import { Navigate, Outlet } from 'react-router-dom'
import { haySesion } from '@/utils/sesion'

export default function RutaProtegida() {
  return haySesion() ? <Outlet /> : <Navigate to="/login" replace />
}
