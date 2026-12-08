import hmac
import math
import re
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.db.models import F, Max, Q
from django.utils import timezone
from rest_framework.authtoken.models import Token

from . import constantes
from .excepciones import (
    BahiaOcupada,
    CodigoIncorrecto,
    Conflicto,
    DatosInvalidos,
    DemasiadosIntentos,
    EnlaceVencido,
    FaltaAsignacion,
    KilometrajeMenor,
    NoAutenticado,
    NoEncontrado,
    PlacaDuplicada,
    OrdenAbierta,
    OrdenCerrada,
    OrdenNoEditable,
    PresupuestoVacio,
    PresupuestoVencido,
    RepuestosSinReservar,
    SinPermiso,
    SinStock,
    TransicionInvalida,
    UsarAccion,
    VersionDesactualizada,
)
from .models import (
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


def listar_ordenes(estado=None, buscar=None, mecanico_usuario=None):
    consulta = Orden.objects.select_related(
        'vehiculo', 'cliente', 'mecanico', 'bahia'
    )
    if mecanico_usuario is not None:
        consulta = consulta.filter(mecanico__usuario=mecanico_usuario)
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


ETIQUETAS_ESTADO = dict(constantes.ESTADOS)

CAMPOS_EDITABLES = (
    'fecha_prometida',
    'diagnostico',
    'notas_internas',
    'notas_cliente',
    'proximo_mantenimiento_fecha',
    'proximo_mantenimiento_km',
    'costo_revision',
    'revision_informada',
)

CAMPOS_PRESUPUESTO = [
    'presupuesto_enviado_en',
    'presupuesto_vence_en',
    'intentos_fallidos',
    'bloqueado_hasta',
    'costo_revision',
    'revision_informada',
]


def _bloquear_orden(orden_id):
    try:
        return Orden.objects.select_for_update().get(pk=orden_id)
    except Orden.DoesNotExist:
        raise NoEncontrado(f'No existe la orden {orden_id}.')


def _comprobar_version(orden, version):
    if orden.version != version:
        raise VersionDesactualizada(
            'La orden cambió mientras la editabas. Recarga e inténtalo de nuevo.',
            {'version_actual': orden.version},
        )


def _subir_version(orden):
    orden.version += 1
    orden.save(update_fields=['version'])


def _registrar_cambio_de_estado(orden, nuevo, usuario, actor, motivo=''):
    anterior = orden.estado
    orden.estado = nuevo
    orden.version += 1
    orden.save(update_fields=['estado', 'version'])
    HistorialEstado.objects.create(
        orden=orden,
        estado_anterior=anterior,
        estado_nuevo=nuevo,
        usuario=usuario,
        actor=actor,
        motivo=motivo,
    )


def _validar_transicion(orden, nuevo):
    if nuevo in constantes.ESTADOS_CON_ACCION_PROPIA:
        raise UsarAccion()
    permitidos = constantes.TRANSICIONES.get(orden.estado, ())
    if nuevo not in permitidos:
        raise TransicionInvalida(
            f'No se puede pasar de {ETIQUETAS_ESTADO[orden.estado]} '
            f'a {ETIQUETAS_ESTADO[nuevo]}.'
        )


def _comprobar_bahia_libre(orden, bahia):
    ocupante = (
        Orden.objects.filter(bahia=bahia, estado__in=constantes.ESTADOS_EN_BAHIA)
        .exclude(pk=orden.pk)
        .first()
    )
    if ocupante is not None:
        raise BahiaOcupada(
            f'La bahía {bahia.nombre} está ocupada con la orden {ocupante.pk}.',
            {'orden_id': ocupante.pk},
        )


def _comprobar_para_reparar(orden):
    if orden.mecanico_id is None or orden.bahia_id is None:
        raise FaltaAsignacion()
    sin_reservar = orden.repuestos.filter(
        decision=constantes.DECISION_APROBADO,
        aporta_cliente=False,
        repuesto__isnull=False,
        stock_descontado=False,
    )
    if sin_reservar.exists():
        raise RepuestosSinReservar()
    _comprobar_bahia_libre(orden, orden.bahia)


def cambiar_estado(orden_id, estado, version, motivo, usuario):
    try:
        with transaction.atomic():
            orden = _bloquear_orden(orden_id)
            _comprobar_version(orden, version)
            _validar_transicion(orden, estado)
            if estado == constantes.EN_REPARACION:
                _comprobar_para_reparar(orden)
            _registrar_cambio_de_estado(
                orden, estado, usuario, constantes.ACTOR_PERSONAL, motivo
            )
    except IntegrityError:
        raise BahiaOcupada()
    return orden


def _mecanico_activo(mecanico_id):
    if mecanico_id is None:
        return None
    mecanico = Mecanico.objects.filter(pk=mecanico_id, activo=True).first()
    if mecanico is None:
        raise DatosInvalidos('El mecánico indicado no existe o está inactivo.')
    return mecanico


def _bahia_activa(bahia_id):
    if bahia_id is None:
        return None
    bahia = Bahia.objects.filter(pk=bahia_id, activo=True).first()
    if bahia is None:
        raise DatosInvalidos('La bahía indicada no existe o está inactiva.')
    return bahia


def actualizar_orden(orden_id, datos, usuario=None):
    try:
        with transaction.atomic():
            orden = _bloquear_orden(orden_id)
            _comprobar_version(orden, datos['version'])
            if orden.estado in constantes.ESTADOS_CERRADOS:
                raise OrdenCerrada()
            anterior_mecanico = orden.mecanico
            reasignado = False
            if 'mecanico_id' in datos:
                orden.mecanico = _mecanico_activo(datos['mecanico_id'])
                reasignado = (
                    anterior_mecanico is not None
                    and orden.mecanico_id != anterior_mecanico.pk
                )
            if 'bahia_id' in datos:
                orden.bahia = _bahia_activa(datos['bahia_id'])
                if (
                    orden.bahia is not None
                    and orden.estado in constantes.ESTADOS_EN_BAHIA
                ):
                    _comprobar_bahia_libre(orden, orden.bahia)
            for campo in CAMPOS_EDITABLES:
                if campo in datos:
                    setattr(orden, campo, datos[campo])
            if orden.estado in constantes.ESTADOS_EN_BAHIA and (
                orden.mecanico_id is None or orden.bahia_id is None
            ):
                raise FaltaAsignacion(
                    'No se puede quitar el mecánico ni la bahía '
                    'mientras la orden está en reparación.'
                )
            orden.version += 1
            orden.save()
            if reasignado:
                nuevo_nombre = orden.mecanico.nombre if orden.mecanico else 'Sin asignar'
                HistorialEstado.objects.create(
                    orden=orden,
                    estado_anterior=orden.estado,
                    estado_nuevo=orden.estado,
                    usuario=usuario,
                    actor=constantes.ACTOR_PERSONAL,
                    motivo=(
                        f'Reasignación de mecánico: '
                        f'{anterior_mecanico.nombre} a {nuevo_nombre}'
                    ),
                )
    except IntegrityError:
        raise BahiaOcupada()
    return orden


def _orden_editable(orden_id):
    orden = _bloquear_orden(orden_id)
    if orden.estado != constantes.DIAGNOSTICO:
        raise OrdenNoEditable(
            'Los ítems solo se editan mientras la orden está en Diagnóstico.'
        )
    return orden


def _buscar_repuesto(repuesto_id):
    if repuesto_id is None:
        raise DatosInvalidos(
            'Elige un repuesto del catálogo o indica que lo aporta el cliente.'
        )
    repuesto = Repuesto.objects.filter(pk=repuesto_id, activo=True).first()
    if repuesto is None:
        raise DatosInvalidos('El repuesto indicado no existe o está inactivo.')
    return repuesto


def agregar_repuesto(orden_id, datos):
    cantidad = datos['cantidad']
    descuento = datos['descuento']
    descripcion = (datos.get('descripcion') or '').strip()
    with transaction.atomic():
        orden = _orden_editable(orden_id)
        if datos['aporta_cliente']:
            if not descripcion:
                raise DatosInvalidos('Describe el repuesto que trae el cliente.')
            if descuento > 0:
                raise DatosInvalidos(
                    'Un repuesto que aporta el cliente no admite descuento.'
                )
            OrdenRepuesto.objects.create(
                orden=orden,
                repuesto=None,
                descripcion=descripcion,
                cantidad=cantidad,
                precio=Decimal('0.00'),
                descuento=Decimal('0.00'),
                aporta_cliente=True,
                decision=constantes.DECISION_APROBADO,
            )
        else:
            repuesto = _buscar_repuesto(datos.get('repuesto_id'))
            if descuento > repuesto.precio * cantidad:
                raise DatosInvalidos(
                    'El descuento no puede superar el monto de la línea.'
                )
            OrdenRepuesto.objects.create(
                orden=orden,
                repuesto=repuesto,
                descripcion=descripcion or repuesto.nombre,
                cantidad=cantidad,
                precio=repuesto.precio,
                descuento=descuento,
                decision=constantes.DECISION_PENDIENTE,
            )
        _subir_version(orden)
    return orden


def agregar_mano_obra(orden_id, datos):
    descripcion = (datos.get('descripcion') or '').strip()
    precio = datos.get('precio')
    with transaction.atomic():
        orden = _orden_editable(orden_id)
        servicio = None
        if datos.get('servicio_id') is not None:
            servicio = ServicioCatalogo.objects.filter(
                pk=datos['servicio_id'], activo=True
            ).first()
            if servicio is None:
                raise DatosInvalidos('El servicio indicado no existe o está inactivo.')
            descripcion = descripcion or servicio.nombre
            if precio is None:
                precio = servicio.precio_sugerido
        if not descripcion or precio is None:
            raise DatosInvalidos(
                'Indica la descripción y el precio del trabajo, '
                'o elige un servicio del catálogo.'
            )
        ManoObra.objects.create(
            orden=orden,
            servicio=servicio,
            descripcion=descripcion,
            precio=precio,
            decision=constantes.DECISION_PENDIENTE,
        )
        _subir_version(orden)
    return orden


def quitar_item(orden_id, tipo, item_id):
    modelo = OrdenRepuesto if tipo == 'repuesto' else ManoObra
    with transaction.atomic():
        orden = _orden_editable(orden_id)
        linea = modelo.objects.filter(pk=item_id, orden=orden).first()
        if linea is None:
            raise NoEncontrado('No existe ese ítem en la orden.')
        linea.delete()
        _subir_version(orden)
    return orden


def enviar_presupuesto(orden_id, datos, usuario):
    with transaction.atomic():
        orden = _bloquear_orden(orden_id)
        if orden.estado not in (constantes.DIAGNOSTICO, constantes.PRESUPUESTADO):
            raise TransicionInvalida(
                'El presupuesto se envía desde Diagnóstico '
                'y se reenvía mientras la orden está Presupuestada.'
            )
        if not (orden.repuestos.exists() or orden.mano_obra.exists()):
            raise PresupuestoVacio()
        ahora = timezone.now()
        orden.presupuesto_enviado_en = ahora
        orden.presupuesto_vence_en = ahora + timedelta(
            days=constantes.VIGENCIA_PRESUPUESTO_DIAS
        )
        orden.intentos_fallidos = 0
        orden.bloqueado_hasta = None
        if 'costo_revision' in datos:
            orden.costo_revision = datos['costo_revision']
        if 'revision_informada' in datos:
            orden.revision_informada = datos['revision_informada']
        orden.save(update_fields=CAMPOS_PRESUPUESTO)
        if orden.estado == constantes.DIAGNOSTICO:
            _registrar_cambio_de_estado(
                orden,
                constantes.PRESUPUESTADO,
                usuario,
                constantes.ACTOR_PERSONAL,
            )
        else:
            _subir_version(orden)
    return orden


def puede_decidir(orden, ahora=None):
    ahora = ahora or timezone.now()
    if orden.estado != constantes.PRESUPUESTADO:
        return False
    if orden.presupuesto_vence_en is not None and ahora > orden.presupuesto_vence_en:
        return False
    if orden.bloqueado_hasta is not None and ahora < orden.bloqueado_hasta:
        return False
    return True


def _comprobar_enlace_vigente(orden, ahora=None):
    ahora = ahora or timezone.now()
    if orden.enlace_expira_en is not None and ahora > orden.enlace_expira_en:
        raise EnlaceVencido()


def obtener_seguimiento(token):
    orden = (
        Orden.objects.select_related('vehiculo', 'cliente')
        .prefetch_related('repuestos', 'mano_obra', 'historial')
        .filter(token_publico=token)
        .first()
    )
    if orden is None:
        raise NoEncontrado('El enlace no es válido.')
    _comprobar_enlace_vigente(orden)
    return orden


def _bloquear_por_token(token):
    orden = (
        Orden.objects.select_for_update(of=('self',))
        .select_related('cliente')
        .filter(token_publico=token)
        .first()
    )
    if orden is None:
        raise NoEncontrado('El enlace no es válido.')
    return orden


def _ya_decidio_el_cliente(orden):
    return orden.historial.filter(actor=constantes.ACTOR_CLIENTE).exists()


def _ultimos_digitos(telefono):
    digitos = re.sub(r'\D', '', telefono or '')
    return digitos[-constantes.DIGITOS_CODIGO_CELULAR:]


def _codigo_correcto(orden, codigo):
    esperado = _ultimos_digitos(orden.cliente.telefono)
    if len(esperado) < constantes.DIGITOS_CODIGO_CELULAR:
        return False
    return hmac.compare_digest(esperado.encode(), codigo.encode())


def _error_de_bloqueo(orden, ahora):
    segundos = max(1, math.ceil((orden.bloqueado_hasta - ahora).total_seconds()))
    minutos = math.ceil(segundos / 60)
    unidad = 'minuto' if minutos == 1 else 'minutos'
    return DemasiadosIntentos(
        f'Superaste los intentos permitidos. Vuelve a intentarlo en {minutos} {unidad}.',
        {'espera_segundos': segundos},
    )


def _registrar_fallo_de_codigo(orden, ahora):
    orden.intentos_fallidos += 1
    if orden.intentos_fallidos >= constantes.INTENTOS_APROBACION:
        orden.bloqueado_hasta = ahora + timedelta(minutes=constantes.MINUTOS_BLOQUEO)
        orden.intentos_fallidos = 0
        orden.save(update_fields=['intentos_fallidos', 'bloqueado_hasta'])
        return _error_de_bloqueo(orden, ahora)
    orden.save(update_fields=['intentos_fallidos'])
    restantes = constantes.INTENTOS_APROBACION - orden.intentos_fallidos
    unidad = 'intento' if restantes == 1 else 'intentos'
    return CodigoIncorrecto(
        f'El código no es correcto. Te quedan {restantes} {unidad}.',
        {'intentos_restantes': restantes},
    )


def _evaluar_stock(lineas):
    pedidos = {}
    for linea in lineas:
        pedidos[linea.repuesto_id] = pedidos.get(linea.repuesto_id, 0) + linea.cantidad
    bloqueados = {
        repuesto.pk: repuesto
        for repuesto in Repuesto.objects.select_for_update()
        .filter(pk__in=list(pedidos))
        .order_by('pk')
    }
    faltantes = []
    for repuesto_id, cantidad in pedidos.items():
        repuesto = bloqueados[repuesto_id]
        if repuesto.stock < cantidad:
            faltantes.append(
                {
                    'repuesto_id': repuesto_id,
                    'nombre': repuesto.nombre,
                    'necesario': cantidad,
                    'disponible': repuesto.stock,
                }
            )
    return bloqueados, pedidos, faltantes


def _descontar_stock(orden, lineas, bloqueados, pedidos, usuario):
    for repuesto_id, cantidad in pedidos.items():
        repuesto = bloqueados[repuesto_id]
        repuesto.stock -= cantidad
        repuesto.save(update_fields=['stock'])
    for linea in lineas:
        MovimientoStock.objects.create(
            repuesto_id=linea.repuesto_id,
            orden=orden,
            tipo=constantes.MOVIMIENTO_SALIDA,
            cantidad=linea.cantidad,
            motivo='Reserva para la orden',
            usuario=usuario,
        )
        linea.stock_descontado = True
        linea.save(update_fields=['stock_descontado'])


def _aplicar_decision(orden, decisiones):
    repuestos = list(orden.repuestos.select_related('repuesto'))
    trabajos = list(orden.mano_obra.all())
    lineas = {('repuesto', r.pk): r for r in repuestos}
    lineas.update({('mano_obra', t.pk): t for t in trabajos})
    elegidas = {}
    for decision in decisiones:
        clave = (decision['tipo'], decision['id'])
        if clave not in lineas:
            raise DatosInvalidos(
                f'El ítem {decision["id"]} no pertenece a este presupuesto.'
            )
        if clave in elegidas:
            raise DatosInvalidos('Cada ítem se decide una sola vez.')
        elegidas[clave] = decision['aprobado']
    decidibles = [
        clave
        for clave, linea in lineas.items()
        if not getattr(linea, 'aporta_cliente', False)
    ]
    faltan = [clave for clave in decidibles if clave not in elegidas]
    if faltan:
        raise DatosInvalidos(
            'Debes aprobar o rechazar cada ítem del presupuesto.',
            {'faltan': [{'tipo': tipo, 'id': item_id} for tipo, item_id in faltan]},
        )
    orden.intentos_fallidos = 0
    orden.bloqueado_hasta = None
    orden.save(update_fields=['intentos_fallidos', 'bloqueado_hasta'])
    for clave in decidibles:
        linea = lineas[clave]
        linea.decision = (
            constantes.DECISION_APROBADO
            if elegidas[clave]
            else constantes.DECISION_RECHAZADO
        )
        linea.save(update_fields=['decision'])
    if decidibles and not any(elegidas[clave] for clave in decidibles):
        for linea in lineas.values():
            if linea.decision != constantes.DECISION_RECHAZADO:
                linea.decision = constantes.DECISION_RECHAZADO
                linea.save(update_fields=['decision'])
        _registrar_cambio_de_estado(
            orden, constantes.RECHAZADO, None, constantes.ACTOR_CLIENTE
        )
        return
    pendientes = [
        r
        for r in repuestos
        if r.decision == constantes.DECISION_APROBADO
        and not r.aporta_cliente
        and r.repuesto_id is not None
        and not r.stock_descontado
    ]
    bloqueados, pedidos, faltantes = _evaluar_stock(pendientes)
    if faltantes:
        nuevo = constantes.ESPERANDO_REPUESTO
    else:
        _descontar_stock(orden, pendientes, bloqueados, pedidos, None)
        nuevo = constantes.APROBADO
    _registrar_cambio_de_estado(orden, nuevo, None, constantes.ACTOR_CLIENTE)


def decidir_presupuesto(token, codigo, decisiones):
    ahora = timezone.now()
    error = None
    with transaction.atomic():
        orden = _bloquear_por_token(token)
        _comprobar_enlace_vigente(orden, ahora)
        if orden.estado != constantes.PRESUPUESTADO:
            if _ya_decidio_el_cliente(orden):
                return orden
            raise TransicionInvalida('Esta orden no está esperando tu respuesta.')
        if orden.presupuesto_vence_en is not None and ahora > orden.presupuesto_vence_en:
            raise PresupuestoVencido()
        if orden.bloqueado_hasta is not None and ahora < orden.bloqueado_hasta:
            raise _error_de_bloqueo(orden, ahora)
        if not _codigo_correcto(orden, codigo):
            error = _registrar_fallo_de_codigo(orden, ahora)
        else:
            _aplicar_decision(orden, decisiones)
    if error is not None:
        raise error
    return orden


def reservar_orden(orden_id, usuario):
    with transaction.atomic():
        orden = _bloquear_orden(orden_id)
        if orden.estado != constantes.ESPERANDO_REPUESTO:
            raise TransicionInvalida(
                'Solo se reintenta la reserva en órdenes que esperan repuesto.'
            )
        pendientes = list(
            orden.repuestos.select_related('repuesto').filter(
                decision=constantes.DECISION_APROBADO,
                aporta_cliente=False,
                repuesto__isnull=False,
                stock_descontado=False,
            )
        )
        bloqueados, pedidos, faltantes = _evaluar_stock(pendientes)
        if faltantes:
            detalle_texto = ', '.join(
                f'{f["nombre"]} (necesitas {f["necesario"]}, hay {f["disponible"]})'
                for f in faltantes
            )
            raise SinStock(
                f'Todavía no hay stock suficiente: {detalle_texto}.',
                {'faltantes': faltantes},
            )
        _descontar_stock(orden, pendientes, bloqueados, pedidos, usuario)
        _registrar_cambio_de_estado(
            orden, constantes.APROBADO, usuario, constantes.ACTOR_PERSONAL
        )
    return orden


def _devolver_stock(orden, motivo, usuario):
    lineas = list(
        orden.repuestos.filter(stock_descontado=True, repuesto__isnull=False)
    )
    if not lineas:
        return
    pedidos = {}
    for linea in lineas:
        pedidos[linea.repuesto_id] = pedidos.get(linea.repuesto_id, 0) + linea.cantidad
    bloqueados = {
        repuesto.pk: repuesto
        for repuesto in Repuesto.objects.select_for_update()
        .filter(pk__in=list(pedidos))
        .order_by('pk')
    }
    for repuesto_id, cantidad in pedidos.items():
        repuesto = bloqueados[repuesto_id]
        repuesto.stock += cantidad
        repuesto.save(update_fields=['stock'])
    for linea in lineas:
        MovimientoStock.objects.create(
            repuesto_id=linea.repuesto_id,
            orden=orden,
            tipo=constantes.MOVIMIENTO_DEVOLUCION,
            cantidad=linea.cantidad,
            motivo=motivo,
            usuario=usuario,
        )
        linea.stock_descontado = False
        linea.save(update_fields=['stock_descontado'])


def entregar_orden(orden_id, nombre, dni, usuario, version=None):
    destinos = {
        constantes.LISTO: constantes.ENTREGADO,
        constantes.RECHAZADO: constantes.ENTREGADO_SIN_REPARAR,
    }
    with transaction.atomic():
        orden = _bloquear_orden(orden_id)
        if version is not None:
            _comprobar_version(orden, version)
        if orden.estado in constantes.ESTADOS_CERRADOS:
            raise OrdenCerrada()
        destino = destinos.get(orden.estado)
        if destino is None:
            raise TransicionInvalida(
                'Solo se entrega una orden Lista o Rechazada. '
                f'Esta orden está en {ETIQUETAS_ESTADO[orden.estado]}.'
            )
        ahora = timezone.now()
        orden.recoge_nombre = nombre.strip()
        orden.recoge_dni = dni
        orden.fecha_entrega = ahora
        orden.enlace_expira_en = ahora + timedelta(
            days=constantes.VIGENCIA_ENLACE_DIAS
        )
        orden.save(
            update_fields=[
                'recoge_nombre',
                'recoge_dni',
                'fecha_entrega',
                'enlace_expira_en',
            ]
        )
        _registrar_cambio_de_estado(
            orden, destino, usuario, constantes.ACTOR_PERSONAL
        )
    return orden


def anular_orden(orden_id, motivo, usuario, version=None):
    with transaction.atomic():
        orden = _bloquear_orden(orden_id)
        if version is not None:
            _comprobar_version(orden, version)
        if orden.estado in constantes.ESTADOS_CERRADOS:
            raise OrdenCerrada()
        if orden.estado in constantes.ESTADOS_EN_BAHIA:
            raise TransicionInvalida(
                'Una orden en reparación o en control de calidad no se puede anular.'
            )
        if constantes.ANULADA not in constantes.TRANSICIONES.get(orden.estado, ()):
            raise TransicionInvalida(
                f'No se puede anular una orden en {ETIQUETAS_ESTADO[orden.estado]}.'
            )
        _devolver_stock(orden, f'Anulación de la orden: {motivo}', usuario)
        orden.enlace_expira_en = timezone.now() + timedelta(
            days=constantes.VIGENCIA_ENLACE_DIAS
        )
        orden.save(update_fields=['enlace_expira_en'])
        _registrar_cambio_de_estado(
            orden, constantes.ANULADA, usuario, constantes.ACTOR_PERSONAL, motivo
        )
    return orden


def historial_vehiculo(placa):
    vehiculo = buscar_vehiculo(placa)
    visitas = (
        Orden.objects.filter(vehiculo=vehiculo)
        .select_related('cliente', 'mecanico')
        .prefetch_related('repuestos', 'mano_obra')
        .order_by('-fecha_ingreso', '-id')
    )
    return vehiculo, visitas


def calcular_tiempos(orden):
    historial = sorted(orden.historial.all(), key=lambda hito: (hito.fecha, hito.pk))
    indice = next(
        (
            posicion
            for posicion, hito in enumerate(historial)
            if hito.estado_nuevo == constantes.LISTO
        ),
        None,
    )
    if indice is None:
        return None
    fin = historial[indice].fecha
    detenido = timedelta(0)
    for posicion in range(indice):
        actual = historial[posicion]
        if actual.estado_nuevo in constantes.ESTADOS_DETENIDOS:
            hasta = min(historial[posicion + 1].fecha, fin)
            if hasta > actual.fecha:
                detenido += hasta - actual.fecha
    total = fin - orden.fecha_ingreso
    return {
        'total': total,
        'detenido': detenido,
        'efectivo': total - detenido,
        'listo_en': fin,
    }


def _horas_promedio(duraciones):
    if not duraciones:
        return None
    segundos = sum(d.total_seconds() for d in duraciones) / len(duraciones)
    return round(segundos / 3600, 2)


def _resumir_tiempos(tiempos):
    return {
        'ordenes_terminadas': len(tiempos),
        'promedio_total_horas': _horas_promedio([t['total'] for t in tiempos]),
        'promedio_detenido_horas': _horas_promedio([t['detenido'] for t in tiempos]),
        'promedio_efectivo_horas': _horas_promedio([t['efectivo'] for t in tiempos]),
    }


def calcular_indicadores(desde=None, hasta=None):
    bahias = list(Bahia.objects.filter(activo=True).order_by('nombre'))
    por_bahia = {bahia.pk: [] for bahia in bahias}
    ordenes = (
        Orden.objects.filter(
            bahia_id__in=list(por_bahia),
            historial__estado_nuevo=constantes.LISTO,
        )
        .distinct()
        .prefetch_related('historial')
    )
    for orden in ordenes:
        tiempos = calcular_tiempos(orden)
        if tiempos is None:
            continue
        dia = timezone.localdate(tiempos['listo_en'])
        if desde is not None and dia < desde:
            continue
        if hasta is not None and dia > hasta:
            continue
        por_bahia[orden.bahia_id].append(tiempos)
    filas = [
        {'id': bahia.pk, 'nombre': bahia.nombre, **_resumir_tiempos(por_bahia[bahia.pk])}
        for bahia in bahias
    ]
    todos = [tiempo for lista in por_bahia.values() for tiempo in lista]
    return {
        'desde': desde.isoformat() if desde else None,
        'hasta': hasta.isoformat() if hasta else None,
        'resumen': _resumir_tiempos(todos),
        'bahias': filas,
    }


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
                    orden=None,
                    tipo=constantes.MOVIMIENTO_INGRESO,
                    cantidad=repuesto.stock,
                    motivo='Stock inicial',
                    usuario=usuario,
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
            orden=None,
            tipo=constantes.MOVIMIENTO_INGRESO,
            cantidad=cantidad,
            motivo=motivo.strip() or 'Ingreso de stock',
            usuario=usuario,
        )
    return repuesto


