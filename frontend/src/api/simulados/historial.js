import { ORDENES_SIMULADAS } from '@/api/simulados/ordenes'

const MES = 30 * 24 * 60 * 60 * 1000

export function simularHistorial(placa) {
  const orden = ORDENES_SIMULADAS.find((fila) => fila.vehiculo.placa === placa)
  if (!orden) {
    return Promise.reject({
      response: { status: 404, data: { codigo: 'NO_ENCONTRADO', mensaje: `No hay un vehículo con la placa ${placa}.` } },
    })
  }
  const antes = new Date(Date.now() - 3 * MES).toISOString()
  return Promise.resolve({
    vehiculo: orden.vehiculo,
    visitas: [
      {
        id: orden.id,
        estado: orden.estado,
        fecha_ingreso: orden.fecha_ingreso,
        fecha_entrega: null,
        kilometraje: 45000,
        cliente: orden.cliente,
        mecanico: orden.mecanico,
        diagnostico: '',
        total: '0.00',
      },
      {
        id: 100 + orden.id,
        estado: 'ENTREGADO',
        fecha_ingreso: antes,
        fecha_entrega: antes,
        kilometraje: 40000,
        cliente: orden.cliente,
        mecanico: 'Carlos Quispe',
        diagnostico: 'Cambio de aceite y filtro',
        total: '85.00',
      },
    ],
  })
}
