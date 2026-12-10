from django.contrib.auth import authenticate, get_user_model
from rest_framework.authtoken.models import Token

from . import constantes
from .excepciones import NoAutenticado, NoEncontrado, SinPermiso


def obtener_rol(usuario):
    nombres = set(usuario.groups.values_list('name', flat=True))
    for rol in constantes.ROLES:
        if rol in nombres:
            return rol
    if usuario.is_superuser:
        return constantes.ROL_ADMIN
    return None


def datos_de_usuario(cuenta):
    return {
        'id': cuenta.pk,
        'username': cuenta.get_username(),
        'nombre': cuenta.get_full_name() or cuenta.get_username(),
        'rol': obtener_rol(cuenta),
    }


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


def verificar_token(clave):
    token = Token.objects.select_related('user').filter(key=clave).first()
    if token is None or not token.user.is_active:
        raise NoAutenticado()
    return datos_de_usuario(token.user)


def obtener_usuario(usuario_id):
    cuenta = get_user_model().objects.filter(pk=usuario_id).first()
    if cuenta is None:
        raise NoEncontrado(f'No existe el usuario {usuario_id}.')
    return datos_de_usuario(cuenta)


def buscar_usuario(username):
    cuenta = get_user_model().objects.filter(username=username).first()
    if cuenta is None:
        raise NoEncontrado(f'No existe el usuario {username}.')
    return datos_de_usuario(cuenta)
