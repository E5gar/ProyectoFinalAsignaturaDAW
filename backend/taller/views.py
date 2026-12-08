from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from . import constantes, services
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
    IngresoStockSerializer,
    LoginSerializer,
    MecanicoActualizarSerializer,
    MecanicoAdminSerializer,
    MecanicoCrearSerializer,
    MecanicoResumenSerializer,
    MermaSerializer,
    OrdenDetalleSerializer,
    OrdenListaSerializer,
    RepuestoActualizarSerializer,
    RepuestoAdminSerializer,
    RepuestoCatalogoSerializer,
    RepuestoCrearSerializer,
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

    def get(self, request):
        return Response({'estado': 'ok'})


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        datos = LoginSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        resultado = services.iniciar_sesion(**datos.validated_data)
        return Response(resultado)


class VehiculoView(APIView):
    permission_classes = [AdminORecepcion]

    def get(self, request, placa):
        vehiculo = services.buscar_vehiculo(placa)
        return Response(VehiculoDetalleSerializer(vehiculo).data)


class VehiculoHistorialView(APIView):
    permission_classes = [AdminORecepcion]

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

    def get(self, request):
        ordenes = services.listar_ordenes(
            request.query_params.get('estado'),
            request.query_params.get('buscar'),
            mecanico_usuario=request.user if es_mecanico(request.user) else None,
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
    permission_classes = [CualquierRol]

    def get(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        return respuesta_detalle(orden_id)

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

    def post(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        datos = AgregarRepuestoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.agregar_repuesto(orden_id, datos.validated_data)
        return respuesta_detalle(orden_id, status.HTTP_201_CREATED)


class OrdenRepuestoItemView(APIView):
    permission_classes = [AdminOMecanico]

    def delete(self, request, orden_id, item_id):
        exigir_orden_propia(request.user, orden_id)
        services.quitar_item(orden_id, 'repuesto', item_id)
        return respuesta_detalle(orden_id)


class OrdenManoObraView(APIView):
    permission_classes = [AdminOMecanico]

    def post(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        datos = AgregarManoObraSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.agregar_mano_obra(orden_id, datos.validated_data)
        return respuesta_detalle(orden_id, status.HTTP_201_CREATED)


class OrdenManoObraItemView(APIView):
    permission_classes = [AdminOMecanico]

    def delete(self, request, orden_id, item_id):
        exigir_orden_propia(request.user, orden_id)
        services.quitar_item(orden_id, 'mano_obra', item_id)
        return respuesta_detalle(orden_id)


class EnviarPresupuestoView(APIView):
    permission_classes = [AdminORecepcion]

    def post(self, request, orden_id):
        datos = EnviarPresupuestoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.enviar_presupuesto(
            orden_id, datos.validated_data, request.user
        )
        return respuesta_detalle(orden_id)


class ReservarOrdenView(APIView):
    permission_classes = [AdminORecepcion]

    def post(self, request, orden_id):
        services.reservar_orden(orden_id, request.user)
        return respuesta_detalle(orden_id)


class EntregarOrdenView(APIView):
    permission_classes = [AdminORecepcion]

    def post(self, request, orden_id):
        datos = EntregarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.entregar_orden(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class AnularOrdenView(APIView):
    permission_classes = [AdminORecepcion]

    def post(self, request, orden_id):
        datos = AnularSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.anular_orden(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class IndicadoresView(APIView):
    permission_classes = [SoloAdmin]

    def get(self, request):
        parametros = {
            clave: valor for clave, valor in request.query_params.items() if valor
        }
        filtro = IndicadoresFiltroSerializer(data=parametros)
        filtro.is_valid(raise_exception=True)
        return Response(services.calcular_indicadores(**filtro.validated_data))


class RepuestosView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        repuestos = services.listar_repuestos(request.user, incluir)
        serializador = RepuestoAdminSerializer if incluir else RepuestoCatalogoSerializer
        return Response(serializador(repuestos, many=True).data)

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

    def get(self, request, repuesto_id):
        repuesto = services.obtener_repuesto(repuesto_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = RepuestoAdminSerializer if es_admin else RepuestoCatalogoSerializer
        return Response(serializador(repuesto).data)

    def patch(self, request, repuesto_id):
        datos = RepuestoActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        repuesto = services.actualizar_repuesto(repuesto_id, datos.validated_data)
        return Response(RepuestoAdminSerializer(repuesto).data)

    def delete(self, request, repuesto_id):
        repuesto = services.desactivar_repuesto(repuesto_id)
        return Response(RepuestoAdminSerializer(repuesto).data)


class RepuestoIngresoView(APIView):
    permission_classes = [SoloAdmin]

    def post(self, request, repuesto_id):
        datos = IngresoStockSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        repuesto = services.registrar_ingreso_stock(
            repuesto_id, usuario=request.user, **datos.validated_data
        )
        return Response(RepuestoAdminSerializer(repuesto).data)


class MecanicosView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        mecanicos = services.listar_mecanicos(request.user, incluir)
        serializador = MecanicoAdminSerializer if incluir else MecanicoResumenSerializer
        return Response(serializador(mecanicos, many=True).data)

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

    def get(self, request, mecanico_id):
        mecanico = services.obtener_mecanico(mecanico_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = MecanicoAdminSerializer if es_admin else MecanicoResumenSerializer
        return Response(serializador(mecanico).data)

    def patch(self, request, mecanico_id):
        datos = MecanicoActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        mecanico = services.actualizar_mecanico(mecanico_id, datos.validated_data)
        return Response(MecanicoAdminSerializer(mecanico).data)

    def delete(self, request, mecanico_id):
        mecanico = services.desactivar_mecanico(mecanico_id)
        return Response(MecanicoAdminSerializer(mecanico).data)


class BahiasView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        bahias = services.listar_bahias(request.user, incluir)
        serializador = BahiaAdminSerializer if incluir else BahiaResumenSerializer
        return Response(serializador(bahias, many=True).data)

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

    def get(self, request, bahia_id):
        bahia = services.obtener_bahia(bahia_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = BahiaAdminSerializer if es_admin else BahiaResumenSerializer
        return Response(serializador(bahia).data)

    def patch(self, request, bahia_id):
        datos = BahiaActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        bahia = services.actualizar_bahia(bahia_id, datos.validated_data)
        return Response(BahiaAdminSerializer(bahia).data)

    def delete(self, request, bahia_id):
        bahia = services.desactivar_bahia(bahia_id)
        return Response(BahiaAdminSerializer(bahia).data)


class ServiciosView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [CualquierRol()]
        return [SoloAdmin()]

    def get(self, request):
        incluir = services.es_parametro_verdadero(
            request.query_params.get('incluir_inactivos')
        )
        servicios = services.listar_servicios(request.user, incluir)
        serializador = ServicioAdminSerializer if incluir else ServicioCatalogoSerializer
        return Response(serializador(servicios, many=True).data)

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

    def get(self, request, servicio_id):
        servicio = services.obtener_servicio(servicio_id, request.user)
        es_admin = services.obtener_rol(request.user) == constantes.ROL_ADMIN
        serializador = ServicioAdminSerializer if es_admin else ServicioCatalogoSerializer
        return Response(serializador(servicio).data)

    def patch(self, request, servicio_id):
        datos = ServicioActualizarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        servicio = services.actualizar_servicio(servicio_id, datos.validated_data)
        return Response(ServicioAdminSerializer(servicio).data)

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


class OrdenHistorialView(APIView):
    permission_classes = [CualquierRol]

    def get(self, request, orden_id):
        exigir_orden_propia(request.user, orden_id)
        orden = services.obtener_orden(orden_id)
        return Response(HistorialSerializer(orden.historial.all(), many=True).data)


class DevolverRepuestoView(APIView):
    permission_classes = [AdminOMecanico]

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

    def get(self, request):
        return Response(services.obtener_alertas())


class MermaRepuestoView(APIView):
    permission_classes = [AdminOMecanico]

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

    def post(self, request, orden_id):
        datos = RevertirSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        services.revertir_estado(
            orden_id, usuario=request.user, **datos.validated_data
        )
        return respuesta_detalle(orden_id)


class CorregirPlacaView(APIView):
    permission_classes = [SoloAdmin]

    def patch(self, request, vehiculo_id):
        datos = CorregirPlacaSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        vehiculo = services.corregir_placa(
            vehiculo_id, datos.validated_data['placa'], request.user
        )
        return Response(VehiculoDetalleSerializer(vehiculo).data)
