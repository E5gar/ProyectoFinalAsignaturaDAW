import { Check, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { claveDeItem } from '@/utils/seguimiento'

const OPCIONES = [
  { aprobado: true, nombre: 'Aprobar', Icono: Check },
  { aprobado: false, nombre: 'Rechazar', Icono: X },
]

export default function ListaPresupuesto({ items, decidiendo, elegidas, elegir }) {
  return (
    <ul>
      {items.map((item) => {
        const clave = claveDeItem(item)
        return (
          <li key={clave} className="flex flex-wrap items-center gap-4 border-b-[0.8px] py-4">
            <div className="min-w-0 flex-1 basis-48">
              <p className="font-semibold">{item.descripcion}</p>
              <p className="font-mono text-xs uppercase text-muted-foreground">
                {item.tipo === 'repuesto' ? `Repuesto x ${item.cantidad}` : 'Mano de obra'} · S/ {item.precio}
              </p>
            </div>
            {decidiendo && item.decision === 'pendiente' ? (
              <div role="group" aria-label={`Respuesta para ${item.descripcion}`} className="flex gap-2">
                {OPCIONES.map(({ aprobado, nombre, Icono }) => (
                  <Button
                    key={nombre}
                    type="button"
                    variant={elegidas[clave] === aprobado ? 'default' : 'outline'}
                    aria-pressed={elegidas[clave] === aprobado}
                    onClick={() => elegir(clave, aprobado)}
                  >
                    <Icono aria-hidden="true" />
                    {nombre}
                  </Button>
                ))}
              </div>
            ) : (
              <span className="font-mono text-xs uppercase">{item.decision}</span>
            )}
          </li>
        )
      })}
    </ul>
  )
}
