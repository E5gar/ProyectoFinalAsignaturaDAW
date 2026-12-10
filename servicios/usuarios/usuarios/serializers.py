from rest_framework import serializers

from . import constantes


class LoginSerializer(serializers.Serializer):
    usuario = serializers.CharField()
    clave = serializers.CharField(write_only=True, trim_whitespace=False)


class LoginRespuestaSerializer(serializers.Serializer):
    token = serializers.CharField()
    rol = serializers.ChoiceField(choices=constantes.ROLES)
    usuario = serializers.CharField()
    nombre = serializers.CharField()


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField()
