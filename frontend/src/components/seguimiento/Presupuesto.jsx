import { useState } from 'react'
import { enviarDecision } from '@/api/seguimiento'
import Campo from '@/components/Campo'
import ListaPresupuesto from '@/components/seguimiento/ListaPresupuesto'
import Totales from '@/components/seguimiento/Totales'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { mensajeDeError } from '@/utils/errores'
import { claveDeItem } from '@/utils/seguimiento'

const RECARGAR = ['PRESUPUESTO_VENCIDO', 'ENLACE_VENCIDO', 'TRANSICION_INVALIDA']

export default function Presupuesto({ token, seguimiento, actualizar, recargar }) {
  const [elegidas, setElegidas] = useState({})
  const [codigo, setCodigo] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const pendientes = seguimiento.items.filter((item) => item.decision === 'pendiente')
  const decidiendo = seguimiento.puede_decidir
  const completo = pendientes.every((item) => claveDeItem(item) in elegidas)

  const elegir = (clave, aprobado) => setElegidas((previas) => ({ ...previas, [clave]: aprobado }))
  const aprobarTodo = () =>
    setElegidas(Object.fromEntries(pendientes.map((item) => [claveDeItem(item), true])))

  async function responder(evento) {
    evento.preventDefault()
    setError('')
    setEnviando(true)
    try {
      const decisiones = pendientes.map((item) => ({
        tipo: item.tipo,
        id: item.id,
        aprobado: elegidas[claveDeItem(item)],
      }))
      actualizar(await enviarDecision(token, { codigo, decisiones }))
    } catch (fallo) {
      const datos = fallo.response?.data
      setError(datos?.detalle?.campos ? 'Ingresa los 4 últimos dígitos de tu celular.' : mensajeDeError(fallo))
      if (RECARGAR.includes(datos?.codigo)) await recargar()
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={responder} className="grid gap-6">
      <ListaPresupuesto items={seguimiento.items} decidiendo={decidiendo} elegidas={elegidas} elegir={elegir} />
      <Totales totales={seguimiento.totales} />

      {decidiendo && (
        <div className="grid justify-items-start gap-4 border-t-[0.8px] pt-6">
          <Button type="button" variant="outline" onClick={aprobarTodo}>
            Aprobar todo
          </Button>
          <div className="w-full max-w-xs">
            <Campo id="codigo" etiqueta="Últimos 4 dígitos de tu celular">
              <Input
                id="codigo"
                inputMode="numeric"
                autoComplete="off"
                pattern="[0-9]{4}"
                maxLength={4}
                required
                value={codigo}
                onChange={(evento) => setCodigo(evento.target.value.replace(/\D/g, ''))}
              />
            </Campo>
          </div>
          <p className="text-sm text-muted-foreground">
            Responde cada ítem. Si rechazas todos, el presupuesto queda rechazado.
          </p>
          <p role="alert" className="min-h-6 text-sm text-acento-texto">{error}</p>
          <Button type="submit" disabled={enviando || !completo || codigo.length !== 4}>
            {enviando ? 'Enviando' : 'Enviar respuesta'}
          </Button>
        </div>
      )}
      {!decidiendo && error && <p role="alert" className="text-sm text-acento-texto">{error}</p>}
    </form>
  )
}
