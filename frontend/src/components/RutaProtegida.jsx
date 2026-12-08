import { Navigate, Outlet } from 'react-router-dom'
import { puede } from '@/utils/permisos'
import { haySesion } from '@/utils/sesion'

export default function RutaProtegida({ permiso }) {
  if (!haySesion()) return <Navigate to="/login" replace />
  if (permiso && !puede(permiso)) return <Navigate to="/ordenes" replace />
  return <Outlet />
}
