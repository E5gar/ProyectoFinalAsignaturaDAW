import cliente from '@/api/cliente'
import { simularPeticion } from '@/api/simulados/detalle'

const USAR_DATOS_SIMULADOS = import.meta.env.VITE_DATOS_SIMULADOS === 'true'

async function pedir(method, url, data) {
  if (USAR_DATOS_SIMULADOS) {
    return simularPeticion(method, url, data)
  }
  const respuesta = await cliente.request({ method, url, data })
  return respuesta.data
}

export const obtenerOrden = (id) => pedir('get', `/ordenes/${id}/`)
export const actualizarOrden = (id, datos) => pedir('patch', `/ordenes/${id}/`, datos)
export const cambiarEstado = (id, datos) => pedir('post', `/ordenes/${id}/estado/`, datos)
export const agregarRepuesto = (id, datos) => pedir('post', `/ordenes/${id}/repuestos/`, datos)
export const agregarManoObra = (id, datos) => pedir('post', `/ordenes/${id}/mano-obra/`, datos)
export const quitarItem = (id, grupo, item) => pedir('delete', `/ordenes/${id}/${grupo}/${item}/`)
export const enviarPresupuesto = (id) => pedir('post', `/ordenes/${id}/presupuesto/enviar/`, {})
export const reservarRepuestos = (id) => pedir('post', `/ordenes/${id}/reservar/`, {})
export const entregarOrden = (id, datos) => pedir('post', `/ordenes/${id}/entregar/`, datos)
export const anularOrden = (id, datos) => pedir('post', `/ordenes/${id}/anular/`, datos)
export const listarCatalogo = (nombre) => pedir('get', `/${nombre}/`)

async function pedirReal(method, url, data) {
  const respuesta = await cliente.request({ method, url, data })
  return respuesta.data
}

export const devolverRepuesto = (id, item, datos) => pedirReal('post', `/ordenes/${id}/repuestos/${item}/devolver/`, datos)
export const registrarMerma = (id, item, datos) => pedirReal('post', `/ordenes/${id}/repuestos/${item}/merma/`, datos)
export const revertirOrden = (id, datos) => pedirReal('post', `/ordenes/${id}/revertir/`, datos)
export const corregirPlaca = (vehiculoId, placa) =>
  pedirReal('patch', `/vehiculos/${vehiculoId}/corregir-placa/`, { placa })
