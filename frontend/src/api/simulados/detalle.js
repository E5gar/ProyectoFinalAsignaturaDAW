import { ORDENES_SIMULADAS } from '@/api/simulados/ordenes'

const CATALOGOS = {
  mecanicos: [
    { id: 1, nombre: 'Carlos Quispe' },
    { id: 2, nombre: 'Ana Torres' },
  ],
  bahias: [
    { id: 1, nombre: 'Bahía 1' },
    { id: 2, nombre: 'Bahía 2' },
  ],
  repuestos: [
    { id: 1, codigo: 'FIL-01', nombre: 'Filtro de aceite', precio: '25.00', stock: 10, stock_minimo: 2 },
    { id: 2, codigo: 'PAS-02', nombre: 'Pastillas de freno', precio: '120.00', stock: 4, stock_minimo: 2 },
  ],
  servicios: [
    { id: 1, nombre: 'Cambio de aceite', precio_sugerido: '60.00', duracion_minutos: 45 },
    { id: 2, nombre: 'Revisión de frenos', precio_sugerido: '80.00', duracion_minutos: 90 },
  ],
}

const detalles = new Map()
let siguienteItem = 1

function error(status, codigo, mensaje) {
  return Promise.reject({ response: { status, data: { codigo, mensaje, detalle: {} } } })
}

function persona(lista, nombre) {
  return lista.find((elemento) => elemento.nombre === nombre) ?? null
}

function crearDetalle(fila) {
  return {
    ...fila,
    version: 1,
    cliente: { id: fila.id, nombre: fila.cliente, telefono: '987654321', documento: '' },
    mecanico: persona(CATALOGOS.mecanicos, fila.mecanico),
    bahia: persona(CATALOGOS.bahias, fila.bahia),
    kilometraje: 45000,
    combustible: 'medio',
    danios_visibles: '',
    objetos_dejados: '',
    diagnostico: '',
    notas_internas: '',
    notas_cliente: '',
    costo_revision: '0.00',
    revision_informada: false,
    repuestos: [],
    mano_obra: [],
    enlace: { token: `demo-${fila.id}` },
    historial: [{ estado: fila.estado, fecha: fila.fecha_ingreso, actor: 'PERSONAL', motivo: '' }],
  }
}

function totalesDeServidor(orden) {
  const total = [
    ...orden.repuestos.map((linea) => Number(linea.precio) * linea.cantidad),
    ...orden.mano_obra.map((linea) => Number(linea.precio)),
  ].reduce((suma, valor) => suma + valor, 0)
  const base = total / 1.18
  return { base: base.toFixed(2), igv: (total - base).toFixed(2), total: total.toFixed(2) }
}

function responder(orden, fila) {
  Object.assign(fila, {
    estado: orden.estado,
    mecanico: orden.mecanico?.nombre ?? null,
    bahia: orden.bahia?.nombre ?? null,
    fecha_prometida: orden.fecha_prometida,
  })
  return Promise.resolve(structuredClone({ ...orden, totales: totalesDeServidor(orden) }))
}

function pasarA(orden, estado, motivo = '') {
  orden.estado = estado
  orden.historial.push({ estado, fecha: new Date().toISOString(), actor: 'PERSONAL', motivo })
}

export function simularPeticion(method, url, datos = {}) {
  const [recurso, id, accion, item] = url.split('/').filter(Boolean)
  if (recurso !== 'ordenes') {
    return Promise.resolve(CATALOGOS[recurso])
  }
  const fila = ORDENES_SIMULADAS.find((orden) => orden.id === Number(id))
  if (!fila) {
    return error(404, 'NO_ENCONTRADO', `No existe la orden ${id}.`)
  }
  if (!detalles.has(fila.id)) {
    detalles.set(fila.id, crearDetalle(fila))
  }
  const orden = detalles.get(fila.id)
  if (method === 'get') {
    return responder(orden, fila)
  }

  if (method === 'patch') {
    const { mecanico_id, bahia_id, version: _version, ...resto } = datos
    Object.assign(orden, resto)
    if (mecanico_id !== undefined) orden.mecanico = CATALOGOS.mecanicos.find((m) => m.id === mecanico_id) ?? null
    if (bahia_id !== undefined) orden.bahia = CATALOGOS.bahias.find((b) => b.id === bahia_id) ?? null
  } else if (method === 'delete') {
    const grupo = accion === 'repuestos' ? 'repuestos' : 'mano_obra'
    orden[grupo] = orden[grupo].filter((linea) => linea.id !== Number(item))
  } else if (accion === 'repuestos') {
    const repuesto = CATALOGOS.repuestos.find((r) => r.id === datos.repuesto_id)
    orden.repuestos.push({
      id: siguienteItem++,
      descripcion: repuesto?.nombre ?? datos.descripcion,
      cantidad: datos.cantidad,
      precio: repuesto?.precio ?? '0.00',
      aporta_cliente: Boolean(datos.aporta_cliente),
      decision: datos.aporta_cliente ? 'aprobado' : 'pendiente',
    })
  } else if (accion === 'mano-obra') {
    const servicio = CATALOGOS.servicios.find((s) => s.id === datos.servicio_id)
    orden.mano_obra.push({
      id: siguienteItem++,
      descripcion: servicio.nombre,
      precio: servicio.precio_sugerido,
      decision: 'pendiente',
    })
  } else if (accion === 'estado') {
    if (datos.estado === 'EN_REPARACION' && (!orden.mecanico || !orden.bahia)) {
      return error(409, 'FALTA_ASIGNACION', 'Asigna un mecánico y una bahía antes de reparar.')
    }
    pasarA(orden, datos.estado)
  } else if (accion === 'presupuesto') {
    if (!orden.repuestos.length && !orden.mano_obra.length) {
      return error(400, 'PRESUPUESTO_VACIO', 'Agrega al menos un ítem antes de enviar.')
    }
    if (orden.estado === 'DIAGNOSTICO') pasarA(orden, 'PRESUPUESTADO')
  } else if (accion === 'reservar') {
    pasarA(orden, 'APROBADO')
  } else if (accion === 'entregar') {
    if (!/^\d{8}$/.test(datos.dni)) {
      return error(400, 'DATOS_INVALIDOS', 'El DNI debe tener 8 dígitos.')
    }
    pasarA(orden, orden.estado === 'LISTO' ? 'ENTREGADO' : 'ENTREGADO_SIN_REPARAR')
  } else if (accion === 'anular') {
    pasarA(orden, 'ANULADA', datos.motivo)
  }
  orden.version += 1
  return responder(orden, fila)
}
