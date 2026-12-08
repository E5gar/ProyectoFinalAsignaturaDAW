import { animate, useReducedMotion } from 'motion/react'
import { useEffect, useState } from 'react'
import { CURVA } from './curva'

export default function Contador({ valor, formato = (cifra) => cifra }) {
  const sinMovimiento = useReducedMotion()
  const animar = !sinMovimiento && typeof valor === 'number'
  const [actual, setActual] = useState(0)

  useEffect(() => {
    if (!animar) return undefined
    const decimales = (String(valor).split('.')[1] ?? '').length
    const controles = animate(0, valor, {
      duration: 1.4,
      ease: CURVA,
      onUpdate: (cifra) => setActual(Number(cifra.toFixed(decimales))),
    })
    return () => controles.stop()
  }, [animar, valor])

  return formato(animar ? actual : valor)
}
