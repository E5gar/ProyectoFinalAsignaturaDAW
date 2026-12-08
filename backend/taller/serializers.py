import re
from decimal import Decimal

from rest_framework import serializers

from . import constantes, services
from .models import (
    Bahia,
    Cliente,
    HistorialEstado,
    ManoObra,
    Mecanico,
    Orden,
    OrdenRepuesto,
    Repuesto,
    ServicioCatalogo,
    Vehiculo,
)


class LoginSerializer(serializers.Serializer):
    usuario = serializers.CharField()
    clave = serializers.CharField(write_only=True, trim_whitespace=False)


class ClienteEntradaSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120)
    telefono = serializers.CharField(max_length=20)
    documento = serializers.CharField(
        max_length=20, allow_blank=True, default=''
    )

    def validate_telefono(self, valor):
        digitos = re.sub(r'\D', '', valor)
        minimo = constantes.DIGITOS_CODIGO_CELULAR
        if len(digitos) < minimo:
            raise serializers.ValidationError(
                f'Ingresa un teléfono con al menos {minimo} dígitos.'
            )
        return valor


class VehiculoEntradaSerializer(serializers.Serializer):
    marca = serializers.CharField(max_length=60)
    modelo = serializers.CharField(max_length=60)
    anio = serializers.IntegerField(
        required=False, allow_null=True, min_value=1900, max_value=2100
    )


class CrearOrdenSerializer(serializers.Serializer):
    placa = serializers.CharField(max_length=15)
    cliente = ClienteEntradaSerializer()
    vehiculo = VehiculoEntradaSerializer()
    checklist = serializers.DictField(
        child=serializers.BooleanField(), default=dict
    )
    kilometraje = serializers.IntegerField(min_value=0, max_value=2000000)
    combustible = serializers.ChoiceField(
        choices=constantes.COMBUSTIBLES, default=constantes.COMBUSTIBLE_VACIO
    )
    danios_visibles = serializers.CharField(
        allow_blank=True, default=''
    )
    objetos_dejados = serializers.CharField(
        allow_blank=True, default=''
    )
    motivo_kilometraje = serializers.CharField(
        allow_blank=True, default=''
    )
    fecha_prometida = serializers.DateTimeField(allow_null=True, default=None)
    clave_idempotencia = serializers.CharField(
        max_length=64, allow_blank=True, default=''
    )

    def validate_placa(self, valor):
        normalizada = services.normalizar_placa(valor)
        if not re.fullmatch(r'[A-Z0-9]{5,10}', normalizada):
            raise serializers.ValidationError(
                'La placa debe tener entre 5 y 10 letras o números.'
            )
        return normalizada


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ['id', 'nombre', 'telefono', 'documento']


class VehiculoResumenSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehiculo
        fields = ['id', 'placa', 'marca', 'modelo', 'anio']


class MecanicoResumenSerializer(serializers.ModelSerializer):
    class Meta:
        model = Mecanico
        fields = ['id', 'nombre']


class BahiaResumenSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bahia
        fields = ['id', 'nombre']


class LineaRepuestoSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrdenRepuesto
        fields = [
            'id',
            'descripcion',
            'cantidad',
            'precio',
            'descuento',
            'aporta_cliente',
            'decision',
        ]


class LineaManoObraSerializer(serializers.ModelSerializer):
    class Meta:
        model = ManoObra
        fields = ['id', 'descripcion', 'precio', 'decision']


class HistorialSerializer(serializers.ModelSerializer):
    estado = serializers.CharField(source='estado_nuevo')

    class Meta:
        model = HistorialEstado
        fields = ['estado', 'fecha', 'actor', 'motivo']


class VehiculoDetalleSerializer(serializers.ModelSerializer):
    propietario = ClienteSerializer(read_only=True)
    ultimo_kilometraje = serializers.SerializerMethodField()
    orden_abierta = serializers.SerializerMethodField()

    class Meta:
        model = Vehiculo
        fields = [
            'id',
            'placa',
            'marca',
            'modelo',
            'anio',
            'propietario',
            'ultimo_kilometraje',
            'orden_abierta',
        ]

    def get_ultimo_kilometraje(self, vehiculo):
        ultima = services.obtener_ultima_visita(vehiculo)
        return ultima.kilometraje if ultima else None

    def get_orden_abierta(self, vehiculo):
        abierta = services.obtener_orden_abierta(vehiculo)
        return abierta.pk if abierta else None


