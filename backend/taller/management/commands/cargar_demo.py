from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from taller import constantes
from taller.models import (
    Auditoria,
    Bahia,
    Cliente,
    HistorialEstado,
    ManoObra,
    Mecanico,
    MovimientoStock,
    Orden,
    OrdenRepuesto,
    Repuesto,
    ServicioCatalogo,
    Vehiculo,
)

PERSONAL = constantes.ACTOR_PERSONAL
CLIENTE = constantes.ACTOR_CLIENTE

USUARIOS = [
    ('admin_demo', constantes.ROL_ADMIN, 'Rosa', 'Vargas'),
    ('recepcion_demo', constantes.ROL_RECEPCION, 'Diana', 'Salazar'),
    ('mecanico_demo', constantes.ROL_MECANICO, 'Carlos', 'Ramos'),
]

MECANICOS = ['Carlos Ramos', 'Ana Torres', 'Luis Pérez']

BAHIAS = ['Bahía 1', 'Bahía 2', 'Bahía 3']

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

SERVICIOS = [
    ('Cambio de aceite', '40.00', 30),
    ('Cambio de pastillas', '60.00', 60),
    ('Alineamiento y balanceo', '80.00', 60),
    ('Diagnóstico electrónico', '50.00', 45),
]

CHECKLIST = {
    'luces': True,
    'llanta_de_repuesto': True,
    'gata': True,
    'radio': True,
    'documentos': False,
}

ORDENES = [
    {
        'placa': 'DEMO01',
        'cliente': ('Lucía Mendoza', '900000101'),
        'vehiculo': ('Toyota', 'Corolla', 2016),
        'kilometraje': 85200,
        'combustible': constantes.COMBUSTIBLE_MEDIO,
        'hace_horas': 120,
        'mecanico': 'Carlos Ramos',
        'bahia': 'Bahía 1',
        'diagnostico': 'Mantenimiento preventivo de los 85 000 km.',
        'notas_cliente': 'Se cambió el aceite y el filtro.',
        'repuestos': [('FIL-001', 1), ('ACE-001', 1)],
        'mano_obra': ['Cambio de aceite'],
        'decision': constantes.DECISION_APROBADO,
        'descontado': True,
        'pasos': [
            (constantes.RECIBIDO, 0, PERSONAL),
            (constantes.DIAGNOSTICO, 1, PERSONAL),
            (constantes.PRESUPUESTADO, 3, PERSONAL),
            (constantes.APROBADO, 9, CLIENTE),
            (constantes.EN_REPARACION, 10, PERSONAL),
            (constantes.CONTROL_CALIDAD, 14, PERSONAL),
            (constantes.LISTO, 15, PERSONAL),
            (constantes.ENTREGADO, 20, PERSONAL),
        ],
        'entrega': ('Lucía Mendoza', '40000101'),
    },
    {
        'placa': 'DEMO02',
        'cliente': ('Jorge Huamán', '900000102'),
        'vehiculo': ('Hyundai', 'Accent', 2018),
        'kilometraje': 64300,
        'combustible': constantes.COMBUSTIBLE_TRES_CUARTOS,
        'hace_horas': 72,
        'mecanico': 'Ana Torres',
        'bahia': 'Bahía 2',
        'diagnostico': 'Pastillas de freno delanteras gastadas.',
        'notas_cliente': 'Tu auto está listo para recoger.',
        'repuestos': [('PAS-001', 1)],
        'mano_obra': ['Cambio de pastillas'],
        'decision': constantes.DECISION_APROBADO,
        'descontado': True,
        'pasos': [
            (constantes.RECIBIDO, 0, PERSONAL),
            (constantes.DIAGNOSTICO, 2, PERSONAL),
            (constantes.PRESUPUESTADO, 4, PERSONAL),
            (constantes.ESPERANDO_REPUESTO, 20, CLIENTE),
            (constantes.APROBADO, 30, PERSONAL),
            (constantes.EN_REPARACION, 31, PERSONAL),
            (constantes.CONTROL_CALIDAD, 36, PERSONAL),
            (constantes.LISTO, 38, PERSONAL),
        ],
    },
    {
        'placa': 'DEMO03',
        'cliente': ('Patricia Rojas', '900000103'),
        'vehiculo': ('Kia', 'Rio', 2019),
        'kilometraje': 41000,
        'combustible': constantes.COMBUSTIBLE_LLENO,
        'hace_horas': 24,
        'prometida': 3,
        'mecanico': 'Luis Pérez',
        'bahia': 'Bahía 3',
        'diagnostico': 'Amortiguadores delanteros con fuga.',
        'notas_cliente': 'Estamos cambiando los amortiguadores.',
        'repuestos': [('AMO-001', 2)],
        'mano_obra': ['Alineamiento y balanceo'],
        'decision': constantes.DECISION_APROBADO,
        'descontado': True,
        'pasos': [
            (constantes.RECIBIDO, 0, PERSONAL),
            (constantes.DIAGNOSTICO, 1, PERSONAL),
            (constantes.PRESUPUESTADO, 2, PERSONAL),
            (constantes.APROBADO, 5, CLIENTE),
            (constantes.EN_REPARACION, 6, PERSONAL),
        ],
    },
    {
        'placa': 'DEMO04',
        'cliente': ('Miguel Castillo', '900000104'),
        'vehiculo': ('Nissan', 'Sentra', 2015),
        'kilometraje': 120500,
        'combustible': constantes.COMBUSTIBLE_UN_CUARTO,
        'hace_horas': 6,
        'prometida': 48,
        'mecanico': 'Carlos Ramos',
        'diagnostico': 'La batería no retiene la carga.',
        'notas_cliente': 'Revisa el presupuesto y apruébalo desde este enlace.',
        'costo_revision': '30.00',
        'revision_informada': True,
        'repuestos': [('BAT-001', 1)],
        'mano_obra': ['Diagnóstico electrónico'],
        'pasos': [
            (constantes.RECIBIDO, 0, PERSONAL),
            (constantes.DIAGNOSTICO, 1, PERSONAL),
            (constantes.PRESUPUESTADO, 2, PERSONAL),
        ],
    },
    {
        'placa': 'DEMO05',
        'cliente': ('Sofía Quispe', '900000105'),
        'vehiculo': ('Chevrolet', 'Sail', 2017),
        'kilometraje': 98000,
        'combustible': constantes.COMBUSTIBLE_MEDIO,
        'hace_horas': 48,
        'prometida': -2,
        'mecanico': 'Ana Torres',
        'diagnostico': 'Correa de distribución con desgaste.',
        'notas_cliente': 'Esperamos la llegada de la correa.',
        'repuestos': [('COR-001', 1), ('FIL-002', 1)],
        'decision': constantes.DECISION_APROBADO,
        'pasos': [
            (constantes.RECIBIDO, 0, PERSONAL),
            (constantes.DIAGNOSTICO, 1, PERSONAL),
            (constantes.PRESUPUESTADO, 3, PERSONAL),
            (constantes.ESPERANDO_REPUESTO, 10, CLIENTE),
        ],
    },
    {
        'placa': 'DEMO06',
        'cliente': ('Raúl Ccori', '900000106'),
        'vehiculo': ('Suzuki', 'Swift', 2020),
        'kilometraje': 30500,
        'combustible': constantes.COMBUSTIBLE_LLENO,
        'hace_horas': 0.5,
        'danios': 'Rayón en la puerta trasera derecha.',
        'objetos': 'Paraguas en el asiento trasero.',
        'pasos': [(constantes.RECIBIDO, 0, PERSONAL)],
    },
]


