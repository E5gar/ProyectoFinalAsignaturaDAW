from datetime import timedelta

from django.utils import timezone

from taller import constantes, services
from taller.models import (
    Auditoria,
    Bahia,
    HistorialEstado,
    MovimientoStock,
    Orden,
    OrdenRepuesto,
    Repuesto,
)
from taller.tests.test_cierre_api import PruebaCierre
from taller.tests.test_permisos_api import PruebaRoles


class PruebaBaseMejoras(PruebaCierre, PruebaRoles):
    pass


class ReasignacionMecanicoTest(PruebaBaseMejoras):
    def test_asignacion_inicial_no_agrega_historial_y_reasignar_si(self):
        orden_id = self.nueva_orden()
        self.assertEqual(len(self.detalle(orden_id)['historial']), 1)
        self.parchar(orden_id, mecanico_id=self.mecanico.pk)
        self.assertEqual(len(self.detalle(orden_id)['historial']), 1)
        respuesta = self.parchar(orden_id, mecanico_id=self.otro_mecanico.pk)
        self.assertEqual(respuesta.status_code, 200)
        historial = respuesta.data['historial']
        self.assertEqual(len(historial), 2)
        self.assertEqual(historial[-1]['estado'], 'RECIBIDO')
        self.assertIn('Carlos Ramos', historial[-1]['motivo'])
        self.assertIn('Otro Mecanico', historial[-1]['motivo'])
        desasignada = self.parchar(orden_id, mecanico_id=None)
        self.assertIn('Sin asignar', desasignada.data['historial'][-1]['motivo'])

    def test_reasignacion_no_duplica_el_estado_en_el_seguimiento_publico(self):
        orden_id = self.en_diagnostico()
        self.parchar(orden_id, mecanico_id=self.mecanico.pk)
        self.parchar(orden_id, mecanico_id=self.otro_mecanico.pk)
        interno = self.detalle(orden_id)['historial']
        self.assertEqual(
            [h['estado'] for h in interno],
            ['RECIBIDO', 'DIAGNOSTICO', 'DIAGNOSTICO'],
        )
        publico = self.ver(orden_id).data['historial']
        self.assertEqual(
            [h['estado'] for h in publico],
            ['RECIBIDO', 'DIAGNOSTICO'],
        )

    def test_reasignar_en_presupuestado_no_altera_los_tiempos(self):
        orden_id = self.en_diagnostico()
        self.parchar(orden_id, mecanico_id=self.mecanico.pk, bahia_id=self.bahia.pk)
        self.agregar_mano_obra(orden_id, servicio_id=self.servicio.pk)
        self.enviar(orden_id)
        self.parchar(orden_id, mecanico_id=self.otro_mecanico.pk)
        self.forzar(orden_id, constantes.LISTO)
        ingreso = timezone.now() - timedelta(hours=10)
        Orden.objects.filter(pk=orden_id).update(fecha_ingreso=ingreso)
        HistorialEstado.objects.filter(orden_id=orden_id).delete()
        for estado, horas in (
            (constantes.RECIBIDO, 0),
            (constantes.DIAGNOSTICO, 1),
            (constantes.PRESUPUESTADO, 2),
            (constantes.PRESUPUESTADO, 4),
            (constantes.APROBADO, 8),
            (constantes.LISTO, 10),
        ):
            HistorialEstado.objects.create(
                orden_id=orden_id,
                estado_nuevo=estado,
                fecha=ingreso + timedelta(hours=horas),
            )
        tiempos = services.calcular_tiempos(
            Orden.objects.prefetch_related('historial').get(pk=orden_id)
        )
        self.assertEqual(tiempos['total'], timedelta(hours=10))
        self.assertEqual(tiempos['detenido'], timedelta(hours=6))
        self.assertEqual(tiempos['efectivo'], timedelta(hours=4))


