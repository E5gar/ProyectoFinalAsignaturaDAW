from rest_framework.permissions import BasePermission

from . import constantes, services
from .excepciones import SinPermiso
from .models import Orden


def permiso_para(*roles):
    class PermisoPorRol(BasePermission):
        def has_permission(self, request, view):
            usuario = request.user
            if not (usuario and usuario.is_authenticated):
                return False
            return services.obtener_rol(usuario) in roles

    return PermisoPorRol


SoloAdmin = permiso_para(constantes.ROL_ADMIN)
AdminORecepcion = permiso_para(constantes.ROL_ADMIN, constantes.ROL_RECEPCION)
AdminOMecanico = permiso_para(constantes.ROL_ADMIN, constantes.ROL_MECANICO)
CualquierRol = permiso_para(*constantes.ROLES)


def es_mecanico(usuario):
    return services.obtener_rol(usuario) == constantes.ROL_MECANICO


def exigir_orden_propia(usuario, orden_id):
    if not es_mecanico(usuario):
        return
    propia = Orden.objects.filter(pk=orden_id, mecanico__usuario_id=usuario.id).exists()
    if not propia:
        raise SinPermiso('Solo puedes trabajar con las órdenes que tienes asignadas.')


def exigir_campos_editables(usuario, campos):
    rol = services.obtener_rol(usuario)
    if rol == constantes.ROL_ADMIN:
        return
    permitidos = {
        constantes.ROL_RECEPCION: constantes.CAMPOS_EDITABLES_RECEPCION,
        constantes.ROL_MECANICO: constantes.CAMPOS_EDITABLES_MECANICO,
    }.get(rol, ())
    prohibidos = sorted(set(campos) - set(permitidos))
    if prohibidos:
        raise SinPermiso(
            'Tu rol no puede editar estos campos: ' + ', '.join(prohibidos) + '.',
            {'campos_no_permitidos': prohibidos},
        )
