import Contador from '@/components/animacion/Contador'
import { formatearHoras } from '@/utils/horas'

export default function Resumen({ resumen }) {
  const cifras = [
    { nombre: 'Órdenes terminadas', valor: resumen.ordenes_terminadas },
    { nombre: 'Promedio total', valor: resumen.promedio_total_horas, formato: formatearHoras },
    { nombre: 'Promedio detenido', valor: resumen.promedio_detenido_horas, formato: formatearHoras },
    { nombre: 'Promedio efectivo', valor: resumen.promedio_efectivo_horas, formato: formatearHoras },
  ]

  return (
    <dl className="grid grid-cols-2 gap-6 lg:grid-cols-4">
      {cifras.map(({ nombre, valor, formato }) => (
        <div key={nombre} className="border-t-2 border-foreground pt-2">
          <dt className="font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground">{nombre}</dt>
          <dd className="mt-1 text-3xl font-semibold md:text-5xl">
            <Contador valor={valor} formato={formato} />
          </dd>
        </div>
      ))}
    </dl>
  )
}
