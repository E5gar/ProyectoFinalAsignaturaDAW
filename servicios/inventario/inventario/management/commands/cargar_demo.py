from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from inventario.models import MovimientoStock, Repuesto

REPUESTOS = [
    ('FIL-001', 'Filtro de aceite', '35.00', 20, 5),
    ('FIL-002', 'Filtro de aire', '45.00', 15, 5),
    ('ACE-001', 'Aceite 10W-40 por galón', '120.00', 12, 4),
    ('PAS-001', 'Pastillas de freno delanteras', '150.00', 8, 3),
    ('DIS-001', 'Disco de freno', '220.00', 4, 2),
    ('BUJ-001', 'Bujía', '25.00', 30, 10),
    ('BAT-001', 'Batería 12 V', '450.00', 3, 2),
    ('REF-001', 'Refrigerante por galón', '60.00', 10, 3),
    ('COR-001', 'Correa de distribución', '280.00', 0, 2),
    ('AMO-001', 'Amortiguador delantero', '320.00', 6, 2),
]


class Command(BaseCommand):
    help = 'Borra los repuestos y carga repuestos de demostración.'

    def handle(self, *args, **opciones):
        if not settings.DEBUG:
            raise CommandError('Este comando borra datos y solo se ejecuta con DEBUG activo.')
        with transaction.atomic():
            MovimientoStock.objects.all().delete()
            Repuesto.objects.all().delete()
            for codigo, nombre, precio, stock, minimo in REPUESTOS:
                Repuesto.objects.create(
                    codigo=codigo,
                    nombre=nombre,
                    precio=Decimal(precio),
                    stock=stock,
                    stock_minimo=minimo,
                )
        self.stdout.write(self.style.SUCCESS('Repuestos de demostración cargados.'))
