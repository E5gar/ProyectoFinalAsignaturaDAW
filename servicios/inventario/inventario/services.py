from django.db import IntegrityError, transaction
from django.db.models import F

from . import constantes
from .excepciones import DatosInvalidos, NoEncontrado, SinPermiso
from .models import MovimientoStock, Repuesto


def obtener_rol(usuario):
    return getattr(usuario, 'rol', None)


def _usuario_id(usuario):
    return getattr(usuario, 'id', None)


def es_parametro_verdadero(valor):
    return str(valor or '').strip().lower() in ('1', 'true', 'si')


def _exigir_admin_inactivos(usuario, incluir_inactivos):
    if incluir_inactivos and obtener_rol(usuario) != constantes.ROL_ADMIN:
        raise SinPermiso('Solo el administrador puede ver registros inactivos.')


def listar_repuestos(usuario, incluir_inactivos=False):
    _exigir_admin_inactivos(usuario, incluir_inactivos)
    consulta = Repuesto.objects.all() if incluir_inactivos else Repuesto.objects.filter(activo=True)
    return consulta.order_by('nombre')


def obtener_repuesto(repuesto_id, usuario):
    consulta = Repuesto.objects.all()
    if obtener_rol(usuario) != constantes.ROL_ADMIN:
        consulta = consulta.filter(activo=True)
    repuesto = consulta.filter(pk=repuesto_id).first()
    if repuesto is None:
        raise NoEncontrado(f'No existe el repuesto {repuesto_id}.')
    return repuesto


def crear_repuesto(datos, usuario):
    codigo = datos['codigo']
    if Repuesto.objects.filter(codigo__iexact=codigo).exists():
        mensaje = 'Ya existe un repuesto con ese código.'
        raise DatosInvalidos(mensaje, {'campos': {'codigo': [mensaje]}})
    try:
        with transaction.atomic():
            repuesto = Repuesto.objects.create(
                codigo=codigo,
                nombre=datos['nombre'],
                precio=datos['precio'],
                stock=datos['stock'],
                stock_minimo=datos['stock_minimo'],
                activo=datos['activo'],
            )
            if repuesto.stock > 0:
                MovimientoStock.objects.create(
                    repuesto=repuesto,
                    orden_id=None,
                    tipo=constantes.MOVIMIENTO_INGRESO,
                    cantidad=repuesto.stock,
                    motivo='Stock inicial',
                    usuario_id=_usuario_id(usuario),
                )
    except IntegrityError:
        mensaje = 'Ya existe un repuesto con ese código.'
        raise DatosInvalidos(mensaje, {'campos': {'codigo': [mensaje]}})
    return repuesto


def actualizar_repuesto(repuesto_id, datos):
    try:
        with transaction.atomic():
            repuesto = Repuesto.objects.select_for_update().filter(pk=repuesto_id).first()
            if repuesto is None:
                raise NoEncontrado(f'No existe el repuesto {repuesto_id}.')
            if 'codigo' in datos:
                codigo = datos['codigo']
                if Repuesto.objects.filter(codigo__iexact=codigo).exclude(pk=repuesto.pk).exists():
                    mensaje = 'Ya existe un repuesto con ese código.'
                    raise DatosInvalidos(mensaje, {'campos': {'codigo': [mensaje]}})
                repuesto.codigo = codigo
            for campo in ('nombre', 'precio', 'stock_minimo', 'activo'):
                if campo in datos:
                    setattr(repuesto, campo, datos[campo])
            repuesto.save()
    except IntegrityError:
        mensaje = 'Ya existe un repuesto con ese código.'
        raise DatosInvalidos(mensaje, {'campos': {'codigo': [mensaje]}})
    return repuesto


def desactivar_repuesto(repuesto_id):
    return actualizar_repuesto(repuesto_id, {'activo': False})


def registrar_ingreso_stock(repuesto_id, cantidad, motivo, usuario):
    with transaction.atomic():
        repuesto = Repuesto.objects.select_for_update().filter(pk=repuesto_id).first()
        if repuesto is None:
            raise NoEncontrado(f'No existe el repuesto {repuesto_id}.')
        if not repuesto.activo:
            raise DatosInvalidos('No se puede ingresar stock a un repuesto inactivo.')
        repuesto.stock += cantidad
        repuesto.save(update_fields=['stock'])
        MovimientoStock.objects.create(
            repuesto=repuesto,
            orden_id=None,
            tipo=constantes.MOVIMIENTO_INGRESO,
            cantidad=cantidad,
            motivo=motivo.strip() or 'Ingreso de stock',
            usuario_id=_usuario_id(usuario),
        )
    return repuesto


