from decimal import Decimal

from django.contrib.auth.models import User

from taller import constantes
from taller.models import Bahia, Mecanico, MovimientoStock, Repuesto, ServicioCatalogo
from taller.tests.test_permisos_api import PruebaRoles


class RepuestosAdminTest(PruebaRoles):
    def test_admin_crea_repuesto_con_stock_inicial_y_movimiento(self):
        respuesta = self.client.post(
            '/api/repuestos/',
            {
                'codigo': 'BUJ-01',
                'nombre': 'Bujia de encendido',
                'precio': '25.50',
                'stock': 10,
                'stock_minimo': 3,
            },
            format='json',
        )
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.data['codigo'], 'BUJ-01')
        self.assertEqual(respuesta.data['stock'], 10)
        self.assertTrue(respuesta.data['activo'])
        movimiento = MovimientoStock.objects.get(repuesto_id=respuesta.data['id'])
        self.assertEqual(movimiento.tipo, constantes.MOVIMIENTO_INGRESO)
        self.assertEqual(movimiento.cantidad, 10)

    def test_codigo_duplicado_se_rechaza(self):
        respuesta = self.client.post(
            '/api/repuestos/',
            {'codigo': 'fil-01', 'nombre': 'Otro', 'precio': '10.00'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
        self.assertIn('codigo', respuesta.data['detalle']['campos'])

    def test_precio_negativo_se_rechaza(self):
        respuesta = self.client.post(
            '/api/repuestos/',
            {'codigo': 'NEG-01', 'nombre': 'Malo', 'precio': '-1.00'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('precio', respuesta.data['detalle']['campos'])

    def test_admin_edita_y_desactiva_repuesto(self):
        editado = self.client.patch(
            f'/api/repuestos/{self.filtro.pk}/',
            {'precio': '95.00', 'stock_minimo': 2},
            format='json',
        )
        self.assertEqual(editado.status_code, 200)
        self.assertEqual(editado.data['precio'], '95.00')
        self.assertEqual(editado.data['stock_minimo'], 2)
        desactivado = self.client.delete(f'/api/repuestos/{self.filtro.pk}/')
        self.assertEqual(desactivado.status_code, 200)
        self.assertFalse(desactivado.data['activo'])
        self.assertEqual(self.client.get('/api/repuestos/').data, [])
        todos = self.client.get('/api/repuestos/?incluir_inactivos=1')
        self.assertEqual(len(todos.data), 1)
        self.assertFalse(todos.data[0]['activo'])

    def test_solo_admin_puede_consultar_inactivos(self):
        self.afirmar_sin_permiso(
            self.recepcion.get('/api/repuestos/?incluir_inactivos=1')
        )
        self.afirmar_sin_permiso(
            self.mecanico_cliente.get('/api/repuestos/?incluir_inactivos=1')
        )

    def test_ingreso_de_stock_suma_y_deja_movimiento(self):
        respuesta = self.client.post(
            f'/api/repuestos/{self.filtro.pk}/ingreso/',
            {'cantidad': 4, 'motivo': 'Compra factura 10'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['stock'], 9)
        movimiento = MovimientoStock.objects.get(repuesto_id=self.filtro.pk)
        self.assertEqual(movimiento.tipo, constantes.MOVIMIENTO_INGRESO)
        self.assertEqual(movimiento.cantidad, 4)
        self.assertEqual(movimiento.motivo, 'Compra factura 10')

    def test_ingreso_en_repuesto_inactivo_o_cantidad_cero_se_rechaza(self):
        cero = self.client.post(
            f'/api/repuestos/{self.filtro.pk}/ingreso/',
            {'cantidad': 0},
            format='json',
        )
        self.assertEqual(cero.status_code, 400)
        Repuesto.objects.filter(pk=self.filtro.pk).update(activo=False)
        inactivo = self.client.post(
            f'/api/repuestos/{self.filtro.pk}/ingreso/',
            {'cantidad': 2},
            format='json',
        )
        self.assertEqual(inactivo.status_code, 400)

    def test_recepcion_y_mecanico_no_escriben_repuestos(self):
        for cliente in (self.recepcion, self.mecanico_cliente):
            self.afirmar_sin_permiso(
                cliente.post(
                    '/api/repuestos/',
                    {'codigo': 'X', 'nombre': 'X', 'precio': '1.00'},
                    format='json',
                )
            )
            self.afirmar_sin_permiso(
                cliente.patch(
                    f'/api/repuestos/{self.filtro.pk}/',
                    {'nombre': 'X'},
                    format='json',
                )
            )
            self.afirmar_sin_permiso(
                cliente.delete(f'/api/repuestos/{self.filtro.pk}/')
            )
            self.afirmar_sin_permiso(
                cliente.post(
                    f'/api/repuestos/{self.filtro.pk}/ingreso/',
                    {'cantidad': 1},
                    format='json',
                )
            )


class MecanicosBahiasServiciosAdminTest(PruebaRoles):
    def test_admin_crea_edita_y_desactiva_mecanico(self):
        usuario = User.objects.create_user('mec_nuevo', password='clave-segura-123')
        creado = self.client.post(
            '/api/mecanicos/',
            {'nombre': 'Luis Perez', 'usuario_id': usuario.pk},
            format='json',
        )
        self.assertEqual(creado.status_code, 201)
        self.assertEqual(creado.data['usuario'], 'mec_nuevo')
        duplicado = self.client.post(
            '/api/mecanicos/',
            {'nombre': 'Otro', 'usuario_id': usuario.pk},
            format='json',
        )
        self.assertEqual(duplicado.status_code, 400)
        self.assertIn('usuario_id', duplicado.data['detalle']['campos'])
        desactivado = self.client.delete(f'/api/mecanicos/{creado.data["id"]}/')
        self.assertEqual(desactivado.status_code, 200)
        self.assertFalse(desactivado.data['activo'])

    def test_admin_crea_edita_y_desactiva_bahia(self):
        creada = self.client.post(
            '/api/bahias/', {'nombre': 'Bahia 3'}, format='json'
        )
        self.assertEqual(creada.status_code, 201)
        duplicada = self.client.post(
            '/api/bahias/', {'nombre': 'bahia 3'}, format='json'
        )
        self.assertEqual(duplicada.status_code, 400)
        desactivada = self.client.delete(f'/api/bahias/{creada.data["id"]}/')
        self.assertEqual(desactivada.status_code, 200)
        self.assertFalse(desactivada.data['activo'])

    def test_no_se_desactiva_una_bahia_ocupada(self):
        orden_id = self.en_diagnostico()
        self.forzar(orden_id, constantes.APROBADO)
        self.asignar(orden_id)
        self.forzar(orden_id, constantes.EN_REPARACION)
        respuesta = self.client.delete(f'/api/bahias/{self.bahia.pk}/')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'BAHIA_OCUPADA')
        self.assertTrue(Bahia.objects.get(pk=self.bahia.pk).activo)

    def test_admin_crea_edita_y_desactiva_servicio(self):
        creado = self.client.post(
            '/api/servicios/',
            {'nombre': 'Scanner', 'precio_sugerido': '50.00', 'duracion_minutos': 45},
            format='json',
        )
        self.assertEqual(creado.status_code, 201)
        editado = self.client.patch(
            f'/api/servicios/{creado.data["id"]}/',
            {'precio_sugerido': '55.00'},
            format='json',
        )
        self.assertEqual(editado.data['precio_sugerido'], '55.00')
        desactivado = self.client.delete(f'/api/servicios/{creado.data["id"]}/')
        self.assertFalse(desactivado.data['activo'])
        self.assertFalse(ServicioCatalogo.objects.get(pk=creado.data['id']).activo)

    def test_recepcion_y_mecanico_no_escriben_mecanicos_bahias_ni_servicios(self):
        for cliente in (self.recepcion, self.mecanico_cliente):
            self.afirmar_sin_permiso(
                cliente.post('/api/mecanicos/', {'nombre': 'X'}, format='json')
            )
            self.afirmar_sin_permiso(
                cliente.post('/api/bahias/', {'nombre': 'X'}, format='json')
            )
            self.afirmar_sin_permiso(
                cliente.post(
                    '/api/servicios/',
                    {'nombre': 'X', 'precio_sugerido': '10.00'},
                    format='json',
                )
            )
