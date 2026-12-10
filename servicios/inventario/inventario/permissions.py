import hmac

from django.conf import settings
from rest_framework.permissions import BasePermission

from . import constantes


def permiso_para(*roles):
    class PermisoPorRol(BasePermission):
        def has_permission(self, request, view):
            usuario = request.user
            if not (usuario and usuario.is_authenticated):
                return False
            return getattr(usuario, 'rol', None) in roles

    return PermisoPorRol


SoloAdmin = permiso_para(constantes.ROL_ADMIN)
CualquierRol = permiso_para(*constantes.ROLES)


class ClaveInterna(BasePermission):
    def has_permission(self, request, view):
        esperada = settings.INTERNAL_API_KEY
        recibida = request.headers.get('X-Clave-Interna', '')
        if not esperada or not recibida:
            return False
        return hmac.compare_digest(esperada.encode(), recibida.encode())
