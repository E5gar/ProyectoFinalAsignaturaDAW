import { Search } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { buscarVehiculo } from '@/api/vehiculos'
import Campo from '@/components/Campo'
import FormularioOrden from '@/components/ordenes/FormularioOrden'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { mensajeDeError } from '@/utils/errores'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'

export default function NuevaOrden() {
  const [placa, setPlaca] = useState('')
  const [busqueda, setBusqueda] = useState(null)
  const [buscando, setBuscando] = useState(false)
  const [error, setError] = useState('')

  async function buscar(evento) {
    evento.preventDefault()
    const texto = placa.trim().toUpperCase()
    const largo = texto.replace(/[^A-Z0-9]/g, '').length
    setBusqueda(null)
    if (largo < 5 || largo > 10) {
      setError('La placa debe tener entre 5 y 10 letras o números.')
      return
    }
    setError('')
    setBuscando(true)
    try {
      setBusqueda({ placa: texto, vehiculo: await buscarVehiculo(texto) })
    } catch (fallo) {
      setError(mensajeDeError(fallo))
    } finally {
      setBuscando(false)
    }
  }

  function aviso() {
    if (!busqueda) return null
    const { vehiculo } = busqueda
    if (!vehiculo) {
      return <p>Vehículo nuevo. Completa sus datos.</p>
    }
    if (vehiculo.orden_abierta) {
      return (
        <p role="alert" className="text-acento-texto">
          Este vehículo ya tiene una orden abierta.{' '}
          <Link to={`/ordenes/${vehiculo.orden_abierta}`} className="underline">
            Ver la orden {vehiculo.orden_abierta}
          </Link>
        </p>
      )
    }
    return (
      <p>
        Vehículo registrado: {vehiculo.marca} {vehiculo.modelo}.
        {vehiculo.ultimo_kilometraje !== null && ` Último kilometraje: ${vehiculo.ultimo_kilometraje} km.`}
      </p>
    )
  }

  return (
    <>
      <p className={ETIQUETA}>Recepción</p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        Nueva orden
      </h1>

      <form onSubmit={buscar} className="my-8 flex flex-wrap items-end gap-4">
        <div className="w-full sm:w-72">
          <Campo id="placa" etiqueta="Placa">
            <Input
              id="placa"
              required
              maxLength={15}
              className="font-mono uppercase"
              value={placa}
              onChange={(evento) => {
                setPlaca(evento.target.value)
                setBusqueda(null)
              }}
            />
          </Campo>
        </div>
        <Button type="submit" variant="outline" disabled={buscando}>
          <Search />
          {buscando ? 'Buscando' : 'Buscar placa'}
        </Button>
      </form>

      <div className="mb-8">
        {error ? <p role="alert" className="text-acento-texto">{error}</p> : aviso()}
      </div>

      {busqueda && !busqueda.vehiculo?.orden_abierta && (
        <FormularioOrden key={busqueda.placa} placa={busqueda.placa} vehiculo={busqueda.vehiculo} />
      )}
    </>
  )
}
