from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from taller import constantes, services
from taller.models import Bahia, Mecanico, Orden, Repuesto, ServicioCatalogo

USUARIOS_DEMO = ('admin_demo', 'recepcion_demo', 'mecanico_demo')


def cargar():
    salida = StringIO()
    call_command('cargar_demo', stdout=salida)
    return salida.getvalue()


@override_settings(DEBUG=True)
class CargarDemoTest(TestCase):
    def test_carga_catalogos_y_un_usuario_por_rol(self):
        cargar()
        self.assertEqual(Mecanico.objects.count(), 3)
        self.assertEqual(Bahia.objects.count(), 3)
        self.assertEqual(Repuesto.objects.count(), 10)
        self.assertEqual(Repuesto.objects.filter(stock=0).count(), 1)
        self.assertTrue(ServicioCatalogo.objects.exists())
        roles = {
            services.obtener_rol(User.objects.get(username=nombre))
            for nombre in USUARIOS_DEMO
        }
        self.assertEqual(roles, set(constantes.ROLES))
        mecanico = Mecanico.objects.get(usuario__username='mecanico_demo')
        self.assertEqual(mecanico.nombre, 'Carlos Ramos')

    def test_carga_seis_ordenes_en_estados_distintos_y_coherentes(self):
        cargar()
        estados = list(Orden.objects.values_list('estado', flat=True))
        self.assertEqual(len(estados), 6)
        self.assertEqual(len(set(estados)), 6)
        for orden in Orden.objects.all():
            historial = list(orden.historial.all())
            self.assertEqual(historial[-1].estado_nuevo, orden.estado)
            self.assertEqual(orden.version, len(historial))

    def test_se_puede_ejecutar_dos_veces_sin_duplicar(self):
        cargar()
        cargar()
        self.assertEqual(Orden.objects.count(), 6)
        self.assertEqual(Repuesto.objects.count(), 10)
        self.assertEqual(User.objects.filter(username__in=USUARIOS_DEMO).count(), 3)

    def test_no_borra_otros_usuarios(self):
        User.objects.create_superuser(username='edgar', password='clave-segura-123')
        cargar()
        self.assertTrue(User.objects.filter(username='edgar').exists())

    def test_los_indicadores_tienen_datos_y_una_bahia_sin_datos(self):
        cargar()
        filas = {fila['nombre']: fila for fila in services.calcular_indicadores()['bahias']}
        self.assertEqual(filas['Bahía 1']['ordenes_terminadas'], 1)
        self.assertEqual(filas['Bahía 1']['promedio_total_horas'], 15.0)
        self.assertEqual(filas['Bahía 1']['promedio_detenido_horas'], 6.0)
        self.assertEqual(filas['Bahía 1']['promedio_efectivo_horas'], 9.0)
        self.assertEqual(filas['Bahía 2']['promedio_detenido_horas'], 26.0)
        self.assertEqual(filas['Bahía 3']['ordenes_terminadas'], 0)
        self.assertIsNone(filas['Bahía 3']['promedio_total_horas'])

    def test_la_orden_presupuestada_se_aprueba_con_su_codigo(self):
        cargar()
        orden = Orden.objects.get(estado=constantes.PRESUPUESTADO)
        self.assertTrue(services.puede_decidir(orden))
        decisiones = [
            {'tipo': 'repuesto', 'id': linea.pk, 'aprobado': True}
            for linea in orden.repuestos.all()
        ] + [
            {'tipo': 'mano_obra', 'id': trabajo.pk, 'aprobado': True}
            for trabajo in orden.mano_obra.all()
        ]
        services.decidir_presupuesto(
            orden.token_publico, orden.cliente.telefono[-4:], decisiones
        )
        self.assertEqual(Orden.objects.get(pk=orden.pk).estado, constantes.APROBADO)

    def test_la_orden_que_espera_repuesto_no_tiene_stock_descontado(self):
        cargar()
        orden = Orden.objects.get(estado=constantes.ESPERANDO_REPUESTO)
        self.assertFalse(orden.repuestos.filter(stock_descontado=True).exists())

    def test_el_resumen_muestra_codigos_y_enlaces(self):
        salida = cargar()
        self.assertIn('DEMO04', salida)
        self.assertIn('codigo 0104', salida)
        self.assertIn('/seguimiento/', salida)


class CargarDemoSinDebugTest(TestCase):
    def test_sin_debug_no_se_ejecuta(self):
        with self.assertRaises(CommandError):
            cargar()
        self.assertFalse(Orden.objects.exists())
