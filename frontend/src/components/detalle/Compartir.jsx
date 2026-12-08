import { Copy, MessageCircle } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'

export default function Compartir({ orden }) {
  const enlace = `${window.location.origin}/seguimiento/${orden.enlace.token}`
  const digitos = orden.cliente.telefono.replace(/\D/g, '')
  const numero = digitos.length === 9 ? `51${digitos}` : digitos
  const mensaje = `Hola ${orden.cliente.nombre}, revisa el presupuesto de tu vehículo ${orden.vehiculo.placa}: ${enlace}`

  async function copiar() {
    try {
      await navigator.clipboard.writeText(enlace)
      toast('Enlace copiado')
    } catch {
      toast('No se pudo copiar. Selecciona el enlace y cópialo.')
    }
  }

  return (
    <div className="grid gap-2">
      <p className="break-all font-mono text-sm">{enlace}</p>
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" onClick={copiar}>
          <Copy />
          Copiar enlace
        </Button>
        <Button variant="outline" asChild>
          <a href={`https://wa.me/${numero}?text=${encodeURIComponent(mensaje)}`} target="_blank" rel="noreferrer">
            <MessageCircle />
            Enviar por WhatsApp
          </a>
        </Button>
      </div>
    </div>
  )
}
