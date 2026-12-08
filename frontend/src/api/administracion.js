import cliente from '@/api/cliente'

export async function obtenerAlertas() {
  const { data } = await cliente.get('/alertas/')
  return data
}

export async function listarAdmin(catalogo) {
  const { data } = await cliente.get(`/${catalogo}/`, { params: { incluir_inactivos: 1 } })
  return data
}

export async function crearRegistro(catalogo, datos) {
  const { data } = await cliente.post(`/${catalogo}/`, datos)
  return data
}

export async function editarRegistro(catalogo, id, datos) {
  const { data } = await cliente.patch(`/${catalogo}/${id}/`, datos)
  return data
}

export async function desactivarRegistro(catalogo, id) {
  const { data } = await cliente.delete(`/${catalogo}/${id}/`)
  return data
}

export async function ingresarStock(id, datos) {
  const { data } = await cliente.post(`/repuestos/${id}/ingreso/`, datos)
  return data
}
