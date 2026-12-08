from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from taller import constantes
from taller.models import (
    Bahia,
    Mecanico,
    Orden,
    OrdenRepuesto,
    Repuesto,
    ServicioCatalogo,
)
from taller.tests.test_ordenes_api import PruebaApi


class PruebaFlujo(PruebaApi):
    def setUp(self):
        super().setUp()
        self.filtro = Repuesto.objects.create(
            codigo='FIL-01',
            nombre='Filtro de aceite',
            precio=Decimal('80.00'),
            stock=5,
        )
        self.mecanico = Mecanico.objects.create(nombre='Carlos Ramos')
        self.bahia = Bahia.objects.create(nombre='Bahia 1')
        self.servicio = ServicioCatalogo.objects.create(
            nombre='Cambio de aceite', precio_sugerido=Decimal('35.00')
        )

    def ruta(self, orden_id, destino=''):
        return f'/api/ordenes/{orden_id}/{destino}'

    def detalle(self, orden_id):
        return self.client.get(self.ruta(orden_id)).data

    def nueva_orden(self, placa='abc-123'):
        return self.crear(placa=placa).data['id']

    def cambiar_estado(self, orden_id, estado, version=None):
        if version is None:
            version = self.detalle(orden_id)['version']
        return self.client.post(
            self.ruta(orden_id, 'estado/'),
            {'estado': estado, 'version': version},
            format='json',
        )

    def en_diagnostico(self, placa='abc-123'):
        orden_id = self.nueva_orden(placa)
        respuesta = self.cambiar_estado(orden_id, constantes.DIAGNOSTICO)
        self.assertEqual(respuesta.status_code, 200)
        return orden_id

    def forzar(self, orden_id, estado, **campos):
        Orden.objects.filter(pk=orden_id).update(estado=estado, **campos)

    def parchar(self, orden_id, version=None, **campos):
        if version is None:
            version = self.detalle(orden_id)['version']
        return self.client.patch(
            self.ruta(orden_id), {'version': version, **campos}, format='json'
        )

    def asignar(self, orden_id):
        respuesta = self.parchar(
            orden_id, mecanico_id=self.mecanico.pk, bahia_id=self.bahia.pk
        )
        self.assertEqual(respuesta.status_code, 200)

    def agregar_repuesto(self, orden_id, **cuerpo):
        return self.client.post(
            self.ruta(orden_id, 'repuestos/'), cuerpo, format='json'
        )

    def agregar_mano_obra(self, orden_id, **cuerpo):
        return self.client.post(
            self.ruta(orden_id, 'mano-obra/'), cuerpo, format='json'
        )

    def enviar(self, orden_id, **cuerpo):
        return self.client.post(
            self.ruta(orden_id, 'presupuesto/enviar/'), cuerpo, format='json'
        )

    def aprobada_y_asignada(self, placa='abc-123'):
        orden_id = self.en_diagnostico(placa)
        self.forzar(orden_id, constantes.APROBADO)
        self.asignar(orden_id)
        return orden_id