def _resolver_usuario_mecanico(usuario_id, mecanico_id=None):
    if usuario_id is None:
        return None
    User = get_user_model()
    usuario = User.objects.filter(pk=usuario_id).first()
    if usuario is None:
        mensaje = 'El usuario indicado no existe.'
        raise DatosInvalidos(mensaje, {'campos': {'usuario_id': [mensaje]}})
    existe = Mecanico.objects.filter(usuario_id=usuario.pk)
    if mecanico_id is not None:
        existe = existe.exclude(pk=mecanico_id)
    if existe.exists():
        mensaje = 'Este usuario ya está asociado a otro mecánico.'
        raise DatosInvalidos(mensaje, {'campos': {'usuario_id': [mensaje]}})
    return usuario


def listar_mecanicos(usuario, incluir_inactivos=False):
    _exigir_admin_inactivos(usuario, incluir_inactivos)
    consulta = Mecanico.objects.select_related('usuario')
    if not incluir_inactivos:
        consulta = consulta.filter(activo=True)
    return consulta.order_by('nombre')


def obtener_mecanico(mecanico_id, usuario):
    consulta = Mecanico.objects.select_related('usuario')
    if obtener_rol(usuario) != constantes.ROL_ADMIN:
        consulta = consulta.filter(activo=True)
    mecanico = consulta.filter(pk=mecanico_id).first()
    if mecanico is None:
        raise NoEncontrado(f'No existe el mecánico {mecanico_id}.')
    return mecanico


