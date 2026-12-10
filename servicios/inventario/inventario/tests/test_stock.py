from decimal import Decimal

from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from inventario import constantes
from inventario.autenticacion import UsuarioRemoto
from inventario.models import MovimientoStock, Repuesto

CLAVE_INTERNA = 'clave-de-prueba'


def cuenta(rol):
    return UsuarioRemoto({'id': 1, 'username': 'prueba', 'nombre': 'Prueba', 'rol': rol})


@override_settings(INTERNAL_API_KEY=CLAVE_INTERNA)
class StockInternoTest(APITestCase):
    def setUp(self):
        self.filtro = Repuesto.objects.create(
            codigo='FIL-01', nombre='Filtro', precio=Decimal('80.00'), stock=5
        )
        self.bujia = Repuesto.objects.create(
            codigo='BUJ-01', nombre='Bujia', precio=Decimal('15.00'), stock=1
        )
        self.interno = APIClient()
        self.interno.credentials(HTTP_X_CLAVE_INTERNA=CLAVE_INTERNA)

    def stock(self, repuesto):
        return Repuesto.objects.get(pk=repuesto.pk).stock

    def reservar(self, lineas):
        return self.interno.post(
            '/api/interno/stock/reservar/',
            {'orden_id': 7, 'usuario_id': None, 'lineas': lineas},
            format='json',
        )

    def test_la_reserva_descuenta_el_stock_y_registra_la_salida(self):
        respuesta = self.reservar([{'repuesto_id': self.filtro.pk, 'cantidad': 2}])
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.data['reservado'])
        self.assertEqual(self.stock(self.filtro), 3)
        movimiento = MovimientoStock.objects.get()
        self.assertEqual(movimiento.tipo, constantes.MOVIMIENTO_SALIDA)
        self.assertEqual(movimiento.orden_id, 7)
        self.assertEqual(movimiento.cantidad, 2)

    def test_la_reserva_es_de_todo_o_nada(self):
        respuesta = self.reservar(
            [
                {'repuesto_id': self.filtro.pk, 'cantidad': 1},
                {'repuesto_id': self.bujia.pk, 'cantidad': 2},
            ]
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(respuesta.data['reservado'])
        self.assertEqual(respuesta.data['faltantes'][0]['repuesto_id'], self.bujia.pk)
        self.assertEqual(self.stock(self.filtro), 5)
        self.assertEqual(self.stock(self.bujia), 1)
        self.assertFalse(MovimientoStock.objects.exists())

    def test_la_devolucion_repone_el_stock(self):
        self.reservar([{'repuesto_id': self.filtro.pk, 'cantidad': 2}])
        respuesta = self.interno.post(
            '/api/interno/stock/devolver/',
            {
                'orden_id': 7,
                'motivo': 'Anulación de la orden',
                'lineas': [{'repuesto_id': self.filtro.pk, 'cantidad': 2}],
            },
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.stock(self.filtro), 5)
        self.assertTrue(
            MovimientoStock.objects.filter(tipo=constantes.MOVIMIENTO_DEVOLUCION).exists()
        )

    def test_la_merma_descuenta_solo_si_hay_stock(self):
        con_stock = self.interno.post(
            '/api/interno/stock/merma/',
            {'orden_id': 7, 'repuesto_id': self.filtro.pk, 'cantidad': 1, 'motivo': 'Defectuoso'},
            format='json',
        )
        sin_stock = self.interno.post(
            '/api/interno/stock/merma/',
            {'orden_id': 7, 'repuesto_id': self.bujia.pk, 'cantidad': 2, 'motivo': 'Defectuoso'},
            format='json',
        )
        self.assertTrue(con_stock.data['stock_descontado'])
        self.assertFalse(sin_stock.data['stock_descontado'])
        self.assertEqual(self.stock(self.filtro), 4)
        self.assertEqual(self.stock(self.bujia), 1)
        self.assertEqual(
            MovimientoStock.objects.filter(tipo=constantes.MOVIMIENTO_MERMA).count(), 2
        )

    def test_sin_la_clave_interna_se_rechaza(self):
        respuesta = APIClient().get('/api/interno/stock/bajo/')
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.data['codigo'], 'SIN_PERMISO')

    def test_stock_bajo_lista_los_repuestos_en_el_minimo(self):
        Repuesto.objects.filter(pk=self.bujia.pk).update(stock_minimo=1)
        respuesta = self.interno.get('/api/interno/stock/bajo/')
        self.assertEqual([r['codigo'] for r in respuesta.data], ['BUJ-01'])


class CatalogoTest(APITestCase):
    def cliente(self, rol):
        cliente = APIClient()
        cliente.force_authenticate(user=cuenta(rol))
        return cliente

    def test_el_administrador_crea_un_repuesto_con_su_ingreso_inicial(self):
        respuesta = self.cliente(constantes.ROL_ADMIN).post(
            '/api/repuestos/',
            {'codigo': 'BUJ-02', 'nombre': 'Bujia', 'precio': '25.50', 'stock': 10},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 201)
        movimiento = MovimientoStock.objects.get(repuesto_id=respuesta.data['id'])
        self.assertEqual(movimiento.tipo, constantes.MOVIMIENTO_INGRESO)
        self.assertEqual(movimiento.cantidad, 10)

    def test_recepcion_lee_pero_no_escribe(self):
        recepcion = self.cliente(constantes.ROL_RECEPCION)
        self.assertEqual(recepcion.get('/api/repuestos/').status_code, 200)
        rechazada = recepcion.post(
            '/api/repuestos/',
            {'codigo': 'X', 'nombre': 'X', 'precio': '1.00'},
            format='json',
        )
        self.assertEqual(rechazada.status_code, 403)
        self.assertEqual(rechazada.data['codigo'], 'SIN_PERMISO')

    def test_sin_sesion_responde_401(self):
        respuesta = APIClient().get('/api/repuestos/')
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')
