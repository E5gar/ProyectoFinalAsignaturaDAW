import { RotateCw } from 'lucide-react'
import { useEffect, useState } from 'react'
import { obtenerIndicadores } from '@/api/indicadores'
import Campo from '@/components/Campo'
import GraficoBahias from '@/components/indicadores/GraficoBahias'
import Resumen from '@/components/indicadores/Resumen'
import TablaBahias from '@/components/indicadores/TablaBahias'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { mensajeDeError } from '@/utils/errores'

const TODO = { desde: '', hasta: '' }

export default function Indicadores() {
  const [fechas, setFechas] = useState(TODO)
  const [rango, setRango] = useState(TODO)
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState('')
  const invertidas = fechas.desde && fechas.hasta && fechas.desde > fechas.hasta

  useEffect(() => {
    let vigente = true
    obtenerIndicadores(rango)
      .then((respuesta) => {
        if (vigente) {
          setDatos(respuesta)
          setError('')
        }
      })
      .catch((fallo) => vigente && setError(mensajeDeError(fallo)))
    return () => {
      vigente = false
    }
  }, [rango])

  function consultar(nuevo) {
    setDatos(null)
    setError('')
    setRango({ ...nuevo })
  }

  function aplicar(evento) {
    evento.preventDefault()
    consultar(fechas)
  }

  function limpiar() {
    setFechas(TODO)
    consultar(TODO)
  }

  const cambiar = (campo) => (evento) => setFechas({ ...fechas, [campo]: evento.target.value })

  return (
    <>
      <p className="font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground">Indicadores</p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        Tiempos por bahía
      </h1>

      <form onSubmit={aplicar} className="mt-8 flex flex-wrap items-end gap-2">
        <div className="w-full sm:w-48">
          <Campo id="desde" etiqueta="Desde">
            <Input id="desde" type="date" value={fechas.desde} onChange={cambiar('desde')} />
          </Campo>
        </div>
        <div className="w-full sm:w-48">
          <Campo id="hasta" etiqueta="Hasta">
            <Input id="hasta" type="date" value={fechas.hasta} onChange={cambiar('hasta')} />
          </Campo>
        </div>
        <Button type="submit" disabled={invertidas}>Aplicar</Button>
        <Button type="button" variant="outline" onClick={limpiar}>Ver todo</Button>
      </form>
      {invertidas && (
        <p role="alert" className="mt-2 text-sm text-acento-texto">
          La fecha inicial no puede ser posterior a la final.
        </p>
      )}

      <div className="mt-12">
        {error ? (
          <div role="alert" className="grid justify-items-start gap-4">
            <p className="text-acento-texto">{error}</p>
            <Button variant="outline" onClick={() => consultar(rango)}>
              <RotateCw />
              Reintentar
            </Button>
          </div>
        ) : !datos ? (
          <div className="grid gap-4" aria-label="Cargando indicadores">
            <Skeleton className="h-24 bg-secondary" />
            <Skeleton className="h-80 bg-secondary" />
          </div>
        ) : (
          <div className="grid gap-12">
            <Resumen resumen={datos.resumen} />
            {datos.resumen.ordenes_terminadas > 0 ? (
              <GraficoBahias bahias={datos.bahias} />
            ) : (
              <p className="text-muted-foreground">Sin datos en el periodo elegido.</p>
            )}
            <TablaBahias bahias={datos.bahias} />
          </div>
        )}
      </div>
    </>
  )
}
