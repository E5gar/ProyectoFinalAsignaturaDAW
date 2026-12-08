export const CATALOGOS = [
  {
    clave: 'repuestos',
    titulo: 'Repuestos',
    nuevo: 'Nuevo repuesto',
    ayudaEdicion: 'El stock cambia solo con ingresos, devoluciones y reservas.',
    campos: [
      { nombre: 'codigo', etiqueta: 'Código', maxLength: 40, requerido: true },
      { nombre: 'nombre', etiqueta: 'Nombre', maxLength: 120, requerido: true },
      { nombre: 'precio', etiqueta: 'Precio (S/)', tipo: 'decimal', requerido: true },
      { nombre: 'stock', etiqueta: 'Stock inicial', tipo: 'entero', min: 0, requerido: true, soloAlCrear: true },
      { nombre: 'stock_minimo', etiqueta: 'Stock mínimo', tipo: 'entero', min: 0, requerido: true },
    ],
    titular: (registro) => registro.nombre,
    detalle: (registro) =>
      `${registro.codigo} · Stock ${registro.stock} (mínimo ${registro.stock_minimo}) · S/ ${registro.precio}`,
  },
  {
    clave: 'mecanicos',
    titulo: 'Mecánicos',
    nuevo: 'Nuevo mecánico',
    ayudaEdicion: 'El usuario permite que el mecánico vea sus órdenes al iniciar sesión.',
    campos: [
      { nombre: 'nombre', etiqueta: 'Nombre', maxLength: 120, requerido: true },
      { nombre: 'usuario_id', etiqueta: 'Número de usuario (opcional)', tipo: 'entero', min: 1, nulable: true },
    ],
    titular: (registro) => registro.nombre,
    detalle: (registro) => (registro.usuario ? `Usuario: ${registro.usuario}` : 'Sin usuario asociado'),
  },
  {
    clave: 'bahias',
    titulo: 'Bahías',
    nuevo: 'Nueva bahía',
    ayudaEdicion: 'No se puede desactivar una bahía con un vehículo en reparación.',
    campos: [{ nombre: 'nombre', etiqueta: 'Nombre', maxLength: 60, requerido: true }],
    titular: (registro) => registro.nombre,
    detalle: () => '',
  },
  {
    clave: 'servicios',
    titulo: 'Servicios',
    nuevo: 'Nuevo servicio',
    ayudaEdicion: 'Los precios de órdenes ya presupuestadas no cambian.',
    campos: [
      { nombre: 'nombre', etiqueta: 'Nombre', maxLength: 120, requerido: true },
      { nombre: 'precio_sugerido', etiqueta: 'Precio sugerido (S/)', tipo: 'decimal', requerido: true },
      { nombre: 'duracion_minutos', etiqueta: 'Duración (minutos)', tipo: 'entero', min: 1, requerido: true },
    ],
    titular: (registro) => registro.nombre,
    detalle: (registro) => `S/ ${registro.precio_sugerido} · ${registro.duracion_minutos} min`,
  },
]

export function armarDatos(campos, valores, creando) {
  const datos = {}
  for (const { nombre, tipo = 'texto', soloAlCrear, nulable } of campos) {
    if (soloAlCrear && !creando) continue
    const texto = (valores[nombre] ?? '').trim()
    if (texto === '') {
      if (nulable && !creando) datos[nombre] = null
      continue
    }
    if (tipo === 'entero') datos[nombre] = Number(texto)
    else if (tipo === 'decimal') datos[nombre] = Number(texto).toFixed(2)
    else datos[nombre] = texto
  }
  return datos
}
