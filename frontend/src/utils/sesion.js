import { CLAVE_TOKEN } from '@/api/cliente'

const CLAVE_USUARIO = 'usuario'

export function guardarSesion({ token, rol, usuario, nombre }) {
  localStorage.setItem(CLAVE_TOKEN, token)
  localStorage.setItem(CLAVE_USUARIO, JSON.stringify({ rol, usuario, nombre }))
}

export function haySesion() {
  return Boolean(localStorage.getItem(CLAVE_TOKEN))
}

export function obtenerUsuario() {
  return JSON.parse(localStorage.getItem(CLAVE_USUARIO) ?? 'null')
}

export function cerrarSesion() {
  localStorage.removeItem(CLAVE_TOKEN)
  localStorage.removeItem(CLAVE_USUARIO)
}
