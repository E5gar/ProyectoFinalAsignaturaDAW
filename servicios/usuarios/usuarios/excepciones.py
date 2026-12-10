from django.core.exceptions import PermissionDenied as PermissionDeniedDjango
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.response import Response


class ErrorNegocio(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    codigo = 'DATOS_INVALIDOS'
    mensaje = 'Los datos enviados no son válidos.'

    def __init__(self, mensaje=None, detalle=None):
        self.mensaje = mensaje or self.mensaje
        self.detalle = detalle or {}
        super().__init__(detail=self.mensaje)


class DatosInvalidos(ErrorNegocio):
    status_code = status.HTTP_400_BAD_REQUEST
    codigo = 'DATOS_INVALIDOS'
    mensaje = 'Los datos enviados no son válidos.'


class FaltaAsignacion(ErrorNegocio):
    status_code = status.HTTP_400_BAD_REQUEST
    codigo = 'FALTA_ASIGNACION'
    mensaje = 'Falta asignar mecánico y bahía antes de reparar.'


class UsarAccion(ErrorNegocio):
    status_code = status.HTTP_400_BAD_REQUEST
    codigo = 'USAR_ACCION'
    mensaje = 'Ese cambio de estado tiene su propia acción. Usa el botón correspondiente.'


class PresupuestoVacio(ErrorNegocio):
    status_code = status.HTTP_400_BAD_REQUEST
    codigo = 'PRESUPUESTO_VACIO'
    mensaje = 'El presupuesto no tiene ítems. Agrega al menos uno.'


class NoAutenticado(ErrorNegocio):
    status_code = status.HTTP_401_UNAUTHORIZED
    codigo = 'NO_AUTENTICADO'
    mensaje = 'Tu sesión no es válida. Inicia sesión de nuevo.'


class SinPermiso(ErrorNegocio):
    status_code = status.HTTP_403_FORBIDDEN
    codigo = 'SIN_PERMISO'
    mensaje = 'No tienes permiso para realizar esta acción.'


class CodigoIncorrecto(ErrorNegocio):
    status_code = status.HTTP_403_FORBIDDEN
    codigo = 'CODIGO_INCORRECTO'
    mensaje = 'El código ingresado no es correcto.'


class NoEncontrado(ErrorNegocio):
    status_code = status.HTTP_404_NOT_FOUND
    codigo = 'NO_ENCONTRADO'
    mensaje = 'No se encontró lo que buscas.'


class OrdenAbierta(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'ORDEN_ABIERTA'
    mensaje = 'Este vehículo ya tiene una orden abierta.'


class TransicionInvalida(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'TRANSICION_INVALIDA'
    mensaje = 'No se puede pasar a ese estado desde el estado actual.'


class BahiaOcupada(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'BAHIA_OCUPADA'
    mensaje = 'La bahía está ocupada con otro vehículo.'


class Conflicto(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'CONFLICTO'
    mensaje = 'La acción entra en conflicto con el estado actual.'


class VersionDesactualizada(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'VERSION_DESACTUALIZADA'
    mensaje = 'La orden cambió mientras la editabas. Recarga e inténtalo de nuevo.'


class KilometrajeMenor(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'KILOMETRAJE_MENOR'
    mensaje = 'El kilometraje es menor al de la última visita. Indica el motivo.'


class PresupuestoVencido(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'PRESUPUESTO_VENCIDO'
    mensaje = 'El presupuesto venció. El taller debe reenviarlo.'


class OrdenNoEditable(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'ORDEN_NO_EDITABLE'
    mensaje = 'La orden ya no se puede editar en este estado.'


class OrdenCerrada(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'ORDEN_CERRADA'
    mensaje = 'La orden está cerrada.'


class RepuestosSinReservar(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'REPUESTOS_SIN_RESERVAR'
    mensaje = 'Hay repuestos aprobados que todavía no están reservados.'


class SinStock(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'SIN_STOCK'
    mensaje = 'No hay stock suficiente.'


class PlacaDuplicada(ErrorNegocio):
    status_code = status.HTTP_409_CONFLICT
    codigo = 'PLACA_DUPLICADA'
    mensaje = 'Ya existe un vehículo con esa placa.'


class EnlaceVencido(ErrorNegocio):
    status_code = status.HTTP_410_GONE
    codigo = 'ENLACE_VENCIDO'
    mensaje = 'El enlace venció. Pide uno nuevo al taller.'


class DemasiadosIntentos(ErrorNegocio):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    codigo = 'DEMASIADOS_INTENTOS'
    mensaje = 'Demasiados intentos. Espera unos minutos e inténtalo de nuevo.'


def construir_respuesta(codigo, mensaje, detalle=None):
    return {'codigo': codigo, 'mensaje': mensaje, 'detalle': detalle or {}}


def _primer_error(datos, campo=''):
    if isinstance(datos, dict):
        for clave, valor in datos.items():
            encontrado = _primer_error(valor, clave)
            if encontrado:
                return encontrado
    elif isinstance(datos, (list, tuple)):
        for valor in datos:
            encontrado = _primer_error(valor, campo)
            if encontrado:
                return encontrado
    elif datos:
        return campo, str(datos)
    return None


def _mensaje_de_validacion(datos):
    encontrado = _primer_error(datos)
    if encontrado is None:
        return DatosInvalidos.mensaje
    campo, texto = encontrado
    if campo in ('', 'detail', 'non_field_errors'):
        return texto
    return f'{campo}: {texto}'


def _traducir(exc, respuesta):
    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        respuesta.status_code = status.HTTP_401_UNAUTHORIZED
        return NoAutenticado.codigo, NoAutenticado.mensaje, {}
    if isinstance(exc, (PermissionDenied, PermissionDeniedDjango)):
        return SinPermiso.codigo, SinPermiso.mensaje, {}
    if isinstance(exc, (NotFound, Http404)):
        return NoEncontrado.codigo, NoEncontrado.mensaje, {}
    if isinstance(exc, Throttled):
        return (
            DemasiadosIntentos.codigo,
            DemasiadosIntentos.mensaje,
            {'espera_segundos': exc.wait},
        )
    if isinstance(exc, ValidationError):
        campos = respuesta.data if isinstance(respuesta.data, dict) else {}
        return (
            DatosInvalidos.codigo,
            _mensaje_de_validacion(respuesta.data),
            {'campos': campos},
        )
    return DatosInvalidos.codigo, _mensaje_de_validacion(respuesta.data), {}


def manejador_excepciones(exc, contexto):
    if isinstance(exc, ErrorNegocio):
        cuerpo = construir_respuesta(exc.codigo, exc.mensaje, exc.detalle)
        return Response(cuerpo, status=exc.status_code)
    from rest_framework.views import exception_handler as manejador_de_drf
    respuesta = manejador_de_drf(exc, contexto)
    if respuesta is None:
        return None
    codigo, mensaje, detalle = _traducir(exc, respuesta)
    respuesta.data = construir_respuesta(codigo, mensaje, detalle)
    return respuesta


class ServicioNoDisponible(ErrorNegocio):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    codigo = 'SERVICIO_NO_DISPONIBLE'
    mensaje = 'Un servicio interno no responde. Inténtalo de nuevo en unos minutos.'
