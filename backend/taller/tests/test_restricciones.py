from django.db import IntegrityError, transaction
from django.test import TestCase

from taller import constantes
from taller.models import Bahia, Cliente, Orden, Vehiculo


class RestriccionesDeOrdenTest(TestCase):
    def setUp(self):
        self.cliente = Cliente.objects.create(
            nombre='Cliente Uno', telefono='900000001'
        )
        self.vehiculo = self.crear_vehiculo('ABC123')
        self.otro_vehiculo = self.crear_vehiculo('XYZ987')
        self.bahia = Bahia.objects.create(nombre='Bahia 1')

    def crear_vehiculo(self, placa):
        return Vehiculo.objects.create(
            placa=placa,
            marca='Toyota',
            modelo='Yaris',
            propietario=self.cliente,
        )

    def crear_orden(self, vehiculo, estado=constantes.RECIBIDO, bahia=None):
        return Orden.objects.create(
            vehiculo=vehiculo,
            cliente=self.cliente,
            estado=estado,
            bahia=bahia,
            kilometraje=1000,
        )

    def test_vehiculo_no_admite_dos_ordenes_abiertas(self):
        self.crear_orden(self.vehiculo)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.crear_orden(self.vehiculo)

    def test_vehiculo_admite_nueva_orden_si_la_anterior_esta_cerrada(self):
        self.crear_orden(self.vehiculo, estado=constantes.ENTREGADO)
        self.crear_orden(self.vehiculo)
        self.assertEqual(Orden.objects.filter(vehiculo=self.vehiculo).count(), 2)

    def test_bahia_no_admite_dos_autos_en_reparacion(self):
        self.crear_orden(
            self.vehiculo, estado=constantes.EN_REPARACION, bahia=self.bahia
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.crear_orden(
                    self.otro_vehiculo,
                    estado=constantes.CONTROL_CALIDAD,
                    bahia=self.bahia,
                )

    def test_bahia_admite_otro_auto_si_el_primero_no_esta_en_reparacion(self):
        self.crear_orden(self.vehiculo, estado=constantes.APROBADO, bahia=self.bahia)
        self.crear_orden(
            self.otro_vehiculo, estado=constantes.EN_REPARACION, bahia=self.bahia
        )
        self.assertEqual(Orden.objects.filter(bahia=self.bahia).count(), 2)
