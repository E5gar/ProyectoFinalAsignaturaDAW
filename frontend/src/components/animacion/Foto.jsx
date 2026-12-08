import { motion, useMotionValue, useReducedMotion, useScroll, useSpring, useTransform } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { cn } from '@/lib/utils'
import { CURVA } from './curva'

const ALCANCE = 28

function useSeguirCursor(activo) {
  const x = useMotionValue(0)
  const y = useMotionValue(0)
  const suaveX = useSpring(x, { stiffness: 60, damping: 20 })
  const suaveY = useSpring(y, { stiffness: 60, damping: 20 })

  useEffect(() => {
    if (!activo) return undefined
    function mover(evento) {
      x.set((evento.clientX / window.innerWidth - 0.5) * 2 * ALCANCE)
      y.set((evento.clientY / window.innerHeight - 0.5) * 2 * ALCANCE)
    }
    window.addEventListener('pointermove', mover)
    return () => window.removeEventListener('pointermove', mover)
  }, [activo, x, y])

  return { x: suaveX, y: suaveY, scale: 1.16 }
}

export default function Foto({ src, alt, efecto, className }) {
  const [fallida, setFallida] = useState(false)
  const marco = useRef(null)
  const sinMovimiento = useReducedMotion()
  const cursor = useSeguirCursor(efecto === 'cursor' && !sinMovimiento)
  const { scrollYProgress } = useScroll({ target: marco, offset: ['start end', 'end start'] })
  const desplazamiento = useTransform(scrollYProgress, [0, 1], ['-10%', '10%'])
  const estilo = efecto === 'cursor' ? cursor : { y: desplazamiento, scale: 1.25 }

  return (
    <div ref={marco} className={cn('aspect-[4/3] overflow-hidden rounded-sm bg-secondary', className)}>
      {!fallida && (
        <motion.div
          className="size-full"
          initial={sinMovimiento ? false : { clipPath: 'inset(0% 0% 100% 0%)' }}
          animate={{ clipPath: 'inset(0% 0% 0% 0%)' }}
          transition={{ duration: 1.2, ease: CURVA }}
        >
          <motion.img
            src={src}
            alt={alt}
            className="size-full object-cover"
            style={sinMovimiento ? undefined : estilo}
            onError={() => setFallida(true)}
          />
        </motion.div>
      )}
    </div>
  )
}
