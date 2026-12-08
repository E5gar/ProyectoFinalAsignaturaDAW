import { useState } from 'react'
import Campo from '@/components/Campo'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'

export default function DialogoFormulario({ titulo, ayuda, campos, inicial = {}, ocupado, onCerrar, onEnviar }) {
  const [valores, setValores] = useState(() =>
    Object.fromEntries(campos.map((campo) => [campo.nombre, String(inicial[campo.nombre] ?? '')])),
  )
  const incompleto = campos.some((campo) => campo.requerido && !valores[campo.nombre].trim())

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
          {campos.map(({ nombre, etiqueta, tipo = 'texto', requerido, ...atributos }) => (
            <Campo key={nombre} id={nombre} etiqueta={etiqueta}>
              <Input
                id={nombre}
                required={requerido}
                type={tipo === 'texto' ? 'text' : 'number'}
                step={tipo === 'decimal' ? '0.01' : undefined}
                min={tipo === 'decimal' ? 0 : undefined}
                value={valores[nombre]}
                onChange={(evento) => setValores((actual) => ({ ...actual, [nombre]: evento.target.value }))}
                {...atributos}
              />
            </Campo>
          ))}
          <Button type="submit" disabled={ocupado || incompleto}>
            Guardar
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}
