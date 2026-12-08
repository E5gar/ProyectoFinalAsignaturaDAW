import { useState } from 'react'
import Campo from '@/components/Campo'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'

export default function DialogoDatos({ titulo, ayuda, campos, ocupado, onCerrar, onEnviar }) {
  const [valores, setValores] = useState(() => Object.fromEntries(campos.map((campo) => [campo.nombre, ''])))
  const incompleto = campos.some((campo) => !valores[campo.nombre].trim())

  async function enviar(evento) {
    evento.preventDefault()
    if (await onEnviar(valores)) onCerrar()
  }

  return (
    <Dialog open onOpenChange={(abierto) => !abierto && onCerrar()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{titulo}</DialogTitle>
          <DialogDescription>{ayuda}</DialogDescription>
        </DialogHeader>
        <form onSubmit={enviar} className="grid gap-4">
          {campos.map(({ nombre, etiqueta, ...atributos }) => (
            <Campo key={nombre} id={nombre} etiqueta={etiqueta}>
              <Input
                id={nombre}
                required
                value={valores[nombre]}
                onChange={(evento) => setValores((actual) => ({ ...actual, [nombre]: evento.target.value }))}
                {...atributos}
              />
            </Campo>
          ))}
          <Button type="submit" disabled={ocupado || incompleto}>
            Confirmar
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}
