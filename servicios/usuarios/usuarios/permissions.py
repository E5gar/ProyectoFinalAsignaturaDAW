import hmac

from django.conf import settings
from rest_framework.permissions import BasePermission


class ClaveInterna(BasePermission):
    def has_permission(self, request, view):
        esperada = settings.INTERNAL_API_KEY
        recibida = request.headers.get('X-Clave-Interna', '')
        if not esperada or not recibida:
            return False
        return hmac.compare_digest(esperada.encode(), recibida.encode())
