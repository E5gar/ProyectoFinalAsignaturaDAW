export function mensajeDeError(error) {
  if (!error.response) {
    return 'No se pudo conectar con el servidor. Revisa tu conexión e intenta de nuevo.'
  }
  return error.response.data?.mensaje ?? 'Ocurrió un problema inesperado. Intenta de nuevo.'
}
