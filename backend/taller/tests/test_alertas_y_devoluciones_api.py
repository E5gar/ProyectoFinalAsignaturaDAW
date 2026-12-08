from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from taller import constantes
from taller.models import HistorialEstado, MovimientoStock, Orden, OrdenRepuesto, Repuesto
from taller.tests.test_cierre_api import PruebaCierre
from taller.tests.test_permisos_api import PruebaRoles


class PruebaBaseAlertas(PruebaCierre, PruebaRoles):
    pass


class HistorialOrdenApiTest(PruebaBaseAlertas):
    def test_devuelve_la_linea_de_tiempo_de_la_orden(self):
        orden_id = self.propia()
        self.cambiar_estado(orden_id, 'DIAGNOSTICO')
        respuesta = self.mecanico_cliente.get(self.ruta(orden_id, 'historial/'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            [h['estado'] for h in respuesta.data], ['RECIBIDO', 'DIAGNOSTICO']
        )

    def test_mecanico_no_ve_historial_de_orden_ajena(self):
        ajena = self.ajena()
        self.afirmar_sin_permiso(
            self.mecanico_cliente.get(self.ruta(ajena, 'historial/'))
        )

    def test_orden_inexistente_responde_404(self):
        respuesta = self.client.get('/api/ordenes/999999/historial/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')

    def test_exige_sesion(self):
        self.client.credentials()
        self.assertEqual(
            self.client.get('/api/ordenes/1/historial/').status_code, 401
        )


class DevolverSobranteApiTest(PruebaBaseAlertas):
    def aprobada_con_tres_filtros(self):
        orden_id = self.en_diagnostico()
        self.parchar(orden_id, mecanico_id=self.mecanico.pk, bahia_id=self.bahia.pk)
        self.agregar_repuesto(orden_id, repuesto_id=self.filtro.pk, cantidad=3)
        self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        self.enviar(orden_id)
        self.assertEqual(self.decidir(orden_id).status_code, 200)
        return orden_id

    def test_devuelve_linea_completa_restaura_stock_y_deja_de_cobrar(self):
        orden_id = self.aprobada_con_tres_filtros()
        self.cambiar_estado(orden_id, 'EN_REPARACION')
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        respuesta = self.mecanico_cliente.post(
            self.ruta(orden_id, f'repuestos/{item_id}/devolver/'),
            {'motivo': 'No hizo falta cambiar filtros'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.stock(), 5)
        self.assertEqual(respuesta.data['repuestos'][0]['decision'], 'rechazado')
        self.assertEqual(respuesta.data['totales']['total'], '35.00')
        devolucion = MovimientoStock.objects.get(
            orden_id=orden_id, tipo=constantes.MOVIMIENTO_DEVOLUCION
        )
        self.assertEqual(devolucion.cantidad, 3)
        self.assertEqual(devolucion.motivo, 'No hizo falta cambiar filtros')
        repetida = self.mecanico_cliente.post(
            self.ruta(orden_id, f'repuestos/{item_id}/devolver/'), {}, format='json'
        )
        self.assertEqual(repetida.status_code, 409)
        self.assertEqual(self.stock(), 5)

    def test_devuelve_cantidad_parcial_y_anular_devuelve_solo_el_resto(self):
        orden_id = self.aprobada_con_tres_filtros()
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        respuesta = self.client.post(
            self.ruta(orden_id, f'repuestos/{item_id}/devolver/'),
            {'cantidad': 1},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.stock(), 3)
        self.assertEqual(respuesta.data['totales']['total'], '195.00')
        self.assertEqual(len(respuesta.data['repuestos']), 2)
        anulada = self.client.post(
            self.ruta(orden_id, 'anular/'),
            {'motivo': 'Cancelada'},
            format='json',
        )
        self.assertEqual(anulada.status_code, 200)
        self.assertEqual(self.stock(), 5)

    def test_no_devuelve_mas_de_lo_cotizado_ni_repuesto_del_cliente(self):
        orden_id = self.aprobada_con_tres_filtros()
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        exceso = self.client.post(
            self.ruta(orden_id, f'repuestos/{item_id}/devolver/'),
            {'cantidad': 5},
            format='json',
        )
        self.assertEqual(exceso.status_code, 400)
        self.assertEqual(exceso.data['codigo'], 'DATOS_INVALIDOS')
        otra = self.en_diagnostico('xyz-987')
        self.agregar_repuesto(
            otra, aporta_cliente=True, descripcion='Pastillas propias'
        )
        self.agregar_mano_obra(otra, servicio_id=self.servicio.pk)
        self.enviar(otra)
        trabajo = next(i for i in self.items_de(otra) if i['tipo'] == 'mano_obra')
        self.decidir(otra, [{'tipo': 'mano_obra', 'id': trabajo['id'], 'aprobado': True}])
        cliente_item = self.detalle(otra)['repuestos'][0]['id']
        propio = self.client.post(
            self.ruta(otra, f'repuestos/{cliente_item}/devolver/'), {}, format='json'
        )
        self.assertEqual(propio.status_code, 409)

    def test_solo_en_estados_permitidos_y_con_permiso(self):
        orden_id = self.aprobada_con_tres_filtros()
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        self.afirmar_sin_permiso(
            self.recepcion.post(
                self.ruta(orden_id, f'repuestos/{item_id}/devolver/'), {}, format='json'
            )
        )
        self.afirmar_sin_permiso(
            self.otro_mecanico_cliente.post(
                self.ruta(orden_id, f'repuestos/{item_id}/devolver/'), {}, format='json'
            )
        )
        self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.cambiar_estado(orden_id, 'CONTROL_CALIDAD')
        self.cambiar_estado(orden_id, 'LISTO')
        en_listo = self.client.post(
            self.ruta(orden_id, f'repuestos/{item_id}/devolver/'), {}, format='json'
        )
        self.assertEqual(en_listo.status_code, 409)
        self.assertEqual(en_listo.data['codigo'], 'TRANSICION_INVALIDA')
        self.assertFalse(
            OrdenRepuesto.objects.filter(orden_id=orden_id, decision='rechazado').exists()
        )


class AlertasApiTest(PruebaBaseAlertas):
    def test_devuelve_stock_bajo_presupuestos_sin_respuesta_y_listos_sin_recoger(self):
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=2, stock_minimo=2)
        Repuesto.objects.create(
            codigo='INA-01',
            nombre='Inactivo',
            precio=Decimal('10.00'),
            stock=0,
            stock_minimo=5,
            activo=False,
        )
        presup = self.presupuestada('aaa-111')
        Orden.objects.filter(pk=presup).update(
            presupuesto_enviado_en=timezone.now() - timedelta(days=3)
        )
        presup_reciente = self.presupuestada('bbb-222')
        Orden.objects.filter(pk=presup_reciente).update(
            presupuesto_enviado_en=timezone.now() - timedelta(hours=12)
        )
        listo_viejo = self.en_diagnostico('ccc-333')
        self.forzar(listo_viejo, constantes.LISTO)
        HistorialEstado.objects.create(
            orden_id=listo_viejo,
            estado_anterior=constantes.CONTROL_CALIDAD,
            estado_nuevo=constantes.LISTO,
        )
        HistorialEstado.objects.filter(
            orden_id=listo_viejo, estado_nuevo=constantes.LISTO
        ).update(fecha=timezone.now() - timedelta(days=4))
        respuesta = self.recepcion.get('/api/alertas/')
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.data
        self.assertEqual(
            datos['resumen'],
            {
                'stock_bajo': 1,
                'presupuestos_sin_respuesta': 1,
                'listos_sin_recoger': 1,
                'total': 3,
            },
        )
        self.assertEqual([r['codigo'] for r in datos['stock_bajo']], ['FIL-01'])
        self.assertEqual([o['id'] for o in datos['presupuestos_sin_respuesta']], [presup])
        self.assertEqual([o['id'] for o in datos['listos_sin_recoger']], [listo_viejo])

    def test_permisos_de_alertas(self):
        self.assertEqual(self.client.get('/api/alertas/').status_code, 200)
        self.assertEqual(self.recepcion.get('/api/alertas/').status_code, 200)
        self.afirmar_sin_permiso(self.mecanico_cliente.get('/api/alertas/'))
        self.client.credentials()
        self.assertEqual(self.client.get('/api/alertas/').status_code, 401)
