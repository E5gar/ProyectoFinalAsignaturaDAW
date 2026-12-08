import { RotateCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { obtenerAlertas } from '@/api/administracion'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { mensajeDeError } from '@/utils/errores'
import { formatearFecha } from '@/utils/formato'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

const dias = (cantidad) => `${cantidad} ${cantidad === 1 ? 'día' : 'días'}`

function Grupo({ titulo, cantidad, vacio, children }) {
  return (
    <section className="mt-12 border-t-[0.8px] pt-8">
      <h2 className="mb-4 text-xl font-semibold">
        {titulo} ({cantidad})
      </h2>
      {cantidad === 0 ? <p className="text-muted-foreground">{vacio}</p> : <ul>{children}</ul>}
    </section>
  )
}

function FilaOrden({ orden, detalle }) {
  return (
    <li className="border-b-[0.8px]">
      <Link
        to={`/ordenes/${orden.id}`}
        className="grid gap-1 py-4 hover:bg-muted md:grid-cols-[8rem_1fr_auto] md:items-center md:gap-6"
      >
        <p className="font-mono">{orden.placa}</p>
        <div>
          <p className="font-semibold">{orden.cliente}</p>
          <p className="text-sm text-muted-foreground">
            Orden {orden.id} · Tel. {orden.telefono}
          </p>
        </div>
        <p className="text-sm">{detalle}</p>
      </Link>
    </li>
  )
}

function Contenido() {
  const [alertas, setAlertas] = useState(null)
  const [error, setError] = useState('')

  const cargar = useCallback(
    () =>
      obtenerAlertas()
        .then((datos) => {
          setAlertas(datos)
          setError('')
        })
        .catch((fallo) => setError(mensajeDeError(fallo))),
    [],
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
  if (!alertas) {
    return (
      <div className="grid gap-4" aria-label="Cargando alertas">
        <Skeleton className="h-24 bg-secondary" />
        <Skeleton className="h-48 bg-secondary" />
      </div>
    )
  }

  const { resumen, stock_bajo, presupuestos_sin_respuesta, listos_sin_recoger } = alertas
  const cifras = [
    { nombre: 'Stock bajo', valor: resumen.stock_bajo },
    { nombre: 'Presupuestos sin respuesta', valor: resumen.presupuestos_sin_respuesta },
    { nombre: 'Listos sin recoger', valor: resumen.listos_sin_recoger },
  ]

  return (
    <>
      <dl className="grid gap-6 sm:grid-cols-3">
        {cifras.map(({ nombre, valor }) => (
          <div key={nombre} className="border-t-2 border-foreground pt-2">
            <dt className={ETIQUETA}>{nombre}</dt>
            <dd className="mt-1 text-3xl font-semibold md:text-5xl">{valor}</dd>
          </div>
        ))}
      </dl>
      {resumen.total === 0 && <p className="mt-8 text-muted-foreground">No hay nada pendiente por ahora.</p>}

      <Grupo titulo="Repuestos con stock bajo" cantidad={stock_bajo.length} vacio="Todos los repuestos están sobre su mínimo.">
        {stock_bajo.map((repuesto) => (
          <li key={repuesto.id} className="grid gap-1 border-b-[0.8px] py-4 md:grid-cols-[8rem_1fr_auto] md:items-center md:gap-6">
            <p className="font-mono">{repuesto.codigo}</p>
            <p className="font-semibold">{repuesto.nombre}</p>
            <p className="text-sm">
              Stock {repuesto.stock} · mínimo {repuesto.stock_minimo}
            </p>
          </li>
        ))}
      </Grupo>

      <Grupo
        titulo="Presupuestos sin respuesta"
        cantidad={presupuestos_sin_respuesta.length}
        vacio="Ningún cliente tiene un presupuesto esperando respuesta."
      >
        {presupuestos_sin_respuesta.map((orden) => (
          <FilaOrden
            key={orden.id}
            orden={orden}
            detalle={`Enviado ${formatearFecha(orden.presupuesto_enviado_en)} · ${dias(orden.dias_sin_respuesta)} sin respuesta`}
          />
        ))}
      </Grupo>

      <Grupo titulo="Vehículos listos sin recoger" cantidad={listos_sin_recoger.length} vacio="No hay vehículos esperando ser recogidos.">
        {listos_sin_recoger.map((orden) => (
          <FilaOrden
            key={orden.id}
            orden={orden}
            detalle={`Listo desde ${formatearFecha(orden.listo_en)} · ${dias(orden.dias_sin_recoger)} sin recoger`}
          />
        ))}
      </Grupo>
    </>
  )
}

export default function Alertas() {
  return (
    <>
      <p className={ETIQUETA}>Alertas</p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        Lo que necesita atención
      </h1>
      <div className="mt-8">
        <Contenido />
      </div>
    </>
  )
}
