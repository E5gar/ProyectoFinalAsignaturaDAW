from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from taller import constantes, services
from taller.models import Cliente, ManoObra, Orden, OrdenRepuesto, Vehiculo


class TotalesTest(TestCase):
    def setUp(self):
        cliente = Cliente.objects.create(
            nombre='Marta Rojas', telefono='987654321'
        )
        vehiculo = Vehiculo.objects.create(
            placa='ABC123', marca='Toyota', modelo='Yaris', propietario=cliente
        )
        self.orden = Orden.objects.create(
            vehiculo=vehiculo, cliente=cliente, kilometraje=1000
        )

    def repuesto(
        self,
        precio,
        cantidad=1,
        descuento='0.00',
        decision=constantes.DECISION_APROBADO,
        aporta_cliente=False,
    ):
        return OrdenRepuesto.objects.create(
            orden=self.orden,
            descripcion='Filtro',
            cantidad=cantidad,
            precio=Decimal(precio),
            descuento=Decimal(descuento),
            decision=decision,
            aporta_cliente=aporta_cliente,
        )

    def trabajo(self, precio, decision=constantes.DECISION_APROBADO):
        return ManoObra.objects.create(
            orden=self.orden,
            descripcion='Cambio',
            precio=Decimal(precio),
            decision=decision,
        )

    def totales(self):
        return services.calcular_totales(Orden.objects.get(pk=self.orden.pk))

    def test_sin_items_todo_es_cero(self):
        self.assertEqual(
            self.totales(), {'base': '0.00', 'igv': '0.00', 'total': '0.00'}
        )

    def test_ejemplo_comprobado_de_80_soles(self):
        self.repuesto('80.00')
        self.assertEqual(
            self.totales(), {'base': '67.80', 'igv': '12.20', 'total': '80.00'}
        )

    def test_suma_repuestos_con_descuento_y_mano_de_obra(self):
        self.repuesto('25.00', cantidad=2, descuento='5.00')
        self.trabajo('35.00')
        self.assertEqual(
            self.totales(), {'base': '67.80', 'igv': '12.20', 'total': '80.00'}
        )

    def test_los_items_pendientes_cuentan(self):
        self.repuesto('80.00', decision=constantes.DECISION_PENDIENTE)
        self.assertEqual(self.totales()['total'], '80.00')

    def test_los_items_rechazados_no_cuentan(self):
        self.repuesto('50.00')
        self.trabajo('30.00', decision=constantes.DECISION_RECHAZADO)
        self.assertEqual(
            self.totales(), {'base': '42.37', 'igv': '7.63', 'total': '50.00'}
        )

    def test_el_repuesto_del_cliente_vale_cero(self):
        self.repuesto('120.00', aporta_cliente=True)
        self.trabajo('30.00')
        self.assertEqual(self.totales()['total'], '30.00')

    def test_rechazo_total_con_revision_informada_cobra_solo_la_revision(self):
        self.repuesto('80.00', decision=constantes.DECISION_RECHAZADO)
        self.trabajo('30.00', decision=constantes.DECISION_RECHAZADO)
        Orden.objects.filter(pk=self.orden.pk).update(
            costo_revision=Decimal('20.00'), revision_informada=True
        )
        self.assertEqual(
            self.totales(),
            {
                'base': '16.95',
                'igv': '3.05',
                'total': '20.00',
                'costo_revision': '20.00',
            },
        )

    def test_rechazo_total_sin_aviso_no_cobra_nada(self):
        self.repuesto('80.00', decision=constantes.DECISION_RECHAZADO)
        Orden.objects.filter(pk=self.orden.pk).update(
            costo_revision=Decimal('20.00'), revision_informada=False
        )
        self.assertEqual(
            self.totales(), {'base': '0.00', 'igv': '0.00', 'total': '0.00'}
        )

    def test_precios_sin_igv_suman_el_impuesto(self):
        self.repuesto('100.00')
        with mock.patch.object(constantes, 'PRECIOS_INCLUYEN_IGV', False):
            totales = self.totales()
        self.assertEqual(
            totales, {'base': '100.00', 'igv': '18.00', 'total': '118.00'}
        )


class SemaforoTest(TestCase):
    def setUp(self):
        self.ahora = timezone.now()

    def semaforo(self, estado=constantes.EN_REPARACION, horas=None):
        fecha = None
        if horas is not None:
            fecha = self.ahora + timedelta(hours=horas)
        orden = Orden(estado=estado, fecha_prometida=fecha)
        return services.calcular_semaforo(orden, self.ahora)

    def test_sin_fecha_prometida_no_hay_semaforo(self):
        self.assertIsNone(self.semaforo())

    def test_verde_si_falta_mas_de_un_dia(self):
        self.assertEqual(self.semaforo(horas=48), 'verde')

    def test_exactamente_24_horas_sigue_en_verde(self):
        self.assertEqual(self.semaforo(horas=24), 'verde')

    def test_amarillo_si_faltan_menos_de_24_horas(self):
        self.assertEqual(self.semaforo(horas=23), 'amarillo')

    def test_rojo_si_ya_paso_la_fecha(self):
        self.assertEqual(self.semaforo(horas=-1), 'rojo')

    def test_listo_no_tiene_semaforo_aunque_este_vencido(self):
        self.assertIsNone(self.semaforo(estado=constantes.LISTO, horas=-5))

    def test_las_ordenes_cerradas_no_tienen_semaforo(self):
        for estado in constantes.ESTADOS_CERRADOS:
            with self.subTest(estado=estado):
                self.assertIsNone(self.semaforo(estado=estado, horas=-5))
