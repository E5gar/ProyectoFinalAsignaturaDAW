from rest_framework.test import APITestCase


class SwaggerInventarioTest(APITestCase):
    def test_esquema_openapi_publico_y_sin_rutas_internas(self):
        respuesta = self.client.get('/api/repuestos/schema/')
        self.assertEqual(respuesta.status_code, 200)
        rutas = respuesta.data['paths']
        self.assertIn('/api/repuestos/', rutas)
        self.assertIn('/api/repuestos/{repuesto_id}/ingreso/', rutas)
        self.assertNotIn('/api/interno/stock/reservar/', rutas)

    def test_interfaz_swagger_responde_200(self):
        respuesta = self.client.get('/api/repuestos/docs/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('swagger-ui', respuesta.content.decode('utf-8').lower())
