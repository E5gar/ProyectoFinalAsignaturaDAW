import { motion, useReducedMotion } from 'motion/react'
import { CURVA } from './curva'

export default function Aparicion({ children, className }) {
  const sinMovimiento = useReducedMotion()

  return (
    <motion.div
      className={className}
      initial={sinMovimiento ? false : { opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.9, ease: CURVA }}
    >
      {children}
    </motion.div>
  )
}
