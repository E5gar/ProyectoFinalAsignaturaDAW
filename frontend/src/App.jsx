import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Marco from '@/components/Marco'
import RutaProtegida from '@/components/RutaProtegida'
import Login from '@/pages/Login'
import Ordenes from '@/pages/Ordenes'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<RutaProtegida />}>
          <Route element={<Marco />}>
            <Route path="/ordenes" element={<Ordenes />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/ordenes" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
