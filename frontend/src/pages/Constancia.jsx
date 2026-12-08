import { Printer, RotateCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { obtenerOrden } from '@/api/detalle'
import Logo from '@/components/Logo'
import Totales from '@/components/seguimiento/Totales'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useImpresionClara } from '@/hooks/useImpresionClara'
import { mensajeDeError } from '@/utils/errores'
import { formatearFecha } from '@/utils/formato'
import { COMBUSTIBLES, REVISIONES } from '@/utils/recepcion'
import { DIRECCION, TELEFONO } from '@/utils/taller'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

function Dato({ nombre, valor }) {
  return (
    <div>
      <dt className={ETIQUETA}>{nombre}</dt>
      <dd>{valor || 'Sin registrar'}</dd>
    </div>
  )
}

function Firma({ nombre }) {
  return (
    <div className="border-t-[0.8px] pt-2">
      <p className={ETIQUETA}>{nombre}</p>
    </div>
  )
}

function Documento({ id }) {
  const [orden, setOrden] = useState(null)
  const [error, setError] = useState('')

  const cargar = useCallback(
    () =>
      obtenerOrden(id)
        .then((datos) => {
          setOrden(datos)
          setError('')
        })
        .catch((fallo) => setError(mensajeDeError(fallo))),
    [id],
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
  if (!orden) {
    return (
      <div className="grid gap-4" aria-label="Cargando constancia">
        <Skeleton className="h-24 bg-secondary" />
        <Skeleton className="h-64 bg-secondary" />
      </div>
    )
  }

  const { vehiculo, cliente } = orden
  const revisados = Object.entries(orden.checklist ?? {})
    .filter(([, marcado]) => marcado)
    .map(([clave]) => REVISIONES.find((revision) => revision.clave === clave)?.nombre ?? clave)
  const lineas = [
    ...orden.repuestos.map((linea) => ({
      clave: `repuesto-${linea.id}`,
      descripcion: linea.descripcion,
      tipo: `Repuesto x ${linea.cantidad}`,
      precio: linea.precio,
      decision: linea.decision,
    })),
    ...orden.mano_obra.map((linea) => ({
      clave: `mano-${linea.id}`,
      descripcion: linea.descripcion,
      tipo: 'Mano de obra',
      precio: linea.precio,
      decision: linea.decision,
    })),
  ]

  return (
    <>
      <div className="flex flex-wrap items-center gap-2 print:hidden">
        <Button onClick={() => window.print()}>
          <Printer />
          Imprimir
        </Button>
        <Button variant="outline" asChild>
          <Link to={`/ordenes/${orden.id}`}>Volver a la orden</Link>
        </Button>
      </div>

      <article className="mt-8 grid gap-8 print:mt-0">
        <header className="flex flex-wrap items-end justify-between gap-4 border-b-2 border-foreground pb-4">
          <div className="grid gap-2">
            <Logo className="h-8" />
            <p className={ETIQUETA}>{DIRECCION}</p>
            <p className={ETIQUETA}>Tel. {TELEFONO}</p>
          </div>
          <div className="text-right">
            <p className={ETIQUETA}>Constancia de recepción</p>
            <p className="text-2xl font-semibold">Orden {orden.id}</p>
            <p className="font-mono text-sm">{formatearFecha(orden.fecha_ingreso)}</p>
          </div>
        </header>

        <section>
          <h2 className="mb-4 text-xl font-semibold">Vehículo y cliente</h2>
          <dl className="grid gap-4 sm:grid-cols-3">
            <Dato nombre="Placa" valor={vehiculo.placa} />
            <Dato nombre="Vehículo" valor={`${vehiculo.marca} ${vehiculo.modelo}`} />
            <Dato nombre="Cliente" valor={cliente.nombre} />
            <Dato nombre="Teléfono" valor={cliente.telefono} />
            <Dato nombre="Kilometraje" valor={`${orden.kilometraje} km`} />
            <Dato nombre="Combustible" valor={COMBUSTIBLES.find((c) => c.valor === orden.combustible)?.nombre} />
            <Dato nombre="Revisado al recibir" valor={revisados.join(', ')} />
            <Dato nombre="Daños visibles" valor={orden.danios_visibles} />
            <Dato nombre="Objetos dejados" valor={orden.objetos_dejados} />
            <Dato nombre="Entrega prometida" valor={orden.fecha_prometida ? formatearFecha(orden.fecha_prometida) : ''} />
          </dl>
        </section>

        <section className="break-inside-avoid">
          <h2 className="mb-4 text-xl font-semibold">Presupuesto</h2>
          {lineas.length === 0 ? (
            <p className="text-muted-foreground">Todavía no hay repuestos ni trabajos.</p>
          ) : (
            <ul className="border-t-2 border-foreground">
              {lineas.map((linea) => (
                <li key={linea.clave} className="flex items-center gap-4 border-b-[0.8px] py-2">
                  <div className="min-w-0 flex-1">
                    <p>{linea.descripcion}</p>
                    <p className="font-mono text-xs uppercase text-muted-foreground">
                      {linea.tipo} · {linea.decision}
                    </p>
                  </div>
                  <span className="font-mono text-sm">S/ {linea.precio}</span>
                </li>
              ))}
            </ul>
          )}
          <div className="mt-4">
            <Totales totales={orden.totales} />
          </div>
        </section>

        <section className="mt-8 grid break-inside-avoid gap-12 sm:grid-cols-2">
          <Firma nombre="Firma del cliente" />
          <Firma nombre="Firma del taller" />
        </section>

        <p className={`${ETIQUETA} text-center`}>Mecánica Automotriz Todo Racing</p>
      </article>
    </>
  )
}

export default function Constancia() {
  const { id } = useParams()
  useImpresionClara()

  return <Documento key={id} id={id} />
}
