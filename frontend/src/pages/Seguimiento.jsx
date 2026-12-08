import { RotateCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { obtenerSeguimiento } from '@/api/seguimiento'
import Aparicion from '@/components/animacion/Aparicion'
import Foto from '@/components/animacion/Foto'
import BotonTema from '@/components/BotonTema'
import LineaTiempo from '@/components/detalle/LineaTiempo'
import InsigniaEstado from '@/components/InsigniaEstado'
import Presupuesto from '@/components/seguimiento/Presupuesto'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { mensajeDeError } from '@/utils/errores'
import Logo from '@/components/Logo'
import { formatearFecha } from '@/utils/formato'
import { avisoDe } from '@/utils/seguimiento'
import { DIRECCION, ENLACE_TELEFONO, TELEFONO } from '@/utils/taller'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

function Seccion({ titulo, children }) {
  return (
    <section className="mt-12 border-t-[0.8px] pt-12 md:mt-24 md:pt-24">
      <h2 className="mb-6 text-2xl font-semibold">{titulo}</h2>
      {children}
    </section>
  )
}

function Contenido({ token }) {
  const [seguimiento, setSeguimiento] = useState(null)
  const [error, setError] = useState('')

  const cargar = useCallback(
    () =>
      obtenerSeguimiento(token)
        .then((datos) => {
          setSeguimiento(datos)
          setError('')
        })
        .catch((fallo) => setError(mensajeDeError(fallo))),
    [token],
  )

  useEffect(() => {
    cargar()
  }, [cargar])

  if (error) {
    return (
      <div role="alert" className="grid justify-items-start gap-4">
        <p className="text-acento-texto">{error}</p>
        <Button variant="outline" onClick={cargar}>
          <RotateCw />
          Reintentar
        </Button>
      </div>
    )
  }
  if (!seguimiento) {
    return (
      <div className="grid gap-4" aria-label="Cargando seguimiento">
        <Skeleton className="h-32 bg-secondary" />
        <Skeleton className="h-48 bg-secondary" />
      </div>
    )
  }

  return (
    <Aparicion>
      <div className="grid items-center gap-12 lg:grid-cols-2">
        <section>
          <p className={ETIQUETA}>Seguimiento de tu vehículo</p>
          <h1 className="mt-2 text-[clamp(3rem,10vw,6rem)] font-semibold leading-none tracking-[-0.02em]">
            {seguimiento.placa}
          </h1>
          <div className="my-6">
            <InsigniaEstado estado={seguimiento.estado} />
          </div>
          <p className="max-w-xl text-lg" aria-live="polite">{avisoDe(seguimiento)}</p>
          <dl className="mt-6 flex flex-wrap gap-8">
            {seguimiento.fecha_prometida && (
              <div>
                <dt className={ETIQUETA}>Entrega prometida</dt>
                <dd>{formatearFecha(seguimiento.fecha_prometida)}</dd>
              </div>
            )}
            {seguimiento.puede_decidir && seguimiento.vence_en && (
              <div>
                <dt className={ETIQUETA}>Presupuesto válido hasta</dt>
                <dd>{formatearFecha(seguimiento.vence_en)}</dd>
              </div>
            )}
          </dl>
          {seguimiento.notas_cliente && (
            <p className="mt-6 max-w-xl border-l-2 border-foreground pl-4">{seguimiento.notas_cliente}</p>
          )}
        </section>
        <Foto src="/img/seguimiento.jpg" alt="Vehículo en revisión en el taller" efecto="scroll" />
      </div>

      {seguimiento.items.length > 0 && (
        <Seccion titulo="Presupuesto">
          <Presupuesto token={token} seguimiento={seguimiento} actualizar={setSeguimiento} recargar={cargar} />
        </Seccion>
      )}

      <Seccion titulo="Avance">
        <LineaTiempo historial={seguimiento.historial} animada />
      </Seccion>
    </Aparicion>
  )
}

export default function Seguimiento() {
  const { token } = useParams()

  return (
    <div className="flex min-h-svh flex-col">
      <header className="sticky top-0 z-10 border-b-[0.8px] bg-background">
        <div className="mx-auto flex h-[76px] max-w-[1224px] items-center justify-between gap-4 px-6 lg:px-16">
          <div className="flex items-center gap-3">
            <Logo variante="emblema" className="h-13" />
            <span className="font-semibold">Mecánica Automotriz</span>
          </div>
          <BotonTema />
        </div>
      </header>

      <main className="mx-auto w-full max-w-[1224px] flex-1 px-6 py-12 md:py-24 lg:px-16">
        <Contenido key={token} token={token} />
      </main>

      <footer className="border-t-[0.8px]">
        <div className="mx-auto flex max-w-[1224px] flex-wrap justify-between gap-2 px-6 py-4 lg:px-16">
          <span className={ETIQUETA}>{DIRECCION}</span>
          <a href={ENLACE_TELEFONO} className={`${ETIQUETA} underline`}>
            Tel. {TELEFONO}
          </a>
        </div>
      </footer>
    </div>
  )
}
