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
