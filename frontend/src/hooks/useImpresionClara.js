import { useEffect } from 'react'

export function useImpresionClara() {
  useEffect(() => {
    const aClaro = () => document.documentElement.classList.remove('dark')
    const aElegido = () =>
      document.documentElement.classList.toggle('dark', localStorage.getItem('tema') === 'oscuro')
    window.addEventListener('beforeprint', aClaro)
    window.addEventListener('afterprint', aElegido)
    return () => {
      window.removeEventListener('beforeprint', aClaro)
      window.removeEventListener('afterprint', aElegido)
    }
  }, [])
}