class OrdenListaSerializer(serializers.ModelSerializer):
    vehiculo = VehiculoResumenSerializer(read_only=True)
    cliente = serializers.CharField(source='cliente.nombre', read_only=True)
    mecanico = serializers.SerializerMethodField()
    bahia = serializers.SerializerMethodField()
    semaforo = serializers.SerializerMethodField()

    class Meta:
        model = Orden
        fields = [
            'id',
            'estado',
            'vehiculo',
            'cliente',
            'mecanico',
            'bahia',
            'fecha_ingreso',
            'fecha_prometida',
            'semaforo',
        ]

    def get_mecanico(self, orden):
        return orden.mecanico.nombre if orden.mecanico else None

    def get_bahia(self, orden):
        return orden.bahia.nombre if orden.bahia else None

    def get_semaforo(self, orden):
        return services.calcular_semaforo(orden)


class OrdenDetalleSerializer(serializers.ModelSerializer):
    vehiculo = VehiculoResumenSerializer(read_only=True)
    cliente = ClienteSerializer(read_only=True)
    mecanico = MecanicoResumenSerializer(read_only=True)
    bahia = BahiaResumenSerializer(read_only=True)
    repuestos = LineaRepuestoSerializer(many=True, read_only=True)
    mano_obra = LineaManoObraSerializer(many=True, read_only=True)
    historial = HistorialSerializer(many=True, read_only=True)
    semaforo = serializers.SerializerMethodField()
    totales = serializers.SerializerMethodField()
    enlace = serializers.SerializerMethodField()

    class Meta:
        model = Orden
        fields = [
            'id',
            'estado',
            'version',
            'vehiculo',
            'cliente',
            'mecanico',
            'bahia',
            'checklist',
            'kilometraje',
            'combustible',
            'danios_visibles',
            'objetos_dejados',
            'motivo_kilometraje',
            'diagnostico',
            'notas_internas',
            'notas_cliente',
            'fecha_prometida',
            'proximo_mantenimiento_fecha',
            'proximo_mantenimiento_km',
            'presupuesto_enviado_en',
            'presupuesto_vence_en',
            'costo_revision',
            'revision_informada',
            'recoge_nombre',
            'recoge_dni',
            'fecha_ingreso',
            'fecha_entrega',
            'semaforo',
            'repuestos',
            'mano_obra',
            'totales',
            'enlace',
            'historial',
        ]

    def get_semaforo(self, orden):
        return services.calcular_semaforo(orden)

    def get_totales(self, orden):
        return services.calcular_totales(orden)

    def get_enlace(self, orden):
        expira = orden.enlace_expira_en
        return {
            'token': orden.token_publico,
            'expira_en': (
                serializers.DateTimeField().to_representation(expira)
                if expira
                else None
            ),
        }


class RepuestoCatalogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Repuesto
        fields = ['id', 'codigo', 'nombre', 'precio', 'stock', 'stock_minimo']


class ServicioCatalogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServicioCatalogo
        fields = ['id', 'nombre', 'precio_sugerido', 'duracion_minutos']


class CambiarEstadoSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=constantes.ESTADOS)
    version = serializers.IntegerField(min_value=1)
    motivo = serializers.CharField(allow_blank=True, default='')


class AgregarRepuestoSerializer(serializers.Serializer):
    repuesto_id = serializers.IntegerField(required=False, allow_null=True)
    descripcion = serializers.CharField(
        max_length=200, required=False, allow_blank=True
    )
    cantidad = serializers.IntegerField(min_value=1, default=1)
    descuento = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0'),
        default=Decimal('0.00'),
    )
    aporta_cliente = serializers.BooleanField(default=False)


class AgregarManoObraSerializer(serializers.Serializer):
    servicio_id = serializers.IntegerField(required=False, allow_null=True)
    descripcion = serializers.CharField(
        max_length=200, required=False, allow_blank=True
    )
    precio = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0'),
        required=False,
    )


