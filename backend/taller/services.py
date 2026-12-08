import re
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.authtoken.models import Token

from . import constantes
from .excepciones import (
    Conflicto,
    DatosInvalidos,
    KilometrajeMenor,
    NoAutenticado,
    NoEncontrado,
    OrdenAbierta,
    SinPermiso,
)
from .models import Cliente, HistorialEstado, Orden, Vehiculo

CENTAVOS = Decimal('0.01')
SEMAFORO_VERDE = 'verde'
SEMAFORO_AMARILLO = 'amarillo'
SEMAFORO_ROJO = 'rojo'


def obtener_rol(usuario):
    nombres = set(usuario.groups.values_list('name', flat=True))
    for rol in constantes.ROLES:
        if rol in nombres:
            return rol
    if usuario.is_superuser:
        return constantes.ROL_ADMIN
    return None


def iniciar_sesion(usuario, clave):
    cuenta = authenticate(username=usuario, password=clave)
    if cuenta is None:
        raise NoAutenticado('Usuario o contraseña incorrectos.')
    rol = obtener_rol(cuenta)
    if rol is None:
        raise SinPermiso('Tu usuario no tiene un rol asignado en el taller.')
    token, _ = Token.objects.get_or_create(user=cuenta)
    return {
        'token': token.key,
        'rol': rol,
        'usuario': cuenta.get_username(),
        'nombre': cuenta.get_full_name() or cuenta.get_username(),
    }


def normalizar_placa(placa):
    return re.sub(r'[\s-]+', '', placa or '').upper()


def buscar_vehiculo(placa):
    normalizada = normalizar_placa(placa)
    vehiculo = (
        Vehiculo.objects.select_related('propietario')
        .filter(placa=normalizada)
        .first()
    )
    if vehiculo is None:
        raise NoEncontrado(
            f'No hay un vehículo registrado con la placa {normalizada}.'
        )
    return vehiculo


def obtener_orden_abierta(vehiculo):
    return (
        Orden.objects.filter(vehiculo=vehiculo)
        .exclude(estado__in=constantes.ESTADOS_CERRADOS)
        .first()
    )


def obtener_ultima_visita(vehiculo):
    return (
        Orden.objects.filter(vehiculo=vehiculo)
        .exclude(estado=constantes.ANULADA)
        .order_by('-fecha_ingreso', '-id')
        .first()
    )


def obtener_orden(orden_id):
    try:
        return (
            Orden.objects.select_related(
                'vehiculo', 'cliente', 'mecanico', 'bahia'
            )
            .prefetch_related('repuestos', 'mano_obra', 'historial')
            .get(pk=orden_id)
        )
    except Orden.DoesNotExist:
        raise NoEncontrado(f'No existe la orden {orden_id}.')


def listar_ordenes(estado=None, buscar=None):
    consulta = Orden.objects.select_related(
        'vehiculo', 'cliente', 'mecanico', 'bahia'
    )
    if estado:
        estados = [e.strip().upper() for e in estado.split(',') if e.strip()]
        validos = dict(constantes.ESTADOS)
        invalidos = [e for e in estados if e not in validos]
        if invalidos:
            raise DatosInvalidos(f'Estado no válido: {", ".join(invalidos)}.')
        consulta = consulta.filter(estado__in=estados)
    texto = (buscar or '').strip()
    if texto:
        filtro = Q(cliente__nombre__icontains=texto)
        placa = normalizar_placa(texto)
        if placa:
            filtro |= Q(vehiculo__placa__icontains=placa)
        if texto.isdigit() and len(texto) <= 9:
            filtro |= Q(pk=int(texto))
        consulta = consulta.filter(filtro)
    return consulta


def _obtener_o_crear_cliente(datos):
    nombre = datos['nombre'].strip()
    telefono = datos['telefono'].strip()
    documento = datos.get('documento', '').strip()
    cliente = None
    if documento:
        cliente = Cliente.objects.filter(documento=documento).first()
    if cliente is None:
        cliente = Cliente.objects.filter(
            nombre__iexact=nombre, telefono=telefono
        ).first()
    if cliente is None:
        return Cliente.objects.create(
            nombre=nombre, telefono=telefono, documento=documento
        )
    cliente.nombre = nombre
    cliente.telefono = telefono
    cliente.documento = documento or cliente.documento
    cliente.save()
    return cliente


def _preparar_vehiculo(placa, datos, cliente):
    vehiculo = Vehiculo.objects.select_for_update().filter(placa=placa).first()
    if vehiculo is None:
        return Vehiculo.objects.create(
            placa=placa,
            marca=datos['marca'],
            modelo=datos['modelo'],
            anio=datos.get('anio'),
            propietario=cliente,
        )
    vehiculo.marca = datos['marca']
    vehiculo.modelo = datos['modelo']
    if datos.get('anio') is not None:
        vehiculo.anio = datos['anio']
    vehiculo.propietario = cliente
    vehiculo.save()
    return vehiculo


