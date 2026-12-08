const resumen = (terminadas, total, detenido, efectivo) => ({
  ordenes_terminadas: terminadas,
  promedio_total_horas: total,
  promedio_detenido_horas: detenido,
  promedio_efectivo_horas: efectivo,
})

export function simularIndicadores({ desde, hasta }) {
  return Promise.resolve({
    desde: desde ?? null,
    hasta: hasta ?? null,
    resumen: resumen(5, 26.4, 9.2, 17.2),
    bahias: [
      { id: 1, nombre: 'Bahía 1', ...resumen(3, 28, 11, 17) },
      { id: 2, nombre: 'Bahía 2', ...resumen(2, 24, 6.5, 17.5) },
      { id: 3, nombre: 'Bahía 3', ...resumen(0, null, null, null) },
    ],
  })
}