def crear_mecanico(datos):
    try:
        with transaction.atomic():
            usuario = _resolver_usuario_mecanico(datos.get('usuario_id'))
            return Mecanico.objects.create(
                nombre=datos['nombre'],
                usuario=usuario,
                activo=datos['activo'],
            )
    except IntegrityError:
        mensaje = 'Este usuario ya está asociado a otro mecánico.'
        raise DatosInvalidos(mensaje, {'campos': {'usuario_id': [mensaje]}})


def actualizar_mecanico(mecanico_id, datos):
    try:
        with transaction.atomic():
            mecanico = Mecanico.objects.select_for_update().filter(pk=mecanico_id).first()
            if mecanico is None:
                raise NoEncontrado(f'No existe el mecánico {mecanico_id}.')
            if 'usuario_id' in datos:
                mecanico.usuario = _resolver_usuario_mecanico(
                    datos['usuario_id'], mecanico.pk
                )
            for campo in ('nombre', 'activo'):
                if campo in datos:
                    setattr(mecanico, campo, datos[campo])
            mecanico.save()
    except IntegrityError:
        mensaje = 'Este usuario ya está asociado a otro mecánico.'
        raise DatosInvalidos(mensaje, {'campos': {'usuario_id': [mensaje]}})
    return mecanico


