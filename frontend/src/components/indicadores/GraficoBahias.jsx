import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from 'recharts'
import {
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
} from '@/components/ui/chart'

const SERIES = {
  promedio_total_horas: { label: 'Total (h)', color: 'var(--chart-1)' },
  promedio_detenido_horas: { label: 'Detenido (h)', color: 'var(--chart-2)' },
  promedio_efectivo_horas: { label: 'Efectivo (h)', color: 'var(--chart-3)' },
}

export default function GraficoBahias({ bahias }) {
  return (
    <ChartContainer config={SERIES} className="aspect-auto h-80 w-full">
      <BarChart data={bahias} margin={{ left: 0, right: 0 }} accessibilityLayer>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="nombre" tickLine={false} />
        <YAxis width={32} tickLine={false} axisLine={false} />
        <ChartTooltip content={<ChartTooltipContent />} />
        <ChartLegend itemSorter={null} content={<ChartLegendContent />} />
        {Object.keys(SERIES).map((clave) => (
          <Bar
            key={clave}
            dataKey={clave}
            fill={`var(--color-${clave})`}
            stroke={clave === 'promedio_efectivo_horas' ? 'var(--foreground)' : undefined}
            radius={1}
            maxBarSize={48}
            isAnimationActive={false}
          />
        ))}
      </BarChart>
    </ChartContainer>
  )
}