class MermaApiTest(PruebaBaseMejoras):
    def test_merma_con_stock_anota_perdida_y_repone_sin_cobrar_dos_veces(self):
        orden_id = self.en_reparacion()
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        respuesta = self.mecanico_cliente.post(
            self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
            {'motivo': 'Sello roto de fabrica'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'EN_REPARACION')
        self.assertEqual(respuesta.data['totales']['total'], '115.00')
        self.assertEqual(self.stock(), 3)
        merma = MovimientoStock.objects.get(
            orden_id=orden_id, tipo=constantes.MOVIMIENTO_MERMA
        )
        self.assertEqual(merma.cantidad, 1)
        self.assertEqual(merma.motivo, 'Sello roto de fabrica')

    def test_merma_sin_stock_pasa_a_esperando_repuesto_libera_bahia_y_luego_reserva(self):
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=1)
        orden_id = self.en_reparacion()
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        respuesta = self.mecanico_cliente.post(
            self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
            {'motivo': 'Empaque danado'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ESPERANDO_REPUESTO')
        self.assertEqual(respuesta.data['totales']['total'], '115.00')
        self.assertEqual(self.stock(), 0)
        self.assertFalse(OrdenRepuesto.objects.get(pk=item_id).stock_descontado)
        otra = self.en_diagnostico('xyz-987')
        self.forzar(otra, constantes.APROBADO)
        self.asignar(otra)
        self.assertEqual(self.cambiar_estado(otra, 'EN_REPARACION').status_code, 200)
        self.assertEqual(self.cambiar_estado(otra, 'CONTROL_CALIDAD').status_code, 200)
        self.assertEqual(self.cambiar_estado(otra, 'LISTO').status_code, 200)
        self.client.post(
            f'/api/repuestos/{self.filtro.pk}/ingreso/',
            {'cantidad': 1},
            format='json',
        )
        reservada = self.client.post(self.ruta(orden_id, 'reservar/'), {}, format='json')
        self.assertEqual(reservada.status_code, 200)
        self.assertEqual(reservada.data['estado'], 'APROBADO')
        self.assertEqual(self.stock(), 0)
        self.assertEqual(reservada.data['totales']['total'], '115.00')
        self.assertEqual(self.cambiar_estado(orden_id, 'EN_REPARACION').status_code, 200)

    def test_merma_parcial_sin_stock_solo_deja_pendiente_lo_defectuoso(self):
        Repuesto.objects.filter(pk=self.filtro.pk).update(stock=2)
        orden_id = self.presupuestada(cantidad=2)
        self.decidir(orden_id)
        self.asignar(orden_id)
        self.cambiar_estado(orden_id, 'EN_REPARACION')
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        respuesta = self.client.post(
            self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
            {'cantidad': 1, 'motivo': 'Una unidad defectuosa'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ESPERANDO_REPUESTO')
        self.assertEqual(respuesta.data['totales']['total'], '195.00')
        self.assertEqual(len(respuesta.data['repuestos']), 2)
        self.client.post(
            f'/api/repuestos/{self.filtro.pk}/ingreso/',
            {'cantidad': 1},
            format='json',
        )
        reservada = self.client.post(self.ruta(orden_id, 'reservar/'), {}, format='json')
        self.assertEqual(reservada.status_code, 200)
        self.assertEqual(self.stock(), 0)
        self.assertEqual(reservada.data['totales']['total'], '195.00')

    def test_solo_en_reparacion_con_motivo_y_permisos(self):
        orden_id = self.presupuestada()
        self.decidir(orden_id)
        self.asignar(orden_id)
        item_id = self.detalle(orden_id)['repuestos'][0]['id']
        fuera_estado = self.client.post(
            self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
            {'motivo': 'Prueba'},
            format='json',
        )
        self.assertEqual(fuera_estado.status_code, 409)
        self.assertEqual(fuera_estado.data['codigo'], 'TRANSICION_INVALIDA')
        self.cambiar_estado(orden_id, 'EN_REPARACION')
        sin_motivo = self.client.post(
            self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
            {'motivo': '   '},
            format='json',
        )
        self.assertEqual(sin_motivo.status_code, 400)
        exceso = self.client.post(
            self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
            {'cantidad': 2, 'motivo': 'Exceso'},
            format='json',
        )
        self.assertEqual(exceso.status_code, 400)
        self.afirmar_sin_permiso(
            self.recepcion.post(
                self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
                {'motivo': 'Prueba'},
                format='json',
            )
        )
        self.afirmar_sin_permiso(
            self.otro_mecanico_cliente.post(
                self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
                {'motivo': 'Prueba'},
                format='json',
            )
        )


class ReversionApiTest(PruebaBaseMejoras):
    def test_admin_revierte_entregado_a_listo_y_limpia_datos_de_entrega(self):
        orden_id = self.listo()
        self.entregar(orden_id)
        respuesta = self.client.post(
            self.ruta(orden_id, 'revertir/'),
            {'motivo': 'Falto ajustar freno de mano'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.data
        self.assertEqual(datos['estado'], 'LISTO')
        self.assertEqual(datos['recoge_nombre'], '')
        self.assertEqual(datos['recoge_dni'], '')
        self.assertIsNone(datos['fecha_entrega'])
        self.assertIsNone(datos['enlace']['expira_en'])
        self.assertEqual(datos['historial'][-1]['estado'], 'LISTO')
        self.assertEqual(datos['historial'][-1]['motivo'], 'Falto ajustar freno de mano')
        self.assertEqual(self.ver(orden_id).status_code, 200)

    def test_admin_revierte_listo_a_en_reparacion_y_respeta_bahia_ocupada(self):
        primera = self.listo('aaa-111')
        segunda = self.en_reparacion('bbb-222')
        bloqueada = self.client.post(
            self.ruta(primera, 'revertir/'),
            {'motivo': 'Regresa al taller'},
            format='json',
        )
        self.assertEqual(bloqueada.status_code, 409)
        self.assertEqual(bloqueada.data['codigo'], 'BAHIA_OCUPADA')
        self.cambiar_estado(segunda, 'CONTROL_CALIDAD')
        self.cambiar_estado(segunda, 'LISTO')
        revertida = self.client.post(
            self.ruta(primera, 'revertir/'),
            {'motivo': 'Regresa al taller'},
            format='json',
        )
        self.assertEqual(revertida.status_code, 200)
        self.assertEqual(revertida.data['estado'], 'EN_REPARACION')

    def test_solo_admin_con_motivo_version_y_estados_permitidos(self):
        orden_id = self.listo()
        self.afirmar_sin_permiso(
            self.recepcion.post(
                self.ruta(orden_id, 'revertir/'), {'motivo': 'Prueba'}, format='json'
            )
        )
        self.afirmar_sin_permiso(
            self.mecanico_cliente.post(
                self.ruta(orden_id, 'revertir/'), {'motivo': 'Prueba'}, format='json'
            )
        )
        sin_motivo = self.client.post(
            self.ruta(orden_id, 'revertir/'), {'motivo': '  '}, format='json'
        )
        self.assertEqual(sin_motivo.status_code, 400)
        vieja = self.client.post(
            self.ruta(orden_id, 'revertir/'),
            {'motivo': 'Prueba', 'version': 99},
            format='json',
        )
        self.assertEqual(vieja.status_code, 409)
        self.assertEqual(vieja.data['codigo'], 'VERSION_DESACTUALIZADA')
        en_diag = self.en_diagnostico('ccc-333')
        invalida = self.client.post(
            self.ruta(en_diag, 'revertir/'), {'motivo': 'Prueba'}, format='json'
        )
        self.assertEqual(invalida.status_code, 409)
        self.assertEqual(invalida.data['codigo'], 'TRANSICION_INVALIDA')


class CorregirPlacaApiTest(PruebaBaseMejoras):
    def test_admin_corrige_placa_normaliza_y_registra_auditoria(self):
        orden_id = self.nueva_orden('abc-123')
        vehiculo_id = self.detalle(orden_id)['vehiculo']['id']
        respuesta = self.client.patch(
            f'/api/vehiculos/{vehiculo_id}/corregir-placa/',
            {'placa': 'xyz 987'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['placa'], 'XYZ987')
        self.assertEqual(self.client.get('/api/vehiculos/xyz-987/').status_code, 200)
        registro = Auditoria.objects.get(accion=constantes.ACCION_CORREGIR_PLACA)
        self.assertIn('ABC123', registro.detalle)
        self.assertIn('XYZ987', registro.detalle)
        self.assertIsNotNone(registro.usuario)

    def test_placa_duplicada_responde_409(self):
        primera = self.nueva_orden('abc-123')
        self.nueva_orden('xyz-987')
        vehiculo_id = self.detalle(primera)['vehiculo']['id']
        respuesta = self.client.patch(
            f'/api/vehiculos/{vehiculo_id}/corregir-placa/',
            {'placa': 'xyz 987'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'PLACA_DUPLICADA')

    def test_misma_placa_formato_invalido_inexistente_y_permisos(self):
        orden_id = self.nueva_orden('abc-123')
        vehiculo_id = self.detalle(orden_id)['vehiculo']['id']
        self.assertEqual(
            self.client.patch(
                f'/api/vehiculos/{vehiculo_id}/corregir-placa/',
                {'placa': 'abc 123'},
                format='json',
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                f'/api/vehiculos/{vehiculo_id}/corregir-placa/',
                {'placa': 'A'},
                format='json',
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                '/api/vehiculos/999999/corregir-placa/',
                {'placa': 'ZZZ999'},
                format='json',
            ).status_code,
            404,
        )
        for cliente in (self.recepcion, self.mecanico_cliente):
            self.afirmar_sin_permiso(
                cliente.patch(
                    f'/api/vehiculos/{vehiculo_id}/corregir-placa/',
                    {'placa': 'DEF456'},
                    format='json',
                )
            )
