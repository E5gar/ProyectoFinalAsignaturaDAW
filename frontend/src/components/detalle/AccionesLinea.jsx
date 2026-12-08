import { PackageX, Undo2 } from 'lucide-react'
import { useState } from 'react'
import { devolverRepuesto, registrarMerma } from '@/api/detalle'
import DialogoFormulario from '@/components/DialogoFormulario'
import { Button } from '@/components/ui/button'
import { puede } from '@/utils/permisos'

const ESTADOS_DEVOLUCION = ['APROBADO', 'EN_REPARACION']

export default function AccionesLinea({ orden, linea, ocupado, ejecutar }) {
  const [dialogo, setDialogo] = useState(null)
  const aplica =
    puede('taller') && linea.grupo === 'repuestos' && !linea.aporta_cliente && linea.decision === 'aprobado'
  const devuelve = aplica && ESTADOS_DEVOLUCION.includes(orden.estado)
  const mermable = aplica && orden.estado === 'EN_REPARACION'

  if (!devuelve && !mermable) return null

  const campoCantidad = {
    nombre: 'cantidad',
    etiqueta: 'Cantidad',
    tipo: 'entero',
    min: 1,
    max: linea.cantidad,
    requerido: true,
  }

  return (
    <>
      {devuelve && (
        <Button
          variant="ghost"
          size="icon"
          disabled={ocupado}
          title="Devolver al stock"
          aria-label={`Devolver ${linea.descripcion} al stock`}
          onClick={() => setDialogo('devolver')}
        >
          <Undo2 />
        </Button>
      )}
      {mermable && (
        <Button
          variant="ghost"
          size="icon"
          disabled={ocupado}
          title="Registrar merma"
          aria-label={`Registrar merma de ${linea.descripcion}`}
          onClick={() => setDialogo('merma')}
        >
          <PackageX />
        </Button>
      )}
      {dialogo === 'devolver' && (
        <DialogoFormulario
          titulo="Devolver al stock"
          ayuda="La pieza vuelve al inventario y deja de cobrarse en esta orden."
          campos={[campoCantidad, { nombre: 'motivo', etiqueta: 'Motivo (opcional)', maxLength: 500 }]}
          inicial={{ cantidad: linea.cantidad }}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={({ cantidad, motivo }) =>
            ejecutar(
              () => devolverRepuesto(orden.id, linea.id, { cantidad: Number(cantidad), motivo: motivo.trim() }),
              'Repuesto devuelto al stock',
            )
          }
        />
      )}
      {dialogo === 'merma' && (
        <DialogoFormulario
          titulo="Registrar merma"
          ayuda="Anota la pieza defectuosa y repone otra desde el stock sin cobrarla dos veces."
          campos={[campoCantidad, { nombre: 'motivo', etiqueta: 'Motivo', maxLength: 500, requerido: true }]}
          inicial={{ cantidad: 1 }}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={({ cantidad, motivo }) =>
            ejecutar(
              () => registrarMerma(orden.id, linea.id, { cantidad: Number(cantidad), motivo: motivo.trim() }),
              'Merma registrada',
            )
          }
        />
      )}
    </>
  )
}
