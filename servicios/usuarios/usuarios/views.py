from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .permissions import ClaveInterna
from .serializers import LoginRespuestaSerializer, LoginSerializer, TokenSerializer


class SaludView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Sistema'],
        summary='Estado del servicio',
        auth=[],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        return Response({'estado': 'ok'})

    def head(self, request):
        return Response()


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Autenticación'],
        summary='Iniciar sesión',
        description='Devuelve el token de acceso, rol, usuario y nombre completo.',
        auth=[],
        request=LoginSerializer,
        responses={200: LoginRespuestaSerializer},
    )
    def post(self, request):
        datos = LoginSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return Response(services.iniciar_sesion(**datos.validated_data))


@extend_schema(exclude=True)
class VerificarTokenView(APIView):
    authentication_classes = []
    permission_classes = [ClaveInterna]

    def post(self, request):
        datos = TokenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return Response(services.verificar_token(datos.validated_data['token']))


@extend_schema(exclude=True)
class UsuarioInternoView(APIView):
    authentication_classes = []
    permission_classes = [ClaveInterna]

    def get(self, request, usuario_id):
        return Response(services.obtener_usuario(usuario_id))


@extend_schema(exclude=True)
class BuscarUsuarioView(APIView):
    authentication_classes = []
    permission_classes = [ClaveInterna]

    def get(self, request):
        return Response(services.buscar_usuario(request.query_params.get('username', '')))
