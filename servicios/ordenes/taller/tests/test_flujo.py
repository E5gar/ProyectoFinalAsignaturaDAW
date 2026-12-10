from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from rest_framework.test import APIClient, APITestCase

from taller import constantes
from taller.autenticacion import UsuarioRemoto
from taller.excepciones import ServicioNoDisponible
from taller.models import Bahia, Mecanico, Orden, OrdenRepuesto, ServicioCatalogo

REPUESTO = {
    'id': 10,
    'codigo': 'FIL-01',
    'nombre': 'Filtro de aceite',
    'precio': '80.00',
    'stock': 5,
    'stock_minimo': 1,
    'activo': True,
}

RESERVA_OK = {'reservado': True, 'faltantes': []}


def cuenta(rol, identificador=1):
    return UsuarioRemoto(
        {
            'id': identificador,
            'username': f'{rol.lower()}_prueba',
            'nombre': rol,
            'rol': rol,
        }
    )


def cuerpo_orden(placa):
    return {
        'placa': placa,
        'cliente': {'nombre': 'Marta Rojas', 'telefono': '987654321', 'documento': ''},
        'vehiculo': {'marca': 'Toyota', 'modelo': 'Yaris', 'anio': 2015},
        'checklist': {'luces': True},
        'kilometraje': 50000,
        'combustible': 'medio',
        'clave_idempotencia': '',
    }


