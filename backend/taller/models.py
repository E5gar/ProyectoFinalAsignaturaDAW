import secrets
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from . import constantes


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    telefono = models.CharField(max_length=20)
    documento = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.nombre


class Vehiculo(models.Model):
    placa = models.CharField(max_length=10, unique=True)
    marca = models.CharField(max_length=60)
    modelo = models.CharField(max_length=60)
    anio = models.PositiveSmallIntegerField(null=True, blank=True)
    propietario = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name='vehiculos'
    )

    def __str__(self):
        return self.placa


class Mecanico(models.Model):
    nombre = models.CharField(max_length=120)
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mecanico',
    )
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Bahia(models.Model):
    nombre = models.CharField(max_length=60, unique=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Repuesto(models.Model):
    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=120)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    stock_minimo = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(precio__gte=0), name='repuesto_precio_no_negativo'
            ),
        ]

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'


class ServicioCatalogo(models.Model):
    nombre = models.CharField(max_length=120)
    precio_sugerido = models.DecimalField(max_digits=10, decimal_places=2)
    duracion_minutos = models.PositiveIntegerField(default=60)
    activo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(precio_sugerido__gte=0),
                name='servicio_precio_no_negativo',
            ),
        ]

    def __str__(self):
        return self.nombre


def generar_token_publico():
    return secrets.token_urlsafe(32)


class Orden(models.Model):
    vehiculo = models.ForeignKey(
        Vehiculo, on_delete=models.PROTECT, related_name='ordenes'
    )
    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name='ordenes'
    )
    mecanico = models.ForeignKey(
        Mecanico,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ordenes',
    )
    bahia = models.ForeignKey(
        Bahia,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ordenes',
    )
    estado = models.CharField(
        max_length=30,
        choices=constantes.ESTADOS,
        default=constantes.RECIBIDO,
        db_index=True,
    )
    version = models.PositiveIntegerField(default=1)
    checklist = models.JSONField(default=dict, blank=True)
    kilometraje = models.PositiveIntegerField()
    combustible = models.CharField(
        max_length=20,
        choices=constantes.COMBUSTIBLES,
        default=constantes.COMBUSTIBLE_VACIO,
    )
    danios_visibles = models.TextField(blank=True)
    objetos_dejados = models.TextField(blank=True)
    motivo_kilometraje = models.TextField(blank=True)
    diagnostico = models.TextField(blank=True)
    notas_internas = models.TextField(blank=True)
    notas_cliente = models.TextField(blank=True)
    fecha_prometida = models.DateTimeField(null=True, blank=True)
    proximo_mantenimiento_fecha = models.DateField(null=True, blank=True)
    proximo_mantenimiento_km = models.PositiveIntegerField(null=True, blank=True)
    presupuesto_enviado_en = models.DateTimeField(null=True, blank=True)
    presupuesto_vence_en = models.DateTimeField(null=True, blank=True)
    costo_revision = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00')
    )
    revision_informada = models.BooleanField(default=False)
    token_publico = models.CharField(
        max_length=64,
        unique=True,
        default=generar_token_publico,
        editable=False,
    )
    enlace_expira_en = models.DateTimeField(null=True, blank=True)
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)
    recoge_nombre = models.CharField(max_length=120, blank=True)
    recoge_dni = models.CharField(max_length=8, blank=True)
    fecha_ingreso = models.DateTimeField(default=timezone.now)
    fecha_entrega = models.DateTimeField(null=True, blank=True)
    clave_idempotencia = models.CharField(
        max_length=64, unique=True, null=True, blank=True
    )

    class Meta:
        ordering = ['-id']
        constraints = [
            models.UniqueConstraint(
                fields=['vehiculo'],
                condition=~Q(estado__in=constantes.ESTADOS_CERRADOS),
                name='una_orden_abierta_por_vehiculo',
            ),
            models.UniqueConstraint(
                fields=['bahia'],
                condition=Q(estado__in=constantes.ESTADOS_EN_BAHIA),
                name='una_orden_en_bahia_a_la_vez',
            ),
            models.CheckConstraint(
                condition=Q(costo_revision__gte=0),
                name='orden_costo_revision_no_negativo',
            ),
        ]

    def __str__(self):
        return f'Orden {self.pk}'


class OrdenRepuesto(models.Model):
    orden = models.ForeignKey(
        Orden, on_delete=models.CASCADE, related_name='repuestos'
    )
    repuesto = models.ForeignKey(
        Repuesto,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='lineas_orden',
    )
    descripcion = models.CharField(max_length=200)
    cantidad = models.PositiveIntegerField(default=1)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    descuento = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00')
    )
    aporta_cliente = models.BooleanField(default=False)
    decision = models.CharField(
        max_length=12,
        choices=constantes.DECISIONES,
        default=constantes.DECISION_PENDIENTE,
    )
    stock_descontado = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(cantidad__gte=1),
                name='orden_repuesto_cantidad_minima',
            ),
            models.CheckConstraint(
                condition=Q(precio__gte=0),
                name='orden_repuesto_precio_no_negativo',
            ),
            models.CheckConstraint(
                condition=Q(descuento__gte=0),
                name='orden_repuesto_descuento_no_negativo',
            ),
        ]

    def __str__(self):
        return self.descripcion


class ManoObra(models.Model):
    orden = models.ForeignKey(
        Orden, on_delete=models.CASCADE, related_name='mano_obra'
    )
    servicio = models.ForeignKey(
        ServicioCatalogo,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='lineas_orden',
    )
    descripcion = models.CharField(max_length=200)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    decision = models.CharField(
        max_length=12,
        choices=constantes.DECISIONES,
        default=constantes.DECISION_PENDIENTE,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(precio__gte=0),
                name='mano_obra_precio_no_negativo',
            ),
        ]

    def __str__(self):
        return self.descripcion


class HistorialEstado(models.Model):
    orden = models.ForeignKey(
        Orden, on_delete=models.CASCADE, related_name='historial'
    )
    estado_anterior = models.CharField(
        max_length=30, choices=constantes.ESTADOS, blank=True
    )
    estado_nuevo = models.CharField(max_length=30, choices=constantes.ESTADOS)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    actor = models.CharField(
        max_length=10,
        choices=constantes.ACTORES,
        default=constantes.ACTOR_PERSONAL,
    )
    motivo = models.TextField(blank=True)
    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['fecha', 'id']

    def __str__(self):
        return f'{self.orden_id}: {self.estado_nuevo}'


class MovimientoStock(models.Model):
    repuesto = models.ForeignKey(
        Repuesto, on_delete=models.PROTECT, related_name='movimientos'
    )
    orden = models.ForeignKey(
        Orden,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='movimientos_stock',
    )
    tipo = models.CharField(max_length=12, choices=constantes.TIPOS_MOVIMIENTO)
    cantidad = models.PositiveIntegerField()
    motivo = models.TextField(blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-fecha', '-id']
        constraints = [
            models.CheckConstraint(
                condition=Q(cantidad__gte=1),
                name='movimiento_stock_cantidad_minima',
            ),
        ]

    def __str__(self):
        return f'{self.tipo} {self.cantidad} {self.repuesto_id}'


class Auditoria(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    accion = models.CharField(max_length=60)
    detalle = models.TextField(blank=True)
    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-fecha', '-id']

    def __str__(self):
        return self.accion
