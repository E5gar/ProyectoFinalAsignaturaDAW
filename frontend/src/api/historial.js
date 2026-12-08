import cliente from '@/api/cliente'
import { simularHistorial } from '@/api/simulados/historial'

const USAR_DATOS_SIMULADOS = import.meta.env.VITE_DATOS_SIMULADOS === 'true'

export async function obtenerHistorial(placa) {
  if (USAR_DATOS_SIMULADOS) {
    return simularHistorial(placa)
  }
  const respuesta = await cliente.get(`/vehiculos/${encodeURIComponent(placa)}/historial/`)
  return respuesta.data
}