class EstadosApiTest(PruebaFlujo):
    def test_pasa_de_recibido_a_diagnostico(self):
        orden_id = self.nueva_orden()
        respuesta = self.cambiar_estado(orden_id, 'DIAGNOSTICO')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'DIAGNOSTICO')
        self.assertEqual(respuesta.data['version'], 2)
        estados = [h['estado'] for h in respuesta.data['historial']]
        self.assertEqual(estados, ['RECIBIDO', 'DIAGNOSTICO'])

    def test_guarda_el_motivo_en_el_historial(self):
        orden_id = self.nueva_orden()
        respuesta = self.client.post(
            self.ruta(orden_id, 'estado/'),
            {'estado': 'DIAGNOSTICO', 'version': 1, 'motivo': 'Revision inicial'},
            format='json',
        )
        self.assertEqual(respuesta.data['historial'][-1]['motivo'], 'Revision inicial')

    def test_version_desactualizada_responde_409(self):
        orden_id = self.nueva_orden()
        respuesta = self.cambiar_estado(orden_id, 'DIAGNOSTICO', version=99)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'VERSION_DESACTUALIZADA')
        self.assertEqual(respuesta.data['detalle'], {'version_actual': 1})
        self.assertEqual(self.detalle(orden_id)['estado'], 'RECIBIDO')

    def test_los_estados_con_accion_propia_piden_usar_la_accion(self):
        orden_id = self.en_diagnostico()
        for estado in constantes.ESTADOS_CON_ACCION_PROPIA:
            with self.subTest(estado=estado):
                respuesta = self.cambiar_estado(orden_id, estado)
                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(respuesta.data['codigo'], 'USAR_ACCION')

    def test_transicion_no_permitida_responde_409(self):
        orden_id = self.nueva_orden()
        respuesta = self.cambiar_estado(orden_id, 'LISTO')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')
        self.assertIn('Recibido', respuesta.data['mensaje'])
        self.assertIn('Listo', respuesta.data['mensaje'])

    def test_no_se_repara_sin_aprobacion_del_cliente(self):
        orden_id = self.en_diagnostico()
        respuesta = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')

    def test_estado_desconocido_responde_400(self):
        orden_id = self.nueva_orden()
        respuesta = self.cambiar_estado(orden_id, 'INVENTADO')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('estado', respuesta.data['detalle']['campos'])

    def test_falta_la_version(self):
        orden_id = self.nueva_orden()
        respuesta = self.client.post(
            self.ruta(orden_id, 'estado/'), {'estado': 'DIAGNOSTICO'}, format='json'
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('version', respuesta.data['detalle']['campos'])

    def test_orden_inexistente_responde_404(self):
        respuesta = self.cambiar_estado(999999, 'DIAGNOSTICO', version=1)
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')


class ItemsApiTest(PruebaFlujo):
    def test_agrega_un_repuesto_del_catalogo_con_el_precio_copiado(self):
        orden_id = self.en_diagnostico()
        antes = self.detalle(orden_id)['version']
        respuesta = self.agregar_repuesto(
            orden_id, repuesto_id=self.filtro.pk, cantidad=1
        )
        self.assertEqual(respuesta.status_code, 201)
        linea = respuesta.data['repuestos'][0]
        self.assertEqual(linea['descripcion'], 'Filtro de aceite')
        self.assertEqual(linea['precio'], '80.00')
        self.assertEqual(linea['decision'], 'pendiente')
        self.assertFalse(linea['aporta_cliente'])
        self.assertEqual(
            respuesta.data['totales'],
            {'base': '67.80', 'igv': '12.20', 'total': '80.00'},
        )
        self.assertEqual(respuesta.data['version'], antes + 1)

    def test_el_precio_no_cambia_si_cambia_el_catalogo(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        self.filtro.precio = Decimal('99.00')
        self.filtro.save()
        detalle = self.detalle(orden_id)
        self.assertEqual(detalle['repuestos'][0]['precio'], '80.00')
        self.assertEqual(detalle['totales']['total'], '80.00')

    def test_el_descuento_no_puede_superar_el_monto_de_la_linea(self):
        orden_id = self.en_diagnostico()
        rechazada = self.agregar_repuesto(
            orden_id, repuesto_id=self.filtro.pk, descuento='80.01'
        )
        self.assertEqual(rechazada.status_code, 400)
        self.assertEqual(rechazada.data['codigo'], 'DATOS_INVALIDOS')
        aceptada = self.agregar_repuesto(
            orden_id, repuesto_id=self.filtro.pk, descuento='80.00'
        )
        self.assertEqual(aceptada.status_code, 201)
        self.assertEqual(aceptada.data['totales']['total'], '0.00')

    def test_el_descuento_no_puede_ser_negativo(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_repuesto(
            orden_id, repuesto_id=self.filtro.pk, descuento='-1'
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('descuento', respuesta.data['detalle']['campos'])

    def test_la_cantidad_minima_es_uno(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_repuesto(
            orden_id, repuesto_id=self.filtro.pk, cantidad=0
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('cantidad', respuesta.data['detalle']['campos'])

    def test_repuesto_que_aporta_el_cliente(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_repuesto(
            orden_id,
            aporta_cliente=True,
            descripcion='Pastillas de freno',
            cantidad=2,
        )
        self.assertEqual(respuesta.status_code, 201)
        linea = respuesta.data['repuestos'][0]
        self.assertEqual(linea['precio'], '0.00')
        self.assertEqual(linea['decision'], 'aprobado')
        self.assertTrue(linea['aporta_cliente'])
        self.assertEqual(respuesta.data['totales']['total'], '0.00')
        self.assertIsNone(OrdenRepuesto.objects.get(orden_id=orden_id).repuesto)

    def test_repuesto_del_cliente_sin_descripcion(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_repuesto(orden_id, aporta_cliente=True)
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')

    def test_repuesto_del_cliente_no_admite_descuento(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_repuesto(
            orden_id, aporta_cliente=True, descripcion='Bateria', descuento='5.00'
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_hay_que_elegir_un_repuesto_o_marcar_que_lo_trae_el_cliente(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_repuesto(orden_id, cantidad=1)
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')

    def test_repuesto_inexistente_o_inactivo(self):
        orden_id = self.en_diagnostico()
        inexistente = self.agregar_repuesto(orden_id, repuesto_id=999999)
        self.assertEqual(inexistente.status_code, 400)
        Repuesto.objects.filter(pk=self.filtro.pk).update(activo=False)
        inactivo = self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        self.assertEqual(inactivo.status_code, 400)

    def test_mano_de_obra_desde_el_catalogo(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        self.assertEqual(respuesta.status_code, 201)
        trabajo = respuesta.data['mano_obra'][0]
        self.assertEqual(trabajo['descripcion'], 'Cambio de aceite')
        self.assertEqual(trabajo['precio'], '35.00')
        self.assertEqual(trabajo['decision'], 'pendiente')

    def test_mano_de_obra_con_precio_propio(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_mano_obra(
            orden_id,
            servicio_id=self.servicio.pk,
            descripcion='Cambio con filtro especial',
            precio='50.00',
        )
        trabajo = respuesta.data['mano_obra'][0]
        self.assertEqual(trabajo['descripcion'], 'Cambio con filtro especial')
        self.assertEqual(trabajo['precio'], '50.00')

    def test_mano_de_obra_manual(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_mano_obra(
            orden_id, descripcion='Alineamiento', precio='60.00'
        )
        self.assertEqual(respuesta.status_code, 201)
        self.assertIsNone(
            respuesta.data['mano_obra'][0].get('servicio')
        )

    def test_mano_de_obra_sin_datos(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_mano_obra(orden_id, descripcion='Alineamiento')
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')

    def test_servicio_inexistente(self):
        orden_id = self.en_diagnostico()
        respuesta = self.agregar_mano_obra(orden_id, servicio_id=999999)
        self.assertEqual(respuesta.status_code, 400)

    def test_los_totales_suman_repuestos_y_mano_de_obra(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        respuesta = self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        self.assertEqual(
            respuesta.data['totales'],
            {'base': '97.46', 'igv': '17.54', 'total': '115.00'},
        )

    def test_los_items_solo_se_editan_en_diagnostico(self):
        orden_id = self.nueva_orden()
        repuesto = self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        trabajo = self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        for respuesta in (repuesto, trabajo):
            self.assertEqual(respuesta.status_code, 409)
            self.assertEqual(respuesta.data['codigo'], 'ORDEN_NO_EDITABLE')

    def test_quita_un_repuesto_y_un_trabajo(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        datos = self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk).data
        version = datos['version']
        borrado = self.client.delete(
            self.ruta(orden_id, f'repuestos/{datos["repuestos"][0]["id"]}/')
        )
        self.assertEqual(borrado.status_code, 200)
        self.assertEqual(borrado.data['repuestos'], [])
        self.assertEqual(borrado.data['version'], version + 1)
        borrado = self.client.delete(
            self.ruta(orden_id, f'mano-obra/{datos["mano_obra"][0]["id"]}/')
        )
        self.assertEqual(borrado.status_code, 200)
        self.assertEqual(borrado.data['mano_obra'], [])
        self.assertEqual(
            borrado.data['totales'],
            {'base': '0.00', 'igv': '0.00', 'total': '0.00'},
        )

    def test_quitar_un_item_inexistente_responde_404(self):
        orden_id = self.en_diagnostico()
        respuesta = self.client.delete(self.ruta(orden_id, 'repuestos/999999/'))
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')

    def test_no_se_quita_un_item_de_otra_orden(self):
        primera = self.en_diagnostico()
        datos = self.agregar_repuesto(primera, repuesto_id=self.filtro.pk).data
        segunda = self.en_diagnostico('xyz-987')
        respuesta = self.client.delete(
            self.ruta(segunda, f'repuestos/{datos["repuestos"][0]["id"]}/')
        )
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(len(self.detalle(primera)['repuestos']), 1)

    def test_no_se_quitan_items_despues_de_enviar_el_presupuesto(self):
        orden_id = self.en_diagnostico()
        datos = self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk).data
        self.enviar(orden_id)
        respuesta = self.client.delete(
            self.ruta(orden_id, f'repuestos/{datos["repuestos"][0]["id"]}/')
        )
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'ORDEN_NO_EDITABLE')


class PresupuestoApiTest(PruebaFlujo):
    def test_un_presupuesto_vacio_se_rechaza(self):
        orden_id = self.en_diagnostico()
        respuesta = self.enviar(orden_id)
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'PRESUPUESTO_VACIO')
        self.assertEqual(self.detalle(orden_id)['estado'], 'DIAGNOSTICO')

    def test_envia_el_presupuesto_y_fija_el_vencimiento(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        respuesta = self.enviar(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'PRESUPUESTADO')
        orden = Orden.objects.get(pk=orden_id)
        self.assertEqual(
            orden.presupuesto_vence_en - orden.presupuesto_enviado_en,
            timedelta(days=constantes.VIGENCIA_PRESUPUESTO_DIAS),
        )
        estados = [h['estado'] for h in respuesta.data['historial']]
        self.assertEqual(estados, ['RECIBIDO', 'DIAGNOSTICO', 'PRESUPUESTADO'])

    def test_enviar_solo_con_mano_de_obra_tambien_vale(self):
        orden_id = self.en_diagnostico()
        self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        respuesta = self.enviar(orden_id)
        self.assertEqual(respuesta.status_code, 200)

    def test_el_reenvio_renueva_el_vencimiento_sin_cambiar_el_estado(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        primera = self.enviar(orden_id)
        Orden.objects.filter(pk=orden_id).update(
            presupuesto_vence_en=timezone.now() - timedelta(days=1),
            intentos_fallidos=3,
        )
        segunda = self.enviar(orden_id)
        self.assertEqual(segunda.status_code, 200)
        self.assertEqual(segunda.data['estado'], 'PRESUPUESTADO')
        self.assertEqual(segunda.data['version'], primera.data['version'] + 1)
        self.assertEqual(len(segunda.data['historial']), 3)
        orden = Orden.objects.get(pk=orden_id)
        self.assertGreater(orden.presupuesto_vence_en, timezone.now())
        self.assertEqual(orden.intentos_fallidos, 0)

    def test_enviar_desde_recibido_responde_409(self):
        orden_id = self.nueva_orden()
        respuesta = self.enviar(orden_id)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')

    def test_guarda_el_costo_de_revision(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        respuesta = self.enviar(
            orden_id, costo_revision='20.00', revision_informada=True
        )
        self.assertEqual(respuesta.status_code, 200)
        orden = Orden.objects.get(pk=orden_id)
        self.assertEqual(orden.costo_revision, Decimal('20.00'))
        self.assertTrue(orden.revision_informada)

    def test_costo_de_revision_negativo(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        respuesta = self.enviar(orden_id, costo_revision='-5')
        self.assertEqual(respuesta.status_code, 400)


class EdicionApiTest(PruebaFlujo):
    def test_asigna_mecanico_y_bahia(self):
        orden_id = self.nueva_orden()
        respuesta = self.parchar(
            orden_id, mecanico_id=self.mecanico.pk, bahia_id=self.bahia.pk
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            respuesta.data['mecanico'],
            {'id': self.mecanico.pk, 'nombre': 'Carlos Ramos'},
        )
        self.assertEqual(
            respuesta.data['bahia'], {'id': self.bahia.pk, 'nombre': 'Bahia 1'}
        )

    def test_cada_edicion_sube_la_version(self):
        orden_id = self.nueva_orden()
        respuesta = self.parchar(orden_id, diagnostico='Falla en la bomba')
        self.assertEqual(respuesta.data['version'], 2)

    def test_una_version_vieja_responde_409(self):
        orden_id = self.nueva_orden()
        respuesta = self.parchar(orden_id, version=7, diagnostico='Algo')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'VERSION_DESACTUALIZADA')

    def test_falta_la_version(self):
        orden_id = self.nueva_orden()
        respuesta = self.client.patch(
            self.ruta(orden_id), {'diagnostico': 'Algo'}, format='json'
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('version', respuesta.data['detalle']['campos'])

    def test_mecanico_o_bahia_inexistente_o_inactivo(self):
        orden_id = self.nueva_orden()
        self.assertEqual(self.parchar(orden_id, mecanico_id=999999).status_code, 400)
        self.assertEqual(self.parchar(orden_id, bahia_id=999999).status_code, 400)
        Mecanico.objects.filter(pk=self.mecanico.pk).update(activo=False)
        Bahia.objects.filter(pk=self.bahia.pk).update(activo=False)
        self.assertEqual(
            self.parchar(orden_id, mecanico_id=self.mecanico.pk).status_code, 400
        )
        self.assertEqual(
            self.parchar(orden_id, bahia_id=self.bahia.pk).status_code, 400
        )

    def test_quita_la_asignacion_antes_de_reparar(self):
        orden_id = self.nueva_orden()
        self.asignar(orden_id)
        respuesta = self.parchar(orden_id, mecanico_id=None, bahia_id=None)
        self.assertEqual(respuesta.status_code, 200)
        self.assertIsNone(respuesta.data['mecanico'])
        self.assertIsNone(respuesta.data['bahia'])

    def test_edita_diagnostico_notas_y_fecha_prometida(self):
        orden_id = self.nueva_orden()
        fecha = (timezone.now() + timedelta(days=3)).isoformat()
        respuesta = self.parchar(
            orden_id,
            diagnostico='Falla en la bomba',
            notas_internas='Revisar tambien el alternador',
            notas_cliente='Estara listo en tres dias',
            fecha_prometida=fecha,
            proximo_mantenimiento_km=55000,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['diagnostico'], 'Falla en la bomba')
        self.assertEqual(
            respuesta.data['notas_internas'], 'Revisar tambien el alternador'
        )
        self.assertEqual(
            respuesta.data['notas_cliente'], 'Estara listo en tres dias'
        )
        self.assertIsNotNone(respuesta.data['fecha_prometida'])
        self.assertEqual(respuesta.data['proximo_mantenimiento_km'], 55000)
        self.assertEqual(respuesta.data['semaforo'], 'verde')

    def test_un_campo_no_enviado_no_se_modifica(self):
        orden_id = self.nueva_orden()
        self.parchar(orden_id, diagnostico='Falla en la bomba')
        respuesta = self.parchar(orden_id, notas_cliente='Aviso')
        self.assertEqual(respuesta.data['diagnostico'], 'Falla en la bomba')

    def test_una_orden_cerrada_no_se_edita(self):
        orden_id = self.nueva_orden()
        self.forzar(orden_id, constantes.ENTREGADO)
        respuesta = self.parchar(orden_id, diagnostico='Algo')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'ORDEN_CERRADA')


class ReparacionApiTest(PruebaFlujo):
    def test_sin_mecanico_y_bahia_no_se_repara(self):
        orden_id = self.en_diagnostico()
        self.forzar(orden_id, constantes.APROBADO)
        respuesta = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'FALTA_ASIGNACION')

    def test_con_repuestos_sin_reservar_no_se_repara(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk)
        OrdenRepuesto.objects.filter(orden_id=orden_id).update(
            decision=constantes.DECISION_APROBADO
        )
        self.forzar(orden_id, constantes.APROBADO)
        self.asignar(orden_id)
        bloqueada = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(bloqueada.status_code, 409)
        self.assertEqual(bloqueada.data['codigo'], 'REPUESTOS_SIN_RESERVAR')
        OrdenRepuesto.objects.filter(orden_id=orden_id).update(
            stock_descontado=True
        )
        aceptada = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(aceptada.status_code, 200)
        self.assertEqual(aceptada.data['estado'], 'EN_REPARACION')

    def test_el_repuesto_del_cliente_no_necesita_reserva(self):
        orden_id = self.en_diagnostico()
        self.agregar_repuesto(
            orden_id, aporta_cliente=True, descripcion='Pastillas de freno'
        )
        self.forzar(orden_id, constantes.APROBADO)
        self.asignar(orden_id)
        respuesta = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(respuesta.status_code, 200)

    def test_una_bahia_ocupada_no_admite_otro_auto(self):
        primera = self.aprobada_y_asignada()
        self.forzar(primera, constantes.EN_REPARACION)
        segunda = self.aprobada_y_asignada('xyz-987')
        respuesta = self.cambiar_estado(segunda, 'EN_REPARACION')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'BAHIA_OCUPADA')
        self.assertEqual(respuesta.data['detalle'], {'orden_id': primera})
        self.assertEqual(self.detalle(segunda)['estado'], 'APROBADO')

    def test_no_se_reasigna_una_bahia_ocupada_en_plena_reparacion(self):
        primera = self.aprobada_y_asignada()
        self.forzar(primera, constantes.EN_REPARACION)
        bahia_dos = Bahia.objects.create(nombre='Bahia 2')
        segunda = self.en_diagnostico('xyz-987')
        self.forzar(segunda, constantes.APROBADO)
        self.parchar(segunda, mecanico_id=self.mecanico.pk, bahia_id=bahia_dos.pk)
        self.forzar(segunda, constantes.EN_REPARACION)
        respuesta = self.parchar(segunda, bahia_id=self.bahia.pk)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'BAHIA_OCUPADA')

    def test_no_se_quita_la_asignacion_en_plena_reparacion(self):
        orden_id = self.aprobada_y_asignada()
        self.forzar(orden_id, constantes.EN_REPARACION)
        respuesta = self.parchar(orden_id, mecanico_id=None)
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'FALTA_ASIGNACION')
        self.assertIsNotNone(self.detalle(orden_id)['mecanico'])

    def test_recorrido_con_control_de_calidad_hasta_listo(self):
        orden_id = self.aprobada_y_asignada()
        self.forzar(orden_id, constantes.EN_REPARACION)
        for estado in (
            constantes.CONTROL_CALIDAD,
            constantes.EN_REPARACION,
            constantes.CONTROL_CALIDAD,
            constantes.LISTO,
        ):
            respuesta = self.cambiar_estado(orden_id, estado)
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(respuesta.data['estado'], estado)
        estados = [h['estado'] for h in self.detalle(orden_id)['historial']]
        self.assertEqual(
            estados,
            [
                'RECIBIDO',
                'DIAGNOSTICO',
                'CONTROL_CALIDAD',
                'EN_REPARACION',
                'CONTROL_CALIDAD',
                'LISTO',
            ],
        )

    def test_de_reparacion_se_puede_esperar_un_repuesto(self):
        orden_id = self.aprobada_y_asignada()
        self.forzar(orden_id, constantes.EN_REPARACION)
        respuesta = self.cambiar_estado(orden_id, 'ESPERANDO_REPUESTO')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ESPERANDO_REPUESTO')

    def test_una_orden_cerrada_no_cambia_de_estado(self):
        orden_id = self.nueva_orden()
        self.forzar(orden_id, constantes.ENTREGADO)
        respuesta = self.cambiar_estado(orden_id, 'DIAGNOSTICO')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')


class CatalogosApiTest(PruebaFlujo):
    def test_lista_de_repuestos_activos(self):
        Repuesto.objects.create(
            codigo='VIE-01',
            nombre='Viejo',
            precio=Decimal('10.00'),
            activo=False,
        )
        respuesta = self.client.get('/api/repuestos/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.data), 1)
        self.assertEqual(
            set(respuesta.data[0]),
            {'id', 'codigo', 'nombre', 'precio', 'stock', 'stock_minimo'},
        )
        self.assertEqual(respuesta.data[0]['precio'], '80.00')
        self.assertEqual(respuesta.data[0]['stock'], 5)

    def test_lista_de_mecanicos_y_bahias_activos(self):
        Mecanico.objects.create(nombre='Inactivo', activo=False)
        Bahia.objects.create(nombre='Bahia 9', activo=False)
        mecanicos = self.client.get('/api/mecanicos/')
        bahias = self.client.get('/api/bahias/')
        self.assertEqual(
            mecanicos.data, [{'id': self.mecanico.pk, 'nombre': 'Carlos Ramos'}]
        )
        self.assertEqual(
            bahias.data, [{'id': self.bahia.pk, 'nombre': 'Bahia 1'}]
        )

    def test_lista_de_servicios_activos(self):
        ServicioCatalogo.objects.create(
            nombre='Viejo', precio_sugerido=Decimal('1.00'), activo=False
        )
        respuesta = self.client.get('/api/servicios/')
        self.assertEqual(len(respuesta.data), 1)
        self.assertEqual(
            set(respuesta.data[0]),
            {'id', 'nombre', 'precio_sugerido', 'duracion_minutos'},
        )
        self.assertEqual(respuesta.data[0]['precio_sugerido'], '35.00')


class SesionRequeridaRutasNuevasTest(PruebaFlujo):
    def test_las_rutas_nuevas_exigen_sesion(self):
        self.client.credentials()
        rutas = [
            ('get', '/api/repuestos/'),
            ('get', '/api/mecanicos/'),
            ('get', '/api/bahias/'),
            ('get', '/api/servicios/'),
            ('patch', '/api/ordenes/1/'),
            ('post', '/api/ordenes/1/estado/'),
            ('post', '/api/ordenes/1/repuestos/'),
            ('delete', '/api/ordenes/1/repuestos/1/'),
            ('post', '/api/ordenes/1/mano-obra/'),
            ('delete', '/api/ordenes/1/mano-obra/1/'),
            ('post', '/api/ordenes/1/presupuesto/enviar/'),
        ]
        for metodo, ruta in rutas:
            with self.subTest(metodo=metodo, ruta=ruta):
                respuesta = getattr(self.client, metodo)(ruta)
                self.assertEqual(respuesta.status_code, 401)
                self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')
