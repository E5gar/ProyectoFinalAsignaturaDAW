import { Link } from 'react-router-dom'
import Semaforo from '@/components/Semaforo'
import { ESTADOS, ESTADOS_TABLERO } from '@/utils/estados'

export default function TableroOrdenes({ ordenes }) {
  return (
    <div className="flex gap-4 overflow-x-auto pb-4">
      {ESTADOS_TABLERO.map((estado) => {
        const { nombre, Icono } = ESTADOS[estado]
        const columna = ordenes.filter((orden) => orden.estado === estado)

        return (
          <section key={estado} className="w-60 shrink-0">
            <h2 className="flex items-center gap-2 border-b-2 border-foreground pb-2 font-mono text-xs uppercase tracking-[0.12em]">
              <Icono className="size-4" aria-hidden="true" />
              <span className="flex-1">{nombre}</span>
              <span>{columna.length}</span>
            </h2>
            {columna.length === 0 && <p className="py-4 text-sm text-muted-foreground">Sin órdenes</p>}
            <ul>
              {columna.map((orden) => (
                <li key={orden.id} className="border-b-[0.8px]">
                  <Link to={`/ordenes/${orden.id}`} className="grid gap-1 py-4 hover:bg-muted">
                    <p className="font-mono text-sm">{orden.vehiculo.placa}</p>
                    <p className="font-semibold">
                      {orden.vehiculo.marca} {orden.vehiculo.modelo}
                    </p>
                    <p className="text-sm text-muted-foreground">
                      {orden.cliente} · Orden {orden.id}
                    </p>
                    <Semaforo valor={orden.semaforo} />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )
      })}
    </div>
  )
}
