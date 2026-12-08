import { useState } from 'react'
import Campo from '@/components/Campo'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'

export default function ConfirmarKilometraje({ ultimo, enviando, onCancelar, onConfirmar }) {
  const [motivo, setMotivo] = useState('')

  function enviar(evento) {
    evento.preventDefault()
    onConfirmar(motivo.trim())
  }

  return (
    <Dialog open onOpenChange={(abierto) => !abierto && onCancelar()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Kilometraje menor</DialogTitle>
          <DialogDescription>
            En la última visita se registraron {ultimo} km. Indica el motivo para continuar.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={enviar} className="grid gap-4">
          <Campo id="motivo" etiqueta="Motivo">
            <Textarea id="motivo" required value={motivo} onChange={(evento) => setMotivo(evento.target.value)} />
          </Campo>
          <Button type="submit" disabled={enviando || !motivo.trim()}>
            Confirmar y crear
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}