def desactivar_mecanico(mecanico_id):
    return actualizar_mecanico(mecanico_id, {'activo': False})


def listar_bahias(usuario, incluir_inactivos=False):
    _exigir_admin_inactivos(usuario, incluir_inactivos)
    consulta = Bahia.objects.all() if incluir_inactivos else Bahia.objects.filter(activo=True)
    return consulta.order_by('nombre')


def obtener_bahia(bahia_id, usuario):
    consulta = Bahia.objects.all()
    if obtener_rol(usuario) != constantes.ROL_ADMIN:
        consulta = consulta.filter(activo=True)
    bahia = consulta.filter(pk=bahia_id).first()
    if bahia is None:
        raise NoEncontrado(f'No existe la bahía {bahia_id}.')
    return bahia


def crear_bahia(datos):
    nombre = datos['nombre']
    if Bahia.objects.filter(nombre__iexact=nombre).exists():
        mensaje = 'Ya existe una bahía con ese nombre.'
        raise DatosInvalidos(mensaje, {'campos': {'nombre': [mensaje]}})
    try:
        return Bahia.objects.create(nombre=nombre, activo=datos['activo'])
    except IntegrityError:
        mensaje = 'Ya existe una bahía con ese nombre.'
        raise DatosInvalidos(mensaje, {'campos': {'nombre': [mensaje]}})


