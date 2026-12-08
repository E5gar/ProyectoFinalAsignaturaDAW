import {
  Ban,
  CircleCheck,
  CircleX,
  ClipboardCheck,
  FileText,
  Flag,
  Handshake,
  Inbox,
  LogOut,
  Package,
  Stethoscope,
  Wrench,
} from 'lucide-react'

export const ESTADOS = {
  RECIBIDO: { nombre: 'Recibido', variante: 'neutro', Icono: Inbox },
  DIAGNOSTICO: { nombre: 'Diagnóstico', variante: 'curso', Icono: Stethoscope },
  PRESUPUESTADO: { nombre: 'Presupuestado', variante: 'curso', Icono: FileText },
  APROBADO: { nombre: 'Aprobado', variante: 'curso', Icono: CircleCheck },
  ESPERANDO_REPUESTO: { nombre: 'Esperando repuesto', variante: 'curso', Icono: Package },
  EN_REPARACION: { nombre: 'En reparación', variante: 'curso', Icono: Wrench },
  CONTROL_CALIDAD: { nombre: 'Control de calidad', variante: 'curso', Icono: ClipboardCheck },
  LISTO: { nombre: 'Listo', variante: 'final', Icono: Flag },
  ENTREGADO: { nombre: 'Entregado', variante: 'final', Icono: Handshake },
  RECHAZADO: { nombre: 'Rechazado', variante: 'acento', Icono: CircleX },
  ENTREGADO_SIN_REPARAR: { nombre: 'Entregado sin reparar', variante: 'neutro', Icono: LogOut },
  ANULADA: { nombre: 'Anulada', variante: 'acento', Icono: Ban },
}

export const ESTADOS_TABLERO = [
  'RECIBIDO',
  'DIAGNOSTICO',
  'PRESUPUESTADO',
  'APROBADO',
  'ESPERANDO_REPUESTO',
  'EN_REPARACION',
  'CONTROL_CALIDAD',
  'LISTO',
]

export const ESTADOS_ABIERTOS = [...ESTADOS_TABLERO, 'RECHAZADO']
