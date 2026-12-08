import { ORDENES_SIMULADAS } from '@/api/simulados/ordenes'
import { ESTADOS_ABIERTOS } from '@/utils/estados'

const ULTIMO_KILOMETRAJE = 45000

function normalizar(placa) {
  return placa.toUpperCase().replace(/[^A-Z0-9]/g, '')
}

function error(status, codigo, mensaje, detalle = {}) {
  return Promise.reject({ response: { status, data: { codigo, mensaje, detalle } } })
}

function ordenesDe(placa) {
  return ORDENES_SIMULADAS.filter((orden) => orden.vehiculo.placa === normalizar(placa))
}

function ordenAbierta(placa) {
  return ordenesDe(placa).find((orden) => ESTADOS_ABIERTOS.includes(orden.estado))
}

export function simularVehiculo(placa) {
  const [ultima] = ordenesDe(placa)
  if (!ultima) {
    return error(404, 'NO_ENCONTRADO', 'No existe un vehículo con esa placa.')
  }
  return Promise.resolve({
    ...ultima.vehiculo,
    propietario: { id: ultima.id, nombre: ultima.cliente, telefono: '987654321', documento: '' },
    ultimo_kilometraje: ULTIMO_KILOMETRAJE,
    orden_abierta: ordenAbierta(placa)?.id ?? null,
  })
}

export function simularCreacion(datos) {
  const abierta = ordenAbierta(datos.placa)
  if (abierta) {
    return error(409, 'ORDEN_ABIERTA', 'Ese vehículo ya tiene una orden abierta.', { orden_id: abierta.id })
  }
  if (ordenesDe(datos.placa).length && datos.kilometraje < ULTIMO_KILOMETRAJE && !datos.motivo_kilometraje) {
    return error(409, 'KILOMETRAJE_MENOR', 'El kilometraje es menor al de la última visita.', {
      ultimo_kilometraje: ULTIMO_KILOMETRAJE,
    })
  }
  const id = Math.max(...ORDENES_SIMULADAS.map((orden) => orden.id)) + 1
  const orden = {
    id,
    estado: 'RECIBIDO',
    vehiculo: { id, placa: normalizar(datos.placa), ...datos.vehiculo },
    cliente: datos.cliente.nombre,
    mecanico: null,
    bahia: null,
    fecha_ingreso: new Date().toISOString(),
    fecha_prometida: datos.fecha_prometida,
    semaforo: datos.fecha_prometida ? 'verde' : null,
  }
  ORDENES_SIMULADAS.unshift(orden)
  return Promise.resolve(orden)
}