def actualizar_bahia(bahia_id, datos):
    try:
        with transaction.atomic():
            bahia = Bahia.objects.select_for_update().filter(pk=bahia_id).first()
            if bahia is None:
                raise NoEncontrado(f'No existe la bahía {bahia_id}.')
            if 'nombre' in datos:
                nombre = datos['nombre']
                if Bahia.objects.filter(nombre__iexact=nombre).exclude(pk=bahia.pk).exists():
                    mensaje = 'Ya existe una bahía con ese nombre.'
                    raise DatosInvalidos(mensaje, {'campos': {'nombre': [mensaje]}})
                bahia.nombre = nombre
            if 'activo' in datos:
                if not datos['activo'] and Orden.objects.filter(
                    bahia=bahia, estado__in=constantes.ESTADOS_EN_BAHIA
                ).exists():
                    raise BahiaOcupada(
                        'No puedes desactivar la bahía mientras tiene un vehículo en reparación.'
                    )
                bahia.activo = datos['activo']
            bahia.save()
    except IntegrityError:
        mensaje = 'Ya existe una bahía con ese nombre.'
        raise DatosInvalidos(mensaje, {'campos': {'nombre': [mensaje]}})
    return bahia


def desactivar_bahia(bahia_id):
    return actualizar_bahia(bahia_id, {'activo': False})


