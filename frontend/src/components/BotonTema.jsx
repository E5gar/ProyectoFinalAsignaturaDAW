import { Moon, Sun } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useTema } from '@/hooks/useTema'

export default function BotonTema() {
  const { tema, alternarTema } = useTema()

  return (
    <Button
      variant="outline"
      size="icon"
      className="size-11 rounded-full"
      onClick={alternarTema}
      aria-label="Cambiar tema"
    >
      {tema === 'claro' ? <Moon /> : <Sun />}
    </Button>
  )
}
