from unittest import mock

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from taller import constantes, services
from taller.excepciones import KilometrajeMenor, NoEncontrado, OrdenAbierta
from taller.models import Cliente, Orden, Vehiculo


def datos_orden(**cambios):
    datos = {
        'placa': 'ABC-123',
        'cliente': {
            'nombre': 'Marta Rojas',
            'telefono': '987654321',
            'documento': '',
        },
        'vehiculo': {'marca': 'Toyota', 'modelo': 'Yaris', 'anio': 2015},
        'checklist': {'luces': True, 'llanta_repuesto': False},
        'kilometraje': 50000,
        'combustible': 'medio',
        'danios_visibles': '',
        'objetos_dejados': '',
        'motivo_kilometraje': '',
        'fecha_prometida': None,
        'clave_idempotencia': '',
    }
    datos.update(cambios)
    return datos


class NormalizarPlacaTest(SimpleTestCase):
    def test_quita_espacios_y_guiones_y_pasa_a_mayusculas(self):
        for escrita in ('abc123', 'ABC-123', 'ABC 123', ' abc - 123 '):
            with self.subTest(placa=escrita):
                self.assertEqual(services.normalizar_placa(escrita), 'ABC123')

    def test_texto_vacio_devuelve_vacio(self):
        self.assertEqual(services.normalizar_placa(None), '')
        self.assertEqual(services.normalizar_placa(' - '), '')


