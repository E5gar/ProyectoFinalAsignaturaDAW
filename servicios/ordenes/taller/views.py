from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from . import constantes, services
from .esquemas import VehiculoHistorialRespuestaSerializer
from .permissions import (
    AdminOMecanico,
    AdminORecepcion,
    CualquierRol,
    SoloAdmin,
    es_mecanico,
    exigir_campos_editables,
    exigir_orden_propia,
)
from .serializers import (
    ActualizarOrdenSerializer,
    AgregarManoObraSerializer,
    AgregarRepuestoSerializer,
    AnularSerializer,
    BahiaActualizarSerializer,
    BahiaAdminSerializer,
    BahiaCrearSerializer,
    BahiaResumenSerializer,
    CambiarEstadoSerializer,
    CorregirPlacaSerializer,
    CrearOrdenSerializer,
    DecisionClienteSerializer,
    DevolverRepuestoSerializer,
    EntregarSerializer,
    EnviarPresupuestoSerializer,
    HistorialSerializer,
    IndicadoresFiltroSerializer,
    MecanicoActualizarSerializer,
    MecanicoAdminSerializer,
    MecanicoCrearSerializer,
    MecanicoResumenSerializer,
    MermaSerializer,
    OrdenDetalleSerializer,
    OrdenListaSerializer,
    RevertirSerializer,
    SeguimientoSerializer,
    ServicioActualizarSerializer,
    ServicioAdminSerializer,
    ServicioCatalogoSerializer,
    ServicioCrearSerializer,
    VehiculoDetalleSerializer,
    VehiculoResumenSerializer,
    VisitaSerializer,
)


def respuesta_detalle(orden_id, codigo=status.HTTP_200_OK):
    orden = services.obtener_orden(orden_id)
    return Response(OrdenDetalleSerializer(orden).data, status=codigo)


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


class VehiculoView(APIView):
    permission_classes = [AdminORecepcion]

    @extend_schema(
        tags=['Vehículos'],
        summary='Consultar vehículo por placa',
        responses={200: VehiculoDetalleSerializer},
    )
    def get(self, request, placa):
        vehiculo = services.buscar_vehiculo(placa)
        return Response(VehiculoDetalleSerializer(vehiculo).data)


class VehiculoHistorialView(APIView):
    permission_classes = [AdminORecepcion]

    @extend_schema(
        tags=['Vehículos'],
        summary='Historial de visitas por placa',
        responses={200: VehiculoHistorialRespuestaSerializer},
    )
    def get(self, request, placa):
        vehiculo, visitas = services.historial_vehiculo(placa)
        return Response(
            {
                'vehiculo': VehiculoResumenSerializer(vehiculo).data,
                'visitas': VisitaSerializer(visitas, many=True).data,
            }
        )


class OrdenesView(APIView):
    def get_permissions(self):
        if self.request.method == 'POST':
            return [AdminORecepcion()]
        return [CualquierRol()]

    @extend_schema(
        tags=['Órdenes'],
        summary='Listar órdenes',
        parameters=[
            OpenApiParameter(
                'estado',
                str,
                OpenApiParameter.QUERY,
                required=False,
                description='Filtrar por uno o más estados separados por coma.',
            ),
            OpenApiParameter(
                'buscar',
                str,
                OpenApiParameter.QUERY,
                required=False,
                description='Buscar por placa, nombre del cliente o número de orden.',
            ),
        ],
        responses={200: OrdenListaSerializer(many=True)},
    )
    def get(self, request):
        ordenes = services.listar_ordenes(
            request.query_params.get('estado'),
            request.query_params.get('buscar'),
            mecanico_usuario=request.user if es_mecanico(request.user) else None,
        )
        return Response(OrdenListaSerializer(ordenes, many=True).data)

    @extend_schema(
        tags=['Órdenes'],
        summary='Crear orden de servicio',
        request=CrearOrdenSerializer,
        responses={201: OrdenDetalleSerializer, 200: OrdenDetalleSerializer},
    )
    def post(self, request):
        datos = CrearOrdenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        orden, creada = services.crear_orden(
            datos.validated_data, request.user
        )
        codigo = status.HTTP_201_CREATED if creada else status.HTTP_200_OK
        return respuesta_detalle(orden.pk, codigo)


