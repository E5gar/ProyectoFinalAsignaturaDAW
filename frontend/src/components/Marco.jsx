import { LogOut, Menu } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import BotonTema from '@/components/BotonTema'
import Logo from '@/components/Logo'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { puede } from '@/utils/permisos'
import { cerrarSesion, obtenerUsuario } from '@/utils/sesion'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'
const SECCIONES = [
  { ruta: '/ordenes', nombre: 'Órdenes' },
  { ruta: '/alertas', nombre: 'Alertas', permiso: 'recepcion' },
  { ruta: '/indicadores', nombre: 'Indicadores', permiso: 'indicadores' },
  { ruta: '/catalogos', nombre: 'Catálogos', permiso: 'administrar' },
]

function Enlaces({ alElegir }) {
  return SECCIONES.filter(({ permiso }) => !permiso || puede(permiso)).map(({ ruta, nombre }) => (
    <NavLink key={ruta} to={ruta} onClick={alElegir} className={`${ETIQUETA} py-2 aria-[current=page]:text-foreground`}>
      {nombre}
    </NavLink>
  ))
}

export default function Marco() {
  const navegar = useNavigate()
  const [abierto, setAbierto] = useState(false)

  function salir() {
    cerrarSesion()
    navegar('/login', { replace: true })
  }

  return (
    <div className="flex min-h-svh flex-col">
      <header className="sticky top-0 z-10 border-b-[0.8px] bg-background print:hidden">
        <div className="mx-auto flex h-14 max-w-[1224px] items-center justify-between gap-4 px-6 lg:px-16">
          <div className="flex items-center gap-2">
            <Sheet open={abierto} onOpenChange={setAbierto}>
              <SheetTrigger asChild>
                <Button variant="outline" size="icon" className="md:hidden" aria-label="Abrir menú">
                  <Menu />
                </Button>
              </SheetTrigger>
              <SheetContent side="right" aria-describedby={undefined}>
                <div className="grid justify-items-start gap-4 p-6">
                  <SheetTitle>Todo Racing</SheetTitle>
                  <nav className="grid gap-2">
                    <Enlaces alElegir={() => setAbierto(false)} />
                  </nav>
                </div>
              </SheetContent>
            </Sheet>
            <Logo className="h-4" />
          </div>
          <nav className="hidden gap-8 md:flex">
            <Enlaces />
          </nav>
          <div className="flex items-center gap-2">
            <span className="hidden text-sm text-muted-foreground lg:inline">{obtenerUsuario()?.nombre}</span>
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

      <footer className="border-t-[0.8px] print:hidden">
        <div className="mx-auto flex max-w-[1224px] flex-wrap justify-between gap-2 px-6 py-4 lg:px-16">
          <span className={ETIQUETA}>El Tambo, Huancayo</span>
          <span className={ETIQUETA}>Órdenes de servicio</span>
        </div>
      </footer>
    </div>
  )
}
