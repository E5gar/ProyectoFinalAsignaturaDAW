from datetime import timedelta

from django.utils import timezone

from taller import constantes
from taller.models import MovimientoStock, Orden, OrdenRepuesto, Repuesto
from taller.tests.test_seguimiento_api import PruebaSeguimiento

DNI = '12345678'

CAMPOS_VISITA = {
    'id',
    'estado',
    'fecha_ingreso',
    'fecha_entrega',
    'kilometraje',
    'cliente',
    'mecanico',
    'diagnostico',
    'total',
}


class PruebaCierre(PruebaSeguimiento):
    def en_reparacion(self, placa='abc-123'):
        orden_id = self.presupuestada(placa)
        self.assertEqual(self.decidir(orden_id).status_code, 200)
        self.asignar(orden_id)
        respuesta = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(respuesta.status_code, 200)
        return orden_id

    def listo(self, placa='abc-123'):
        orden_id = self.en_reparacion(placa)
        for estado in ('CONTROL_CALIDAD', 'LISTO'):
            self.assertEqual(self.cambiar_estado(orden_id, estado).status_code, 200)
        return orden_id

    def entregar(self, orden_id, **cambios):
        cuerpo = {'nombre': 'Pedro Quispe', 'dni': DNI}
        cuerpo.update(cambios)
        return self.client.post(
            self.ruta(orden_id, 'entregar/'), cuerpo, format='json'
        )

    def anular(self, orden_id, **cambios):
        cuerpo = {'motivo': 'El cliente retiro el vehiculo'}
        cuerpo.update(cambios)
        return self.client.post(
            self.ruta(orden_id, 'anular/'), cuerpo, format='json'
        )

    def devoluciones(self, orden_id):
        return MovimientoStock.objects.filter(
            orden_id=orden_id, tipo=constantes.MOVIMIENTO_DEVOLUCION
        )


class DetalleRevisionTest(PruebaCierre):
    def test_el_detalle_trae_el_costo_y_el_aviso_de_revision(self):
        orden_id = self.nueva_orden()
        inicial = self.detalle(orden_id)
        self.assertEqual(inicial['costo_revision'], '0.00')
        self.assertFalse(inicial['revision_informada'])
        respuesta = self.parchar(
            orden_id, costo_revision='25.50', revision_informada=True
        )
        self.assertEqual(respuesta.data['costo_revision'], '25.50')
        self.assertTrue(respuesta.data['revision_informada'])