class OrdenDetalleView(APIView):
    permission_classes = [CualquierRol]

    @extend_schema(
        tags=['Órdenes'],
        summary='Detalle de la orden',
        responses={200: OrdenDetalleSerializer},
    )
    def get(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        return respuesta_detalle(orden_id)

    @extend_schema(
        tags=['Órdenes'],
        summary='Actualizar campos de la orden según rol',
        request=ActualizarOrdenSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def patch(self, request, orden_id):
        datos = ActualizarOrdenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        campos = [campo for campo in datos.validated_data if campo != 'version']
        exigir_campos_editables(request.user, campos)
        exigir_orden_propia(request.user, orden_id)
        services.actualizar_orden(orden_id, datos.validated_data, usuario=request.user)
        return respuesta_detalle(orden_id)


class OrdenEstadoView(APIView):
    permission_classes = [AdminOMecanico]

    @extend_schema(
        tags=['Órdenes'],
        summary='Cambiar estado del taller',
        request=CambiarEstadoSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        datos = CambiarEstadoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.cambiar_estado(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class OrdenRepuestosView(APIView):
    permission_classes = [AdminOMecanico]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Agregar repuesto a la orden',
        request=AgregarRepuestoSerializer,
        responses={201: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        datos = AgregarRepuestoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.agregar_repuesto(orden_id, datos.validated_data)
        return respuesta_detalle(orden_id, status.HTTP_201_CREATED)


class OrdenRepuestoItemView(APIView):
    permission_classes = [AdminOMecanico]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Quitar repuesto de la orden',
        responses={200: OrdenDetalleSerializer},
    )
    def delete(self, request, orden_id, item_id):
        exigir_orden_propia(request.user, orden_id)
        services.quitar_item(orden_id, 'repuesto', item_id)
        return respuesta_detalle(orden_id)


class OrdenManoObraView(APIView):
    permission_classes = [AdminOMecanico]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Agregar mano de obra a la orden',
        request=AgregarManoObraSerializer,
        responses={201: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        datos = AgregarManoObraSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.agregar_mano_obra(orden_id, datos.validated_data)
        return respuesta_detalle(orden_id, status.HTTP_201_CREATED)


class OrdenManoObraItemView(APIView):
    permission_classes = [AdminOMecanico]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Quitar trabajo de mano de obra',
        responses={200: OrdenDetalleSerializer},
    )
    def delete(self, request, orden_id, item_id):
        exigir_orden_propia(request.user, orden_id)
        services.quitar_item(orden_id, 'mano_obra', item_id)
        return respuesta_detalle(orden_id)


class EnviarPresupuestoView(APIView):
    permission_classes = [AdminORecepcion]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Enviar o reenviar presupuesto al cliente',
        request=EnviarPresupuestoSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        datos = EnviarPresupuestoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.enviar_presupuesto(
            orden_id, datos.validated_data, request.user
        )
        return respuesta_detalle(orden_id)


class ReservarOrdenView(APIView):
    permission_classes = [AdminORecepcion]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Reintentar reserva de stock',
        request=None,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        services.reservar_orden(orden_id, request.user)
        return respuesta_detalle(orden_id)


class EntregarOrdenView(APIView):
    permission_classes = [AdminORecepcion]

    @extend_schema(
        tags=['Cierre'],
        summary='Entregar vehículo',
        request=EntregarSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        datos = EntregarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.entregar_orden(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class AnularOrdenView(APIView):
    permission_classes = [AdminORecepcion]

    @extend_schema(
        tags=['Cierre'],
        summary='Anular orden con devolución de stock',
        request=AnularSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        datos = AnularSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.anular_orden(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class IndicadoresView(APIView):
    permission_classes = [SoloAdmin]

    @extend_schema(
        tags=['Indicadores y alertas'],
        summary='Indicadores de tiempos por bahía',
        parameters=[
            OpenApiParameter('desde', OpenApiTypes.DATE, OpenApiParameter.QUERY, required=False),
            OpenApiParameter('hasta', OpenApiTypes.DATE, OpenApiParameter.QUERY, required=False),
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        parametros = {
            clave: valor for clave, valor in request.query_params.items() if valor
        }
        filtro = IndicadoresFiltroSerializer(data=parametros)
        filtro.is_valid(raise_exception=True)
        return Response(services.calcular_indicadores(**filtro.validated_data))


class MecanicosView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Catálogos'],
        summary='Listar mecánicos',
        parameters=[
            OpenApiParameter(
                'incluir_inactivos',
                bool,
                OpenApiParameter.QUERY,
                required=False,
                description='Incluir inactivos (solo administrador: 1, true o si).',
            )
        ],
        responses={200: MecanicoAdminSerializer(many=True)},
    )
    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        mecanicos = services.listar_mecanicos(request.user, incluir)
        serializador = MecanicoAdminSerializer if incluir else MecanicoResumenSerializer
        return Response(serializador(mecanicos, many=True).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Crear mecánico',
        request=MecanicoCrearSerializer,
        responses={201: MecanicoAdminSerializer},
    )
    def post(self, request):
        datos = MecanicoCrearSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        mecanico = services.crear_mecanico(datos.validated_data)
        return Response(
            MecanicoAdminSerializer(mecanico).data,
            status=status.HTTP_201_CREATED,
        )


class MecanicoDetalleView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Catálogos'],
        summary='Consultar mecánico',
        responses={200: MecanicoAdminSerializer},
    )
    def get(self, request, mecanico_id):
        mecanico = services.obtener_mecanico(mecanico_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = MecanicoAdminSerializer if es_admin else MecanicoResumenSerializer
        return Response(serializador(mecanico).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Editar mecánico',
        request=MecanicoActualizarSerializer,
        responses={200: MecanicoAdminSerializer},
    )
    def patch(self, request, mecanico_id):
        datos = MecanicoActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        mecanico = services.actualizar_mecanico(mecanico_id, datos.validated_data)
        return Response(MecanicoAdminSerializer(mecanico).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Desactivar mecánico',
        responses={200: MecanicoAdminSerializer},
    )
    def delete(self, request, mecanico_id):
        mecanico = services.desactivar_mecanico(mecanico_id)
        return Response(MecanicoAdminSerializer(mecanico).data)


class BahiasView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Catálogos'],
        summary='Listar bahías',
        parameters=[
            OpenApiParameter(
                'incluir_inactivos',
                bool,
                OpenApiParameter.QUERY,
                required=False,
                description='Incluir inactivas (solo administrador: 1, true o si).',
            )
        ],
        responses={200: BahiaAdminSerializer(many=True)},
    )
    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        bahias = services.listar_bahias(request.user, incluir)
        serializador = BahiaAdminSerializer if incluir else BahiaResumenSerializer
        return Response(serializador(bahias, many=True).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Crear bahía',
        request=BahiaCrearSerializer,
        responses={201: BahiaAdminSerializer},
    )
    def post(self, request):
        datos = BahiaCrearSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        bahia = services.crear_bahia(datos.validated_data)
        return Response(
            BahiaAdminSerializer(bahia).data,
            status=status.HTTP_201_CREATED,
        )


class BahiaDetalleView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Catálogos'],
        summary='Consultar bahía',
        responses={200: BahiaAdminSerializer},
    )
    def get(self, request, bahia_id):
        bahia = services.obtener_bahia(bahia_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = BahiaAdminSerializer if es_admin else BahiaResumenSerializer
        return Response(serializador(bahia).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Editar bahía',
        request=BahiaActualizarSerializer,
        responses={200: BahiaAdminSerializer},
    )
    def patch(self, request, bahia_id):
        datos = BahiaActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        bahia = services.actualizar_bahia(bahia_id, datos.validated_data)
        return Response(BahiaAdminSerializer(bahia).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Desactivar bahía',
        responses={200: BahiaAdminSerializer},
    )
    def delete(self, request, bahia_id):
        bahia = services.desactivar_bahia(bahia_id)
        return Response(BahiaAdminSerializer(bahia).data)


class ServiciosView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Catálogos'],
        summary='Listar servicios',
        parameters=[
            OpenApiParameter(
                'incluir_inactivos',
                bool,
                OpenApiParameter.QUERY,
                required=False,
                description='Incluir inactivos (solo administrador: 1, true o si).',
            )
        ],
        responses={200: ServicioAdminSerializer(many=True)},
    )
    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        servicios = services.listar_servicios(request.user, incluir)
        serializador = ServicioAdminSerializer if incluir else ServicioCatalogoSerializer
        return Response(serializador(servicios, many=True).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Crear servicio',
        request=ServicioCrearSerializer,
        responses={201: ServicioAdminSerializer},
    )
    def post(self, request):
        datos = ServicioCrearSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        servicio = services.crear_servicio(datos.validated_data)
        return Response(
            ServicioAdminSerializer(servicio).data,
            status=status.HTTP_201_CREATED,
        )


class ServicioDetalleView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    @extend_schema(
        tags=['Catálogos'],
        summary='Consultar servicio',
        responses={200: ServicioAdminSerializer},
    )
    def get(self, request, servicio_id):
        servicio = services.obtener_servicio(servicio_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = ServicioAdminSerializer if es_admin else ServicioCatalogoSerializer
        return Response(serializador(servicio).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Editar servicio',
        request=ServicioActualizarSerializer,
        responses={200: ServicioAdminSerializer},
    )
    def patch(self, request, servicio_id):
        datos = ServicioActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        servicio = services.actualizar_servicio(servicio_id, datos.validated_data)
        return Response(ServicioAdminSerializer(servicio).data)

    @extend_schema(
        tags=['Catálogos'],
        summary='Desactivar servicio',
        responses={200: ServicioAdminSerializer},
    )
    def delete(self, request, servicio_id):
        servicio = services.desactivar_servicio(servicio_id)
        return Response(ServicioAdminSerializer(servicio).data)


class LimiteSeguimiento(AnonRateThrottle):
    scope = 'seguimiento'

    def get_rate(self):
        return constantes.LIMITE_SEGUIMIENTO


class SeguimientoView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LimiteSeguimiento]

    @extend_schema(
        tags=['Seguimiento público'],
        summary='Vista pública del cliente',
        auth=[],
        responses={200: SeguimientoSerializer},
    )
    def get(self, request, token):
        orden = services.obtener_seguimiento(token)
        return Response(SeguimientoSerializer(orden).data)


class SeguimientoDecisionView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LimiteSeguimiento]

    @extend_schema(
        tags=['Seguimiento público'],
        summary='Aprobar o rechazar presupuesto desde enlace público',
        auth=[],
        request=DecisionClienteSerializer,
        responses={200: SeguimientoSerializer},
    )
    def post(self, request, token):
        datos = DecisionClienteSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.decidir_presupuesto(token, **datos.validated_data)
        orden = services.obtener_seguimiento(token)
        return Response(SeguimientoSerializer(orden).data)


class OrdenHistorialView(APIView):
    permission_classes = [CualquierRol]

    @extend_schema(
        tags=['Órdenes'],
        summary='Línea de tiempo de la orden',
        responses={200: HistorialSerializer(many=True)},
    )
    def get(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        orden = services.obtener_orden(orden_id)
        return Response(HistorialSerializer(orden.historial.all(), many=True).data)


class DevolverRepuestoView(APIView):
    permission_classes = [AdminOMecanico]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Devolver repuesto sobrante al stock',
        request=DevolverRepuestoSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id, item_id):
        exigir_orden_propia(request.user, orden_id)
        datos = DevolverRepuestoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.devolver_sobrante(
            orden_id, item_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class AlertasView(APIView):
    permission_classes = [AdminORecepcion]

    @extend_schema(
        tags=['Indicadores y alertas'],
        summary='Alertas del taller',
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        return Response(services.obtener_alertas())


class MermaRepuestoView(APIView):
    permission_classes = [AdminOMecanico]

    @extend_schema(
        tags=['Presupuesto'],
        summary='Registrar merma y reponer desde stock',
        request=MermaSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id, item_id):
        exigir_orden_propia(request.user, orden_id)
        datos = MermaSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.registrar_merma(
            orden_id, item_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class RevertirOrdenView(APIView):
    permission_classes = [SoloAdmin]

    @extend_schema(
        tags=['Cierre'],
        summary='Revertir estado Listo o Entregado',
        request=RevertirSerializer,
        responses={200: OrdenDetalleSerializer},
    )
    def post(self, request, orden_id):
        datos = RevertirSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.revertir_estado(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class CorregirPlacaView(APIView):
    permission_classes = [SoloAdmin]

    @extend_schema(
        tags=['Vehículos'],
        summary='Corregir placa con auditoría',
        request=CorregirPlacaSerializer,
        responses={200: VehiculoDetalleSerializer},
    )
    def patch(self, request, vehiculo_id):
        datos = CorregirPlacaSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        vehiculo = services.corregir_placa(
            vehiculo_id, datos.validated_data['placa'], request.user
        )
        return Response(VehiculoDetalleSerializer(vehiculo).data)
