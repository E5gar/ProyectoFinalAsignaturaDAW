import { obtenerUsuario } from '@/utils/sesion'

const PERMISOS = {
  ADMIN: ['recepcion', 'taller', 'indicadores', 'administrar'],
  RECEPCION: ['recepcion'],
  MECANICO: ['taller'],
}

export const puede = (permiso) => PERMISOS[obtenerUsuario()?.rol]?.includes(permiso) ?? false
