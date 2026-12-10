from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .permissions import ClaveInterna
from .serializers import LoginSerializer, TokenSerializer


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        datos = LoginSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return Response(services.iniciar_sesion(**datos.validated_data))


class VerificarTokenView(APIView):
    authentication_classes = []
    permission_classes = [ClaveInterna]

    def post(self, request):
        datos = TokenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return Response(services.verificar_token(datos.validated_data['token']))


class UsuarioInternoView(APIView):
    authentication_classes = []
    permission_classes = [ClaveInterna]

    def get(self, request, usuario_id):
        return Response(services.obtener_usuario(usuario_id))


class BuscarUsuarioView(APIView):
    authentication_classes = []
    permission_classes = [ClaveInterna]

    def get(self, request):
        return Response(services.buscar_usuario(request.query_params.get('username', '')))