class PruebaFlujo(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin = APIClient()
        self.admin.force_authenticate(user=cuenta(constantes.ROL_ADMIN))
        self.publico = APIClient()
        self.servicio = ServicioCatalogo.objects.create(
            nombre='Cambio de aceite', precio_sugerido=Decimal('35.00')
        )
        self.mecanico = Mecanico.objects.create(
            nombre='Carlos Ramos', usuario_id=2, usuario_nombre='mecanico_prueba'
        )
        self.bahia = Bahia.objects.create(nombre='Bahia 1')
        parche = mock.patch('taller.clientes.obtener_repuesto', return_value=dict(REPUESTO))
        parche.start()
        self.addCleanup(parche.stop)

    def ruta(self, orden_id, destino=''):
        return f'/api/ordenes/{orden_id}/{destino}'

    def version_de(self, orden_id):
        return self.admin.get(self.ruta(orden_id)).data['version']

    def presupuestada(self, placa='abc-123'):
        orden_id = self.admin.post('/api/ordenes/', cuerpo_orden(placa), format='json').data['id']
        self.admin.post(
            self.ruta(orden_id, 'estado/'),
            {'estado': 'DIAGNOSTICO', 'version': 1},
            format='json',
        )
        self.admin.post(
            self.ruta(orden_id, 'repuestos/'),
            {'repuesto_id': REPUESTO['id'], 'cantidad': 1},
            format='json',
        )
        self.admin.post(
            self.ruta(orden_id, 'mano-obra/'),
            {'servicio_id': self.servicio.pk},
            format='json',
        )
        self.admin.post(self.ruta(orden_id, 'presupuesto/enviar/'), {}, format='json')
        return orden_id

    def decidir(self, orden_id, codigo='4321'):
        token = Orden.objects.get(pk=orden_id).token_publico
        base = f'/api/publico/seguimiento/{token}/'
        items = self.publico.get(base).data['items']
        decisiones = [
            {'tipo': item['tipo'], 'id': item['id'], 'aprobado': True} for item in items
        ]
        return self.publico.post(
            f'{base}decision/',
            {'codigo': codigo, 'decisiones': decisiones},
            format='json',
        )

    def en_reparacion(self, placa='abc-123'):
        orden_id = self.presupuestada(placa)
        with mock.patch('taller.clientes.reservar_stock', return_value=dict(RESERVA_OK)):
            self.decidir(orden_id)
        asignada = self.admin.patch(
            self.ruta(orden_id),
            {
                'version': self.version_de(orden_id),
                'mecanico_id': self.mecanico.pk,
                'bahia_id': self.bahia.pk,
            },
            format='json',
        )
        reparacion = self.admin.post(
            self.ruta(orden_id, 'estado/'),
            {'estado': 'EN_REPARACION', 'version': asignada.data['version']},
            format='json',
        )
        self.assertEqual(reparacion.status_code, 200)
        return orden_id


class FlujoMicroserviciosTest(PruebaFlujo):
    def test_aprobacion_reserva_stock_y_permite_reparar(self):
        orden_id = self.presupuestada()
        with mock.patch('taller.clientes.reservar_stock', return_value=dict(RESERVA_OK)) as reservar:
            respuesta = self.decidir(orden_id)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'APROBADO')
        self.assertTrue(OrdenRepuesto.objects.get(orden_id=orden_id).stock_descontado)
        reservar.assert_called_once_with(
            orden_id, [{'repuesto_id': REPUESTO['id'], 'cantidad': 1}], None
        )

    def test_sin_stock_espera_repuesto_y_luego_reserva(self):
        orden_id = self.presupuestada()
        sin_stock = {
            'reservado': False,
            'faltantes': [
                {
                    'repuesto_id': REPUESTO['id'],
                    'nombre': REPUESTO['nombre'],
                    'necesario': 1,
                    'disponible': 0,
                }
            ],
        }
        with mock.patch('taller.clientes.reservar_stock', return_value=sin_stock):
            respuesta = self.decidir(orden_id)
        self.assertEqual(respuesta.data['estado'], 'ESPERANDO_REPUESTO')
        self.assertFalse(OrdenRepuesto.objects.get(orden_id=orden_id).stock_descontado)
        with mock.patch('taller.clientes.reservar_stock', return_value=sin_stock):
            fallida = self.admin.post(self.ruta(orden_id, 'reservar/'), {}, format='json')
        self.assertEqual(fallida.status_code, 409)
        self.assertEqual(fallida.data['codigo'], 'SIN_STOCK')
        with mock.patch('taller.clientes.reservar_stock', return_value=dict(RESERVA_OK)):
            reservada = self.admin.post(self.ruta(orden_id, 'reservar/'), {}, format='json')
        self.assertEqual(reservada.status_code, 200)
        self.assertEqual(reservada.data['estado'], 'APROBADO')
        self.assertTrue(OrdenRepuesto.objects.get(orden_id=orden_id).stock_descontado)

    def test_error_despues_de_reservar_compensa_devolviendo_stock(self):
        orden_id = self.presupuestada()
        with (
            mock.patch('taller.clientes.reservar_stock', return_value=dict(RESERVA_OK)),
            mock.patch('taller.clientes.devolver_stock', return_value={'devuelto': True}) as devolver,
            mock.patch('taller.services._registrar_cambio_de_estado', side_effect=RuntimeError('Fallo')),
        ):
            with self.assertRaises(RuntimeError):
                self.decidir(orden_id)
        devolver.assert_called_once_with(
            orden_id,
            [{'repuesto_id': REPUESTO['id'], 'cantidad': 1}],
            'Reversa por un error al registrar la reserva',
            None,
        )
        self.assertEqual(Orden.objects.get(pk=orden_id).estado, constantes.PRESUPUESTADO)

    def test_servicio_inventario_caido_responde_503(self):
        orden_id = self.presupuestada()
        with mock.patch('taller.clientes.reservar_stock', side_effect=ServicioNoDisponible()):
            respuesta = self.decidir(orden_id)
        self.assertEqual(respuesta.status_code, 503)
        self.assertEqual(respuesta.data['codigo'], 'SERVICIO_NO_DISPONIBLE')

    def test_anular_orden_aprobada_devuelve_el_stock(self):
        orden_id = self.presupuestada()
        with mock.patch('taller.clientes.reservar_stock', return_value=dict(RESERVA_OK)):
            self.decidir(orden_id)
        with mock.patch('taller.clientes.devolver_stock', return_value={'devuelto': True}) as devolver:
            respuesta = self.admin.post(
                self.ruta(orden_id, 'anular/'), {'motivo': 'Cliente desistio'}, format='json'
            )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ANULADA')
        self.assertFalse(OrdenRepuesto.objects.get(orden_id=orden_id).stock_descontado)
        devolver.assert_called_once()

    def test_devolver_sobrante_y_registrar_merma(self):
        orden_id = self.en_reparacion()
        item_id = self.admin.get(self.ruta(orden_id)).data['repuestos'][0]['id']
        with mock.patch('taller.clientes.registrar_merma', return_value={'stock_descontado': False}):
            merma = self.admin.post(
                self.ruta(orden_id, f'repuestos/{item_id}/merma/'),
                {'motivo': 'Empaque roto'},
                format='json',
            )
        self.assertEqual(merma.status_code, 200)
        self.assertEqual(merma.data['estado'], 'ESPERANDO_REPUESTO')

    def test_devolver_sobrante_actualiza_total(self):
        orden_id = self.en_reparacion()
        item_id = self.admin.get(self.ruta(orden_id)).data['repuestos'][0]['id']
        with mock.patch('taller.clientes.devolver_stock', return_value={'devuelto': True}) as devolver:
            respuesta = self.admin.post(
                self.ruta(orden_id, f'repuestos/{item_id}/devolver/'),
                {'motivo': 'No hizo falta'},
                format='json',
            )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['totales']['total'], '35.00')
        devolver.assert_called_once()

    def test_alertas_y_permisos_con_usuarios_remotos(self):
        propia = self.admin.post('/api/ordenes/', cuerpo_orden('AAA111'), format='json').data['id']
        self.admin.patch(
            self.ruta(propia),
            {'version': 1, 'mecanico_id': self.mecanico.pk},
            format='json',
        )
        self.admin.post('/api/ordenes/', cuerpo_orden('BBB222'), format='json')
        mecanico = APIClient()
        mecanico.force_authenticate(user=cuenta(constantes.ROL_MECANICO, 2))
        recepcion = APIClient()
        recepcion.force_authenticate(user=cuenta(constantes.ROL_RECEPCION, 3))
        self.assertEqual([o['id'] for o in mecanico.get('/api/ordenes/').data], [propia])
        self.assertEqual(mecanico.get('/api/indicadores/').status_code, 403)
        self.assertEqual(recepcion.get('/api/indicadores/').status_code, 403)
        stock_bajo = [
            {
                'id': REPUESTO['id'],
                'codigo': REPUESTO['codigo'],
                'nombre': REPUESTO['nombre'],
                'stock': 1,
                'stock_minimo': 3,
            }
        ]
        with mock.patch('taller.clientes.stock_bajo', return_value=stock_bajo):
            alertas = recepcion.get('/api/alertas/')
        self.assertEqual(alertas.status_code, 200)
        self.assertEqual(alertas.data['resumen']['stock_bajo'], 1)

    def test_crear_mecanico_valida_usuario_remoto(self):
        remoto = {'id': 5, 'username': 'ana_mec', 'nombre': 'Ana', 'rol': 'MECANICO'}
        with mock.patch('taller.clientes.obtener_usuario', return_value=remoto):
            creado = self.admin.post(
                '/api/mecanicos/', {'nombre': 'Ana Torres', 'usuario_id': 5}, format='json'
            )
        self.assertEqual(creado.status_code, 201)
        self.assertEqual(creado.data['usuario'], 'ana_mec')
        with mock.patch('taller.clientes.obtener_usuario', return_value=None):
            rechazado = self.admin.post(
                '/api/mecanicos/', {'nombre': 'Nadie', 'usuario_id': 999}, format='json'
            )
        self.assertEqual(rechazado.status_code, 400)
