const HORA = 60 * 60 * 1000

function enHoras(horas) {
  return new Date(Date.now() + horas * HORA).toISOString()
}

function orden(id, estado, placa, marca, modelo, cliente, extra = {}) {
  return {
    id,
    estado,
    vehiculo: { id, placa, marca, modelo, anio: 2019 },
    cliente,
    mecanico: null,
    bahia: null,
    fecha_ingreso: enHoras(-30),
    fecha_prometida: null,
    semaforo: null,
    ...extra,
  }
}

export const ORDENES_SIMULADAS = [
  orden(8, 'RECIBIDO', 'ABC123', 'Toyota', 'Yaris', 'Marta Rojas', {
    fecha_prometida: enHoras(48),
    semaforo: 'verde',
  }),
  orden(7, 'DIAGNOSTICO', 'W2K456', 'Kia', 'Rio', 'Luis Paredes', {
    mecanico: 'Carlos Quispe',
    fecha_prometida: enHoras(10),
    semaforo: 'amarillo',
  }),
  orden(6, 'PRESUPUESTADO', 'BHT908', 'Hyundai', 'Accent', 'Rosa Huamán', {
    mecanico: 'Carlos Quispe',
  }),
  orden(5, 'ESPERANDO_REPUESTO', 'F5M221', 'Nissan', 'Sentra', 'Jorge Camarena', {
    mecanico: 'Ana Torres',
    fecha_prometida: enHoras(-5),
    semaforo: 'rojo',
  }),
  orden(4, 'EN_REPARACION', 'C7P310', 'Chevrolet', 'Sail', 'Elena Poma', {
    mecanico: 'Ana Torres',
    bahia: 'Bahía 1',
    fecha_prometida: enHoras(30),
    semaforo: 'verde',
  }),
  orden(3, 'CONTROL_CALIDAD', 'D1R774', 'Suzuki', 'Swift', 'Pedro Lazo', {
    mecanico: 'Carlos Quispe',
    bahia: 'Bahía 2',
    fecha_prometida: enHoras(6),
    semaforo: 'amarillo',
  }),
  orden(2, 'LISTO', 'A9T652', 'Mazda', '3', 'Carmen Soto', {
    mecanico: 'Ana Torres',
  }),
  orden(1, 'ENTREGADO', 'B3N118', 'Volkswagen', 'Gol', 'Raúl Meza', {
    mecanico: 'Carlos Quispe',
  }),
]
