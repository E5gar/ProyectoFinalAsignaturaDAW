from rest_framework.test import APITestCase


class SwaggerOrdenesTest(APITestCase):
    def test_esquema_openapi_publico(self):
        respuesta = self.client.get('/api/schema/')
        self.assertEqual(respuesta.status_code, 200)
        rutas = respuesta.data['paths']
        self.assertIn('/api/ordenes/', rutas)
        self.assertIn('/api/publico/seguimiento/{token}/', rutas)

    def test_interfaz_swagger_responde_200(self):
        respuesta = self.client.get('/api/docs/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('swagger-ui', respuesta.content.decode('utf-8').lower())
