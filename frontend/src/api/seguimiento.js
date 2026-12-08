import cliente from '@/api/cliente'
import { simularDecision, simularSeguimiento } from '@/api/simulados/seguimiento'

const USAR_DATOS_SIMULADOS = import.meta.env.VITE_DATOS_SIMULADOS === 'true'

export async function obtenerSeguimiento(token) {
  if (USAR_DATOS_SIMULADOS) {
    return simularSeguimiento(token)
  }
  const respuesta = await cliente.get(`/publico/seguimiento/${encodeURIComponent(token)}/`)
  return respuesta.data
}

export async function enviarDecision(token, datos) {
  if (USAR_DATOS_SIMULADOS) {
    return simularDecision(token, datos)
  }
  const respuesta = await cliente.post(`/publico/seguimiento/${encodeURIComponent(token)}/decision/`, datos)
  return respuesta.data
}
