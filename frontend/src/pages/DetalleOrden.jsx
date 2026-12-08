import { RotateCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { toast } from 'sonner'
import { listarCatalogo, obtenerOrden } from '@/api/detalle'
import Acciones from '@/components/detalle/Acciones'
import Asignacion from '@/components/detalle/Asignacion'
import Compartir from '@/components/detalle/Compartir'
import Items from '@/components/detalle/Items'
import LineaTiempo from '@/components/detalle/LineaTiempo'
import InsigniaEstado from '@/components/InsigniaEstado'
import Semaforo from '@/components/Semaforo'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { ESTADOS_CERRADOS } from '@/utils/acciones'
import { mensajeDeError } from '@/utils/errores'
import { puede } from '@/utils/permisos'
import { COMBUSTIBLES, REVISIONES } from '@/utils/recepcion'

const ETIQUETA = 'font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground'
const CATALOGOS = ['mecanicos', 'bahias', 'repuestos', 'servicios']
const CON_ENLACE = ['PRESUPUESTADO', 'APROBADO', 'ESPERANDO_REPUESTO', 'EN_REPARACION', 'CONTROL_CALIDAD', 'LISTO', 'RECHAZADO']

function Seccion({ titulo, children }) {
  return (
    <section className="mt-8 border-t-[0.8px] pt-8">
      <h2 className="mb-4 text-xl font-semibold">{titulo}</h2>
      {children}
    </section>
  )
}

function Dato({ nombre, valor }) {
  return (
    <div>
      <dt className={ETIQUETA}>{nombre}</dt>
      <dd>{valor || 'Sin registrar'}</dd>
    </div>
  )
}

function Detalle({ id }) {
  const [orden, setOrden] = useState(null)
  const [catalogos, setCatalogos] = useState(null)
  const [error, setError] = useState('')
  const [ocupado, setOcupado] = useState(false)

  const cargar = useCallback(
    () =>
      Promise.all([obtenerOrden(id), ...CATALOGOS.map(listarCatalogo)])
        .then(([detalle, ...listas]) => {
          setOrden(detalle)
          setCatalogos(Object.fromEntries(CATALOGOS.map((nombre, i) => [nombre, listas[i]])))
          setError('')
        })
        .catch((fallo) => setError(mensajeDeError(fallo))),
    [id],
  )

  useEffect(() => {
    cargar()
  }, [cargar])

  async function ejecutar(peticion, aviso) {
    setOcupado(true)
    try {
      setOrden(await peticion())
      toast(aviso)
      return true
    } catch (fallo) {
      const campos = fallo.response?.data?.detalle?.campos
      toast(campos ? [Object.values(campos)[0]].flat()[0] : mensajeDeError(fallo))
      if (fallo.response?.data?.codigo === 'VERSION_DESACTUALIZADA') await cargar()
      return false
    } finally {
      setOcupado(false)
    }
  }

  if (error) {
    return (
      <div role="alert" className="grid justify-items-start gap-4">
        <p className="text-acento-texto">{error}</p>
        <Button variant="outline" onClick={cargar}>
          <RotateCw />
          Reintentar
        </Button>
        <Link to="/ordenes" className="underline">Volver a las órdenes</Link>
      </div>
    )
  }
  if (!orden) {
    return (
      <div className="grid gap-4" aria-label="Cargando orden">
        <Skeleton className="h-24 bg-secondary" />
        <Skeleton className="h-48 bg-secondary" />
      </div>
    )
  }

  const { vehiculo, cliente } = orden
  const revisados = Object.entries(orden.checklist ?? {}).filter(([, marcado]) => marcado)

  return (
    <>
      <p className={ETIQUETA}>
        Orden {orden.id} · {vehiculo.placa}
      </p>
      <h1 className="mt-2 text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.02em]">
        {vehiculo.marca} {vehiculo.modelo}
      </h1>
      <div className="my-4 flex flex-wrap items-center gap-4">
        <InsigniaEstado estado={orden.estado} />
        <Semaforo valor={orden.semaforo} />
        {puede('recepcion') && (
          <Link to={`/vehiculos/${vehiculo.placa}`} className="text-sm underline">
            Ver historial del vehículo
          </Link>
        )}
        {puede('recepcion') && (
          <Link to={`/ordenes/${orden.id}/constancia`} className="text-sm underline">
            Ver constancia
          </Link>
        )}
      </div>
      <Acciones orden={orden} ocupado={ocupado} ejecutar={ejecutar} />

      <Seccion titulo="Recepción">
        <dl className="grid gap-4 sm:grid-cols-3">
          <Dato nombre="Cliente" valor={cliente.nombre} />
          <Dato nombre="Teléfono" valor={cliente.telefono} />
          <Dato nombre="Kilometraje" valor={`${orden.kilometraje} km`} />
          <Dato nombre="Combustible" valor={COMBUSTIBLES.find((c) => c.valor === orden.combustible)?.nombre} />
          <Dato nombre="Daños visibles" valor={orden.danios_visibles} />
          <Dato nombre="Objetos dejados" valor={orden.objetos_dejados} />
          <Dato nombre="Revisado" valor={revisados.map(([clave]) => REVISIONES.find((r) => r.clave === clave)?.nombre ?? clave).join(', ')} />
        </dl>
      </Seccion>

      <Seccion titulo="Asignación y diagnóstico">
        <Asignacion
          key={orden.version}
          orden={orden}
          mecanicos={catalogos.mecanicos}
          bahias={catalogos.bahias}
          cerrada={ESTADOS_CERRADOS.includes(orden.estado)}
          ocupado={ocupado}
          ejecutar={ejecutar}
        />
      </Seccion>

      <Seccion titulo="Presupuesto">
        <Items
          orden={orden}
          repuestos={catalogos.repuestos}
          servicios={catalogos.servicios}
          ocupado={ocupado}
          ejecutar={ejecutar}
        />
      </Seccion>

      {puede('recepcion') && orden.enlace?.token && CON_ENLACE.includes(orden.estado) && (
        <Seccion titulo="Enlace para el cliente">
          <Compartir orden={orden} />
        </Seccion>
      )}

      <Seccion titulo="Historial">
        <LineaTiempo historial={orden.historial} />
      </Seccion>
    </>
  )
}

export default function DetalleOrden() {
  const { id } = useParams()
  return <Detalle key={id} id={id} />
}
