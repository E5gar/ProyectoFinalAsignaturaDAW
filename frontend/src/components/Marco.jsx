import { LogOut } from 'lucide-react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import BotonTema from '@/components/BotonTema'
import { Button } from '@/components/ui/button'
import { cerrarSesion, obtenerUsuario } from '@/utils/sesion'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

export default function Marco() {
  const navegar = useNavigate()

  function salir() {
    cerrarSesion()
    navegar('/login', { replace: true })
  }

  return (
    <div className="flex min-h-svh flex-col">
      <header className="sticky top-0 z-10 border-b-[0.8px] bg-background">
        <div className="mx-auto flex h-14 max-w-[1224px] items-center justify-between gap-4 px-6 lg:px-16">
          <span className="font-semibold">Todo Racing</span>
          <nav>
            <NavLink to="/ordenes" className={`${ETIQUETA} aria-[current=page]:text-foreground`}>
              Órdenes
            </NavLink>
          </nav>
          <div className="flex items-center gap-2">
            <span className="hidden text-sm text-muted-foreground sm:inline">{obtenerUsuario()?.nombre}</span>
            <BotonTema />
            <Button variant="outline" size="icon" className="rounded-full" onClick={salir} aria-label="Cerrar sesión">
              <LogOut />
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-[1224px] flex-1 px-6 py-8 lg:px-16">
        <Outlet />
      </main>

      <footer className="border-t-[0.8px]">
        <div className="mx-auto flex max-w-[1224px] flex-wrap justify-between gap-2 px-6 py-4 lg:px-16">
          <span className={ETIQUETA}>El Tambo, Huancayo</span>
          <span className={ETIQUETA}>Órdenes de servicio</span>
        </div>
      </footer>
    </div>
  )
}
