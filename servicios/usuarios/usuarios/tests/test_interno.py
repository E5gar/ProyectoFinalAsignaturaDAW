from django.contrib.auth.models import Group, User
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient, APITestCase

CLAVE_INTERNA = 'clave-de-prueba'


@override_settings(INTERNAL_API_KEY=CLAVE_INTERNA)
class InternoTest(APITestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            'rosa', password='clave-segura-123', first_name='Rosa', last_name='Quispe'
        )
        self.usuario.groups.add(Group.objects.get(name='RECEPCION'))
        self.token = Token.objects.create(user=self.usuario)
        self.interno = APIClient()
        self.interno.credentials(HTTP_X_CLAVE_INTERNA=CLAVE_INTERNA)

    def test_verifica_un_token_valido_y_devuelve_el_rol(self):
        respuesta = self.interno.post(
            '/api/interno/verificar/', {'token': self.token.key}, format='json'
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['id'], self.usuario.pk)
        self.assertEqual(respuesta.data['rol'], 'RECEPCION')
        self.assertEqual(respuesta.data['nombre'], 'Rosa Quispe')

    def test_un_token_invalido_responde_401(self):
        respuesta = self.interno.post(
            '/api/interno/verificar/', {'token': 'invalido'}, format='json'
        )
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')

    def test_sin_la_clave_interna_responde_403(self):
        respuesta = APIClient().post(
            '/api/interno/verificar/', {'token': self.token.key}, format='json'
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.data['codigo'], 'SIN_PERMISO')

    def test_busca_un_usuario_por_id_y_por_nombre(self):
        por_id = self.interno.get(f'/api/interno/usuarios/{self.usuario.pk}/')
        por_nombre = self.interno.get('/api/interno/usuarios/buscar/', {'username': 'rosa'})
        self.assertEqual(por_id.data['username'], 'rosa')
        self.assertEqual(por_nombre.data['id'], self.usuario.pk)

    def test_usuario_inexistente_responde_404(self):
        respuesta = self.interno.get('/api/interno/usuarios/999999/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')
