import cliente from '@/api/cliente'
import { simularVehiculo } from '@/api/simulados/recepcion'

const USAR_DATOS_SIMULADOS = import.meta.env.VITE_DATOS_SIMULADOS === 'true'

export async function buscarVehiculo(placa) {
  try {
    if (USAR_DATOS_SIMULADOS) {
      return await simularVehiculo(placa)
    }
    const { data } = await cliente.get(`/vehiculos/${encodeURIComponent(placa)}/`)
    return data
  } catch (fallo) {
    if (fallo.response?.status === 404) {
      return null
    }
    throw fallo
  }
}
