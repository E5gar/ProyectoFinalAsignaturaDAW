import { CircleCheck, Clock, TriangleAlert } from 'lucide-react'

const NIVELES = {
  verde: { texto: 'A tiempo', color: 'text-verde', Icono: CircleCheck },
  amarillo: { texto: 'Por vencer', color: 'text-ocre', Icono: Clock },
  rojo: { texto: 'Atrasada', color: 'text-acento-texto', Icono: TriangleAlert },
}

export default function Semaforo({ valor }) {
  if (!valor) {
    return null
  }
  const { texto, color, Icono } = NIVELES[valor]

  return (
    <span className={`inline-flex items-center gap-1 text-sm ${color}`}>
      <Icono className="size-4" aria-hidden="true" />
      {texto}
    </span>
  )
}
