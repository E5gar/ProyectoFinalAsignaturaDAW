import cliente from '@/api/cliente'

const USAR_DATOS_SIMULADOS = import.meta.env.VITE_DATOS_SIMULADOS === 'true'
const CLAVE_SIMULADA = 'demo'

function simularIngreso({ usuario, clave }) {
  if (clave !== CLAVE_SIMULADA) {
    return Promise.reject({
      response: {
        status: 401,
        data: { codigo: 'NO_AUTENTICADO', mensaje: 'Usuario o contraseña incorrectos.' },
      },
    })
  }
  const rol = ['RECEPCION', 'MECANICO'].find((nombre) => usuario.toUpperCase().startsWith(nombre)) ?? 'ADMIN'
  return Promise.resolve({ token: 'simulado', rol, usuario, nombre: usuario })
}

export async function iniciarSesion(credenciales) {
  if (USAR_DATOS_SIMULADOS) {
    return simularIngreso(credenciales)
  }
  const { data } = await cliente.post('/auth/login/', credenciales)
  return data
}
