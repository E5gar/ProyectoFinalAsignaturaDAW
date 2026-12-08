import axios from 'axios'

export const CLAVE_TOKEN = 'token'
export const CLAVE_USUARIO = 'usuario'

const cliente = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
})

const esSinSesion = (url = '') => url.startsWith('/publico/') || url.startsWith('/auth/')

cliente.interceptors.request.use((config) => {
  const token = localStorage.getItem(CLAVE_TOKEN)
  if (token && !esSinSesion(config.url)) {
    config.headers.Authorization = `Token ${token}`
  }
  return config
})

cliente.interceptors.response.use(
  (respuesta) => respuesta,
  (error) => {
    if (error.response?.status === 401 && !esSinSesion(error.config?.url)) {
      localStorage.removeItem(CLAVE_TOKEN)
      localStorage.removeItem(CLAVE_USUARIO)
      window.location.assign('/login')
    }
    return Promise.reject(error)
  },
)

export default cliente
