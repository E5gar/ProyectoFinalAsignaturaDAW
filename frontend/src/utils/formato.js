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

export function aEntradaDeFecha(valor) {
  if (!valor) return ''
  const enLima = new Date(new Date(valor).getTime() - 5 * 60 * 60 * 1000)
  return enLima.toISOString().slice(0, 16)
}

const DIA = new Intl.DateTimeFormat('es-PE', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  timeZone: 'America/Lima',
})

export function formatearDia(valor) {
  return valor ? DIA.format(new Date(valor)) : 'Sin fecha'
}