class EntregaTest(PruebaCierre):
    def test_entrega_una_orden_lista(self):
        orden_id = self.listo()
        respuesta = self.entregar(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.data
        self.assertEqual(datos['estado'], 'ENTREGADO')
        self.assertEqual(datos['recoge_nombre'], 'Pedro Quispe')
        self.assertEqual(datos['recoge_dni'], DNI)
        self.assertIsNotNone(datos['fecha_entrega'])
        self.assertIsNotNone(datos['enlace']['expira_en'])
        self.assertEqual(datos['historial'][-1]['estado'], 'ENTREGADO')
        orden = self.orden(orden_id)
        self.assertEqual(
            orden.enlace_expira_en - orden.fecha_entrega,
            timedelta(days=constantes.VIGENCIA_ENLACE_DIAS),
        )

    def test_el_dni_debe_tener_ocho_digitos(self):
        orden_id = self.listo()
        for dni in ('1234567', '123456789', 'abcdefgh', ''):
            with self.subTest(dni=dni):
                respuesta = self.entregar(orden_id, dni=dni)
                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
                self.assertIn('dni', respuesta.data['detalle']['campos'])
        self.assertEqual(self.detalle(orden_id)['estado'], 'LISTO')

    def test_falta_el_nombre(self):
        orden_id = self.listo()
        respuesta = self.client.post(
            self.ruta(orden_id, 'entregar/'), {'dni': DNI}, format='json'
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('nombre', respuesta.data['detalle']['campos'])

    def test_solo_se_entrega_una_orden_lista_o_rechazada(self):
        orden_id = self.en_reparacion()
        respuesta = self.entregar(orden_id)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')
        self.assertIn('En reparación', respuesta.data['mensaje'])

    def test_una_orden_rechazada_se_entrega_sin_reparar(self):
        orden_id = self.presupuestada()
        self.decidir(orden_id, self.decisiones(orden_id, False))
        respuesta = self.entregar(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ENTREGADO_SIN_REPARAR')

    def test_no_se_entrega_dos_veces(self):
        orden_id = self.listo()
        self.entregar(orden_id)
        respuesta = self.entregar(orden_id)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'ORDEN_CERRADA')

    def test_la_version_si_se_envia_se_comprueba(self):
        orden_id = self.listo()
        vieja = self.entregar(orden_id, version=99)
        self.assertEqual(vieja.status_code, 409)
        self.assertEqual(vieja.data['codigo'], 'VERSION_DESACTUALIZADA')
        actual = self.detalle(orden_id)['version']
        self.assertEqual(self.entregar(orden_id, version=actual).status_code, 200)

    def test_el_enlace_sigue_activo_unos_dias_y_luego_vence(self):
        orden_id = self.listo()
        self.entregar(orden_id)
        vigente = self.ver(orden_id)
        self.assertEqual(vigente.status_code, 200)
        self.assertEqual(vigente.data['estado'], 'ENTREGADO')
        self.assertFalse(vigente.data['puede_decidir'])
        Orden.objects.filter(pk=orden_id).update(
            enlace_expira_en=timezone.now() - timedelta(minutes=1)
        )
        vencido = self.ver(orden_id)
        self.assertEqual(vencido.status_code, 410)
        self.assertEqual(vencido.data['codigo'], 'ENLACE_VENCIDO')

    def test_tras_entregar_la_placa_admite_una_nueva_orden(self):
        orden_id = self.listo()
        self.entregar(orden_id)
        self.assertEqual(self.crear().status_code, 201)


class AnulacionTest(PruebaCierre):
    def test_anula_una_orden_recibida_con_motivo(self):
        orden_id = self.nueva_orden()
        respuesta = self.anular(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ANULADA')
        ultimo = respuesta.data['historial'][-1]
        self.assertEqual(ultimo['estado'], 'ANULADA')
        self.assertEqual(ultimo['motivo'], 'El cliente retiro el vehiculo')
        self.assertIsNotNone(respuesta.data['enlace']['expira_en'])

    def test_el_motivo_es_obligatorio(self):
        orden_id = self.nueva_orden()
        vacio = self.client.post(self.ruta(orden_id, 'anular/'), {}, format='json')
        espacios = self.anular(orden_id, motivo='   ')
        for respuesta in (vacio, espacios):
            self.assertEqual(respuesta.status_code, 400)
            self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
            self.assertIn('motivo', respuesta.data['detalle']['campos'])
        self.assertEqual(self.detalle(orden_id)['estado'], 'RECIBIDO')

    def test_anular_una_orden_aprobada_devuelve_el_stock(self):
        orden_id = self.presupuestada()
        self.decidir(orden_id)
        self.assertEqual(self.stock(), 4)
        respuesta = self.anular(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.stock(), 5)
        devolucion = self.devoluciones(orden_id).get()
        self.assertEqual(devolucion.cantidad, 1)
        self.assertIn('El cliente retiro el vehiculo', devolucion.motivo)
        self.assertIsNotNone(devolucion.usuario)
        self.assertFalse(
            OrdenRepuesto.objects.get(orden_id=orden_id).stock_descontado
        )

    def test_anular_sin_stock_descontado_no_mueve_nada(self):
        orden_id = self.presupuestada()
        self.assertEqual(self.anular(orden_id).status_code, 200)
        self.assertEqual(self.stock(), 5)
        self.assertFalse(self.devoluciones(orden_id).exists())

    def test_anula_una_orden_que_espera_repuesto(self):
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=0)
        orden_id = self.presupuestada()
        self.decidir(orden_id)
        respuesta = self.anular(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ANULADA')
        self.assertEqual(self.stock(), 0)
        self.assertFalse(self.devoluciones(orden_id).exists())

    def test_no_se_anula_en_reparacion_ni_en_control_de_calidad(self):
        orden_id = self.en_reparacion()
        en_reparacion = self.anular(orden_id)
        self.assertEqual(en_reparacion.status_code, 409)
        self.assertEqual(en_reparacion.data['codigo'], 'TRANSICION_INVALIDA')
        self.cambiar_estado(orden_id, 'CONTROL_CALIDAD')
        en_control = self.anular(orden_id)
        self.assertEqual(en_control.status_code, 409)
        self.assertEqual(self.stock(), 4)
        self.assertFalse(self.devoluciones(orden_id).exists())

    def test_no_se_anula_una_orden_lista(self):
        orden_id = self.listo()
        respuesta = self.anular(orden_id)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')

    def test_no_se_anula_dos_veces(self):
        orden_id = self.nueva_orden()
        self.anular(orden_id)
        respuesta = self.anular(orden_id)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'ORDEN_CERRADA')

    def test_tras_anular_la_placa_admite_una_nueva_orden(self):
        orden_id = self.nueva_orden()
        self.anular(orden_id)
        self.assertEqual(self.crear().status_code, 201)


class EsperaDeRepuestoTest(PruebaCierre):
    def test_una_orden_detenida_en_plena_reparacion_vuelve_con_reservar(self):
        orden_id = self.en_reparacion()
        detenida = self.cambiar_estado(orden_id, 'ESPERANDO_REPUESTO')
        self.assertEqual(detenida.status_code, 200)
        reserva = self.client.post(
            self.ruta(orden_id, 'reservar/'), {}, format='json'
        )
        self.assertEqual(reserva.status_code, 200)
        self.assertEqual(reserva.data['estado'], 'APROBADO')
        self.assertEqual(self.stock(), 4)
        retoma = self.cambiar_estado(orden_id, 'EN_REPARACION')
        self.assertEqual(retoma.status_code, 200)
        self.assertEqual(retoma.data['estado'], 'EN_REPARACION')


class HistorialVehiculoTest(PruebaCierre):
    def test_lista_las_visitas_de_la_mas_nueva_a_la_mas_antigua(self):
        primera = self.listo()
        self.entregar(primera)
        segunda = self.crear().data['id']
        respuesta = self.client.get('/api/vehiculos/abc-123/historial/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.data), {'vehiculo', 'visitas'})
        self.assertEqual(respuesta.data['vehiculo']['placa'], 'ABC123')
        visitas = respuesta.data['visitas']
        self.assertEqual([v['id'] for v in visitas], [segunda, primera])
        self.assertEqual(set(visitas[0]), CAMPOS_VISITA)
        self.assertEqual(visitas[0]['estado'], 'RECIBIDO')
        self.assertEqual(visitas[0]['total'], '0.00')
        self.assertEqual(visitas[1]['estado'], 'ENTREGADO')
        self.assertEqual(visitas[1]['total'], '115.00')
        self.assertEqual(visitas[1]['mecanico'], 'Carlos Ramos')
        self.assertEqual(visitas[1]['cliente'], 'Marta Rojas')
        self.assertIsNotNone(visitas[1]['fecha_entrega'])

    def test_vehiculo_inexistente_responde_404(self):
        respuesta = self.client.get('/api/vehiculos/zzz-999/historial/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')


class SesionCierreTest(PruebaCierre):
    def test_las_rutas_nuevas_exigen_sesion(self):
        self.client.credentials()
        rutas = [
            ('post', '/api/ordenes/1/entregar/'),
            ('post', '/api/ordenes/1/anular/'),
            ('get', '/api/vehiculos/abc-123/historial/'),
        ]
        for metodo, ruta in rutas:
            with self.subTest(metodo=metodo, ruta=ruta):
                respuesta = getattr(self.client, metodo)(ruta)
                self.assertEqual(respuesta.status_code, 401)
                self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')
