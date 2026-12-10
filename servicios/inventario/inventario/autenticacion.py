import requests
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .excepciones import ServicioNoDisponible


class UsuarioRemoto:
    is_authenticated = True
    is_anonymous = False

    def __init__(self, datos):
        self.id = datos['id']
        self.pk = datos['id']
        self.username = datos['username']
        self.nombre = datos['nombre']
        self.rol = datos['rol']


def consultar_usuario(token):
    try:
        respuesta = requests.post(
            f'{settings.USUARIOS_URL}/api/interno/verificar/',
            json={'token': token},
            headers={'X-Clave-Interna': settings.INTERNAL_API_KEY},
            timeout=settings.TIEMPO_ESPERA_SERVICIOS,
        )
    except requests.RequestException:
        raise ServicioNoDisponible('No se pudo validar tu sesión. Inténtalo de nuevo en unos minutos.')
    if respuesta.status_code == 401:
        raise AuthenticationFailed()
    if respuesta.status_code != 200:
        raise ServicioNoDisponible('No se pudo validar tu sesión. Inténtalo de nuevo en unos minutos.')
    return respuesta.json()


class AutenticacionRemota(BaseAuthentication):
    def authenticate(self, request):
        partes = get_authorization_header(request).split()
        if not partes or partes[0].lower() != b'token':
            return None
        if len(partes) != 2:
            raise AuthenticationFailed()
        try:
            clave = partes[1].decode()
        except UnicodeError:
            raise AuthenticationFailed()
        return UsuarioRemoto(consultar_usuario(clave)), clave

    def authenticate_header(self, request):
        return 'Token'
