from django.core.exceptions import PermissionDenied as PermissionDeniedDjango
from django.http import Http404
from django.test import TestCase
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotAuthenticated,
    Throttled,
    ValidationError,
)

from taller import excepciones
from taller.excepciones import manejador_excepciones

CODIGOS_DE_LA_GUIA = [
    (excepciones.DatosInvalidos, 400, 'DATOS_INVALIDOS'),
    (excepciones.FaltaAsignacion, 400, 'FALTA_ASIGNACION'),
    (excepciones.UsarAccion, 400, 'USAR_ACCION'),
    (excepciones.PresupuestoVacio, 400, 'PRESUPUESTO_VACIO'),
    (excepciones.NoAutenticado, 401, 'NO_AUTENTICADO'),
    (excepciones.SinPermiso, 403, 'SIN_PERMISO'),
    (excepciones.CodigoIncorrecto, 403, 'CODIGO_INCORRECTO'),
    (excepciones.NoEncontrado, 404, 'NO_ENCONTRADO'),
    (excepciones.OrdenAbierta, 409, 'ORDEN_ABIERTA'),
    (excepciones.TransicionInvalida, 409, 'TRANSICION_INVALIDA'),
    (excepciones.BahiaOcupada, 409, 'BAHIA_OCUPADA'),
    (excepciones.Conflicto, 409, 'CONFLICTO'),
    (excepciones.VersionDesactualizada, 409, 'VERSION_DESACTUALIZADA'),
    (excepciones.KilometrajeMenor, 409, 'KILOMETRAJE_MENOR'),
    (excepciones.PresupuestoVencido, 409, 'PRESUPUESTO_VENCIDO'),
    (excepciones.OrdenNoEditable, 409, 'ORDEN_NO_EDITABLE'),
    (excepciones.OrdenCerrada, 409, 'ORDEN_CERRADA'),
    (excepciones.RepuestosSinReservar, 409, 'REPUESTOS_SIN_RESERVAR'),
    (excepciones.SinStock, 409, 'SIN_STOCK'),
    (excepciones.PlacaDuplicada, 409, 'PLACA_DUPLICADA'),
    (excepciones.EnlaceVencido, 410, 'ENLACE_VENCIDO'),
    (excepciones.DemasiadosIntentos, 429, 'DEMASIADOS_INTENTOS'),
]


class ErroresDeNegocioTest(TestCase):
    def test_cada_error_usa_el_estado_y_el_codigo_de_la_guia(self):
        for clase, estado, codigo in CODIGOS_DE_LA_GUIA:
            with self.subTest(codigo=codigo):
                respuesta = manejador_excepciones(clase(), {})
                self.assertEqual(respuesta.status_code, estado)
                self.assertEqual(respuesta.data['codigo'], codigo)
                self.assertTrue(respuesta.data['mensaje'])
                self.assertEqual(respuesta.data['detalle'], {})

    def test_el_detalle_y_el_mensaje_propio_viajan_en_la_respuesta(self):
        error = excepciones.OrdenAbierta(
            'El vehículo ya tiene la orden 5.', {'orden_id': 5}
        )
        respuesta = manejador_excepciones(error, {})
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(
            respuesta.data,
            {
                'codigo': 'ORDEN_ABIERTA',
                'mensaje': 'El vehículo ya tiene la orden 5.',
                'detalle': {'orden_id': 5},
            },
        )


class ErroresDeDrfTest(TestCase):
    def test_no_autenticado_responde_401(self):
        respuesta = manejador_excepciones(NotAuthenticated(), {})
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')

    def test_token_invalido_responde_401(self):
        respuesta = manejador_excepciones(AuthenticationFailed(), {})
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')

    def test_permiso_denegado_de_django_responde_403(self):
        respuesta = manejador_excepciones(PermissionDeniedDjango(), {})
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.data['codigo'], 'SIN_PERMISO')

    def test_recurso_inexistente_responde_404(self):
        respuesta = manejador_excepciones(Http404(), {})
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.data['codigo'], 'NO_ENCONTRADO')

    def test_validacion_responde_400_con_el_primer_error_como_mensaje(self):
        error = ValidationError({'placa': ['Este campo es obligatorio.']})
        respuesta = manejador_excepciones(error, {})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
        self.assertEqual(
            respuesta.data['mensaje'], 'placa: Este campo es obligatorio.'
        )
        self.assertIn('placa', respuesta.data['detalle']['campos'])

    def test_validacion_general_no_antepone_el_campo(self):
        respuesta = manejador_excepciones(ValidationError('Dato incorrecto.'), {})
        self.assertEqual(respuesta.data['mensaje'], 'Dato incorrecto.')

    def test_limite_de_peticiones_responde_429_con_la_espera(self):
        respuesta = manejador_excepciones(Throttled(wait=30), {})
        self.assertEqual(respuesta.status_code, 429)
        self.assertEqual(respuesta.data['codigo'], 'DEMASIADOS_INTENTOS')
        self.assertEqual(respuesta.data['detalle'], {'espera_segundos': 30})
