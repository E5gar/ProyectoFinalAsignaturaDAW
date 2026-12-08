from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .serializers import (
    CrearOrdenSerializer,
    LoginSerializer,
    OrdenDetalleSerializer,
    OrdenListaSerializer,
    VehiculoDetalleSerializer,
)


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        datos = LoginSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        resultado = services.iniciar_sesion(**datos.validated_data)
        return Response(resultado)


class VehiculoView(APIView):
    def get(self, request, placa):
        vehiculo = services.buscar_vehiculo(placa)
        return Response(VehiculoDetalleSerializer(vehiculo).data)


class OrdenesView(APIView):
    def get(self, request):
        ordenes = services.listar_ordenes(
            request.query_params.get('estado'),
            request.query_params.get('buscar'),
        )
        return Response(OrdenListaSerializer(ordenes, many=True).data)

    def post(self, request):
        datos = CrearOrdenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        orden, creada = services.crear_orden(
            datos.validated_data, request.user
        )
        orden = services.obtener_orden(orden.pk)
        codigo = status.HTTP_201_CREATED if creada else status.HTTP_200_OK
        return Response(OrdenDetalleSerializer(orden).data, status=codigo)


class OrdenDetalleView(APIView):
    def get(self, request, orden_id):
        orden = services.obtener_orden(orden_id)
        return Response(OrdenDetalleSerializer(orden).data)