def listar_servicios(usuario, incluir_inactivos=False):
    _exigir_admin_inactivos(usuario, incluir_inactivos)
    consulta = (
        ServicioCatalogo.objects.all()
        if incluir_inactivos
        else ServicioCatalogo.objects.filter(activo=True)
    )
    return consulta.order_by('nombre')


def obtener_servicio(servicio_id, usuario):
    consulta = ServicioCatalogo.objects.all()
    if obtener_rol(usuario) != constantes.ROL_ADMIN:
        consulta = consulta.filter(activo=True)
    servicio = consulta.filter(pk=servicio_id).first()
    if servicio is None:
        raise NoEncontrado(f'No existe el servicio {servicio_id}.')
    return servicio


def crear_servicio(datos):
    return ServicioCatalogo.objects.create(
        nombre=datos['nombre'],
        precio_sugerido=datos['precio_sugerido'],
        duracion_minutos=datos['duracion_minutos'],
        activo=datos['activo'],
    )


def actualizar_servicio(servicio_id, datos):
    with transaction.atomic():
        servicio = (
            ServicioCatalogo.objects.select_for_update()
            .filter(pk=servicio_id)
            .first()
        )
        if servicio is None:
            raise NoEncontrado(f'No existe el servicio {servicio_id}.')
        for campo in ('nombre', 'precio_sugerido', 'duracion_minutos', 'activo'):
            if campo in datos:
                setattr(servicio, campo, datos[campo])
        servicio.save()
    return servicio


