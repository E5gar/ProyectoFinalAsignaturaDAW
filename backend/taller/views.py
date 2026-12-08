from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from . import constantes, services
from .models import Bahia, Mecanico, Repuesto, ServicioCatalogo
from .serializers import (
    ActualizarOrdenSerializer,
    AgregarManoObraSerializer,
    AgregarRepuestoSerializer,
    AnularSerializer,
    BahiaResumenSerializer,
    CambiarEstadoSerializer,
    CrearOrdenSerializer,
    DecisionClienteSerializer,
    EntregarSerializer,
    EnviarPresupuestoSerializer,
    IndicadoresFiltroSerializer,
    LoginSerializer,
    MecanicoResumenSerializer,
    OrdenDetalleSerializer,
    OrdenListaSerializer,
    RepuestoCatalogoSerializer,
    SeguimientoSerializer,
    ServicioCatalogoSerializer,
    VehiculoDetalleSerializer,
    VehiculoResumenSerializer,
    VisitaSerializer,
)


def respuesta_detalle(orden_id, codigo=status.HTTP_200_OK):
    orden = services.obtener_orden(orden_id)
    return Response(OrdenDetalleSerializer(orden).data, status=codigo)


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
        codigo = status.HTTP_201_CREATED if creada else status.HTTP_200_OK
        return respuesta_detalle(orden.pk, codigo)


class OrdenDetalleView(APIView):
    def get(self, request, orden_id):
        return respuesta_detalle(orden_id)

    def patch(self, request, orden_id):
        datos = ActualizarOrdenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.actualizar_orden(orden_id, datos.validated_data)
        return respuesta_detalle(orden_id)


class OrdenEstadoView(APIView):
    def post(self, request, orden_id):
        datos = CambiarEstadoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.cambiar_estado(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class OrdenRepuestosView(APIView):
    def post(self, request, orden_id):
        datos = AgregarRepuestoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.agregar_repuesto(orden_id, datos.validated_data)
        return respuesta_detalle(orden_id, status.HTTP_201_CREATED)


class OrdenRepuestoItemView(APIView):
    def delete(self, request, orden_id, item_id):
        services.quitar_item(orden_id, 'repuesto', item_id)
        return respuesta_detalle(orden_id)


class OrdenManoObraView(APIView):
    def post(self, request, orden_id):
        datos = AgregarManoObraSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.agregar_mano_obra(orden_id, datos.validated_data)
        return respuesta_detalle(orden_id, status.HTTP_201_CREATED)


class OrdenManoObraItemView(APIView):
    def delete(self, request, orden_id, item_id):
        services.quitar_item(orden_id, 'mano_obra', item_id)
        return respuesta_detalle(orden_id)


class EnviarPresupuestoView(APIView):
    def post(self, request, orden_id):
        datos = EnviarPresupuestoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.enviar_presupuesto(
            orden_id, datos.validated_data, request.user
        )
        return respuesta_detalle(orden_id)


class CatalogoRepuestosView(generics.ListAPIView):
    queryset = Repuesto.objects.filter(activo=True).order_by('nombre')
    serializer_class = RepuestoCatalogoSerializer


class CatalogoMecanicosView(generics.ListAPIView):
    queryset = Mecanico.objects.filter(activo=True).order_by('nombre')
    serializer_class = MecanicoResumenSerializer


class CatalogoBahiasView(generics.ListAPIView):
    queryset = Bahia.objects.filter(activo=True).order_by('nombre')
    serializer_class = BahiaResumenSerializer


class CatalogoServiciosView(generics.ListAPIView):
    queryset = ServicioCatalogo.objects.filter(activo=True).order_by('nombre')
    serializer_class = ServicioCatalogoSerializer


class LimiteSeguimiento(AnonRateThrottle):
    scope = 'seguimiento'

    def get_rate(self):
        return constantes.LIMITE_SEGUIMIENTO


class ReservarOrdenView(APIView):
    def post(self, request, orden_id):
        services.reservar_orden(orden_id, request.user)
        return respuesta_detalle(orden_id)


class SeguimientoView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LimiteSeguimiento]

    def get(self, request, token):
        orden = services.obtener_seguimiento(token)
        return Response(SeguimientoSerializer(orden).data)


class SeguimientoDecisionView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LimiteSeguimiento]

    def post(self, request, token):
        datos = DecisionClienteSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.decidir_presupuesto(token, **datos.validated_data)
        orden = services.obtener_seguimiento(token)
        return Response(SeguimientoSerializer(orden).data)


class VehiculoHistorialView(APIView):
    def get(self, request, placa):
        vehiculo, visitas = services.historial_vehiculo(placa)
        return Response(
            {
                'vehiculo': VehiculoResumenSerializer(vehiculo).data,
                'visitas': VisitaSerializer(visitas, many=True).data,
            }
        )


class EntregarOrdenView(APIView):
    def post(self, request, orden_id):
        datos = EntregarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.entregar_orden(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class AnularOrdenView(APIView):
    def post(self, request, orden_id):
        datos = AnularSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.anular_orden(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class IndicadoresView(APIView):
    def get(self, request):
        parametros = {
            clave: valor for clave, valor in request.query_params.items() if valor
        }
        filtro = IndicadoresFiltroSerializer(data=parametros)
        filtro.is_valid(raise_exception=True)
        return Response(services.calcular_indicadores(**filtro.validated_data))
