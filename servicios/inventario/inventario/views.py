from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import constantes, services
from .permissions import CualquierRol, ClaveInterna, SoloAdmin
from .serializers import (
    DevolucionSerializer,
    IngresoStockSerializer,
    MermaInternaSerializer,
    RepuestoActualizarSerializer,
    RepuestoAdminSerializer,
    RepuestoCatalogoSerializer,
    RepuestoCrearSerializer,
    ReservaSerializer,
)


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


class RepuestosView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Repuestos'],
        summary='Listar repuestos',
        parameters=[
            OpenApiParameter(
                'incluir_inactivos',
                bool,
                OpenApiParameter.QUERY,
                required=False,
                description='Incluir repuestos inactivos (solo administrador: 1, true o si).',
            )
        ],
        responses={200: RepuestoAdminSerializer(many=True)},
    )
    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        repuestos = services.listar_repuestos(request.user, incluir)
        serializador = RepuestoAdminSerializer if incluir else RepuestoCatalogoSerializer
        return Response(serializador(repuestos, many=True).data)

    @extend_schema(
        tags=['Repuestos'],
        summary='Crear repuesto',
        request=RepuestoCrearSerializer,
        responses={201: RepuestoAdminSerializer},
    )
    def post(self, request):
        datos = RepuestoCrearSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        repuesto = services.crear_repuesto(datos.validated_data, request.user)
        return Response(
            RepuestoAdminSerializer(repuesto).data,
            status=status.HTTP_201_CREATED,
        )


class RepuestoDetalleView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Repuestos'],
        summary='Consultar repuesto',
        responses={200: RepuestoAdminSerializer},
    )
    def get(self, request, repuesto_id):
        repuesto = services.obtener_repuesto(repuesto_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = RepuestoAdminSerializer if es_admin else RepuestoCatalogoSerializer
        return Response(serializador(repuesto).data)

    @extend_schema(
        tags=['Repuestos'],
        summary='Editar repuesto',
        request=RepuestoActualizarSerializer,
        responses={200: RepuestoAdminSerializer},
    )
    def patch(self, request, repuesto_id):
        datos = RepuestoActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        repuesto = services.actualizar_repuesto(repuesto_id, datos.validated_data)
        return Response(RepuestoAdminSerializer(repuesto).data)

    @extend_schema(
        tags=['Repuestos'],
        summary='Desactivar repuesto',
        responses={200: RepuestoAdminSerializer},
    )
    def delete(self, request, repuesto_id):
        repuesto = services.desactivar_repuesto(repuesto_id)
        return Response(RepuestoAdminSerializer(repuesto).data)


class RepuestoIngresoView(APIView):
    permission_classes = [SoloAdmin]

    @extend_schema(
        tags=['Repuestos'],
        summary='Registrar ingreso de stock',
        request=IngresoStockSerializer,
        responses={200: RepuestoAdminSerializer},
    )
    def post(self, request, repuesto_id):
        datos = IngresoStockSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        repuesto = services.registrar_ingreso_stock(
            repuesto_id, usuario=request.user, **datos.validated_data
        )
        return Response(RepuestoAdminSerializer(repuesto).data)


@extend_schema(exclude=True)
class VistaInterna(APIView):
    authentication_classes = []
    permission_classes = [ClaveInterna]


class RepuestosInternosView(VistaInterna):
    def get(self, request):
        repuestos = services.listar_para_servicios(request.query_params.get('codigo'))
        return Response(RepuestoAdminSerializer(repuestos, many=True).data)


class RepuestoInternoView(VistaInterna):
    def get(self, request, repuesto_id):
        repuesto = services.obtener_para_servicios(repuesto_id)
        return Response(RepuestoAdminSerializer(repuesto).data)


class ReservarStockView(VistaInterna):
    def post(self, request):
        datos = ReservaSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return Response(services.reservar_stock(**datos.validated_data))


class DevolverStockView(VistaInterna):
    def post(self, request):
        datos = DevolucionSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return Response(services.devolver_stock(**datos.validated_data))


class MermaStockView(VistaInterna):
    def post(self, request):
        datos = MermaInternaSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return Response(services.registrar_merma(**datos.validated_data))


class StockBajoView(VistaInterna):
    def get(self, request):
        return Response(services.repuestos_con_stock_bajo())
