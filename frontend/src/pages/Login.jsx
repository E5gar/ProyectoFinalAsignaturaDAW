import { ArrowUpRight } from 'lucide-react'
import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { iniciarSesion } from '@/api/auth'
import BotonTema from '@/components/BotonTema'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { mensajeDeError } from '@/utils/errores'
import Logo from '@/components/Logo'
import { guardarSesion, haySesion } from '@/utils/sesion'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

export default function Login() {
  const navegar = useNavigate()
  const [usuario, setUsuario] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [fotoFallida, setFotoFallida] = useState(false)

  if (haySesion()) {
    return <Navigate to="/ordenes" replace />
  }

  async function ingresar(evento) {
    evento.preventDefault()
    setError('')
    setEnviando(true)
    try {
      guardarSesion(await iniciarSesion({ usuario, clave }))
      navegar('/ordenes', { replace: true })
    } catch (fallo) {
      setError(mensajeDeError(fallo))
      setEnviando(false)
    }
  }

  return (
    <div className="flex min-h-svh flex-col">
      <header className="sticky top-0 border-b-[0.8px] bg-background">
        <div className="mx-auto flex h-[76px] max-w-[1224px] items-center justify-between gap-4 px-6 lg:px-16">
          <div className="flex items-center gap-3">
            <Logo variante="emblema" className="h-13" />
            <span className="font-semibold">Mecánica Automotriz</span>
          </div>
          <BotonTema />
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-[1224px] flex-1 items-center gap-12 px-6 py-12 md:grid-cols-[1fr_1.2fr] lg:px-16">
        <section>
          <p className={ETIQUETA}>Ingreso del personal</p>
          <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
            Cada auto, bien visto
          </h1>

          <form onSubmit={ingresar} className="mt-8 grid max-w-sm gap-4">
            <div className="grid gap-2">
              <Label htmlFor="usuario" className={ETIQUETA}>Usuario</Label>
              <Input
                id="usuario"
                autoComplete="username"
                required
                value={usuario}
                onChange={(evento) => setUsuario(evento.target.value)}
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="clave" className={ETIQUETA}>Contraseña</Label>
              <Input
                id="clave"
                type="password"
                autoComplete="current-password"
                required
                value={clave}
                onChange={(evento) => setClave(evento.target.value)}
              />
            </div>
            <p role="alert" className="min-h-6 text-sm text-acento-texto">{error}</p>
            <Button type="submit" disabled={enviando} className="group justify-between px-4">
              {enviando ? 'Ingresando' : 'Ingresar'}
              <span className="flex size-7 items-center justify-center rounded-full bg-primary-foreground text-primary">
                <ArrowUpRight className="transition-transform duration-500 group-hover:rotate-45 motion-reduce:transition-none" />
              </span>
            </Button>
          </form>
        </section>

        <div className="hidden aspect-[4/3] overflow-hidden rounded-sm bg-secondary md:block">
          {!fotoFallida && (
            <img
              src="/img/login.jpg"
              alt="Trabajo en un taller mecánico"
              className="size-full object-cover"
              onError={() => setFotoFallida(true)}
            />
          )}
        </div>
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
