import { LogOut } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import BotonTema from '@/components/BotonTema'
import { Button } from '@/components/ui/button'
import { cerrarSesion, obtenerUsuario } from '@/utils/sesion'

export default function Ordenes() {
  const navegar = useNavigate()

  function salir() {
    cerrarSesion()
    navegar('/login', { replace: true })
  }

  return (
    <main className="mx-auto max-w-[1224px] px-6 py-12 lg:px-16">
      <div className="flex justify-end gap-2">
        <BotonTema />
        <Button variant="outline" size="icon" className="rounded-full" onClick={salir} aria-label="Cerrar sesión">
          <LogOut />
        </Button>
      </div>
      <p className="font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground">Órdenes de servicio</p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        Todo el taller, en un solo lugar
      </h1>
      <p className="mt-8 text-muted-foreground">Hola, {obtenerUsuario()?.nombre}. La lista de órdenes llega en la siguiente rama.</p>
    </main>
  )
}