class EnviarPresupuestoSerializer(serializers.Serializer):
    costo_revision = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0'),
        required=False,
    )
    revision_informada = serializers.BooleanField(required=False)


class ActualizarOrdenSerializer(serializers.Serializer):
    version = serializers.IntegerField(min_value=1)
    mecanico_id = serializers.IntegerField(required=False, allow_null=True)
    bahia_id = serializers.IntegerField(required=False, allow_null=True)
    fecha_prometida = serializers.DateTimeField(required=False, allow_null=True)
    diagnostico = serializers.CharField(required=False, allow_blank=True)
    notas_internas = serializers.CharField(required=False, allow_blank=True)
    notas_cliente = serializers.CharField(required=False, allow_blank=True)
    proximo_mantenimiento_fecha = serializers.DateField(
        required=False, allow_null=True
    )
    proximo_mantenimiento_km = serializers.IntegerField(
        required=False, allow_null=True, min_value=0
    )
    costo_revision = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0'),
        required=False,
    )
    revision_informada = serializers.BooleanField(required=False)


class DecisionItemSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=['repuesto', 'mano_obra'])
    id = serializers.IntegerField(min_value=1)
    aprobado = serializers.BooleanField()


class DecisionClienteSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=20)
    decisiones = DecisionItemSerializer(many=True)

    def validate_codigo(self, valor):
        digitos = constantes.DIGITOS_CODIGO_CELULAR
        limpio = valor.strip()
        if not re.fullmatch(r'[0-9]{%d}' % digitos, limpio):
            raise serializers.ValidationError(
                f'Ingresa los últimos {digitos} dígitos de tu celular.'
            )
        return limpio


class SeguimientoSerializer(serializers.ModelSerializer):
    placa = serializers.CharField(source='vehiculo.placa', read_only=True)
    vence_en = serializers.DateTimeField(
        source='presupuesto_vence_en', read_only=True
    )
    puede_decidir = serializers.SerializerMethodField()
    items = serializers.SerializerMethodField()
    totales = serializers.SerializerMethodField()
    historial = serializers.SerializerMethodField()

    class Meta:
        model = Orden
        fields = [
            'placa',
            'estado',
            'fecha_prometida',
            'notas_cliente',
            'vence_en',
            'puede_decidir',
            'items',
            'totales',
            'historial',
        ]

    def get_puede_decidir(self, orden):
        return services.puede_decidir(orden)

    def get_items(self, orden):
        items = [
            {
                'tipo': 'repuesto',
                'id': linea.pk,
                'descripcion': linea.descripcion,
                'cantidad': linea.cantidad,
                'precio': str(linea.precio),
                'decision': linea.decision,
            }
            for linea in sorted(orden.repuestos.all(), key=lambda r: r.pk)
        ]
        items += [
            {
                'tipo': 'mano_obra',
                'id': trabajo.pk,
                'descripcion': trabajo.descripcion,
                'cantidad': 1,
                'precio': str(trabajo.precio),
                'decision': trabajo.decision,
            }
            for trabajo in sorted(orden.mano_obra.all(), key=lambda t: t.pk)
        ]
        return items

    def get_totales(self, orden):
        return services.calcular_totales(orden)

    def get_historial(self, orden):
        campo = serializers.DateTimeField()
        return [
            {
                'estado': hito.estado_nuevo,
                'fecha': campo.to_representation(hito.fecha),
            }
            for hito in orden.historial.all()
            if hito.estado_anterior != hito.estado_nuevo
        ]


class EntregarSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120)
    dni = serializers.CharField(max_length=20)
    version = serializers.IntegerField(min_value=1, required=False)

    def validate_dni(self, valor):
        longitud = constantes.LONGITUD_DNI
        limpio = valor.strip()
        if not re.fullmatch(r'[0-9]{%d}' % longitud, limpio):
            raise serializers.ValidationError(
                f'El DNI debe tener {longitud} dígitos.'
            )
        return limpio


class AnularSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=500)
    version = serializers.IntegerField(min_value=1, required=False)


