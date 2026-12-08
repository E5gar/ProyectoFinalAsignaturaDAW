import cliente from '@/api/cliente'
import { ORDENES_SIMULADAS } from '@/api/simulados/ordenes'

const USAR_DATOS_SIMULADOS = import.meta.env.VITE_DATOS_SIMULADOS === 'true'

function normalizar(texto) {
  return texto.toLowerCase().replace(/[-\s]/g, '')
}

function simularLista({ estado, buscar }) {
  const estados = estado ? estado.split(',') : null
  const termino = normalizar(buscar ?? '')
  return ORDENES_SIMULADAS.filter(
    (orden) =>
      (!estados || estados.includes(orden.estado)) &&
      (!termino ||
        [orden.vehiculo.placa, orden.cliente, String(orden.id)].some((campo) =>
          normalizar(campo).includes(termino),
        )),
  )
}

export async function listarOrdenes({ estado, buscar }) {
  if (USAR_DATOS_SIMULADOS) {
    return simularLista({ estado, buscar })
  }
  const { data } = await cliente.get('/ordenes/', {
    params: { estado: estado || undefined, buscar: buscar || undefined },
  })
  return data
}
