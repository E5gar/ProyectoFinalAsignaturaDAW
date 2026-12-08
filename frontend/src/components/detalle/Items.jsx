import { Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { agregarManoObra, agregarRepuesto, quitarItem } from '@/api/detalle'
import Campo from '@/components/Campo'
import AccionesLinea from '@/components/detalle/AccionesLinea'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { puede } from '@/utils/permisos'

const CLIENTE_TRAE = 'cliente'

export default function Items({ orden, repuestos, servicios, ocupado, ejecutar }) {
  const [repuesto, setRepuesto] = useState('')
  const [cantidad, setCantidad] = useState('1')
  const [descripcion, setDescripcion] = useState('')
  const [servicio, setServicio] = useState('')
  const editable = orden.estado === 'DIAGNOSTICO' && puede('taller')
  const lineas = [
    ...orden.repuestos.map((linea) => ({ ...linea, grupo: 'repuestos' })),
    ...orden.mano_obra.map((linea) => ({ ...linea, grupo: 'mano-obra' })),
  ]

  async function sumarRepuesto(evento) {
    evento.preventDefault()
    const datos =
      repuesto === CLIENTE_TRAE
        ? { aporta_cliente: true, descripcion, cantidad: Number(cantidad) }
        : { repuesto_id: Number(repuesto), cantidad: Number(cantidad) }
    if (await ejecutar(() => agregarRepuesto(orden.id, datos), 'Repuesto agregado')) {
      setRepuesto('')
      setCantidad('1')
      setDescripcion('')
    }
  }

  async function sumarTrabajo(evento) {
    evento.preventDefault()
    if (await ejecutar(() => agregarManoObra(orden.id, { servicio_id: Number(servicio) }), 'Trabajo agregado')) {
      setServicio('')
    }
  }

  return (
    <div className="grid gap-4">
      {lineas.length === 0 && <p className="text-muted-foreground">Todavía no hay repuestos ni trabajos.</p>}
      <ul>
        {lineas.map((linea) => (
          <li key={`${linea.grupo}-${linea.id}`} className="flex items-center gap-4 border-b-[0.8px] py-2">
            <div className="min-w-0 flex-1">
              <p>{linea.descripcion}</p>
              <p className="font-mono text-xs uppercase text-muted-foreground">
                {linea.grupo === 'repuestos' ? `Repuesto x ${linea.cantidad}` : 'Mano de obra'} · {linea.decision}
              </p>
            </div>
            <span className="font-mono text-sm">S/ {linea.precio}</span>
            <AccionesLinea orden={orden} linea={linea} ocupado={ocupado} ejecutar={ejecutar} />
            {editable && (
              <Button
                variant="ghost"
                size="icon"
                disabled={ocupado}
                aria-label={`Quitar ${linea.descripcion}`}
                onClick={() => ejecutar(() => quitarItem(orden.id, linea.grupo, linea.id), 'Ítem quitado')}
              >
                <Trash2 />
              </Button>
            )}
          </li>
        ))}
      </ul>

      {editable ? (
        <>
          <form onSubmit={sumarRepuesto} className="flex flex-wrap items-end gap-2">
            <div className="w-full sm:w-72">
              <Campo id="repuesto" etiqueta="Repuesto">
                <Select value={repuesto} onValueChange={setRepuesto}>
                  <SelectTrigger id="repuesto" className="w-full">
                    <SelectValue placeholder="Elegir repuesto" />
                  </SelectTrigger>
                  <SelectContent>
                    {repuestos.map((opcion) => (
                      <SelectItem key={opcion.id} value={String(opcion.id)}>
                        {opcion.nombre} (stock {opcion.stock})
                      </SelectItem>
                    ))}
                    <SelectItem value={CLIENTE_TRAE}>Lo trae el cliente</SelectItem>
                  </SelectContent>
                </Select>
              </Campo>
            </div>
            {repuesto === CLIENTE_TRAE && (
              <div className="w-full sm:w-60">
                <Campo id="descripcion" etiqueta="Descripción">
                  <Input id="descripcion" required maxLength={200} value={descripcion} onChange={(e) => setDescripcion(e.target.value)} />
                </Campo>
              </div>
            )}
            <div className="w-24">
              <Campo id="cantidad" etiqueta="Cantidad">
                <Input id="cantidad" type="number" min="1" required value={cantidad} onChange={(e) => setCantidad(e.target.value)} />
              </Campo>
            </div>
            <Button type="submit" variant="outline" disabled={ocupado || !repuesto}>
              <Plus />
              Agregar repuesto
            </Button>
          </form>
          <form onSubmit={sumarTrabajo} className="flex flex-wrap items-end gap-2">
            <div className="w-full sm:w-72">
              <Campo id="servicio" etiqueta="Servicio">
                <Select value={servicio} onValueChange={setServicio}>
                  <SelectTrigger id="servicio" className="w-full">
                    <SelectValue placeholder="Elegir servicio" />
                  </SelectTrigger>
                  <SelectContent>
                    {servicios.map((opcion) => (
                      <SelectItem key={opcion.id} value={String(opcion.id)}>{opcion.nombre}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </Campo>
            </div>
            <Button type="submit" variant="outline" disabled={ocupado || !servicio}>
              <Plus />
              Agregar trabajo
            </Button>
          </form>
        </>
      ) : (
        <p className="text-sm text-muted-foreground">
          {puede('taller') ? 'Los ítems solo se editan en Diagnóstico.' : 'Los ítems los registra el mecánico.'}
        </p>
      )}

      <dl className="ml-auto grid w-full max-w-xs grid-cols-2 gap-1 font-mono text-sm">
        <dt>Base</dt>
        <dd className="text-right">S/ {orden.totales.base}</dd>
        <dt>IGV</dt>
        <dd className="text-right">S/ {orden.totales.igv}</dd>
        <dt className="border-t-2 border-foreground pt-1 text-base">Total</dt>
        <dd className="border-t-2 border-foreground pt-1 text-right text-base">S/ {orden.totales.total}</dd>
      </dl>
    </div>
  )
}
