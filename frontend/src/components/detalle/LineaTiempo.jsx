import { ESTADOS } from '@/utils/estados'
import { formatearFecha } from '@/utils/formato'

export default function LineaTiempo({ historial }) {
  return (
    <ol className="ml-1 border-l-[0.8px]">
      {historial.map((hito, indice) => (
        <li key={indice} className="relative pb-4 pl-6">
          <span className="absolute -left-1 top-2 size-2 rounded-full bg-foreground" />
          <p className="font-semibold">{ESTADOS[hito.estado].nombre}</p>
          <p className="font-mono text-xs text-muted-foreground">{formatearFecha(hito.fecha)}</p>
          {hito.motivo && <p className="text-sm text-muted-foreground">{hito.motivo}</p>}
        </li>
      ))}
    </ol>
  )
}
