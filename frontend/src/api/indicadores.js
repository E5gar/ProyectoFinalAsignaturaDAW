import cliente from '@/api/cliente'
import { simularIndicadores } from '@/api/simulados/indicadores'

const USAR_DATOS_SIMULADOS = import.meta.env.VITE_DATOS_SIMULADOS === 'true'

export async function obtenerIndicadores(rango) {
  const params = Object.fromEntries(Object.entries(rango).filter(([, valor]) => valor))
  if (USAR_DATOS_SIMULADOS) {
    return simularIndicadores(params)
  }
  const respuesta = await cliente.get('/indicadores/', { params })
  return respuesta.data
}
