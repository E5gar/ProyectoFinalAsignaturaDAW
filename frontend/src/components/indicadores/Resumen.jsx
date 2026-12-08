import { formatearHoras } from '@/utils/horas'

export default function Resumen({ resumen }) {
  const cifras = [
    { nombre: 'Órdenes terminadas', valor: resumen.ordenes_terminadas },
    { nombre: 'Tiempo total', valor: formatearHoras(resumen.promedio_total_horas) },
    { nombre: 'Tiempo detenido', valor: formatearHoras(resumen.promedio_detenido_horas) },
    { nombre: 'Tiempo efectivo', valor: formatearHoras(resumen.promedio_efectivo_horas) },
  ]

  return (
    <dl className="grid grid-cols-2 gap-6 lg:grid-cols-4">
      {cifras.map(({ nombre, valor }) => (
        <div key={nombre} className="border-t-2 border-foreground pt-2">
          <dt className="font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground">{nombre}</dt>
          <dd className="mt-1 text-3xl font-semibold md:text-5xl">{valor}</dd>
        </div>
      ))}
    </dl>
  )
}
