import { useState } from 'react'
import {
  anularOrden,
  cambiarEstado,
  entregarOrden,
  enviarPresupuesto,
  reservarRepuestos,
} from '@/api/detalle'
import DialogoDatos from '@/components/detalle/DialogoDatos'
import { Button } from '@/components/ui/button'
import {
  CAMBIOS_DE_ESTADO,
  ESTADOS_ANULABLES,
  ESTADOS_CERRADOS,
  ESTADOS_ENTREGABLES,
} from '@/utils/acciones'

export default function Acciones({ orden, ocupado, ejecutar }) {
  const [dialogo, setDialogo] = useState(null)
  const { id, estado, version } = orden

  if (ESTADOS_CERRADOS.includes(estado)) {
    return <p className="text-muted-foreground">Esta orden está cerrada.</p>
  }

  return (
    <div className="flex flex-wrap gap-2">
      {(CAMBIOS_DE_ESTADO[estado] ?? []).map((cambio) => (
        <Button
          key={cambio.estado}
          disabled={ocupado}
          onClick={() => ejecutar(() => cambiarEstado(id, { estado: cambio.estado, version }), 'Estado actualizado')}
        >
          {cambio.texto}
        </Button>
      ))}
      {(estado === 'DIAGNOSTICO' || estado === 'PRESUPUESTADO') && (
        <Button disabled={ocupado} onClick={() => ejecutar(() => enviarPresupuesto(id), 'Presupuesto enviado')}>
          {estado === 'DIAGNOSTICO' ? 'Enviar presupuesto' : 'Reenviar presupuesto'}
        </Button>
      )}
      {estado === 'ESPERANDO_REPUESTO' && (
        <Button disabled={ocupado} onClick={() => ejecutar(() => reservarRepuestos(id), 'Repuestos reservados')}>
          Reservar repuestos
        </Button>
      )}
      {ESTADOS_ENTREGABLES.includes(estado) && (
        <Button disabled={ocupado} onClick={() => setDialogo('entregar')}>
          Entregar vehículo
        </Button>
      )}
      {ESTADOS_ANULABLES.includes(estado) && (
        <Button variant="outline" disabled={ocupado} onClick={() => setDialogo('anular')}>
          Anular orden
        </Button>
      )}

      {dialogo === 'entregar' && (
        <DialogoDatos
          titulo="Entregar vehículo"
          ayuda="Datos de la persona que recoge."
          campos={[
            { nombre: 'nombre', etiqueta: 'Nombre', maxLength: 120 },
            { nombre: 'dni', etiqueta: 'DNI', maxLength: 8, inputMode: 'numeric' },
          ]}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={(datos) => ejecutar(() => entregarOrden(id, { ...datos, version }), 'Vehículo entregado')}
        />
      )}
      {dialogo === 'anular' && (
        <DialogoDatos
          titulo="Anular orden"
          ayuda="Esta acción no se puede deshacer."
          campos={[{ nombre: 'motivo', etiqueta: 'Motivo', maxLength: 500 }]}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={(datos) => ejecutar(() => anularOrden(id, { ...datos, version }), 'Orden anulada')}
        />
      )}
    </div>
  )
}
