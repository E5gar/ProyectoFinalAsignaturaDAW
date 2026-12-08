from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    usuario = serializers.CharField()
    clave = serializers.CharField(write_only=True, trim_whitespace=False)
