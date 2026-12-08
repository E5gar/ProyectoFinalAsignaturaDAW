import { motion, useReducedMotion } from 'motion/react'
import { CURVA } from './curva'

export default function PalabrasQueSuben({ texto, className }) {
  const sinMovimiento = useReducedMotion()
  const palabras = texto.split(' ')

  return (
    <h1 className={className} aria-label={texto}>
      {palabras.map((palabra, indice) => (
        <span key={indice} aria-hidden="true">
          <span className="inline-block overflow-hidden pb-[0.12em] align-bottom">
            <motion.span
              className="inline-block"
              initial={sinMovimiento ? false : { y: '120%' }}
              animate={{ y: 0 }}
              transition={{ duration: 1, delay: indice * 0.08, ease: CURVA }}
            >
              {palabra}
            </motion.span>
          </span>
          {indice < palabras.length - 1 && ' '}
        </span>
      ))}
    </h1>
  )
}
