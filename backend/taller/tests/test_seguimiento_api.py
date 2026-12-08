from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from taller import constantes
from taller.models import MovimientoStock, Orden, OrdenRepuesto, Repuesto
from taller.tests.test_presupuesto_api import PruebaFlujo

CODIGO = '4321'

CAMPOS_SEGUIMIENTO = {
    'placa',
    'estado',
    'fecha_prometida',
    'notas_cliente',
    'vence_en',
    'puede_decidir',
    'items',
    'totales',
    'historial',
}


class PruebaSeguimiento(PruebaFlujo):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.publico = APIClient()

    def ruta_publica(self, orden_id, destino=''):
        token = Orden.objects.get(pk=orden_id).token_publico
        return f'/api/publico/seguimiento/{token}/{destino}'

    def ver(self, orden_id):
        return self.publico.get(self.ruta_publica(orden_id))

    def items_de(self, orden_id):
        return self.ver(orden_id).data['items']

    def decisiones(self, orden_id, aprobado):
        return [
            {'tipo': item['tipo'], 'id': item['id'], 'aprobado': aprobado}
            for item in self.items_de(orden_id)
        ]

    def decidir(self, orden_id, decisiones=None, codigo=CODIGO):
        if decisiones is None:
            decisiones = self.decisiones(orden_id, True)
        return self.publico.post(
            self.ruta_publica(orden_id, 'decision/'),
            {'codigo': codigo, 'decisiones': decisiones},
            format='json',
        )

    def presupuestada(self, placa='abc-123', cantidad=1):
        orden_id = self.en_diagnostico(placa)
        self.agregar_repuesto(
            orden_id, repuesto_id=self.filtro.pk, cantidad=cantidad
        )
        self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        self.enviar(orden_id)
        return orden_id

    def orden(self, orden_id):
        return Orden.objects.get(pk=orden_id)

    def stock(self):
        return Repuesto.objects.get(pk=self.filtro.pk).stock


