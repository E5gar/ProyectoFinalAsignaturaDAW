import { useEffect, useState } from 'react'

const CLAVE_TEMA = 'tema'

export function useTema() {
  const [tema, setTema] = useState(() => localStorage.getItem(CLAVE_TEMA) ?? 'claro')

  useEffect(() => {
    document.documentElement.classList.toggle('dark', tema === 'oscuro')
    localStorage.setItem(CLAVE_TEMA, tema)
  }, [tema])

  const alternarTema = () => setTema((actual) => (actual === 'claro' ? 'oscuro' : 'claro'))

  return { tema, alternarTema }
}
