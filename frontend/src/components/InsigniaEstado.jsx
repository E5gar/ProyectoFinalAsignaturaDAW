import { Badge } from '@/components/ui/badge'
import { ESTADOS } from '@/utils/estados'

const VARIANTES = {
  neutro: 'bg-secondary text-foreground',
  curso: 'border-foreground bg-transparent text-foreground',
  final: 'bg-primary text-primary-foreground',
  acento: 'border-destructive bg-transparent text-acento-texto',
}

export default function InsigniaEstado({ estado }) {
  const { nombre, variante, Icono } = ESTADOS[estado]

  return (
    <Badge variant="outline" className={`h-6 font-mono uppercase ${VARIANTES[variante]}`}>
      <Icono aria-hidden="true" />
      {nombre}
    </Badge>
  )
}
