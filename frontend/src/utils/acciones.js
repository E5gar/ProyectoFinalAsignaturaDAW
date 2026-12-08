export const CAMBIOS_DE_ESTADO = {
  RECIBIDO: [{ estado: 'DIAGNOSTICO', texto: 'Iniciar diagnóstico' }],
  APROBADO: [{ estado: 'EN_REPARACION', texto: 'Iniciar reparación' }],
  EN_REPARACION: [
    { estado: 'CONTROL_CALIDAD', texto: 'Pasar a control de calidad' },
    { estado: 'ESPERANDO_REPUESTO', texto: 'Esperar repuesto' },
  ],
  CONTROL_CALIDAD: [
    { estado: 'LISTO', texto: 'Marcar como lista' },
    { estado: 'EN_REPARACION', texto: 'Devolver a reparación' },
  ],
}

export const ESTADOS_ANULABLES = ['RECIBIDO', 'DIAGNOSTICO', 'PRESUPUESTADO', 'APROBADO', 'ESPERANDO_REPUESTO']
export const ESTADOS_ENTREGABLES = ['LISTO', 'RECHAZADO']
export const ESTADOS_CERRADOS = ['ENTREGADO', 'ENTREGADO_SIN_REPARAR', 'ANULADA']

export const TEXTO_REVERSION = {
  LISTO: 'Revertir a En reparación',
  ENTREGADO: 'Revertir a Listo',
}