class Command(BaseCommand):
    help = 'Borra los datos del taller y carga datos de demostración.'

    def add_arguments(self, parser):
        parser.add_argument('--clave', default='demo-taller-2026')

    def handle(self, *args, **opciones):
        if not settings.DEBUG:
            raise CommandError(
                'Este comando borra los datos del taller y solo se ejecuta con DEBUG activo.'
            )
        with transaction.atomic():
            self.limpiar()
            usuarios = self.crear_usuarios(opciones['clave'])
            mecanicos = self.crear_mecanicos(usuarios['mecanico_demo'])
            bahias = {nombre: Bahia.objects.create(nombre=nombre) for nombre in BAHIAS}
            repuestos = {
                codigo: Repuesto.objects.create(
                    codigo=codigo,
                    nombre=nombre,
                    precio=Decimal(precio),
                    stock=stock,
                    stock_minimo=minimo,
                )
                for codigo, nombre, precio, stock, minimo in REPUESTOS
            }
            servicios = {
                nombre: ServicioCatalogo.objects.create(
                    nombre=nombre,
                    precio_sugerido=Decimal(precio),
                    duracion_minutos=minutos,
                )
                for nombre, precio, minutos in SERVICIOS
            }
            catalogos = {
                'usuario': usuarios['recepcion_demo'],
                'mecanicos': mecanicos,
                'bahias': bahias,
                'repuestos': repuestos,
                'servicios': servicios,
            }
            ahora = timezone.now()
            ordenes = [self.crear_orden(datos, ahora, catalogos) for datos in ORDENES]
        self.mostrar_resumen(ordenes, opciones['clave'])

    def limpiar(self):
        MovimientoStock.objects.all().delete()
        Auditoria.objects.all().delete()
        Orden.objects.all().delete()
        Vehiculo.objects.all().delete()
        Cliente.objects.all().delete()
        Mecanico.objects.all().delete()
        Bahia.objects.all().delete()
        Repuesto.objects.all().delete()
        ServicioCatalogo.objects.all().delete()
        User.objects.filter(username__in=[u[0] for u in USUARIOS]).delete()

    def crear_usuarios(self, clave):
        usuarios = {}
        for nombre, rol, primero, apellido in USUARIOS:
            usuario = User.objects.create_user(
                username=nombre,
                password=clave,
                first_name=primero,
                last_name=apellido,
            )
            usuario.groups.add(Group.objects.get(name=rol))
            usuarios[nombre] = usuario
        return usuarios

    def crear_mecanicos(self, usuario_mecanico):
        mecanicos = {}
        for posicion, nombre in enumerate(MECANICOS):
            mecanicos[nombre] = Mecanico.objects.create(
                nombre=nombre,
                usuario=usuario_mecanico if posicion == 0 else None,
            )
        return mecanicos

    def crear_orden(self, datos, ahora, catalogos):
        ingreso = ahora - timedelta(hours=datos['hace_horas'])
        momentos = {}
        for estado, horas, _ in datos['pasos']:
            momentos.setdefault(estado, ingreso + timedelta(hours=horas))
        nombre, telefono = datos['cliente']
        cliente = Cliente.objects.create(nombre=nombre, telefono=telefono)
        marca, modelo, anio = datos['vehiculo']
        vehiculo = Vehiculo.objects.create(
            placa=datos['placa'],
            marca=marca,
            modelo=modelo,
            anio=anio,
            propietario=cliente,
        )
        enviado = momentos.get(constantes.PRESUPUESTADO)
        entregado = momentos.get(constantes.ENTREGADO)
        recoge_nombre, recoge_dni = datos.get('entrega', ('', ''))
        prometida = datos.get('prometida')
        orden = Orden.objects.create(
            vehiculo=vehiculo,
            cliente=cliente,
            mecanico=catalogos['mecanicos'].get(datos.get('mecanico')),
            bahia=catalogos['bahias'].get(datos.get('bahia')),
            estado=datos['pasos'][-1][0],
            version=len(datos['pasos']),
            checklist=dict(CHECKLIST),
            kilometraje=datos['kilometraje'],
            combustible=datos['combustible'],
            danios_visibles=datos.get('danios', ''),
            objetos_dejados=datos.get('objetos', ''),
            diagnostico=datos.get('diagnostico', ''),
            notas_cliente=datos.get('notas_cliente', ''),
            fecha_prometida=(
                ahora + timedelta(hours=prometida) if prometida is not None else None
            ),
            presupuesto_enviado_en=enviado,
            presupuesto_vence_en=(
                enviado + timedelta(days=constantes.VIGENCIA_PRESUPUESTO_DIAS)
                if enviado
                else None
            ),
            costo_revision=Decimal(datos.get('costo_revision', '0.00')),
            revision_informada=datos.get('revision_informada', False),
            recoge_nombre=recoge_nombre,
            recoge_dni=recoge_dni,
            fecha_ingreso=ingreso,
            fecha_entrega=entregado,
            enlace_expira_en=(
                entregado + timedelta(days=constantes.VIGENCIA_ENLACE_DIAS)
                if entregado
                else None
            ),
        )
        anterior = ''
        for estado, horas, actor in datos['pasos']:
            HistorialEstado.objects.create(
                orden=orden,
                estado_anterior=anterior,
                estado_nuevo=estado,
                usuario=catalogos['usuario'] if actor == PERSONAL else None,
                actor=actor,
                fecha=ingreso + timedelta(hours=horas),
            )
            anterior = estado
        decision = datos.get('decision', constantes.DECISION_PENDIENTE)
        descontado = datos.get('descontado', False)
        reserva = momentos.get(constantes.APROBADO, ingreso)
        for codigo, cantidad in datos.get('repuestos', []):
            repuesto = catalogos['repuestos'][codigo]
            OrdenRepuesto.objects.create(
                orden=orden,
                repuesto=repuesto,
                descripcion=repuesto.nombre,
                cantidad=cantidad,
                precio=repuesto.precio,
                decision=decision,
                stock_descontado=descontado,
            )
            if descontado:
                MovimientoStock.objects.create(
                    repuesto=repuesto,
                    orden=orden,
                    tipo=constantes.MOVIMIENTO_SALIDA,
                    cantidad=cantidad,
                    motivo='Reserva para la orden',
                    fecha=reserva,
                )
        for nombre_servicio in datos.get('mano_obra', []):
            servicio = catalogos['servicios'][nombre_servicio]
            ManoObra.objects.create(
                orden=orden,
                servicio=servicio,
                descripcion=servicio.nombre,
                precio=servicio.precio_sugerido,
                decision=decision,
            )
        return orden

    def mostrar_resumen(self, ordenes, clave):
        self.stdout.write(self.style.SUCCESS('Datos de demostración cargados.'))
        nombres = ', '.join(usuario[0] for usuario in USUARIOS)
        self.stdout.write(f'Usuarios: {nombres}. Clave: {clave}')
        digitos = constantes.DIGITOS_CODIGO_CELULAR
        for orden in ordenes:
            codigo = orden.cliente.telefono[-digitos:]
            self.stdout.write(
                f'Orden {orden.pk}  {orden.vehiculo.placa}  {orden.estado}  '
                f'codigo {codigo}  /seguimiento/{orden.token_publico}'
            )
