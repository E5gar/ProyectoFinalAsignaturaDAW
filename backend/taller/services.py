from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token

from . import constantes
from .excepciones import NoAutenticado, SinPermiso


def obtener_rol(usuario):
    nombres = set(usuario.groups.values_list('name', flat=True))
    for rol in constantes.ROLES:
        if rol in nombres:
            return rol
    if usuario.is_superuser:
        return constantes.ROL_ADMIN
    return None


def iniciar_sesion(usuario, clave):
    cuenta = authenticate(username=usuario, password=clave)
    if cuenta is None:
        raise NoAutenticado('Usuario o contraseña incorrectos.')
    rol = obtener_rol(cuenta)
    if rol is None:
        raise SinPermiso('Tu usuario no tiene un rol asignado en el taller.')
    token, _ = Token.objects.get_or_create(user=cuenta)
    return {
        'token': token.key,
        'rol': rol,
        'usuario': cuenta.get_username(),
        'nombre': cuenta.get_full_name() or cuenta.get_username(),
    }
