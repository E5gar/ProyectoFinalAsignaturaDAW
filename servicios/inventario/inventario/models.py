from django.db import models
from django.db.models import Q
from django.utils import timezone

from . import constantes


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


class MovimientoStock(models.Model):
    repuesto = models.ForeignKey(
        Repuesto, on_delete=models.PROTECT, related_name='movimientos'
    )
    orden_id = models.PositiveIntegerField(null=True, blank=True)
    tipo = models.CharField(max_length=12, choices=constantes.TIPOS_MOVIMIENTO)
    cantidad = models.PositiveIntegerField()
    motivo = models.TextField(blank=True)
    usuario_id = models.PositiveIntegerField(null=True, blank=True)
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
