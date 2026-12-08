import { useState } from 'react'
import { actualizarOrden } from '@/api/detalle'
import Campo from '@/components/Campo'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { aEntradaDeFecha } from '@/utils/formato'
import { puede } from '@/utils/permisos'

const NINGUNO = 'ninguno'

function Opciones({ id, etiqueta, valor, lista, disabled, onCambio }) {
  return (
    <Campo id={id} etiqueta={etiqueta}>
      <Select value={valor} onValueChange={onCambio} disabled={disabled}>
        <SelectTrigger id={id} className="w-full">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={NINGUNO}>Sin asignar</SelectItem>
          {lista.map((opcion) => (
            <SelectItem key={opcion.id} value={String(opcion.id)}>{opcion.nombre}</SelectItem>
          ))}
        </SelectContent>
      </Select>
    </Campo>
  )
}

export default function Asignacion({ orden, mecanicos, bahias, cerrada, ocupado, ejecutar }) {
  const [valores, setValores] = useState(() => ({
    mecanico: String(orden.mecanico?.id ?? NINGUNO),
    bahia: String(orden.bahia?.id ?? NINGUNO),
    fecha_prometida: aEntradaDeFecha(orden.fecha_prometida),
    diagnostico: orden.diagnostico ?? '',
    notas_cliente: orden.notas_cliente ?? '',
    notas_internas: orden.notas_internas ?? '',
    costo_revision: orden.costo_revision ?? '',
    revision_informada: Boolean(orden.revision_informada),
  }))

  const cambiar = (nombre, valor) => setValores((actual) => ({ ...actual, [nombre]: valor }))
  const asigna = !cerrada && puede('recepcion')
  const diagnostica = !cerrada && puede('taller')
  const enlazar = (nombre, editable) => ({
    id: nombre,
    disabled: !editable,
    value: valores[nombre],
    onChange: (evento) => cambiar(nombre, evento.target.value),
  })

  function datosDeAsignacion() {
    const { mecanico, bahia, fecha_prometida, costo_revision, revision_informada } = valores
    return {
      mecanico_id: mecanico === NINGUNO ? null : Number(mecanico),
      bahia_id: bahia === NINGUNO ? null : Number(bahia),
      fecha_prometida: fecha_prometida ? `${fecha_prometida}:00-05:00` : null,
      revision_informada,
      ...(costo_revision === '' ? {} : { costo_revision }),
    }
  }

  function guardar(evento) {
    evento.preventDefault()
    const { diagnostico, notas_cliente, notas_internas } = valores
    const datos = {
      version: orden.version,
      ...(asigna ? datosDeAsignacion() : {}),
      ...(diagnostica ? { diagnostico, notas_cliente, notas_internas } : {}),
    }
    ejecutar(() => actualizarOrden(orden.id, datos), 'Cambios guardados')
  }

  return (
    <form onSubmit={guardar} className="grid gap-4 sm:grid-cols-2">
      <Opciones
        id="mecanico"
        etiqueta="Mecánico"
        valor={valores.mecanico}
        lista={mecanicos}
        disabled={!asigna}
        onCambio={(valor) => cambiar('mecanico', valor)}
      />
      <Opciones
        id="bahia"
        etiqueta="Bahía"
        valor={valores.bahia}
        lista={bahias}
        disabled={!asigna}
        onCambio={(valor) => cambiar('bahia', valor)}
      />
      <Campo id="fecha_prometida" etiqueta="Entrega prometida">
        <Input {...enlazar('fecha_prometida', asigna)} type="datetime-local" />
      </Campo>
      <Campo id="costo_revision" etiqueta="Costo de revisión (S/)">
        <Input {...enlazar('costo_revision', asigna)} type="number" min="0" step="0.01" />
      </Campo>
      <Label className="flex min-h-11 items-center gap-2 sm:col-span-2">
        <Checkbox
          disabled={!asigna}
          checked={valores.revision_informada}
          onCheckedChange={(marcado) => cambiar('revision_informada', marcado === true)}
        />
        Se informó el costo de revisión al recibir el vehículo
      </Label>
      <Campo id="diagnostico" etiqueta="Diagnóstico">
        <Textarea {...enlazar('diagnostico', diagnostica)} />
      </Campo>
      <Campo id="notas_cliente" etiqueta="Notas para el cliente">
        <Textarea {...enlazar('notas_cliente', diagnostica)} />
      </Campo>
      <Campo id="notas_internas" etiqueta="Notas internas">
        <Textarea {...enlazar('notas_internas', diagnostica)} />
      </Campo>
      {(asigna || diagnostica) && (
        <Button type="submit" variant="outline" disabled={ocupado} className="self-end justify-self-start">
          Guardar cambios
        </Button>
      )}
    </form>
  )
}
