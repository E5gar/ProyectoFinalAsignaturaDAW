import { ORDENES_SIMULADAS } from '@/api/simulados/ordenes'

const CODIGO = '4321'
const DIA = 24 * 60 * 60 * 1000

const ITEMS = [
  { tipo: 'repuesto', id: 1, descripcion: 'Pastillas de freno', cantidad: 1, precio: '120.00' },
  { tipo: 'mano_obra', id: 1, descripcion: 'Revisión de frenos', cantidad: 1, precio: '80.00' },
]

const seguimientos = new Map()

function error(status, codigo, mensaje) {
  return Promise.reject({ response: { status, data: { codigo, mensaje, detalle: {} } } })
}

function crear(fila) {
  const pendiente = fila.estado === 'PRESUPUESTADO'
  return {
    placa: fila.vehiculo.placa,
    estado: fila.estado,
    fecha_prometida: fila.fecha_prometida,
    notas_cliente: '',
    vence_en: new Date(Date.now() + 7 * DIA).toISOString(),
    puede_decidir: pendiente,
    items: ITEMS.map((item) => ({ ...item, decision: pendiente ? 'pendiente' : 'aprobado' })),
    totales: { base: '169.49', igv: '30.51', total: '200.00' },
    historial: [{ estado: fila.estado, fecha: fila.fecha_ingreso }],
  }
}

function buscar(token) {
  const fila = ORDENES_SIMULADAS.find((orden) => `demo-${orden.id}` === token)
  if (!fila) return null
  if (!seguimientos.has(token)) seguimientos.set(token, crear(fila))
  return seguimientos.get(token)
}

export function simularSeguimiento(token) {
  const seguimiento = buscar(token)
  if (!seguimiento) return error(404, 'NO_ENCONTRADO', 'El enlace no es válido.')
  return Promise.resolve(structuredClone(seguimiento))
}

export function simularDecision(token, { codigo, decisiones }) {
  const seguimiento = buscar(token)
  if (!seguimiento) return error(404, 'NO_ENCONTRADO', 'El enlace no es válido.')
  if (codigo !== CODIGO) return error(403, 'CODIGO_INCORRECTO', 'El código no es correcto.')

  for (const item of seguimiento.items) {
    const decision = decisiones.find((d) => d.tipo === item.tipo && d.id === item.id)
    if (decision) item.decision = decision.aprobado ? 'aprobado' : 'rechazado'
  }
  seguimiento.estado = decisiones.some((d) => d.aprobado) ? 'APROBADO' : 'RECHAZADO'
  seguimiento.puede_decidir = false
  seguimiento.historial.push({ estado: seguimiento.estado, fecha: new Date().toISOString() })
  const quedan = seguimiento.items.filter((item) => item.decision === 'aprobado')
  if (quedan.length === 1) {
    seguimiento.totales =
      quedan[0].tipo === 'repuesto'
        ? { base: '101.69', igv: '18.31', total: '120.00' }
        : { base: '67.80', igv: '12.20', total: '80.00' }
  }
  if (!quedan.length) seguimiento.totales = { base: '0.00', igv: '0.00', total: '0.00' }
  return Promise.resolve(structuredClone(seguimiento))
}
