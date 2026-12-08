from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from taller import constantes
from taller.models import Orden, OrdenRepuesto

RUTA_ORDENES = '/api/ordenes/'

CAMPOS_DETALLE = {
    'id',
    'estado',
    'version',
    'vehiculo',
    'cliente',
    'mecanico',
    'bahia',
    'checklist',
    'kilometraje',
    'combustible',
    'danios_visibles',
    'objetos_dejados',
    'motivo_kilometraje',
    'diagnostico',
    'notas_internas',
    'notas_cliente',
    'fecha_prometida',
    'proximo_mantenimiento_fecha',
    'proximo_mantenimiento_km',
    'presupuesto_enviado_en',
    'presupuesto_vence_en',
    'costo_revision',
    'revision_informada',
    'recoge_nombre',
    'recoge_dni',
    'fecha_ingreso',
    'fecha_entrega',
    'semaforo',
    'repuestos',
    'mano_obra',
    'totales',
    'enlace',
    'historial',
}

CAMPOS_LISTA = {
    'id',
    'estado',
    'vehiculo',
    'cliente',
    'mecanico',
    'bahia',
    'fecha_ingreso',
    'fecha_prometida',
    'semaforo',
}

CAMPOS_VEHICULO = {
    'id',
    'placa',
    'marca',
    'modelo',
    'anio',
    'propietario',
    'ultimo_kilometraje',
    'orden_abierta',
}


def cuerpo_orden(**cambios):
    cuerpo = {
        'placa': 'abc-123',
        'cliente': {
            'nombre': 'Marta Rojas',
            'telefono': '987654321',
            'documento': '',
        },
        'vehiculo': {'marca': 'Toyota', 'modelo': 'Yaris', 'anio': 2015},
        'checklist': {'luces': True, 'llanta_repuesto': False},
        'kilometraje': 50000,
        'combustible': 'medio',
        'clave_idempotencia': '',
    }
    cuerpo.update(cambios)
    return cuerpo


class PruebaApi(APITestCase):
    def setUp(self):
        usuario = User.objects.create_user(
            'recepcion', password='clave-segura-123'
        )
        usuario.groups.add(Group.objects.get(name=constantes.ROL_RECEPCION))
        token = Token.objects.create(user=usuario)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')

    def crear(self, **cambios):
        return self.client.post(
            RUTA_ORDENES, cuerpo_orden(**cambios), format='json'
        )

    def cerrar(self, orden_id, estado=constantes.ENTREGADO):
        Orden.objects.filter(pk=orden_id).update(estado=estado)


