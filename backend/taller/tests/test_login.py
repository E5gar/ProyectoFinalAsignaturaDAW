from django.contrib.auth.models import Group, User
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

RUTA_LOGIN = '/api/auth/login/'
CLAVE = 'clave-segura-123'


class LoginTest(APITestCase):
    def crear_usuario(self, nombre, rol=None, **extra):
        usuario = User.objects.create_user(
            username=nombre, password=CLAVE, **extra
        )
        if rol:
            usuario.groups.add(Group.objects.get(name=rol))
        return usuario

    def iniciar_sesion(self, usuario, clave=CLAVE):
        return self.client.post(
            RUTA_LOGIN, {'usuario': usuario, 'clave': clave}, format='json'
        )

    def test_los_tres_grupos_existen(self):
        nombres = set(Group.objects.values_list('name', flat=True))
        self.assertTrue({'ADMIN', 'RECEPCION', 'MECANICO'} <= nombres)

    def test_cada_rol_inicia_sesion_y_recibe_su_rol(self):
        for rol in ('ADMIN', 'RECEPCION', 'MECANICO'):
            with self.subTest(rol=rol):
                self.crear_usuario(f'usuario_{rol.lower()}', rol=rol)
                respuesta = self.iniciar_sesion(f'usuario_{rol.lower()}')
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(respuesta.data['rol'], rol)

    def test_la_respuesta_trae_token_rol_usuario_y_nombre(self):
        usuario = self.crear_usuario(
            'rosa', rol='RECEPCION', first_name='Rosa', last_name='Quispe'
        )
        respuesta = self.iniciar_sesion('rosa')
        self.assertEqual(
            set(respuesta.data), {'token', 'rol', 'usuario', 'nombre'}
        )
        self.assertEqual(respuesta.data['nombre'], 'Rosa Quispe')
        self.assertEqual(respuesta.data['usuario'], 'rosa')
        self.assertEqual(
            respuesta.data['token'], Token.objects.get(user=usuario).key
        )

    def test_sin_nombre_se_devuelve_el_usuario(self):
        self.crear_usuario('sinnombre', rol='MECANICO')
        respuesta = self.iniciar_sesion('sinnombre')
        self.assertEqual(respuesta.data['nombre'], 'sinnombre')

    def test_superusuario_sin_grupo_es_admin(self):
        User.objects.create_superuser(username='root', password=CLAVE)
        respuesta = self.iniciar_sesion('root')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['rol'], 'ADMIN')

    def test_clave_incorrecta_responde_401(self):
        self.crear_usuario('rosa', rol='RECEPCION')
        respuesta = self.iniciar_sesion('rosa', clave='otra-clave')
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')
        self.assertEqual(
            respuesta.data['mensaje'], 'Usuario o contraseña incorrectos.'
        )

    def test_usuario_inexistente_responde_401(self):
        respuesta = self.iniciar_sesion('nadie')
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')

    def test_usuario_inactivo_responde_401(self):
        self.crear_usuario('baja', rol='MECANICO', is_active=False)
        respuesta = self.iniciar_sesion('baja')
        self.assertEqual(respuesta.status_code, 401)

    def test_usuario_sin_rol_responde_403(self):
        self.crear_usuario('sinrol')
        respuesta = self.iniciar_sesion('sinrol')
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.data['codigo'], 'SIN_PERMISO')

    def test_faltan_campos_responde_400_con_el_detalle(self):
        respuesta = self.client.post(RUTA_LOGIN, {}, format='json')
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
        self.assertIn('usuario', respuesta.data['detalle']['campos'])
        self.assertIn('clave', respuesta.data['detalle']['campos'])

    def test_dos_inicios_de_sesion_devuelven_el_mismo_token(self):
        self.crear_usuario('rosa', rol='RECEPCION')
        primero = self.iniciar_sesion('rosa')
        segundo = self.iniciar_sesion('rosa')
        self.assertEqual(primero.data['token'], segundo.data['token'])

    def test_un_token_invalido_en_la_cabecera_no_impide_iniciar_sesion(self):
        self.crear_usuario('rosa', rol='RECEPCION')
        self.client.credentials(HTTP_AUTHORIZATION='Token invalido')
        respuesta = self.iniciar_sesion('rosa')
        self.assertEqual(respuesta.status_code, 200)
