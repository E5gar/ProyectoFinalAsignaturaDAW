from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from taller import constantes
from taller.models import Mecanico, Orden
from taller.tests.test_ordenes_api import RUTA_ORDENES, cuerpo_orden
from taller.tests.test_presupuesto_api import PruebaFlujo

CLAVE = 'clave-segura-123'


class PruebaRoles(PruebaFlujo):
    def setUp(self):
        super().setUp()
        self.recepcion = self.cliente_con_rol('recep_rol', constantes.ROL_RECEPCION)[1]
        usuario_mecanico, self.mecanico_cliente = self.cliente_con_rol(
            'mec_uno', constantes.ROL_MECANICO
        )
        Mecanico.objects.filter(pk=self.mecanico.pk).update(usuario=usuario_mecanico)
        usuario_otro, self.otro_mecanico_cliente = self.cliente_con_rol(
            'mec_dos', constantes.ROL_MECANICO
        )
        self.otro_mecanico = Mecanico.objects.create(
            nombre='Otro Mecanico', usuario=usuario_otro
        )
        self.sin_rol = self.cliente_con_rol('sin_rol', None)[1]

    def cliente_con_rol(self, nombre, rol):
        usuario = User.objects.create_user(nombre, password=CLAVE)
        if rol:
            usuario.groups.add(Group.objects.get(name=rol))
        token = Token.objects.create(user=usuario)
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        return usuario, cliente

    def orden_de(self, mecanico, placa):
        orden_id = self.nueva_orden(placa)
        respuesta = self.parchar(orden_id, mecanico_id=mecanico.pk)
        self.assertEqual(respuesta.status_code, 200)
        return orden_id

    def propia(self, placa='aaa-111'):
        return self.orden_de(self.mecanico, placa)

    def ajena(self, placa='bbb-222'):
        return self.orden_de(self.otro_mecanico, placa)

    def patch_con(self, cliente, orden_id, **campos):
        version = self.detalle(orden_id)['version']
        return cliente.patch(
            self.ruta(orden_id), {'version': version, **campos}, format='json'
        )

    def estado_con(self, cliente, orden_id, estado):
        version = self.detalle(orden_id)['version']
        return cliente.post(
            self.ruta(orden_id, 'estado/'),
            {'estado': estado, 'version': version},
            format='json',
        )

    def afirmar_sin_permiso(self, respuesta):
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.data['codigo'], 'SIN_PERMISO')


class VisibilidadTest(PruebaRoles):
    def ids(self, cliente, **parametros):
        respuesta = cliente.get(RUTA_ORDENES, parametros)
        self.assertEqual(respuesta.status_code, 200)
        return [orden['id'] for orden in respuesta.data]

    def test_admin_y_recepcion_ven_todas_las_ordenes(self):
        propia = self.propia()
        ajena = self.ajena()
        sin_asignar = self.nueva_orden('ccc-333')
        esperado = [sin_asignar, ajena, propia]
        self.assertEqual(self.ids(self.client), esperado)
        self.assertEqual(self.ids(self.recepcion), esperado)

    def test_el_mecanico_solo_ve_las_suyas(self):
        propia = self.propia()
        ajena = self.ajena()
        self.nueva_orden('ccc-333')
        self.assertEqual(self.ids(self.mecanico_cliente), [propia])
        self.assertEqual(self.ids(self.otro_mecanico_cliente), [ajena])

    def test_la_busqueda_del_mecanico_tambien_se_limita(self):
        propia = self.propia()
        self.ajena()
        self.assertEqual(self.ids(self.mecanico_cliente, buscar='aaa'), [propia])
        self.assertEqual(self.ids(self.mecanico_cliente, buscar='bbb'), [])

    def test_el_mecanico_solo_abre_el_detalle_de_las_suyas(self):
        propia = self.propia()
        ajena = self.ajena()
        self.assertEqual(self.mecanico_cliente.get(self.ruta(propia)).status_code, 200)
        self.afirmar_sin_permiso(self.mecanico_cliente.get(self.ruta(ajena)))

    def test_un_usuario_sin_rol_no_entra_a_nada(self):
        for ruta in (RUTA_ORDENES, '/api/repuestos/', '/api/bahias/'):
            with self.subTest(ruta=ruta):
                self.afirmar_sin_permiso(self.sin_rol.get(ruta))


