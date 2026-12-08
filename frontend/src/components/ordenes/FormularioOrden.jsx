import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { crearOrden } from '@/api/ordenes'
import Campo from '@/components/Campo'
import ConfirmarKilometraje from '@/components/ordenes/ConfirmarKilometraje'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { mensajeDeError } from '@/utils/errores'
import { COMBUSTIBLES, REVISIONES } from '@/utils/recepcion'

const SECCION = 'grid gap-4 border-t-[0.8px] pt-8 sm:grid-cols-2'
const TITULO = 'text-xl font-semibold sm:col-span-2'

function valoresIniciales(vehiculo) {
  return {
    nombre: vehiculo?.propietario?.nombre ?? '',
    telefono: vehiculo?.propietario?.telefono ?? '',
    documento: vehiculo?.propietario?.documento ?? '',
    marca: vehiculo?.marca ?? '',
    modelo: vehiculo?.modelo ?? '',
    anio: vehiculo?.anio ?? '',
    kilometraje: '',
    combustible: 'vacio',
    danios_visibles: '',
    objetos_dejados: '',
    fecha_prometida: '',
  }
}

export default function FormularioOrden({ placa, vehiculo }) {
  const navegar = useNavigate()
  const [clave] = useState(() => crypto.randomUUID())
  const [valores, setValores] = useState(() => valoresIniciales(vehiculo))
  const [checklist, setChecklist] = useState(() =>
    Object.fromEntries(REVISIONES.map((revision) => [revision.clave, false])),
  )
  const [fallo, setFallo] = useState(null)
  const [ultimoKilometraje, setUltimoKilometraje] = useState(null)
  const [enviando, setEnviando] = useState(false)

  const campos = fallo?.response?.data?.detalle?.campos ?? {}
  const ordenAbierta = fallo?.response?.data?.detalle?.orden_id

  function enlazar(nombre) {
    return {
      id: nombre,
      value: valores[nombre],
      onChange: (evento) => setValores((actual) => ({ ...actual, [nombre]: evento.target.value })),
    }
  }

  async function crear(motivo = '') {
    setFallo(null)
    setEnviando(true)
    try {
      const orden = await crearOrden({
        placa,
        cliente: { nombre: valores.nombre, telefono: valores.telefono, documento: valores.documento },
        vehiculo: {
          marca: valores.marca,
          modelo: valores.modelo,
          anio: valores.anio ? Number(valores.anio) : null,
        },
        checklist,
        kilometraje: Number(valores.kilometraje),
        combustible: valores.combustible,
        danios_visibles: valores.danios_visibles,
        objetos_dejados: valores.objetos_dejados,
        motivo_kilometraje: motivo,
        fecha_prometida: valores.fecha_prometida ? `${valores.fecha_prometida}:00-05:00` : null,
        clave_idempotencia: clave,
      })
      toast(`Orden ${orden.id} creada`)
      navegar('/ordenes')
    } catch (error) {
      setEnviando(false)
      if (error.response?.data?.codigo === 'KILOMETRAJE_MENOR') {
        setUltimoKilometraje(error.response.data.detalle.ultimo_kilometraje)
        return
      }
      setUltimoKilometraje(null)
      setFallo(error)
    }
  }

  function enviar(evento) {
    evento.preventDefault()
    crear()
  }

  return (
    <>
      <form onSubmit={enviar} className="grid gap-8">
        <fieldset className={SECCION}>
          <h2 className={TITULO}>Cliente</h2>
          <Campo id="nombre" etiqueta="Nombre" error={campos.cliente?.nombre}>
            <Input {...enlazar('nombre')} required maxLength={120} />
          </Campo>
          <Campo id="telefono" etiqueta="Teléfono" error={campos.cliente?.telefono}>
            <Input {...enlazar('telefono')} required maxLength={20} inputMode="tel" />
          </Campo>
          <Campo id="documento" etiqueta="Documento (opcional)" error={campos.cliente?.documento}>
            <Input {...enlazar('documento')} maxLength={20} />
          </Campo>
        </fieldset>

        <fieldset className={SECCION}>
          <h2 className={TITULO}>Vehículo</h2>
          <Campo id="marca" etiqueta="Marca" error={campos.vehiculo?.marca}>
            <Input {...enlazar('marca')} required maxLength={60} />
          </Campo>
          <Campo id="modelo" etiqueta="Modelo" error={campos.vehiculo?.modelo}>
            <Input {...enlazar('modelo')} required maxLength={60} />
          </Campo>
          <Campo id="anio" etiqueta="Año (opcional)" error={campos.vehiculo?.anio}>
            <Input {...enlazar('anio')} type="number" min={1900} max={2100} />
          </Campo>
        </fieldset>

        <fieldset className={SECCION}>
          <h2 className={TITULO}>Recepción</h2>
          <Campo id="kilometraje" etiqueta="Kilometraje" error={campos.kilometraje}>
            <Input {...enlazar('kilometraje')} type="number" required min={0} max={2000000} />
          </Campo>
          <Campo id="combustible" etiqueta="Combustible" error={campos.combustible}>
            <Select
              value={valores.combustible}
              onValueChange={(combustible) => setValores((actual) => ({ ...actual, combustible }))}
            >
              <SelectTrigger id="combustible" className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {COMBUSTIBLES.map(({ valor, nombre }) => (
                  <SelectItem key={valor} value={valor}>{nombre}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </Campo>

          <div className="grid gap-2 sm:col-span-2 sm:grid-cols-3">
            {REVISIONES.map(({ clave: revision, nombre }) => (
              <Label key={revision} className="flex min-h-11 items-center gap-2">
                <Checkbox
                  checked={checklist[revision]}
                  onCheckedChange={(marcado) =>
                    setChecklist((actual) => ({ ...actual, [revision]: marcado === true }))
                  }
                />
                {nombre}
              </Label>
            ))}
          </div>

          <Campo id="danios_visibles" etiqueta="Daños visibles" error={campos.danios_visibles}>
            <Textarea {...enlazar('danios_visibles')} />
          </Campo>
          <Campo id="objetos_dejados" etiqueta="Objetos dejados" error={campos.objetos_dejados}>
            <Textarea {...enlazar('objetos_dejados')} />
          </Campo>
          <Campo id="fecha_prometida" etiqueta="Entrega prometida (opcional)" error={campos.fecha_prometida}>
            <Input {...enlazar('fecha_prometida')} type="datetime-local" />
          </Campo>
        </fieldset>

        {fallo && (
          <p role="alert" className="text-acento-texto">
            {mensajeDeError(fallo)}{' '}
            {ordenAbierta && (
              <Link to={`/ordenes/${ordenAbierta}`} className="underline">
                Ver la orden {ordenAbierta}
              </Link>
            )}
          </p>
        )}

        <Button type="submit" disabled={enviando} className="justify-self-start px-8">
          {enviando ? 'Creando' : 'Crear orden'}
        </Button>
      </form>

      {ultimoKilometraje !== null && (
        <ConfirmarKilometraje
          ultimo={ultimoKilometraje}
          enviando={enviando}
          onCancelar={() => setUltimoKilometraje(null)}
          onConfirmar={crear}
        />
      )}
    </>
  )
}