def _error_orden_abierta(orden, placa):
    return OrdenAbierta(
        f'El vehículo con placa {placa} ya tiene abierta la orden {orden.pk}.',
        {'orden_id': orden.pk},
    )


def _registrar_orden(placa, datos, clave, usuario):
    cliente = _obtener_o_crear_cliente(datos['cliente'])
    vehiculo = _preparar_vehiculo(placa, datos['vehiculo'], cliente)
    abierta = obtener_orden_abierta(vehiculo)
    if abierta is not None:
        raise _error_orden_abierta(abierta, placa)
    kilometraje = datos['kilometraje']
    motivo = datos.get('motivo_kilometraje', '').strip()
    ultima = obtener_ultima_visita(vehiculo)
    if ultima is not None and kilometraje < ultima.kilometraje:
        if not motivo:
            raise KilometrajeMenor(
                f'El kilometraje ({kilometraje}) es menor al de la última '
                f'visita ({ultima.kilometraje}). Indica el motivo.',
                {'ultimo_kilometraje': ultima.kilometraje},
            )
    else:
        motivo = ''
    orden = Orden.objects.create(
        vehiculo=vehiculo,
        cliente=cliente,
        kilometraje=kilometraje,
        combustible=datos.get('combustible', constantes.COMBUSTIBLE_VACIO),
        checklist=datos.get('checklist', {}),
        danios_visibles=datos.get('danios_visibles', ''),
        objetos_dejados=datos.get('objetos_dejados', ''),
        motivo_kilometraje=motivo,
        fecha_prometida=datos.get('fecha_prometida'),
        clave_idempotencia=clave,
    )
    HistorialEstado.objects.create(
        orden=orden,
        estado_anterior='',
        estado_nuevo=constantes.RECIBIDO,
        usuario=usuario,
        actor=constantes.ACTOR_PERSONAL,
    )
    return orden


def _resolver_choque(placa, clave):
    if clave:
        existente = Orden.objects.filter(clave_idempotencia=clave).first()
        if existente is not None:
            return existente, False
    vehiculo = Vehiculo.objects.filter(placa=placa).first()
    abierta = obtener_orden_abierta(vehiculo) if vehiculo else None
    if abierta is not None:
        raise _error_orden_abierta(abierta, placa)
    raise Conflicto(
        'No se pudo crear la orden por una operación simultánea. '
        'Inténtalo de nuevo.'
    )


def crear_orden(datos, usuario):
    clave = datos.get('clave_idempotencia') or None
    if clave:
        existente = Orden.objects.filter(clave_idempotencia=clave).first()
        if existente is not None:
            return existente, False
    placa = normalizar_placa(datos['placa'])
    try:
        with transaction.atomic():
            orden = _registrar_orden(placa, datos, clave, usuario)
    except IntegrityError:
        return _resolver_choque(placa, clave)
    return orden, True


def _redondear(valor):
    return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def _importe_repuesto(linea):
    if linea.aporta_cliente:
        return Decimal('0.00')
    return linea.precio * linea.cantidad - linea.descuento


def _desglosar(total):
    total = _redondear(total)
    factor = 1 + constantes.IGV_PORCENTAJE / 100
    if constantes.PRECIOS_INCLUYEN_IGV:
        base = _redondear(total / factor)
        igv = total - base
        return base, igv, total
    base = total
    igv = _redondear(base * constantes.IGV_PORCENTAJE / 100)
    return base, igv, base + igv


def calcular_totales(orden):
    repuestos = list(orden.repuestos.all())
    trabajos = list(orden.mano_obra.all())
    lineas = repuestos + trabajos
    rechazado = constantes.DECISION_RECHAZADO
    todo_rechazado = bool(lineas) and all(
        linea.decision == rechazado for linea in lineas
    )
    if todo_rechazado and orden.revision_informada:
        base, igv, total = _desglosar(orden.costo_revision)
        return {
            'base': str(base),
            'igv': str(igv),
            'total': str(total),
            'costo_revision': str(_redondear(orden.costo_revision)),
        }
    subtotal = sum(
        (_importe_repuesto(r) for r in repuestos if r.decision != rechazado),
        Decimal('0.00'),
    ) + sum(
        (t.precio for t in trabajos if t.decision != rechazado),
        Decimal('0.00'),
    )
    base, igv, total = _desglosar(subtotal)
    return {'base': str(base), 'igv': str(igv), 'total': str(total)}


def calcular_semaforo(orden, ahora=None):
    if orden.fecha_prometida is None:
        return None
    if orden.estado == constantes.LISTO:
        return None
    if orden.estado in constantes.ESTADOS_CERRADOS:
        return None
    ahora = ahora or timezone.now()
    if ahora > orden.fecha_prometida:
        return SEMAFORO_ROJO
    margen = timedelta(hours=constantes.ALERTA_ATRASO_HORAS)
    if orden.fecha_prometida - ahora < margen:
        return SEMAFORO_AMARILLO
    return SEMAFORO_VERDE
