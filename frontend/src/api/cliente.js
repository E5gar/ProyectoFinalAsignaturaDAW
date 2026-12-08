import axios from 'axios'

export const CLAVE_TOKEN = 'token'
export const CLAVE_USUARIO = 'usuario'

const cliente = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
})

cliente.interceptors.request.use((config) => {
  const token = localStorage.getItem(CLAVE_TOKEN)
  const esPublica = config.url.startsWith('/publico/') || config.url.startsWith('/auth/')
  if (token && !esPublica) {
    config.headers.Authorization = `Token ${token}`
  }
  return config
})

cliente.interceptors.response.use(
  (respuesta) => respuesta,
  (error) => {
    const url = error.config?.url ?? ''
    if (error.response?.status === 401 && !url.startsWith('/auth/')) {
      localStorage.removeItem(CLAVE_TOKEN)
      localStorage.removeItem(CLAVE_USUARIO)
      window.location.assign('/login')
    }
    return Promise.reject(error)
  },
)

export default cliente