class VerSeguimientoTest(PruebaSeguimiento):
    def test_devuelve_solo_los_campos_publicos(self):
        orden_id = self.presupuestada()
        respuesta = self.ver(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.data
        self.assertEqual(set(datos), CAMPOS_SEGUIMIENTO)
        self.assertEqual(datos['placa'], 'ABC123')
        self.assertEqual(datos['estado'], 'PRESUPUESTADO')
        self.assertTrue(datos['puede_decidir'])
        self.assertIsNotNone(datos['vence_en'])
        self.assertEqual(
            datos['totales'],
            {'base': '97.46', 'igv': '17.54', 'total': '115.00'},
        )

    def test_items_con_tipo_precio_y_decision(self):
        orden_id = self.presupuestada()
        repuesto, trabajo = self.items_de(orden_id)
        self.assertEqual(
            set(repuesto),
            {'tipo', 'id', 'descripcion', 'cantidad', 'precio', 'decision'},
        )
        self.assertEqual(repuesto['tipo'], 'repuesto')
        self.assertEqual(repuesto['descripcion'], 'Filtro de aceite')
        self.assertEqual(repuesto['precio'], '80.00')
        self.assertEqual(repuesto['decision'], 'pendiente')
        self.assertEqual(trabajo['tipo'], 'mano_obra')
        self.assertEqual(trabajo['cantidad'], 1)
        self.assertEqual(trabajo['precio'], '35.00')

    def test_el_historial_solo_trae_estado_y_fecha(self):
        orden_id = self.presupuestada()
        historial = self.ver(orden_id).data['historial']
        self.assertEqual(
            [h['estado'] for h in historial],
            ['RECIBIDO', 'DIAGNOSTICO', 'PRESUPUESTADO'],
        )
        for hito in historial:
            self.assertEqual(set(hito), {'estado', 'fecha'})

    def test_no_expone_datos_internos(self):
        orden_id = self.presupuestada()
        Orden.objects.filter(pk=orden_id).update(
            notas_internas='NOTA-SECRETA-INTERNA',
            diagnostico='DIAGNOSTICO-INTERNO',
            recoge_nombre='Pedro Recoge',
            recoge_dni='87654321',
            notas_cliente='Pasa por la tarde',
        )
        contenido = self.ver(orden_id).content.decode('utf-8')
        for prohibido in (
            'NOTA-SECRETA-INTERNA',
            'DIAGNOSTICO-INTERNO',
            'Marta Rojas',
            '987654321',
            'Pedro Recoge',
            '87654321',
            'Toyota',
            'Yaris',
            'FIL-01',
        ):
            with self.subTest(dato=prohibido):
                self.assertNotIn(prohibido, contenido)
        self.assertIn('Pasa por la tarde', contenido)

    def test_un_token_inexistente_responde_404(self):
        respuesta = self.publico.get('/api/publico/seguimiento/no-existe/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')

    def test_un_token_viejo_en_la_cabecera_no_estorba(self):
        orden_id = self.presupuestada()
        self.publico.credentials(HTTP_AUTHORIZATION='Token invalido')
        self.assertEqual(self.ver(orden_id).status_code, 200)

    def test_enlace_vencido_responde_410(self):
        orden_id = self.presupuestada()
        Orden.objects.filter(pk=orden_id).update(
            enlace_expira_en=timezone.now() - timedelta(minutes=1)
        )
        consulta = self.ver(orden_id)
        self.assertEqual(consulta.status_code, 410)
        self.assertEqual(consulta.data['codigo'], 'ENLACE_VENCIDO')
        decision = self.decidir(orden_id, [])
        self.assertEqual(decision.status_code, 410)
        self.assertEqual(decision.data['codigo'], 'ENLACE_VENCIDO')

    def test_enlace_con_vigencia_futura_funciona(self):
        orden_id = self.presupuestada()
        Orden.objects.filter(pk=orden_id).update(
            enlace_expira_en=timezone.now() + timedelta(days=3)
        )
        self.assertEqual(self.ver(orden_id).status_code, 200)


class DecisionTest(PruebaSeguimiento):
    def test_aprobar_todo_descuenta_el_stock_y_pasa_a_aprobado(self):
        orden_id = self.presupuestada()
        respuesta = self.decidir(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'APROBADO')
        self.assertFalse(respuesta.data['puede_decidir'])
        self.assertEqual(
            {item['decision'] for item in respuesta.data['items']}, {'aprobado'}
        )
        self.assertEqual(self.stock(), 4)
        movimiento = MovimientoStock.objects.get(orden_id=orden_id)
        self.assertEqual(movimiento.tipo, constantes.MOVIMIENTO_SALIDA)
        self.assertEqual(movimiento.cantidad, 1)
        self.assertIsNone(movimiento.usuario)
        self.assertTrue(OrdenRepuesto.objects.get(orden_id=orden_id).stock_descontado)
        ultimo = self.detalle(orden_id)['historial'][-1]
        self.assertEqual(ultimo['estado'], 'APROBADO')
        self.assertEqual(ultimo['actor'], 'cliente')

    def test_descuenta_la_cantidad_completa(self):
        orden_id = self.presupuestada(cantidad=2)
        self.decidir(orden_id)
        self.assertEqual(self.stock(), 3)

    def test_aprobar_dos_veces_no_descuenta_dos_veces(self):
        orden_id = self.presupuestada()
        primera = self.decidir(orden_id)
        segunda = self.decidir(orden_id)
        self.assertEqual(primera.status_code, 200)
        self.assertEqual(segunda.status_code, 200)
        self.assertEqual(segunda.data['estado'], 'APROBADO')
        self.assertEqual(self.stock(), 4)
        self.assertEqual(MovimientoStock.objects.filter(orden_id=orden_id).count(), 1)

    def test_una_segunda_decision_distinta_no_cambia_nada(self):
        orden_id = self.presupuestada()
        self.decidir(orden_id)
        repetida = self.decidir(orden_id, self.decisiones(orden_id, False))
        self.assertEqual(repetida.status_code, 200)
        self.assertEqual(repetida.data['estado'], 'APROBADO')
        self.assertEqual(self.stock(), 4)

    def test_aprobacion_parcial_solo_el_repuesto(self):
        orden_id = self.presupuestada()
        decisiones = [
            {'tipo': i['tipo'], 'id': i['id'], 'aprobado': i['tipo'] == 'repuesto'}
            for i in self.items_de(orden_id)
        ]
        respuesta = self.decidir(orden_id, decisiones)
        self.assertEqual(respuesta.data['estado'], 'APROBADO')
        self.assertEqual(respuesta.data['totales']['total'], '80.00')
        estados = {i['tipo']: i['decision'] for i in respuesta.data['items']}
        self.assertEqual(estados, {'repuesto': 'aprobado', 'mano_obra': 'rechazado'})
        self.assertEqual(self.stock(), 4)

    def test_aprobacion_parcial_solo_la_mano_de_obra_no_toca_el_stock(self):
        orden_id = self.presupuestada()
        decisiones = [
            {'tipo': i['tipo'], 'id': i['id'], 'aprobado': i['tipo'] == 'mano_obra'}
            for i in self.items_de(orden_id)
        ]
        respuesta = self.decidir(orden_id, decisiones)
        self.assertEqual(respuesta.data['estado'], 'APROBADO')
        self.assertEqual(respuesta.data['totales']['total'], '35.00')
        self.assertEqual(self.stock(), 5)
        self.assertFalse(MovimientoStock.objects.filter(orden_id=orden_id).exists())

    def test_rechazar_todo_pasa_a_rechazado_sin_tocar_el_stock(self):
        orden_id = self.presupuestada()
        respuesta = self.decidir(orden_id, self.decisiones(orden_id, False))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'RECHAZADO')
        self.assertEqual(
            respuesta.data['totales'],
            {'base': '0.00', 'igv': '0.00', 'total': '0.00'},
        )
        self.assertEqual(self.stock(), 5)
        self.assertEqual(
            self.detalle(orden_id)['historial'][-1]['actor'], 'cliente'
        )

    def test_rechazo_total_con_revision_informada_cobra_solo_la_revision(self):
        orden_id = self.presupuestada()
        Orden.objects.filter(pk=orden_id).update(
            costo_revision=Decimal('20.00'), revision_informada=True
        )
        respuesta = self.decidir(orden_id, self.decisiones(orden_id, False))
        self.assertEqual(respuesta.data['estado'], 'RECHAZADO')
        self.assertEqual(
            respuesta.data['totales'],
            {
                'base': '16.95',
                'igv': '3.05',
                'total': '20.00',
                'costo_revision': '20.00',
            },
        )

    def test_sin_stock_pasa_a_esperando_repuesto_y_no_descuenta_nada(self):
        bujia = Repuesto.objects.create(
            codigo='BUJ-01', nombre='Bujia', precio=Decimal('15.00'), stock=0
        )
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        self.agregar_repuesto(orden_id, repuesto_id=bujia.pk)
        self.enviar(orden_id)
        respuesta = self.decidir(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ESPERANDO_REPUESTO')
        self.assertEqual(self.stock(), 5)
        self.assertEqual(Repuesto.objects.get(pk=bujia.pk).stock, 0)
        self.assertFalse(MovimientoStock.objects.filter(orden_id=orden_id).exists())
        self.assertFalse(
            OrdenRepuesto.objects.filter(
                orden_id=orden_id, stock_descontado=True
            ).exists()
        )
        self.assertEqual(
            {i['decision'] for i in respuesta.data['items']}, {'aprobado'}
        )

    def test_la_ultima_pieza_solo_la_recibe_una_orden(self):
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=1)
        primera = self.presupuestada('abc-123')
        segunda = self.presupuestada('xyz-987')
        self.assertEqual(self.decidir(primera).data['estado'], 'APROBADO')
        self.assertEqual(
            self.decidir(segunda).data['estado'], 'ESPERANDO_REPUESTO'
        )
        self.assertEqual(self.stock(), 0)

    def test_falta_un_item_se_rechaza_y_no_cambia_nada(self):
        orden_id = self.presupuestada()
        repuesto, trabajo = self.items_de(orden_id)
        respuesta = self.decidir(
            orden_id,
            [{'tipo': repuesto['tipo'], 'id': repuesto['id'], 'aprobado': True}],
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
        self.assertEqual(
            respuesta.data['detalle']['faltan'],
            [{'tipo': trabajo['tipo'], 'id': trabajo['id']}],
        )
        self.assertEqual(self.detalle(orden_id)['estado'], 'PRESUPUESTADO')
        self.assertEqual(self.stock(), 5)
        self.assertEqual(self.orden(orden_id).intentos_fallidos, 0)

    def test_una_lista_vacia_se_rechaza(self):
        orden_id = self.presupuestada()
        respuesta = self.decidir(orden_id, [])
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')

    def test_un_item_ajeno_o_repetido_se_rechaza(self):
        orden_id = self.presupuestada()
        validas = self.decisiones(orden_id, True)
        ajeno = self.decidir(
            orden_id,
            validas + [{'tipo': 'repuesto', 'id': 999999, 'aprobado': True}],
        )
        repetido = self.decidir(orden_id, validas + [validas[0]])
        self.assertEqual(ajeno.status_code, 400)
        self.assertEqual(repetido.status_code, 400)
        self.assertEqual(self.detalle(orden_id)['estado'], 'PRESUPUESTADO')

    def test_faltan_campos(self):
        orden_id = self.presupuestada()
        respuesta = self.publico.post(
            self.ruta_publica(orden_id, 'decision/'), {}, format='json'
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('codigo', respuesta.data['detalle']['campos'])
        self.assertIn('decisiones', respuesta.data['detalle']['campos'])

    def test_un_codigo_con_formato_invalido_no_cuenta_como_intento(self):
        orden_id = self.presupuestada()
        for codigo in ('12', 'abcd', '43210'):
            with self.subTest(codigo=codigo):
                respuesta = self.decidir(orden_id, codigo=codigo)
                self.assertEqual(respuesta.status_code, 400)
                self.assertIn('codigo', respuesta.data['detalle']['campos'])
        self.assertEqual(self.orden(orden_id).intentos_fallidos, 0)

    def test_el_repuesto_del_cliente_no_se_decide_y_no_toca_el_stock(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(
            orden_id, aporta_cliente=True, descripcion='Pastillas de freno'
        )
        self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        self.enviar(orden_id)
        items = self.items_de(orden_id)
        pastillas = next(i for i in items if i['descripcion'] == 'Pastillas de freno')
        trabajo = next(i for i in items if i['tipo'] == 'mano_obra')
        self.assertEqual(pastillas['decision'], 'aprobado')
        respuesta = self.decidir(
            orden_id,
            [{'tipo': 'mano_obra', 'id': trabajo['id'], 'aprobado': True}],
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'APROBADO')
        self.assertEqual(self.stock(), 5)
        self.assertFalse(MovimientoStock.objects.filter(orden_id=orden_id).exists())

    def test_rechazar_lo_cobrable_rechaza_tambien_el_repuesto_del_cliente(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(
            orden_id, aporta_cliente=True, descripcion='Pastillas de freno'
        )
        self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        self.enviar(orden_id)
        trabajo = next(i for i in self.items_de(orden_id) if i['tipo'] == 'mano_obra')
        respuesta = self.decidir(
            orden_id,
            [{'tipo': 'mano_obra', 'id': trabajo['id'], 'aprobado': False}],
        )
        self.assertEqual(respuesta.data['estado'], 'RECHAZADO')
        self.assertEqual(
            {i['decision'] for i in respuesta.data['items']}, {'rechazado'}
        )

    def test_una_orden_fuera_de_presupuestado_responde_409(self):
        orden_id = self.en_diagnostico()
        respuesta = self.decidir(orden_id, [])
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')

    def test_una_orden_anulada_no_admite_decision(self):
        orden_id = self.presupuestada()
        decisiones = self.decisiones(orden_id, True)
        self.forzar(orden_id, constantes.ANULADA)
        respuesta = self.decidir(orden_id, decisiones)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')
        self.assertEqual(self.stock(), 5)

    def test_un_presupuesto_vencido_no_se_aprueba_y_el_reenvio_lo_habilita(self):
        orden_id = self.presupuestada()
        Orden.objects.filter(pk=orden_id).update(
            presupuesto_vence_en=timezone.now() - timedelta(days=1)
        )
        self.assertFalse(self.ver(orden_id).data['puede_decidir'])
        vencido = self.decidir(orden_id)
        self.assertEqual(vencido.status_code, 409)
        self.assertEqual(vencido.data['codigo'], 'PRESUPUESTO_VENCIDO')
        self.assertEqual(self.detalle(orden_id)['estado'], 'PRESUPUESTADO')
        self.assertEqual(self.stock(), 5)
        self.enviar(orden_id)
        self.assertTrue(self.ver(orden_id).data['puede_decidir'])
        self.assertEqual(self.decidir(orden_id).status_code, 200)

    def test_despues_de_aprobar_el_taller_puede_pasar_a_reparacion(self):
        orden_id = self.presupuestada()
        self.decidir(orden_id)
        self.asignar(orden_id)
        respuesta = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'EN_REPARACION')


class IntentosTest(PruebaSeguimiento):
    def test_un_codigo_incorrecto_se_cuenta_aunque_la_peticion_falle(self):
        orden_id = self.presupuestada()
        respuesta = self.decidir(orden_id, codigo='0000')
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.data['codigo'], 'CODIGO_INCORRECTO')
        self.assertEqual(respuesta.data['detalle'], {'intentos_restantes': 4})
        self.assertEqual(self.orden(orden_id).intentos_fallidos, 1)
        self.assertEqual(self.detalle(orden_id)['estado'], 'PRESUPUESTADO')
        self.assertEqual(self.stock(), 5)

    def test_cinco_fallos_bloquean_el_enlace(self):
        orden_id = self.presupuestada()
        for restantes in (4, 3, 2, 1):
            respuesta = self.decidir(orden_id, codigo='0000')
            self.assertEqual(respuesta.status_code, 403)
            self.assertEqual(
                respuesta.data['detalle'], {'intentos_restantes': restantes}
            )
        quinta = self.decidir(orden_id, codigo='0000')
        self.assertEqual(quinta.status_code, 429)
        self.assertEqual(quinta.data['codigo'], 'DEMASIADOS_INTENTOS')
        self.assertEqual(quinta.data['detalle'], {'espera_segundos': 900})
        orden = self.orden(orden_id)
        self.assertIsNotNone(orden.bloqueado_hasta)
        self.assertEqual(orden.intentos_fallidos, 0)

    def test_bloqueado_ni_el_codigo_correcto_sirve_hasta_que_pase_el_tiempo(self):
        orden_id = self.presupuestada()
        for _ in range(5):
            self.decidir(orden_id, codigo='0000')
        bloqueada = self.decidir(orden_id)
        self.assertEqual(bloqueada.status_code, 429)
        espera = bloqueada.data['detalle']['espera_segundos']
        self.assertTrue(0 < espera <= 900)
        self.assertEqual(self.detalle(orden_id)['estado'], 'PRESUPUESTADO')
        self.assertFalse(self.ver(orden_id).data['puede_decidir'])
        Orden.objects.filter(pk=orden_id).update(
            bloqueado_hasta=timezone.now() - timedelta(seconds=1)
        )
        self.assertTrue(self.ver(orden_id).data['puede_decidir'])
        respuesta = self.decidir(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        orden = self.orden(orden_id)
        self.assertEqual(orden.intentos_fallidos, 0)
        self.assertIsNone(orden.bloqueado_hasta)

    def test_el_exito_reinicia_el_contador(self):
        orden_id = self.presupuestada()
        self.decidir(orden_id, codigo='0000')
        self.decidir(orden_id, codigo='1111')
        self.assertEqual(self.orden(orden_id).intentos_fallidos, 2)
        self.assertEqual(self.decidir(orden_id).status_code, 200)
        self.assertEqual(self.orden(orden_id).intentos_fallidos, 0)

    def test_reenviar_el_presupuesto_levanta_el_bloqueo(self):
        orden_id = self.presupuestada()
        for _ in range(5):
            self.decidir(orden_id, codigo='0000')
        self.assertEqual(self.decidir(orden_id).status_code, 429)
        self.enviar(orden_id)
        orden = self.orden(orden_id)
        self.assertIsNone(orden.bloqueado_hasta)
        self.assertEqual(self.decidir(orden_id).status_code, 200)


class ReservarApiTest(PruebaSeguimiento):
    def esperando(self):
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=0)
        orden_id = self.presupuestada()
        self.decidir(orden_id)
        self.assertEqual(self.detalle(orden_id)['estado'], 'ESPERANDO_REPUESTO')
        return orden_id

    def reservar(self, orden_id):
        return self.client.post(self.ruta(orden_id, 'reservar/'), {}, format='json')

    def test_con_stock_nuevo_la_reserva_aprueba_la_orden(self):
        orden_id = self.esperando()
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=3)
        respuesta = self.reservar(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'APROBADO')
        self.assertEqual(self.stock(), 2)
        self.assertTrue(OrdenRepuesto.objects.get(orden_id=orden_id).stock_descontado)
        movimiento = MovimientoStock.objects.get(orden_id=orden_id)
        self.assertEqual(movimiento.cantidad, 1)
        self.assertIsNotNone(movimiento.usuario)
        self.assertEqual(respuesta.data['historial'][-1]['actor'], 'personal')

    def test_sin_stock_responde_409_y_no_cambia_nada(self):
        orden_id = self.esperando()
        respuesta = self.reservar(orden_id)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'SIN_STOCK')
        self.assertEqual(
            respuesta.data['detalle']['faltantes'],
            [
                {
                    'repuesto_id': self.filtro.pk,
                    'nombre': 'Filtro de aceite',
                    'necesario': 1,
                    'disponible': 0,
                }
            ],
        )
        self.assertEqual(self.detalle(orden_id)['estado'], 'ESPERANDO_REPUESTO')
        self.assertFalse(MovimientoStock.objects.filter(orden_id=orden_id).exists())

    def test_reservar_dos_veces_no_descuenta_dos_veces(self):
        orden_id = self.esperando()
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=3)
        self.reservar(orden_id)
        segunda = self.reservar(orden_id)
        self.assertEqual(segunda.status_code, 409)
        self.assertEqual(segunda.data['codigo'], 'TRANSICION_INVALIDA')
        self.assertEqual(self.stock(), 2)

    def test_solo_se_reserva_una_orden_que_espera_repuesto(self):
        orden_id = self.en_diagnostico()
        respuesta = self.reservar(orden_id)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')

    def test_orden_inexistente(self):
        respuesta = self.reservar(999999)
        self.assertEqual(respuesta.status_code, 404)

    def test_exige_sesion(self):
        orden_id = self.esperando()
        self.client.credentials()
        respuesta = self.reservar(orden_id)
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')

    def test_despues_de_reservar_se_puede_reparar(self):
        orden_id = self.esperando()
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=3)
        self.reservar(orden_id)
        self.asignar(orden_id)
        respuesta = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(respuesta.status_code, 200)


class LimiteApiTest(PruebaSeguimiento):
    def test_supera_el_limite_de_peticiones(self):
        orden_id = self.presupuestada()
        ruta = self.ruta_publica(orden_id)
        cache.clear()
        with mock.patch.object(constantes, 'LIMITE_SEGUIMIENTO', '3/min'):
            for _ in range(3):
                self.assertEqual(self.publico.get(ruta).status_code, 200)
            respuesta = self.publico.get(ruta)
        self.assertEqual(respuesta.status_code, 429)
        self.assertEqual(respuesta.data['codigo'], 'DEMASIADOS_INTENTOS')
        self.assertIn('espera_segundos', respuesta.data['detalle'])
