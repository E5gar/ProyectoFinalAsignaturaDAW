import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Marco from '@/components/Marco'
import RutaProtegida from '@/components/RutaProtegida'
import { Toaster } from '@/components/ui/sonner'
import Alertas from '@/pages/Alertas'
import Catalogos from '@/pages/Catalogos'
import Constancia from '@/pages/Constancia'
import DetalleOrden from '@/pages/DetalleOrden'
import Historial from '@/pages/Historial'
import Indicadores from '@/pages/Indicadores'
import Login from '@/pages/Login'
import NuevaOrden from '@/pages/NuevaOrden'
import Ordenes from '@/pages/Ordenes'
import Seguimiento from '@/pages/Seguimiento'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/seguimiento/:token" element={<Seguimiento />} />
        <Route element={<RutaProtegida />}>
          <Route element={<Marco />}>
            <Route path="/ordenes" element={<Ordenes />} />
            <Route element={<RutaProtegida permiso="recepcion" />}>
              <Route path="/ordenes/nueva" element={<NuevaOrden />} />
              <Route path="/vehiculos/:placa" element={<Historial />} />
              <Route path="/ordenes/:id/constancia" element={<Constancia />} />
              <Route path="/alertas" element={<Alertas />} />
            </Route>
            <Route path="/ordenes/:id" element={<DetalleOrden />} />
            <Route element={<RutaProtegida permiso="indicadores" />}>
              <Route path="/indicadores" element={<Indicadores />} />
            </Route>
            <Route element={<RutaProtegida permiso="administrar" />}>
              <Route path="/catalogos" element={<Catalogos />} />
            </Route>
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/ordenes" replace />} />
      </Routes>
      <Toaster />
    </BrowserRouter>
  )
}
