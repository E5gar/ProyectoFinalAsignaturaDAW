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