class VisitaSerializer(serializers.ModelSerializer):
    cliente = serializers.CharField(source='cliente.nombre', read_only=True)
    mecanico = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()

    class Meta:
        model = Orden
        fields = [
            'id',
            'estado',
            'fecha_ingreso',
            'fecha_entrega',
            'kilometraje',
            'cliente',
            'mecanico',
            'diagnostico',
            'total',
        ]

    def get_mecanico(self, orden):
        return orden.mecanico.nombre if orden.mecanico else None

    def get_total(self, orden):
        return services.calcular_totales(orden)['total']


class IndicadoresFiltroSerializer(serializers.Serializer):
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)

    def validate(self, datos):
        desde = datos.get('desde')
        hasta = datos.get('hasta')
        if desde and hasta and desde > hasta:
            raise serializers.ValidationError(
                'La fecha inicial no puede ser posterior a la final.'
            )
        return datos


class RepuestoAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Repuesto
        fields = ['id', 'codigo', 'nombre', 'precio', 'stock', 'stock_minimo', 'activo']


class RepuestoCrearSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=40)
    nombre = serializers.CharField(max_length=120)
    precio = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0')
    )
    stock = serializers.IntegerField(min_value=0, default=0)
    stock_minimo = serializers.IntegerField(min_value=0, default=0)
    activo = serializers.BooleanField(default=True)


class RepuestoActualizarSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=40, required=False)
    nombre = serializers.CharField(max_length=120, required=False)
    precio = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0'), required=False
    )
    stock_minimo = serializers.IntegerField(min_value=0, required=False)
    activo = serializers.BooleanField(required=False)


class IngresoStockSerializer(serializers.Serializer):
    cantidad = serializers.IntegerField(min_value=1)
    motivo = serializers.CharField(max_length=500, allow_blank=True, default='')


class MecanicoAdminSerializer(serializers.ModelSerializer):
    usuario_id = serializers.IntegerField(read_only=True)
    usuario = serializers.SerializerMethodField()

    class Meta:
        model = Mecanico
        fields = ['id', 'nombre', 'usuario_id', 'usuario', 'activo']

    def get_usuario(self, mecanico):
        return mecanico.usuario.username if mecanico.usuario else None


class MecanicoCrearSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120)
    usuario_id = serializers.IntegerField(required=False, allow_null=True)
    activo = serializers.BooleanField(default=True)


class MecanicoActualizarSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120, required=False)
    usuario_id = serializers.IntegerField(required=False, allow_null=True)
    activo = serializers.BooleanField(required=False)


class BahiaAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bahia
        fields = ['id', 'nombre', 'activo']


class BahiaCrearSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=60)
    activo = serializers.BooleanField(default=True)


class BahiaActualizarSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=60, required=False)
    activo = serializers.BooleanField(required=False)


class ServicioAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServicioCatalogo
        fields = ['id', 'nombre', 'precio_sugerido', 'duracion_minutos', 'activo']


class ServicioCrearSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120)
    precio_sugerido = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0')
    )
    duracion_minutos = serializers.IntegerField(min_value=1, default=60)
    activo = serializers.BooleanField(default=True)


class ServicioActualizarSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120, required=False)
    precio_sugerido = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0'), required=False
    )
    duracion_minutos = serializers.IntegerField(min_value=1, required=False)
    activo = serializers.BooleanField(required=False)


class DevolverRepuestoSerializer(serializers.Serializer):
    cantidad = serializers.IntegerField(min_value=1, required=False)
    motivo = serializers.CharField(max_length=500, allow_blank=True, default='')


class MermaSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=500)
    cantidad = serializers.IntegerField(min_value=1, default=1)


class RevertirSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=500)
    version = serializers.IntegerField(min_value=1, required=False)


class CorregirPlacaSerializer(serializers.Serializer):
    placa = serializers.CharField(max_length=15)

    def validate_placa(self, valor):
        normalizada = services.normalizar_placa(valor)
        if not re.fullmatch(r'[A-Z0-9]{5,10}', normalizada):
            raise serializers.ValidationError(
                'La placa debe tener entre 5 y 10 letras o números.'
            )
        return normalizada
