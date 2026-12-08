import { PackagePlus, Pencil, Plus, RotateCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import {
  crearRegistro,
  desactivarRegistro,
  editarRegistro,
  ingresarStock,
  listarAdmin,
} from '@/api/administracion'
import DialogoFormulario from '@/components/DialogoFormulario'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { armarDatos } from '@/utils/catalogos'
import { mensajeDeError } from '@/utils/errores'

const CAMPOS_STOCK = [
  { nombre: 'cantidad', etiqueta: 'Cantidad', tipo: 'entero', min: 1, requerido: true },
  { nombre: 'motivo', etiqueta: 'Motivo (opcional)', maxLength: 500 },
]

export default function CatalogoAdmin({ definicion }) {
  const { clave, campos, nuevo, ayudaEdicion, titular, detalle } = definicion
  const [registros, setRegistros] = useState(null)
  const [error, setError] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const [dialogo, setDialogo] = useState(null)

  const cargar = useCallback(
    () =>
      listarAdmin(clave)
        .then((datos) => {
          setRegistros(datos)
          setError('')
        })
        .catch((fallo) => setError(mensajeDeError(fallo))),
    [clave],
  )

  useEffect(() => {
    cargar()
  }, [cargar])

  async function ejecutar(peticion, aviso) {
    setOcupado(true)
    try {
      await peticion()
      toast(aviso)
      await cargar()
      return true
    } catch (fallo) {
      const detalleCampos = fallo.response?.data?.detalle?.campos
      toast(detalleCampos ? [Object.values(detalleCampos)[0]].flat()[0] : mensajeDeError(fallo))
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
      </div>
    )
  }
  if (!registros) {
    return (
      <div className="grid gap-4" aria-label="Cargando catálogo">
        <Skeleton className="h-20 bg-secondary" />
        <Skeleton className="h-20 bg-secondary" />
      </div>
    )
  }

  const creando = dialogo?.tipo === 'crear'

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="font-mono text-xs uppercase tracking-[0.12em] text-muted-foreground">
          Registros: {registros.length}
        </p>
        <Button onClick={() => setDialogo({ tipo: 'crear' })}>
          <Plus />
          {nuevo}
        </Button>
      </div>

      {registros.length === 0 ? (
        <p className="text-muted-foreground">Todavía no hay registros.</p>
      ) : (
        <ul className="border-t-2 border-foreground">
          {registros.map((registro) => (
            <li key={registro.id} className="flex flex-wrap items-center gap-4 border-b-[0.8px] py-4">
              <div className={`min-w-0 flex-1 basis-56 ${registro.activo ? '' : 'text-muted-foreground'}`}>
                <p className="flex flex-wrap items-center gap-2 font-semibold">
                  {titular(registro)}
                  {!registro.activo && (
                    <Badge variant="outline" className="h-6 border-foreground font-mono uppercase text-foreground">
                      Inactivo
                    </Badge>
                  )}
                </p>
                {detalle(registro) && <p className="text-sm text-muted-foreground">{detalle(registro)}</p>}
              </div>
              <div className="flex flex-wrap gap-2">
                <Button variant="outline" disabled={ocupado} onClick={() => setDialogo({ tipo: 'editar', registro })}>
                  <Pencil />
                  Editar
                </Button>
                {clave === 'repuestos' && registro.activo && (
                  <Button variant="outline" disabled={ocupado} onClick={() => setDialogo({ tipo: 'stock', registro })}>
                    <PackagePlus />
                    Ingresar stock
                  </Button>
                )}
                <Button
                  variant="outline"
                  disabled={ocupado}
                  onClick={() =>
                    registro.activo
                      ? ejecutar(() => desactivarRegistro(clave, registro.id), 'Registro desactivado')
                      : ejecutar(() => editarRegistro(clave, registro.id, { activo: true }), 'Registro reactivado')
                  }
                >
                  {registro.activo ? 'Desactivar' : 'Reactivar'}
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {(creando || dialogo?.tipo === 'editar') && (
        <DialogoFormulario
          titulo={creando ? nuevo : 'Editar registro'}
          ayuda={creando ? 'Completa los datos del nuevo registro.' : ayudaEdicion}
          campos={campos.filter((campo) => creando || !campo.soloAlCrear)}
          inicial={creando ? {} : dialogo.registro}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={(valores) =>
            creando
              ? ejecutar(() => crearRegistro(clave, armarDatos(campos, valores, true)), 'Registro creado')
              : ejecutar(
                  () => editarRegistro(clave, dialogo.registro.id, armarDatos(campos, valores, false)),
                  'Cambios guardados',
                )
          }
        />
      )}
      {dialogo?.tipo === 'stock' && (
        <DialogoFormulario
          titulo={`Ingresar stock: ${dialogo.registro.nombre}`}
          ayuda={`Stock actual: ${dialogo.registro.stock}. El ingreso queda registrado como movimiento.`}
          campos={CAMPOS_STOCK}
          ocupado={ocupado}
          onCerrar={() => setDialogo(null)}
          onEnviar={({ cantidad, motivo }) =>
            ejecutar(
              () => ingresarStock(dialogo.registro.id, { cantidad: Number(cantidad), motivo: motivo.trim() }),
              'Stock actualizado',
            )
          }
        />
      )}
    </div>
  )
}
