from datetime import timedelta

from django.utils import timezone

from taller import constantes
from taller.models import Bahia, HistorialEstado, Orden
from taller.tests.test_ordenes_api import PruebaApi

RUTA = '/api/indicadores/'

CAMPOS_FILA = {
    'id',
    'nombre',
    'ordenes_terminadas',
    'promedio_total_horas',
    'promedio_detenido_horas',
    'promedio_efectivo_horas',
}

RECORRIDO_BASICO = [
    (constantes.RECIBIDO, 0),
    (constantes.DIAGNOSTICO, 1),
    (constantes.PRESUPUESTADO, 3),
    (constantes.APROBADO, 9),
    (constantes.EN_REPARACION, 10),
    (constantes.LISTO, 15),
]


class IndicadoresApiTest(PruebaApi):
    def setUp(self):
        super().setUp()
        self.bahia_uno = Bahia.objects.create(nombre='Bahia 1')
        self.bahia_dos = Bahia.objects.create(nombre='Bahia 2')
        Bahia.objects.create(nombre='Bahia 9', activo=False)
        self.placas = iter(['AAA111', 'BBB222', 'CCC333', 'DDD444'])

    def terminada(self, bahia, pasos, hace_horas=48):
        orden_id = self.crear(placa=next(self.placas)).data['id']
        ingreso = timezone.now() - timedelta(hours=hace_horas)
        HistorialEstado.objects.filter(orden_id=orden_id).delete()
        anterior = ''
        for estado, horas in pasos:
            HistorialEstado.objects.create(
                orden_id=orden_id,
                estado_anterior=anterior,
                estado_nuevo=estado,
                fecha=ingreso + timedelta(hours=horas),
            )
            anterior = estado
        Orden.objects.filter(pk=orden_id).update(
            fecha_ingreso=ingreso, bahia=bahia, estado=pasos[-1][0]
        )
        return orden_id

    def consultar(self, **parametros):
        respuesta = self.client.get(RUTA, parametros)
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.data

    def fila(self, datos, nombre):
        return next(f for f in datos['bahias'] if f['nombre'] == nombre)

    def test_sin_ordenes_terminadas_los_promedios_quedan_vacios(self):
        datos = self.consultar()
        self.assertEqual(set(datos), {'desde', 'hasta', 'resumen', 'bahias'})
        self.assertIsNone(datos['desde'])
        self.assertEqual([f['nombre'] for f in datos['bahias']], ['Bahia 1', 'Bahia 2'])
        for fila in datos['bahias'] + [datos['resumen'] | {'id': 0, 'nombre': ''}]:
            self.assertEqual(set(fila), CAMPOS_FILA)
            self.assertEqual(fila['ordenes_terminadas'], 0)
            self.assertIsNone(fila['promedio_total_horas'])
            self.assertIsNone(fila['promedio_detenido_horas'])
            self.assertIsNone(fila['promedio_efectivo_horas'])

    def test_una_orden_terminada_separa_el_tiempo_detenido(self):
        self.terminada(self.bahia_uno, RECORRIDO_BASICO)
        datos = self.consultar()
        fila = self.fila(datos, 'Bahia 1')
        self.assertEqual(fila['ordenes_terminadas'], 1)
        self.assertEqual(fila['promedio_total_horas'], 15.0)
        self.assertEqual(fila['promedio_detenido_horas'], 6.0)
        self.assertEqual(fila['promedio_efectivo_horas'], 9.0)
        self.assertEqual(self.fila(datos, 'Bahia 2')['ordenes_terminadas'], 0)

    def test_esperar_repuesto_tambien_cuenta_como_detenido(self):
        self.terminada(
            self.bahia_uno,
            [
                (constantes.RECIBIDO, 0),
                (constantes.DIAGNOSTICO, 2),
                (constantes.PRESUPUESTADO, 4),
                (constantes.ESPERANDO_REPUESTO, 20),
                (constantes.APROBADO, 30),
                (constantes.EN_REPARACION, 31),
                (constantes.CONTROL_CALIDAD, 36),
                (constantes.LISTO, 38),
            ],
        )
        fila = self.fila(self.consultar(), 'Bahia 1')
        self.assertEqual(fila['promedio_total_horas'], 38.0)
        self.assertEqual(fila['promedio_detenido_horas'], 26.0)
        self.assertEqual(fila['promedio_efectivo_horas'], 12.0)

    def test_se_mide_hasta_el_primer_listo(self):
        self.terminada(
            self.bahia_uno,
            RECORRIDO_BASICO
            + [
                (constantes.EN_REPARACION, 16),
                (constantes.LISTO, 20),
                (constantes.ENTREGADO, 22),
            ],
        )
        fila = self.fila(self.consultar(), 'Bahia 1')
        self.assertEqual(fila['ordenes_terminadas'], 1)
        self.assertEqual(fila['promedio_total_horas'], 15.0)

    def test_promedia_varias_ordenes(self):
        self.terminada(
            self.bahia_uno,
            [(constantes.RECIBIDO, 0), (constantes.DIAGNOSTICO, 1), (constantes.LISTO, 10)],
        )
        self.terminada(
            self.bahia_uno,
            [(constantes.RECIBIDO, 0), (constantes.DIAGNOSTICO, 1), (constantes.LISTO, 20)],
        )
        fila = self.fila(self.consultar(), 'Bahia 1')
        self.assertEqual(fila['ordenes_terminadas'], 2)
        self.assertEqual(fila['promedio_total_horas'], 15.0)
        self.assertEqual(fila['promedio_detenido_horas'], 0.0)
        self.assertEqual(fila['promedio_efectivo_horas'], 15.0)

    def test_una_orden_sin_listo_no_cuenta(self):
        self.terminada(
            self.bahia_uno,
            [
                (constantes.RECIBIDO, 0),
                (constantes.DIAGNOSTICO, 1),
                (constantes.PRESUPUESTADO, 2),
            ],
        )
        self.assertEqual(self.fila(self.consultar(), 'Bahia 1')['ordenes_terminadas'], 0)

    def test_el_resumen_junta_todas_las_bahias(self):
        self.terminada(self.bahia_uno, RECORRIDO_BASICO)
        self.terminada(self.bahia_dos, [(constantes.RECIBIDO, 0), (constantes.LISTO, 25)])
        resumen = self.consultar()['resumen']
        self.assertEqual(resumen['ordenes_terminadas'], 2)
        self.assertEqual(resumen['promedio_total_horas'], 20.0)
        self.assertEqual(resumen['promedio_detenido_horas'], 3.0)

    def test_filtra_por_la_fecha_del_primer_listo(self):
        pasos_viejos = [(constantes.RECIBIDO, 0), (constantes.LISTO, 5)]
        pasos_nuevos = [(constantes.RECIBIDO, 0), (constantes.LISTO, 1)]
        self.terminada(self.bahia_uno, pasos_viejos, hace_horas=240)
        self.terminada(self.bahia_uno, pasos_nuevos, hace_horas=3)
        hoy = timezone.localdate()
        recientes = self.consultar(desde=(hoy - timedelta(days=3)).isoformat())
        self.assertEqual(recientes['desde'], (hoy - timedelta(days=3)).isoformat())
        self.assertEqual(self.fila(recientes, 'Bahia 1')['promedio_total_horas'], 1.0)
        antiguas = self.consultar(hasta=(hoy - timedelta(days=5)).isoformat())
        self.assertEqual(self.fila(antiguas, 'Bahia 1')['promedio_total_horas'], 5.0)

    def test_fecha_inicial_posterior_a_la_final(self):
        respuesta = self.client.get(RUTA, {'desde': '2026-12-10', 'hasta': '2026-12-01'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.data['codigo'], 'DATOS_INVALIDOS')
        self.assertEqual(
            respuesta.data['mensaje'],
            'La fecha inicial no puede ser posterior a la final.',
        )

    def test_fecha_con_formato_invalido(self):
        respuesta = self.client.get(RUTA, {'desde': '2026-13-40'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('desde', respuesta.data['detalle']['campos'])

    def test_los_parametros_vacios_se_ignoran(self):
        respuesta = self.client.get(RUTA, {'desde': '', 'hasta': ''})
        self.assertEqual(respuesta.status_code, 200)
        self.assertIsNone(respuesta.data['desde'])

    def test_exige_sesion(self):
        self.client.credentials()
        respuesta = self.client.get(RUTA)
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.data['codigo'], 'NO_AUTENTICADO')