class CreacionYCierreTest(PruebaRoles):
    def test_la_recepcion_crea_y_el_mecanico_no(self):
        creada = self.recepcion.post(RUTA_ORDENES, cuerpo_orden(), format='json')
        self.assertEqual(creada.status_code, 201)
        rechazada = self.mecanico_cliente.post(
            RUTA_ORDENES, cuerpo_orden(placa='zzz-999'), format='json'
        )
        self.afirmar_sin_permiso(rechazada)
        self.assertEqual(Orden.objects.count(), 1)

    def test_anular_es_de_admin_y_recepcion(self):
        propia = self.propia()
        self.afirmar_sin_permiso(
            self.mecanico_cliente.post(
                self.ruta(propia, 'anular/'), {'motivo': 'Prueba'}, format='json'
            )
        )
        respuesta = self.recepcion.post(
            self.ruta(propia, 'anular/'), {'motivo': 'Cliente desistio'}, format='json'
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estado'], 'ANULADA')

    def test_entregar_es_de_admin_y_recepcion(self):
        propia = self.propia()
        self.afirmar_sin_permiso(
            self.mecanico_cliente.post(
                self.ruta(propia, 'entregar/'),
                {'nombre': 'Pedro Quispe', 'dni': '12345678'},
                format='json',
            )
        )

    def test_reservar_es_de_admin_y_recepcion(self):
        propia = self.propia()
        self.afirmar_sin_permiso(
            self.mecanico_cliente.post(self.ruta(propia, 'reservar/'), {}, format='json')
        )
        respuesta = self.recepcion.post(self.ruta(propia, 'reservar/'), {}, format='json')
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.data['codigo'], 'TRANSICION_INVALIDA')


class EdicionPorCamposTest(PruebaRoles):
    def test_la_recepcion_edita_asignaciones_fecha_y_revision(self):
        orden_id = self.nueva_orden()
        fecha = (timezone.now() + timedelta(days=2)).isoformat()
        respuesta = self.patch_con(
            self.recepcion,
            orden_id,
            mecanico_id=self.mecanico.pk,
            bahia_id=self.bahia.pk,
            fecha_prometida=fecha,
            costo_revision='20.00',
            revision_informada=True,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['costo_revision'], '20.00')

    def test_la_recepcion_no_edita_el_trabajo_del_mecanico(self):
        orden_id = self.nueva_orden()
        version = self.detalle(orden_id)['version']
        respuesta = self.patch_con(
            self.recepcion,
            orden_id,
            diagnostico='Algo',
            mecanico_id=self.mecanico.pk,
        )
        self.afirmar_sin_permiso(respuesta)
        self.assertEqual(
            respuesta.data['detalle']['campos_no_permitidos'], ['diagnostico']
        )
        detalle = self.detalle(orden_id)
        self.assertEqual(detalle['version'], version)
        self.assertEqual(detalle['diagnostico'], '')
        self.assertIsNone(detalle['mecanico'])

    def test_el_mecanico_edita_su_trabajo_en_sus_ordenes(self):
        propia = self.propia()
        respuesta = self.patch_con(
            self.mecanico_cliente,
            propia,
            diagnostico='Falla en la bomba',
            notas_internas='Revisar el alternador',
            proximo_mantenimiento_km=55000,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['diagnostico'], 'Falla en la bomba')
        self.assertEqual(respuesta.data['proximo_mantenimiento_km'], 55000)

    def test_el_mecanico_no_cambia_asignaciones(self):
        propia = self.propia()
        respuesta = self.patch_con(
            self.mecanico_cliente, propia, mecanico_id=self.otro_mecanico.pk
        )
        self.afirmar_sin_permiso(respuesta)
        self.assertEqual(self.detalle(propia)['mecanico']['id'], self.mecanico.pk)

    def test_el_mecanico_no_edita_ordenes_ajenas(self):
        ajena = self.ajena()
        respuesta = self.patch_con(self.mecanico_cliente, ajena, diagnostico='Intruso')
        self.afirmar_sin_permiso(respuesta)
        self.assertEqual(self.detalle(ajena)['diagnostico'], '')