def desactivar_servicio(servicio_id):
    return actualizar_servicio(servicio_id, {'activo': False})


def devolver_sobrante(orden_id, item_id, usuario, cantidad=None, motivo=''):
    with transaction.atomic():
        orden = _bloquear_orden(orden_id)
        if orden.estado in constantes.ESTADOS_CERRADOS:
            raise OrdenCerrada()
        estados_permitidos = (
            constantes.APROBADO,
            constantes.ESPERANDO_REPUESTO,
            constantes.EN_REPARACION,
        )
        if orden.estado not in estados_permitidos:
            raise TransicionInvalida(
                'Solo puedes devolver repuestos sobrantes cuando la orden está aprobada o en reparación.'
            )
        linea = (
            OrdenRepuesto.objects.select_for_update()
            .filter(pk=item_id, orden=orden)
            .first()
        )
        if linea is None:
            raise NoEncontrado('No existe ese repuesto en la orden.')
        if linea.aporta_cliente or linea.repuesto_id is None or not linea.stock_descontado:
            raise Conflicto('Este repuesto no tiene stock descontado para devolver.')
        devolver = linea.cantidad if cantidad is None else cantidad
        if devolver > linea.cantidad:
            raise DatosInvalidos(
                f'No puedes devolver {devolver} unidades porque la línea solo tiene {linea.cantidad}.'
            )
        repuesto = Repuesto.objects.select_for_update().get(pk=linea.repuesto_id)
        repuesto.stock += devolver
        repuesto.save(update_fields=['stock'])
        MovimientoStock.objects.create(
            repuesto=repuesto,
            orden=orden,
            tipo=constantes.MOVIMIENTO_DEVOLUCION,
            cantidad=devolver,
            motivo=motivo.strip() or 'Devolución de sobrante',
            usuario=usuario,
        )
        if devolver == linea.cantidad:
            linea.stock_descontado = False
            linea.decision = constantes.DECISION_RECHAZADO
            linea.save(update_fields=['stock_descontado', 'decision'])
        else:
            restante = linea.cantidad - devolver
            linea.descuento = min(linea.descuento, linea.precio * restante)
            linea.cantidad = restante
            linea.save(update_fields=['cantidad', 'descuento'])
            OrdenRepuesto.objects.create(
                orden=orden,
                repuesto=repuesto,
                descripcion=linea.descripcion,
                cantidad=devolver,
                precio=linea.precio,
                descuento=Decimal('0.00'),
                aporta_cliente=False,
                decision=constantes.DECISION_RECHAZADO,
                stock_descontado=False,
            )
        _subir_version(orden)
    return orden


