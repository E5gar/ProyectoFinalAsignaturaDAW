const AVISOS = {
  RECIBIDO: 'Recibimos tu vehículo. Pronto empezará el diagnóstico.',
  DIAGNOSTICO: 'Estamos revisando tu vehículo para preparar el presupuesto.',
  PRESUPUESTADO: 'Tu presupuesto está listo. Aprueba o rechaza cada ítem.',
  APROBADO: 'Registramos tu aprobación. La reparación empezará pronto.',
  ESPERANDO_REPUESTO: 'Estamos esperando un repuesto para continuar.',
  EN_REPARACION: 'Estamos reparando tu vehículo.',
  CONTROL_CALIDAD: 'Estamos comprobando que todo haya quedado bien.',
  LISTO: 'Tu vehículo está listo. Ya puedes recogerlo.',
  ENTREGADO: 'Tu vehículo fue entregado. Gracias por tu visita.',
  RECHAZADO: 'Rechazaste el presupuesto. Coordina con el taller el recojo de tu vehículo.',
  ENTREGADO_SIN_REPARAR: 'Tu vehículo fue entregado sin reparar.',
  ANULADA: 'Esta orden fue anulada. Comunícate con el taller si tienes dudas.',
}

export function avisoDe(seguimiento) {
  if (seguimiento.estado === 'PRESUPUESTADO' && !seguimiento.puede_decidir) {
    const vencido = seguimiento.vence_en && new Date(seguimiento.vence_en) < new Date()
    return vencido
      ? 'El presupuesto venció. Pide al taller que te lo envíe de nuevo.'
      : 'Por ahora no se puede responder. Intenta de nuevo en unos minutos.'
  }
  return AVISOS[seguimiento.estado]
}

export const claveDeItem = (item) => `${item.tipo}-${item.id}`
