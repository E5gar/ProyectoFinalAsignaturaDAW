import { motion, useReducedMotion } from 'motion/react'
import { CURVA } from '@/components/animacion/curva'
import { ESTADOS } from '@/utils/estados'
import { formatearFecha } from '@/utils/formato'

export default function LineaTiempo({ historial, animada = false }) {
  const sinMovimiento = useReducedMotion()
  const enCascada = animada && !sinMovimiento

  return (
    <ol className="ml-1 border-l-[0.8px]">
      {historial.map((hito, indice) => (
        <motion.li
          key={indice}
          className="relative pb-4 pl-6"
          initial={enCascada ? { opacity: 0, y: 16 } : false}
          whileInView={enCascada ? { opacity: 1, y: 0 } : undefined}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: indice * 0.08, ease: CURVA }}
        >
          <span className="absolute -left-1 top-2 size-2 rounded-full bg-foreground" />
          <p className="font-semibold">{ESTADOS[hito.estado].nombre}</p>
          <p className="font-mono text-xs text-muted-foreground">{formatearFecha(hito.fecha)}</p>
          {hito.motivo && <p className="text-sm text-muted-foreground">{hito.motivo}</p>}
        </motion.li>
      ))}
    </ol>
  )
}