def obtener_alertas(ahora=None):
    ahora = ahora or timezone.now()
    stock_bajo = [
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
    limite_presupuesto = ahora - timedelta(
        days=constantes.PRESUPUESTO_SIN_RESPUESTA_DIAS
    )
    presupuestos = (
        Orden.objects.filter(
            estado=constantes.PRESUPUESTADO,
            presupuesto_enviado_en__isnull=False,
            presupuesto_enviado_en__lte=limite_presupuesto,
        )
        .select_related('vehiculo', 'cliente')
        .order_by('presupuesto_enviado_en', 'id')
    )
    presupuestos_sin_respuesta = [
        {
            'id': orden.pk,
            'placa': orden.vehiculo.placa,
            'cliente': orden.cliente.nombre,
            'telefono': orden.cliente.telefono,
            'presupuesto_enviado_en': timezone.localtime(
                orden.presupuesto_enviado_en
            ).isoformat(),
            'presupuesto_vence_en': (
                timezone.localtime(orden.presupuesto_vence_en).isoformat()
                if orden.presupuesto_vence_en
                else None
            ),
            'dias_sin_respuesta': (ahora - orden.presupuesto_enviado_en).days,
        }
        for orden in presupuestos
    ]
    limite_listo = ahora - timedelta(days=constantes.LISTO_SIN_RECOGER_DIAS)
    listos = (
        Orden.objects.filter(estado=constantes.LISTO)
        .annotate(
            listo_en=Max(
                'historial__fecha',
                filter=Q(historial__estado_nuevo=constantes.LISTO),
            )
        )
        .filter(listo_en__isnull=False, listo_en__lte=limite_listo)
        .select_related('vehiculo', 'cliente')
        .order_by('listo_en', 'id')
    )
    listos_sin_recoger = [
        {
            'id': orden.pk,
            'placa': orden.vehiculo.placa,
            'cliente': orden.cliente.nombre,
            'telefono': orden.cliente.telefono,
            'listo_en': timezone.localtime(orden.listo_en).isoformat(),
            'dias_sin_recoger': (ahora - orden.listo_en).days,
        }
        for orden in listos
    ]
    return {
        'resumen': {
            'stock_bajo': len(stock_bajo),
            'presupuestos_sin_respuesta': len(presupuestos_sin_respuesta),
            'listos_sin_recoger': len(listos_sin_recoger),
            'total': (
                len(stock_bajo)
                + len(presupuestos_sin_respuesta)
                + len(listos_sin_recoger)
            ),
        },
        'stock_bajo': stock_bajo,
        'presupuestos_sin_respuesta': presupuestos_sin_respuesta,
        'listos_sin_recoger': listos_sin_recoger,
    }


def registrar_merma(orden_id, item_id, motivo, usuario, cantidad=1):
    motivo_limpio = motivo.strip()
    with transaction.atomic():
        orden = _bloquear_orden(orden_id)
        if orden.estado != constantes.EN_REPARACION:
            raise TransicionInvalida(
                'Solo se puede registrar merma cuando la orden está En reparación.'
            )
        linea = (
            OrdenRepuesto.objects.select_for_update()
            .filter(pk=item_id, orden=orden)
            .first()
        )
        if linea is None:
            raise NoEncontrado('No existe ese repuesto en la orden.')
        if (
            linea.aporta_cliente
            or linea.repuesto_id is None
            or linea.decision != constantes.DECISION_APROBADO
            or not linea.stock_descontado
        ):
            raise Conflicto(
                'Solo se puede registrar merma de un repuesto aprobado y ya descontado.'
            )
        if cantidad > linea.cantidad:
            raise DatosInvalidos(
                f'La merma ({cantidad}) no puede superar la cantidad de la línea ({linea.cantidad}).'
            )
        repuesto = Repuesto.objects.select_for_update().get(pk=linea.repuesto_id)
        MovimientoStock.objects.create(
            repuesto=repuesto,
            orden=orden,
            tipo=constantes.MOVIMIENTO_MERMA,
            cantidad=cantidad,
            motivo=motivo_limpio,
            usuario=usuario,
        )
        if repuesto.stock >= cantidad:
            repuesto.stock -= cantidad
            repuesto.save(update_fields=['stock'])
            _subir_version(orden)
        else:
            if cantidad == linea.cantidad:
                linea.stock_descontado = False
                linea.save(update_fields=['stock_descontado'])
            else:
                restante = linea.cantidad - cantidad
                descuento_restante = min(linea.descuento, linea.precio * restante)
                descuento_faltante = linea.descuento - descuento_restante
                linea.cantidad = restante
                linea.descuento = descuento_restante
                linea.save(update_fields=['cantidad', 'descuento'])
                OrdenRepuesto.objects.create(
                    orden=orden,
                    repuesto=repuesto,
                    descripcion=linea.descripcion,
                    cantidad=cantidad,
                    precio=linea.precio,
                    descuento=descuento_faltante,
                    aporta_cliente=False,
                    decision=constantes.DECISION_APROBADO,
                    stock_descontado=False,
                )
            _registrar_cambio_de_estado(
                orden,
                constantes.ESPERANDO_REPUESTO,
                usuario,
                constantes.ACTOR_PERSONAL,
                f'Merma sin stock: {motivo_limpio}',
            )
    return orden


def revertir_estado(orden_id, motivo, usuario, version=None):
    motivo_limpio = motivo.strip()
    try:
        with transaction.atomic():
            orden = _bloquear_orden(orden_id)
            if version is not None:
                _comprobar_version(orden, version)
            destino = constantes.REVERSIONES.get(orden.estado)
            if destino is None:
                raise TransicionInvalida(
                    'Solo se puede revertir una orden en estado Listo o Entregado.'
                )
            if destino == constantes.EN_REPARACION:
                _comprobar_para_reparar(orden)
            if orden.estado == constantes.ENTREGADO:
                orden.fecha_entrega = None
                orden.recoge_nombre = ''
                orden.recoge_dni = ''
                orden.enlace_expira_en = None
                orden.save(
                    update_fields=[
                        'fecha_entrega',
                        'recoge_nombre',
                        'recoge_dni',
                        'enlace_expira_en',
                    ]
                )
            _registrar_cambio_de_estado(
                orden,
                destino,
                usuario,
                constantes.ACTOR_PERSONAL,
                motivo_limpio,
            )
    except IntegrityError:
        raise BahiaOcupada()
    return orden


def corregir_placa(vehiculo_id, placa, usuario):
    nueva = normalizar_placa(placa)
    try:
        with transaction.atomic():
            vehiculo = (
                Vehiculo.objects.select_for_update()
                .select_related('propietario')
                .filter(pk=vehiculo_id)
                .first()
            )
            if vehiculo is None:
                raise NoEncontrado(f'No existe el vehículo {vehiculo_id}.')
            if vehiculo.placa == nueva:
                raise DatosInvalidos('La nueva placa debe ser distinta a la actual.')
            if Vehiculo.objects.filter(placa=nueva).exclude(pk=vehiculo.pk).exists():
                raise PlacaDuplicada(
                    f'Ya existe otro vehículo registrado con la placa {nueva}.'
                )
            anterior = vehiculo.placa
            vehiculo.placa = nueva
            vehiculo.save(update_fields=['placa'])
            Auditoria.objects.create(
                usuario=usuario,
                accion=constantes.ACCION_CORREGIR_PLACA,
                detalle=f'Vehículo {vehiculo.pk}: {anterior} -> {nueva}',
            )
    except IntegrityError:
        raise PlacaDuplicada()
    return vehiculo