def listar_para_servicios(codigo=None):
    consulta = Repuesto.objects.all().order_by('id')
    if codigo:
        consulta = consulta.filter(codigo=codigo)
    return consulta


def obtener_para_servicios(repuesto_id):
    repuesto = Repuesto.objects.filter(pk=repuesto_id).first()
    if repuesto is None:
        raise NoEncontrado(f'No existe el repuesto {repuesto_id}.')
    return repuesto


def _agrupar(lineas):
    pedidos = {}
    for linea in lineas:
        repuesto_id = linea['repuesto_id']
        pedidos[repuesto_id] = pedidos.get(repuesto_id, 0) + linea['cantidad']
    return pedidos


def _bloquear(pedidos):
    return {
        repuesto.pk: repuesto
        for repuesto in Repuesto.objects.select_for_update()
        .filter(pk__in=list(pedidos))
        .order_by('pk')
    }


def reservar_stock(orden_id, lineas, usuario_id):
    pedidos = _agrupar(lineas)
    with transaction.atomic():
        bloqueados = _bloquear(pedidos)
        faltantes = []
        for repuesto_id, cantidad in pedidos.items():
            repuesto = bloqueados.get(repuesto_id)
            if repuesto is None:
                raise DatosInvalidos(f'No existe el repuesto {repuesto_id}.')
            if repuesto.stock < cantidad:
                faltantes.append(
                    {
                        'repuesto_id': repuesto_id,
                        'nombre': repuesto.nombre,
                        'necesario': cantidad,
                        'disponible': repuesto.stock,
                    }
                )
        if faltantes:
            return {'reservado': False, 'faltantes': faltantes}
        for repuesto_id, cantidad in pedidos.items():
            repuesto = bloqueados[repuesto_id]
            repuesto.stock -= cantidad
            repuesto.save(update_fields=['stock'])
        for linea in lineas:
            MovimientoStock.objects.create(
                repuesto_id=linea['repuesto_id'],
                orden_id=orden_id,
                tipo=constantes.MOVIMIENTO_SALIDA,
                cantidad=linea['cantidad'],
                motivo='Reserva para la orden',
                usuario_id=usuario_id,
            )
    return {'reservado': True, 'faltantes': []}


def devolver_stock(orden_id, lineas, motivo, usuario_id):
    pedidos = _agrupar(lineas)
    with transaction.atomic():
        bloqueados = _bloquear(pedidos)
        for repuesto_id, cantidad in pedidos.items():
            repuesto = bloqueados.get(repuesto_id)
            if repuesto is None:
                raise DatosInvalidos(f'No existe el repuesto {repuesto_id}.')
            repuesto.stock += cantidad
            repuesto.save(update_fields=['stock'])
        for linea in lineas:
            MovimientoStock.objects.create(
                repuesto_id=linea['repuesto_id'],
                orden_id=orden_id,
                tipo=constantes.MOVIMIENTO_DEVOLUCION,
                cantidad=linea['cantidad'],
                motivo=motivo.strip() or 'Devolución de stock',
                usuario_id=usuario_id,
            )
    return {'devuelto': True}


def registrar_merma(orden_id, repuesto_id, cantidad, motivo, usuario_id):
    with transaction.atomic():
        repuesto = Repuesto.objects.select_for_update().filter(pk=repuesto_id).first()
        if repuesto is None:
            raise NoEncontrado(f'No existe el repuesto {repuesto_id}.')
        MovimientoStock.objects.create(
            repuesto=repuesto,
            orden_id=orden_id,
            tipo=constantes.MOVIMIENTO_MERMA,
            cantidad=cantidad,
            motivo=motivo.strip(),
            usuario_id=usuario_id,
        )
        descontado = repuesto.stock >= cantidad
        if descontado:
            repuesto.stock -= cantidad
            repuesto.save(update_fields=['stock'])
    return {'stock_descontado': descontado}


def repuestos_con_stock_bajo():
    return [
        {
            'id': repuesto.pk,
            'codigo': repuesto.codigo,
            'nombre': repuesto.nombre,
            'stock': repuesto.stock,
            'stock_minimo': repuesto.stock_minimo,
        }
        for repuesto in Repuesto.objects.filter(
            activo=True, stock__lte=F('stock_minimo')
        ).order_by('stock', 'nombre')
    ]
