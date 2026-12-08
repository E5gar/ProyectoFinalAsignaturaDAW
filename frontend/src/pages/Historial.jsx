import { ArrowRight, RotateCw, Search } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { obtenerHistorial } from '@/api/historial'
import Campo from '@/components/Campo'
import InsigniaEstado from '@/components/InsigniaEstado'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { mensajeDeError } from '@/utils/errores'
import { formatearDia } from '@/utils/formato'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

function Buscador() {
  const navegar = useNavigate()
  const [texto, setTexto] = useState('')

  function buscar(evento) {
    evento.preventDefault()
    const placa = texto.replace(/[\s-]/g, '').toUpperCase()
    if (placa) navegar(`/vehiculos/${placa}`)
  }

  return (
    <form onSubmit={buscar} className="mt-6 flex flex-wrap items-end gap-2">
      <div className="w-full sm:w-60">
        <Campo id="placa" etiqueta="Otra placa">
          <Input id="placa" maxLength={10} value={texto} onChange={(evento) => setTexto(evento.target.value)} />
        </Campo>
      </div>
      <Button type="submit" variant="outline">
        <Search />
        Buscar
      </Button>
    </form>
  )
}

function Visita({ visita }) {
  return (
    <li className="border-b-[0.8px]">
      <Link to={`/ordenes/${visita.id}`} className="grid gap-2 py-4 hover:bg-muted md:grid-cols-[1fr_2fr_auto] md:gap-6">
        <div className="grid content-start justify-items-start gap-2">
          <p className="font-semibold">{formatearDia(visita.fecha_ingreso)}</p>
          <InsigniaEstado estado={visita.estado} />
        </div>
        <div>
          <p>{visita.diagnostico || 'Sin diagnóstico registrado'}</p>
          <p className="text-sm text-muted-foreground">
            Orden {visita.id} · {visita.kilometraje} km · {visita.cliente} · {visita.mecanico ?? 'Sin mecánico'}
          </p>
          {visita.fecha_entrega && (
            <p className="text-sm text-muted-foreground">Entregado el {formatearDia(visita.fecha_entrega)}</p>
          )}
        </div>
        <p className="flex items-center gap-2 font-mono">
          S/ {visita.total}
          <ArrowRight aria-hidden="true" className="size-4" />
        </p>
      </Link>
    </li>
  )
}

function Contenido({ placa }) {
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState('')

  const cargar = useCallback(
    () =>
      obtenerHistorial(placa)
        .then((respuesta) => {
          setDatos(respuesta)
          setError('')
        })
        .catch((fallo) => setError(mensajeDeError(fallo))),
    [placa],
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
  if (!datos) {
    return (
      <div className="grid gap-4" aria-label="Cargando historial">
        <Skeleton className="h-20 bg-secondary" />
        <Skeleton className="h-20 bg-secondary" />
      </div>
    )
  }

  const { vehiculo, visitas } = datos

  return (
    <>
      <p className="text-xl font-semibold">
        {vehiculo.marca} {vehiculo.modelo} {vehiculo.anio}
      </p>
      <p className={`${ETIQUETA} mt-8`}>Visitas: {visitas.length}</p>
      {visitas.length === 0 ? (
        <p className="mt-4 text-muted-foreground">Este vehículo todavía no tiene visitas.</p>
      ) : (
        <ul className="mt-2 border-t-2 border-foreground">
          {visitas.map((visita) => (
            <Visita key={visita.id} visita={visita} />
          ))}
        </ul>
      )}
    </>
  )
}

export default function Historial() {
  const { placa } = useParams()

  return (
    <>
      <p className={ETIQUETA}>Historial del vehículo</p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        {placa.toUpperCase()}
      </h1>
      <Buscador key={`buscador-${placa}`} />
      <div className="mt-8">
        <Contenido key={placa} placa={placa} />
      </div>
    </>
  )
}
