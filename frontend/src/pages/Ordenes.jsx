import { Plus, RotateCw } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listarOrdenes } from '@/api/ordenes'
import CintaEstados from '@/components/animacion/CintaEstados'
import ListaOrdenes from '@/components/ordenes/ListaOrdenes'
import TableroOrdenes from '@/components/ordenes/TableroOrdenes'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { mensajeDeError } from '@/utils/errores'
import { ESTADOS, ESTADOS_ABIERTOS, ESTADOS_TABLERO } from '@/utils/estados'
import { puede } from '@/utils/permisos'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'
const VISTAS = [
  { valor: 'lista', nombre: 'Lista' },
  { valor: 'tablero', nombre: 'Tablero' },
]

function parametroEstado(vista, filtro) {
  if (vista === 'tablero') return ESTADOS_TABLERO.join(',')
  if (filtro === 'ABIERTAS') return ESTADOS_ABIERTOS.join(',')
  if (filtro === 'TODAS') return ''
  return filtro
}

export default function Ordenes() {
  const [vista, setVista] = useState('lista')
  const [filtro, setFiltro] = useState('ABIERTAS')
  const [texto, setTexto] = useState('')
  const [buscar, setBuscar] = useState('')
  const [intento, setIntento] = useState(0)
  const [resultado, setResultado] = useState({ clave: '', ordenes: [], error: '' })

  const estado = parametroEstado(vista, filtro)
  const clave = JSON.stringify([estado, buscar, intento])
  const cargando = resultado.clave !== clave

  useEffect(() => {
    const espera = setTimeout(() => setBuscar(texto.trim()), 300)
    return () => clearTimeout(espera)
  }, [texto])

  useEffect(() => {
    let vigente = true
    listarOrdenes({ estado, buscar })
      .then((ordenes) => vigente && setResultado({ clave, ordenes, error: '' }))
      .catch((fallo) => vigente && setResultado({ clave, ordenes: [], error: mensajeDeError(fallo) }))
    return () => {
      vigente = false
    }
  }, [clave, estado, buscar])

  function contenido() {
    if (cargando) {
      return (
        <div className="grid gap-4" aria-label="Cargando órdenes">
          <Skeleton className="h-20 bg-secondary" />
          <Skeleton className="h-20 bg-secondary" />
          <Skeleton className="h-20 bg-secondary" />
        </div>
      )
    }
    if (resultado.error) {
      return (
        <div role="alert" className="grid justify-items-start gap-4">
          <p className="text-acento-texto">{resultado.error}</p>
          <Button variant="outline" onClick={() => setIntento((actual) => actual + 1)}>
            <RotateCw />
            Reintentar
          </Button>
        </div>
      )
    }
    if (vista === 'tablero') {
      return <TableroOrdenes ordenes={resultado.ordenes} />
    }
    if (resultado.ordenes.length === 0) {
      return <p className="text-muted-foreground">No hay órdenes con ese filtro.</p>
    }
    return <ListaOrdenes ordenes={resultado.ordenes} />
  }

  return (
    <>
      <p className={ETIQUETA}>Órdenes de servicio</p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        El taller hoy
      </h1>
      {puede('recepcion') && (
        <Button asChild className="mt-4">
          <Link to="/ordenes/nueva">
            <Plus />
            Nueva orden
          </Link>
        </Button>
      )}

      <CintaEstados />

      <div className="my-8 flex flex-wrap items-end gap-4">
        <div className="grid w-full gap-2 sm:w-72">
          <Label htmlFor="buscar" className={ETIQUETA}>Buscar</Label>
          <Input
            id="buscar"
            placeholder="Placa, cliente o número"
            value={texto}
            onChange={(evento) => setTexto(evento.target.value)}
          />
        </div>

        {vista === 'lista' && (
          <div className="grid w-full gap-2 sm:w-60">
            <Label htmlFor="estado" className={ETIQUETA}>Estado</Label>
            <Select value={filtro} onValueChange={setFiltro}>
              <SelectTrigger id="estado" className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="ABIERTAS">Abiertas</SelectItem>
                <SelectItem value="TODAS">Todas</SelectItem>
                {Object.entries(ESTADOS).map(([valor, { nombre }]) => (
                  <SelectItem key={valor} value={valor}>{nombre}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}

        <div className="flex gap-2 sm:ml-auto">
          {VISTAS.map(({ valor, nombre }) => (
            <Button
              key={valor}
              variant={vista === valor ? 'default' : 'outline'}
              aria-pressed={vista === valor}
              className="font-mono text-xs uppercase"
              onClick={() => setVista(valor)}
            >
              {nombre}
            </Button>
          ))}
        </div>
      </div>

      {contenido()}
    </>
  )
}
