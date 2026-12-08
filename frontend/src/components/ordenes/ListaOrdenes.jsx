import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import InsigniaEstado from '@/components/InsigniaEstado'
import Semaforo from '@/components/Semaforo'
import { formatearFecha } from '@/utils/formato'

export default function ListaOrdenes({ ordenes }) {
  return (
    <ul className="border-t-[0.8px]">
      {ordenes.map((orden) => (
        <li key={orden.id} className="border-b-[0.8px]">
          <Link
            to={`/ordenes/${orden.id}`}
            className="group grid grid-cols-[auto_1fr] items-center gap-4 py-4 hover:bg-muted md:grid-cols-[auto_1.5fr_1fr_14rem]"
          >
            <div className="flex size-20 items-center justify-center rounded-sm bg-secondary font-mono text-sm">
              {orden.vehiculo.placa}
            </div>
            <div className="min-w-0">
              <p className="text-xl font-semibold">
                {orden.vehiculo.marca} {orden.vehiculo.modelo}
              </p>
              <p className="text-sm text-muted-foreground">
                {orden.cliente} · Orden {orden.id}
              </p>
            </div>
            <div className="col-span-2 grid gap-1 md:col-span-1">
              <p className="text-sm">
                {orden.mecanico ?? 'Sin mecánico'} · {orden.bahia ?? 'Sin bahía'}
              </p>
              <p className="font-mono text-xs text-muted-foreground">
                Entrega: {formatearFecha(orden.fecha_prometida)}
              </p>
              <Semaforo valor={orden.semaforo} />
            </div>
            <div className="col-span-2 flex items-center gap-4 md:col-span-1 md:justify-self-end">
              <InsigniaEstado estado={orden.estado} />
              <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" aria-hidden="true" />
            </div>
          </Link>
        </li>
      ))}
    </ul>
  )
}
