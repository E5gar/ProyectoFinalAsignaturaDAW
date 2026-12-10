from rest_framework.test import APITestCase


class SaludInventarioTest(APITestCase):
    def test_salud_responde_ok_sin_autenticacion(self):
        respuesta = self.client.get('/api/salud/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data, {'estado': 'ok'})