class CrearOrdenApiTest(PruebaApi):
    def test_crea_la_orden_y_devuelve_el_detalle(self):
        respuesta = self.crear()
        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.data
        self.assertEqual(set(datos), CAMPOS_DETALLE)
        self.assertEqual(datos['estado'], 'RECIBIDO')
        self.assertEqual(datos['version'], 1)
        self.assertEqual(datos['vehiculo']['placa'], 'ABC123')
        self.assertEqual(datos['cliente']['nombre'], 'Marta Rojas')
        self.assertEqual(datos['combustible'], 'medio')
        self.assertEqual(datos['kilometraje'], 50000)
        self.assertEqual(
            datos['checklist'], {'luces': True, 'llanta_repuesto': False}
        )
        self.assertIsNone(datos['mecanico'])
        self.assertIsNone(datos['bahia'])
        self.assertIsNone(datos['semaforo'])
        self.assertEqual(datos['repuestos'], [])
        self.assertEqual(datos['mano_obra'], [])
        self.assertEqual(
            datos['totales'], {'base': '0.00', 'igv': '0.00', 'total': '0.00'}
        )
        self.assertGreater(len(datos['enlace']['token']), 20)
        self.assertIsNone(datos['enlace']['expira_en'])
        self.assertEqual(len(datos['historial']), 1)
        self.assertEqual(datos['historial'][0]['estado'], 'RECIBIDO')
        self.assertEqual(datos['historial'][0]['actor'], 'personal')

    def test_la_misma_clave_responde_200_con_la_misma_orden(self):
        primera = self.crear(clave_idempotencia='clave-formulario-1')
        segunda = self.crear(clave_idempotencia='clave-formulario-1')
        self.assertEqual(primera.status_code, 201)
        self.assertEqual(segunda.status_code, 200)
        self.assertEqual(primera.data['id'], segunda.data['id'])
        self.assertEqual(Orden.objects.count(), 1)

    def test_placa_con_orden_abierta_responde_409_con_el_numero(self):
        primera = self.crear()
        respuesta = self.crear(placa='ABC 123')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'ORDEN_ABIERTA')
        self.assertEqual(
            respuesta.data['detalle'], {'orden_id': primera.data['id']}
        )
        self.assertIn(str(primera.data['id']), respuesta.data['mensaje'])

    def test_kilometraje_menor_responde_409_y_se_acepta_con_motivo(self):
        primera = self.crear(kilometraje=50000)
        self.cerrar(primera.data['id'])
        rechazada = self.crear(kilometraje=40000)
        self.assertEqual(rechazada.status_code, 409)
        self.assertEqual(rechazada.data['codigo'], 'KILOMETRAJE_MENOR')
        self.assertEqual(
            rechazada.data['detalle'], {'ultimo_kilometraje': 50000}
        )
        self.assertIn('40000', rechazada.data['mensaje'])
        aceptada = self.crear(
            kilometraje=40000, motivo_kilometraje='Tablero cambiado'
        )
        self.assertEqual(aceptada.status_code, 201)
        self.assertEqual(
            aceptada.data['motivo_kilometraje'], 'Tablero cambiado'
        )

    def test_falta_la_placa(self):
        cuerpo = cuerpo_orden()
        del cuerpo['placa']
        respuesta = self.client.post(RUTA_ORDENES, cuerpo, format='json')
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
        self.assertIn('placa', respuesta.data['detalle']['campos'])

    def test_placa_invalida(self):
        respuesta = self.crear(placa='A')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('placa', respuesta.data['detalle']['campos'])

    def test_telefono_con_pocos_digitos(self):
        respuesta = self.crear(
            cliente={'nombre': 'Marta Rojas', 'telefono': '12'}
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(
            'telefono', respuesta.data['detalle']['campos']['cliente']
        )

    def test_combustible_invalido(self):
        respuesta = self.crear(combustible='mucho')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('combustible', respuesta.data['detalle']['campos'])

    def test_kilometraje_negativo(self):
        respuesta = self.crear(kilometraje=-5)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('kilometraje', respuesta.data['detalle']['campos'])

    def test_una_peticion_invalida_no_crea_nada(self):
        self.crear(combustible='mucho')
        self.assertEqual(Orden.objects.count(), 0)


class DetalleOrdenApiTest(PruebaApi):
    def test_detalle_de_una_orden(self):
        orden_id = self.crear().data['id']
        respuesta = self.client.get(f'{RUTA_ORDENES}{orden_id}/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.data), CAMPOS_DETALLE)
        self.assertEqual(respuesta.data['id'], orden_id)

    def test_orden_inexistente_responde_404(self):
        respuesta = self.client.get(f'{RUTA_ORDENES}999999/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')

    def test_el_detalle_incluye_items_y_totales(self):
        orden_id = self.crear().data['id']
        OrdenRepuesto.objects.create(
            orden_id=orden_id,
            descripcion='Filtro de aceite',
            cantidad=1,
            precio=Decimal('80.00'),
            decision=constantes.DECISION_APROBADO,
        )
        respuesta = self.client.get(f'{RUTA_ORDENES}{orden_id}/')
        self.assertEqual(
            respuesta.data['totales'],
            {'base': '67.80', 'igv': '12.20', 'total': '80.00'},
        )
        self.assertEqual(len(respuesta.data['repuestos']), 1)
        self.assertEqual(respuesta.data['repuestos'][0]['precio'], '80.00')

    def test_el_detalle_muestra_el_semaforo(self):
        orden_id = self.crear().data['id']
        Orden.objects.filter(pk=orden_id).update(
            fecha_prometida=timezone.now() - timedelta(hours=2)
        )
        respuesta = self.client.get(f'{RUTA_ORDENES}{orden_id}/')
        self.assertEqual(respuesta.data['semaforo'], 'rojo')


class ListaOrdenesApiTest(PruebaApi):
    def setUp(self):
        super().setUp()
        self.primera = self.crear(
            placa='AAA-BBB',
            cliente={
                'nombre': 'Marta Rojas',
                'telefono': '987654321',
                'documento': '',
            },
        ).data['id']
        self.segunda = self.crear(
            placa='CCC-DDD',
            cliente={
                'nombre': 'Luis Paz',
                'telefono': '912345678',
                'documento': '',
            },
        ).data['id']
        Orden.objects.filter(pk=self.segunda).update(
            estado=constantes.DIAGNOSTICO
        )

    def ids(self, **parametros):
        respuesta = self.client.get(RUTA_ORDENES, parametros)
        self.assertEqual(respuesta.status_code, 200)
        return [orden['id'] for orden in respuesta.data]

    def test_lista_todas_las_ordenes_de_la_mas_nueva_a_la_mas_antigua(self):
        self.assertEqual(self.ids(), [self.segunda, self.primera])

    def test_cada_fila_trae_los_campos_acordados(self):
        respuesta = self.client.get(RUTA_ORDENES)
        self.assertEqual(set(respuesta.data[0]), CAMPOS_LISTA)
        self.assertEqual(respuesta.data[0]['cliente'], 'Luis Paz')
        self.assertEqual(respuesta.data[0]['vehiculo']['placa'], 'CCCDDD')

    def test_filtra_por_estado(self):
        self.assertEqual(self.ids(estado='DIAGNOSTICO'), [self.segunda])
        self.assertEqual(self.ids(estado='RECIBIDO'), [self.primera])

    def test_filtra_por_varios_estados(self):
        self.assertEqual(
            self.ids(estado='RECIBIDO,DIAGNOSTICO'),
            [self.segunda, self.primera],
        )

    def test_estado_invalido_responde_400(self):
        respuesta = self.client.get(RUTA_ORDENES, {'estado': 'INVENTADO'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')

    def test_busca_por_placa_sin_importar_como_se_escriba(self):
        self.assertEqual(self.ids(buscar='ccc ddd'), [self.segunda])
        self.assertEqual(self.ids(buscar='ccc-dd'), [self.segunda])

    def test_busca_por_nombre_del_cliente(self):
        self.assertEqual(self.ids(buscar='luis'), [self.segunda])

    def test_busca_por_numero_de_orden(self):
        self.assertEqual(self.ids(buscar=str(self.primera)), [self.primera])

    def test_busqueda_sin_resultados(self):
        self.assertEqual(self.ids(buscar='zzzzzz'), [])


class VehiculoApiTest(PruebaApi):
    def test_devuelve_propietario_ultimo_kilometraje_y_orden_abierta(self):
        orden_id = self.crear().data['id']
        respuesta = self.client.get('/api/vehiculos/abc-123/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.data), CAMPOS_VEHICULO)
        self.assertEqual(respuesta.data['placa'], 'ABC123')
        self.assertEqual(respuesta.data['propietario']['nombre'], 'Marta Rojas')
        self.assertEqual(respuesta.data['ultimo_kilometraje'], 50000)
        self.assertEqual(respuesta.data['orden_abierta'], orden_id)

    def test_sin_orden_abierta_el_campo_es_nulo(self):
        orden_id = self.crear().data['id']
        self.cerrar(orden_id)
        respuesta = self.client.get('/api/vehiculos/ABC123/')
        self.assertIsNone(respuesta.data['orden_abierta'])
        self.assertEqual(respuesta.data['ultimo_kilometraje'], 50000)

    def test_vehiculo_inexistente_responde_404(self):
        respuesta = self.client.get('/api/vehiculos/zzz-999/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')
        self.assertIn('ZZZ999', respuesta.data['mensaje'])


class SesionRequeridaTest(PruebaApi):
    def test_las_rutas_exigen_sesion(self):
        self.client.credentials()
        rutas = [
            ('get', RUTA_ORDENES),
            ('post', RUTA_ORDENES),
            ('get', f'{RUTA_ORDENES}1/'),
            ('get', '/api/vehiculos/abc-123/'),
        ]
        for metodo, ruta in rutas:
            with self.subTest(metodo=metodo, ruta=ruta):
                respuesta = getattr(self.client, metodo)(ruta)
                self.assertEqual(respuesta.status_code, 401)
                self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')
