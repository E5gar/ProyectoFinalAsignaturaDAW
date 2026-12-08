const FECHA = new Intl.DateTimeFormat('es-PE', {
  day: '2-digit',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'America/Lima',
})

export function formatearFecha(valor) {
  return valor ? FECHA.format(new Date(valor)) : 'Sin fecha'
}
