import { formatearHoras } from '@/utils/horas'

const COLUMNAS = [
  { nombre: 'Terminadas', leer: (bahia) => bahia.ordenes_terminadas },
  { nombre: 'Total', leer: (bahia) => formatearHoras(bahia.promedio_total_horas) },
  { nombre: 'Detenido', leer: (bahia) => formatearHoras(bahia.promedio_detenido_horas) },
  { nombre: 'Efectivo', leer: (bahia) => formatearHoras(bahia.promedio_efectivo_horas) },
]

export default function TablaBahias({ bahias }) {
  return (
    <ul>
      {bahias.map((bahia) => (
        <li key={bahia.id} className="grid gap-2 border-b-[0.8px] py-4 md:grid-cols-[1fr_3fr]">
          <p className="font-semibold">{bahia.nombre}</p>
          <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {COLUMNAS.map(({ nombre, leer }) => (
              <div key={nombre}>
                <dt className="font-mono text-xs uppercase text-muted-foreground">{nombre}</dt>
                <dd className="font-mono">{leer(bahia)}</dd>
              </div>
            ))}
          </dl>
        </li>
      ))}
    </ul>
  )
}