class TallerPorRolTest(PruebaRoles):
    def test_flujo_entre_el_mecanico_y_la_recepcion(self):
        propia = self.propia()
        diagnostico = self.estado_con(self.mecanico_cliente, propia, 'DIAGNOSTICO')
        self.assertEqual(diagnostico.status_code, 200)
        self.afirmar_sin_permiso(self.estado_con(self.recepcion, propia, 'EN_REPARACION'))
        agregado = self.mecanico_cliente.post(
            self.ruta(propia, 'repuestos/'),
            {'repuesto_id': self.filtro.pk},
            format='json',
        )
        self.assertEqual(agregado.status_code, 201)
        self.afirmar_sin_permiso(
            self.recepcion.post(
                self.ruta(propia, 'repuestos/'),
                {'repuesto_id': self.filtro.pk},
                format='json',
            )
        )
        trabajo = self.mecanico_cliente.post(
            self.ruta(propia, 'mano-obra/'),
            {'servicio_id': self.servicio.pk},
            format='json',
        )
        self.assertEqual(trabajo.status_code, 201)
        item = agregado.data['repuestos'][0]['id']
        self.afirmar_sin_permiso(
            self.recepcion.delete(self.ruta(propia, f'repuestos/{item}/'))
        )
        self.afirmar_sin_permiso(
            self.mecanico_cliente.post(
                self.ruta(propia, 'presupuesto/enviar/'), {}, format='json'
            )
        )
        enviado = self.recepcion.post(
            self.ruta(propia, 'presupuesto/enviar/'), {}, format='json'
        )
        self.assertEqual(enviado.status_code, 200)
        self.assertEqual(enviado.data['estado'], 'PRESUPUESTADO')

    def test_el_mecanico_no_toca_ordenes_ajenas(self):
        ajena = self.ajena()
        self.afirmar_sin_permiso(self.estado_con(self.mecanico_cliente, ajena, 'DIAGNOSTICO'))
        self.afirmar_sin_permiso(
            self.mecanico_cliente.post(
                self.ruta(ajena, 'repuestos/'),
                {'repuesto_id': self.filtro.pk},
                format='json',
            )
        )
        self.afirmar_sin_permiso(
            self.mecanico_cliente.post(
                self.ruta(ajena, 'mano-obra/'),
                {'servicio_id': self.servicio.pk},
                format='json',
            )
        )
        self.assertEqual(self.detalle(ajena)['estado'], 'RECIBIDO')


class SoloAdminTest(PruebaRoles):
    def test_los_indicadores_son_solo_para_admin(self):
        self.assertEqual(self.client.get('/api/indicadores/').status_code, 200)
        self.afirmar_sin_permiso(self.recepcion.get('/api/indicadores/'))
        self.afirmar_sin_permiso(self.mecanico_cliente.get('/api/indicadores/'))

    def test_los_vehiculos_son_para_admin_y_recepcion(self):
        self.nueva_orden('abc-123')
        for ruta in ('/api/vehiculos/abc-123/', '/api/vehiculos/abc-123/historial/'):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.recepcion.get(ruta).status_code, 200)
                self.afirmar_sin_permiso(self.mecanico_cliente.get(ruta))

    def test_los_catalogos_se_leen_con_cualquier_rol(self):
        rutas = ('/api/repuestos/', '/api/mecanicos/', '/api/bahias/', '/api/servicios/')
        for ruta in rutas:
            for cliente in (self.client, self.recepcion, self.mecanico_cliente):
                with self.subTest(ruta=ruta):
                    self.assertEqual(cliente.get(ruta).status_code, 200)
