from rest_framework.test import APITestCase


class SwaggerUsuariosTest(APITestCase):
    def test_esquema_openapi_publico_y_sin_rutas_internas(self):
        respuesta = self.client.get('/api/auth/schema/')
        self.assertEqual(respuesta.status_code, 200)
        rutas = respuesta.data['paths']
        self.assertIn('/api/auth/login/', rutas)
        self.assertNotIn('/api/interno/verificar/', rutas)

    def test_interfaz_swagger_responde_200(self):
        respuesta = self.client.get('/api/auth/docs/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('swagger-ui', respuesta.content.decode('utf-8').lower())
