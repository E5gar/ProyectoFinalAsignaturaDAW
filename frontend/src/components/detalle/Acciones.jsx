import { useState } from 'react'
import {
  anularOrden,
  cambiarEstado,
  corregirPlaca,
  entregarOrden,
  enviarPresupuesto,
  obtenerOrden,
  reservarRepuestos,
  revertirOrden,
} from '@/api/detalle'
import DialogoDatos from '@/components/detalle/DialogoDatos'
import { Button } from '@/components/ui/button'
import {
  CAMBIOS_DE_ESTADO,
  ESTADOS_ANULABLES,
  ESTADOS_CERRADOS,
  ESTADOS_ENTREGABLES,
  TEXTO_REVERSION,
} from '@/utils/acciones'
import { puede } from '@/utils/permisos'

export default function Acciones({ orden, ocupado, ejecutar }) {
  const [dialogo, setDialogo] = useState(null)
  const { id, estado, version, vehiculo } = orden
  const recepcion = puede('recepcion')
  const administra = puede('administrar')
  const cerrada = ESTADOS_CERRADOS.includes(estado)
  const cambios = puede('taller') ? (CAMBIOS_DE_ESTADO[estado] ?? []) : []
  const textoReversion = administra ? TEXTO_REVERSION[estado] : null

  return (
    <div className="flex flex-wrap items-center gap-2">
      {cerrada ? (
        <p className="mr-2 text-muted-foreground">Esta orden está cerrada.</p>
      ) : (
        <>
          {cambios.map((cambio) => (
            <Button
              key={cambio.estado}
              disabled={ocupado}
              onClick={() => ejecutar(() => cambiarEstado(id, { estado: cambio.estado, version }), 'Estado actualizado')}
            >
              {cambio.texto}
            </Button>
          ))}
          {recepcion && (estado === 'DIAGNOSTICO' || estado === 'PRESUPUESTADO') && (
            <Button disabled={ocupado} onClick={() => ejecutar(() => enviarPresupuesto(id), 'Presupuesto enviado')}>
              {estado === 'DIAGNOSTICO' ? 'Enviar presupuesto' : 'Reenviar presupuesto'}
            </Button>
          )}
          {recepcion && estado === 'ESPERANDO_REPUESTO' && (
            <Button disabled={ocupado} onClick={() => ejecutar(() => reservarRepuestos(id), 'Repuestos reservados')}>
              Reservar repuestos
            </Button>
          )}
          {recepcion && ESTADOS_ENTREGABLES.includes(estado) && (
            <Button disabled={ocupado} onClick={() => setDialogo('entregar')}>
              Entregar vehículo
            </Button>
          )}
          {recepcion && ESTADOS_ANULABLES.includes(estado) && (
            <Button variant="outline" disabled={ocupado} onClick={() => setDialogo('anular')}>
              Anular orden
            </Button>
          )}
        </>
      )}
      {textoReversion && (
        <Button variant="outline" disabled={ocupado} onClick={() => setDialogo('revertir')}>
          {textoReversion}
        </Button>
      )}
      {administra && (
        <Button variant="outline" disabled={ocupado} onClick={() => setDialogo('placa')}>
          Corregir placa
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
      {dialogo === 'revertir' && (
        <DialogoDatos
          titulo={textoReversion}
          ayuda="El motivo queda registrado en el historial de la orden."
          campos={[{ nombre: 'motivo', etiqueta: 'Motivo', maxLength: 500 }]}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={(datos) => ejecutar(() => revertirOrden(id, { ...datos, version }), 'Estado revertido')}
        />
      )}
      {dialogo === 'placa' && (
        <DialogoDatos
          titulo="Corregir placa"
          ayuda={`Placa actual: ${vehiculo.placa}. El cambio queda registrado en auditoría.`}
          campos={[{ nombre: 'placa', etiqueta: 'Placa correcta', maxLength: 15 }]}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={({ placa }) =>
            ejecutar(async () => {
              await corregirPlaca(vehiculo.id, placa)
              return obtenerOrden(id)
            }, 'Placa corregida')
          }
        />
      )}
    </div>
  )
}