class CrearOrdenTest(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user('recepcion', password='clave-123')

    def crear(self, **cambios):
        return services.crear_orden(datos_orden(**cambios), self.usuario)

    def cerrar(self, orden, estado=constantes.ENTREGADO):
        Orden.objects.filter(pk=orden.pk).update(estado=estado)

    def test_crea_cliente_vehiculo_orden_e_historial(self):
        orden, creada = self.crear()
        self.assertTrue(creada)
        self.assertEqual(orden.estado, constantes.RECIBIDO)
        self.assertEqual(orden.version, 1)
        self.assertEqual(orden.vehiculo.placa, 'ABC123')
        self.assertEqual(orden.cliente.nombre, 'Marta Rojas')
        self.assertEqual(orden.vehiculo.propietario, orden.cliente)
        self.assertEqual(orden.kilometraje, 50000)
        self.assertEqual(orden.combustible, 'medio')
        self.assertEqual(
            orden.checklist, {'luces': True, 'llanta_repuesto': False}
        )
        historial = list(orden.historial.all())
        self.assertEqual(len(historial), 1)
        self.assertEqual(historial[0].estado_anterior, '')
        self.assertEqual(historial[0].estado_nuevo, constantes.RECIBIDO)
        self.assertEqual(historial[0].usuario, self.usuario)
        self.assertEqual(historial[0].actor, constantes.ACTOR_PERSONAL)

    def test_placas_escritas_distinto_son_el_mismo_vehiculo(self):
        primera, _ = self.crear(placa='abc123')
        self.cerrar(primera)
        segunda, _ = self.crear(placa='ABC 123')
        self.assertEqual(Vehiculo.objects.count(), 1)
        self.assertEqual(segunda.vehiculo_id, primera.vehiculo_id)

    def test_no_admite_una_segunda_orden_abierta(self):
        primera, _ = self.crear()
        for escrita in ('ABC123', 'abc-123', 'ABC 123'):
            with self.subTest(placa=escrita):
                with self.assertRaises(OrdenAbierta) as contexto:
                    self.crear(placa=escrita)
                self.assertEqual(
                    contexto.exception.detalle, {'orden_id': primera.pk}
                )
                self.assertIn(str(primera.pk), contexto.exception.mensaje)
        self.assertEqual(Orden.objects.count(), 1)

    def test_admite_nueva_orden_si_la_anterior_esta_cerrada(self):
        for estado in constantes.ESTADOS_CERRADOS:
            with self.subTest(estado=estado):
                orden, _ = self.crear()
                self.cerrar(orden, estado)
                nueva, creada = self.crear()
                self.assertTrue(creada)
                self.cerrar(nueva)

    def test_la_misma_clave_devuelve_la_orden_existente(self):
        primera, creada = self.crear(clave_idempotencia='clave-1')
        repetida, creada_otra_vez = self.crear(clave_idempotencia='clave-1')
        self.assertTrue(creada)
        self.assertFalse(creada_otra_vez)
        self.assertEqual(repetida.pk, primera.pk)
        self.assertEqual(Orden.objects.count(), 1)

    def test_clave_vacia_no_se_guarda(self):
        primera, _ = self.crear(clave_idempotencia='')
        self.cerrar(primera)
        segunda, _ = self.crear(clave_idempotencia='')
        self.assertIsNone(primera.clave_idempotencia)
        self.assertIsNone(segunda.clave_idempotencia)

    def test_kilometraje_menor_exige_motivo(self):
        primera, _ = self.crear(kilometraje=50000)
        self.cerrar(primera)
        with self.assertRaises(KilometrajeMenor) as contexto:
            self.crear(kilometraje=40000)
        self.assertEqual(
            contexto.exception.detalle, {'ultimo_kilometraje': 50000}
        )
        self.assertEqual(Orden.objects.count(), 1)
        orden, _ = self.crear(
            kilometraje=40000, motivo_kilometraje='Cambio de tablero'
        )
        self.assertEqual(orden.motivo_kilometraje, 'Cambio de tablero')

    def test_el_motivo_se_ignora_si_el_kilometraje_no_es_menor(self):
        primera, _ = self.crear(kilometraje=50000)
        self.cerrar(primera)
        orden, _ = self.crear(
            kilometraje=50000, motivo_kilometraje='Sin necesidad'
        )
        self.assertEqual(orden.motivo_kilometraje, '')

    def test_las_ordenes_anuladas_no_cuentan_para_el_kilometraje(self):
        primera, _ = self.crear(kilometraje=30000)
        self.cerrar(primera)
        segunda, _ = self.crear(kilometraje=90000)
        self.cerrar(segunda, constantes.ANULADA)
        nueva, creada = self.crear(kilometraje=31000)
        self.assertTrue(creada)
        self.assertEqual(nueva.motivo_kilometraje, '')

    def test_cambio_de_dueno_actualiza_el_vehiculo_y_guarda_el_dueno_en_la_orden(self):
        primera, _ = self.crear()
        self.cerrar(primera)
        nuevo = {'nombre': 'Luis Paz', 'telefono': '912345678', 'documento': ''}
        segunda, _ = self.crear(cliente=nuevo)
        vehiculo = Vehiculo.objects.get(placa='ABC123')
        self.assertEqual(vehiculo.propietario, segunda.cliente)
        self.assertEqual(segunda.cliente.nombre, 'Luis Paz')
        self.assertEqual(
            Orden.objects.get(pk=primera.pk).cliente.nombre, 'Marta Rojas'
        )

    def test_reutiliza_el_cliente_con_el_mismo_nombre_y_telefono(self):
        primera, _ = self.crear()
        self.cerrar(primera)
        self.crear(
            cliente={
                'nombre': 'marta rojas',
                'telefono': '987654321',
                'documento': '',
            }
        )
        self.assertEqual(Cliente.objects.count(), 1)

    def test_reutiliza_el_cliente_por_documento_y_actualiza_el_telefono(self):
        primera, _ = self.crear(
            cliente={
                'nombre': 'Marta Rojas',
                'telefono': '987654321',
                'documento': '12345678',
            }
        )
        self.cerrar(primera)
        segunda, _ = self.crear(
            cliente={
                'nombre': 'Marta Rojas',
                'telefono': '900111222',
                'documento': '12345678',
            }
        )
        self.assertEqual(Cliente.objects.count(), 1)
        self.assertEqual(segunda.cliente.telefono, '900111222')

    def test_un_error_no_deja_cambios_a_medias(self):
        primera, _ = self.crear(kilometraje=50000)
        self.cerrar(primera)
        nuevo = {'nombre': 'Luis Paz', 'telefono': '912345678', 'documento': ''}
        with self.assertRaises(KilometrajeMenor):
            self.crear(cliente=nuevo, kilometraje=100)
        self.assertFalse(Cliente.objects.filter(nombre='Luis Paz').exists())
        self.assertEqual(
            Vehiculo.objects.get(placa='ABC123').propietario.nombre,
            'Marta Rojas',
        )

    def test_un_choque_de_base_de_datos_se_traduce_a_orden_abierta(self):
        primera, _ = self.crear()
        with mock.patch.object(
            services, 'obtener_orden_abierta', side_effect=[None, primera]
        ):
            with self.assertRaises(OrdenAbierta) as contexto:
                self.crear()
        self.assertEqual(contexto.exception.detalle, {'orden_id': primera.pk})


class ConsultasTest(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user('recepcion', password='clave-123')

    def test_buscar_vehiculo_normaliza_la_placa(self):
        orden, _ = services.crear_orden(datos_orden(), self.usuario)
        self.assertEqual(
            services.buscar_vehiculo('abc-123').pk, orden.vehiculo_id
        )

    def test_buscar_vehiculo_inexistente(self):
        with self.assertRaises(NoEncontrado) as contexto:
            services.buscar_vehiculo('zzz-999')
        self.assertIn('ZZZ999', contexto.exception.mensaje)

    def test_obtener_orden_inexistente(self):
        with self.assertRaises(NoEncontrado):
            services.obtener_orden(999999)
