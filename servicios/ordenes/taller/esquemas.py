from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework import serializers

from .serializers import VehiculoResumenSerializer, VisitaSerializer


class EsquemaAutenticacionRemota(OpenApiAuthenticationExtension):
    target_class = 'taller.autenticacion.AutenticacionRemota'
    name = 'tokenAuth'

    def get_security_definition(self, auto_schema):
        return {
            'type': 'apiKey',
            'in': 'header',
            'name': 'Authorization',
            'description': 'Token de sesión con el formato: Token <tu_token>',
        }


class VehiculoHistorialRespuestaSerializer(serializers.Serializer):
    vehiculo = VehiculoResumenSerializer()
    visitas = VisitaSerializer(many=True)
