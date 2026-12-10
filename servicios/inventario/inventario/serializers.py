from decimal import Decimal

from rest_framework import serializers

from .models import Repuesto


class RepuestoCatalogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Repuesto
        fields = ['id', 'codigo', 'nombre', 'precio', 'stock', 'stock_minimo']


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


class LineaStockSerializer(serializers.Serializer):
    repuesto_id = serializers.IntegerField(min_value=1)
    cantidad = serializers.IntegerField(min_value=1)


class ReservaSerializer(serializers.Serializer):
    orden_id = serializers.IntegerField(min_value=1)
    usuario_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    lineas = LineaStockSerializer(many=True)


class DevolucionSerializer(serializers.Serializer):
    orden_id = serializers.IntegerField(min_value=1)
    usuario_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    motivo = serializers.CharField(max_length=500, allow_blank=True, default='')
    lineas = LineaStockSerializer(many=True)


class MermaInternaSerializer(serializers.Serializer):
    orden_id = serializers.IntegerField(min_value=1)
    usuario_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    repuesto_id = serializers.IntegerField(min_value=1)
    cantidad = serializers.IntegerField(min_value=1)
    motivo = serializers.CharField(max_length=500, allow_blank=True, default='')
