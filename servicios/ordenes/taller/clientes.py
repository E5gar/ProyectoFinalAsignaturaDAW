import requests
from django.conf import settings

from .excepciones import DatosInvalidos, ServicioNoDisponible


def _pedir(metodo, base, ruta, **opciones):
    try:
        return requests.request(
            metodo,
            f'{base}/api/{ruta}',
            headers={'X-Clave-Interna': settings.INTERNAL_API_KEY},
            timeout=settings.TIEMPO_ESPERA_SERVICIOS,
            **opciones,
        )
    except requests.RequestException:
        raise ServicioNoDisponible()


def _cuerpo(respuesta):
    if respuesta.status_code >= 500:
        raise ServicioNoDisponible()
    try:
        cuerpo = respuesta.json()
    except ValueError:
        raise ServicioNoDisponible()
    if respuesta.status_code >= 400:
        mensaje = cuerpo.get('mensaje') if isinstance(cuerpo, dict) else None
        raise DatosInvalidos(mensaje)
    return cuerpo


def obtener_repuesto(repuesto_id):
    respuesta = _pedir('get', settings.INVENTARIO_URL, f'interno/repuestos/{repuesto_id}/')
    if respuesta.status_code == 404:
        return None
    return _cuerpo(respuesta)


def listar_repuestos():
    return _cuerpo(_pedir('get', settings.INVENTARIO_URL, 'interno/repuestos/'))


def reservar_stock(orden_id, lineas, usuario_id):
    return _cuerpo(
        _pedir(
            'post',
            settings.INVENTARIO_URL,
            'interno/stock/reservar/',
            json={'orden_id': orden_id, 'usuario_id': usuario_id, 'lineas': lineas},
        )
    )


def devolver_stock(orden_id, lineas, motivo, usuario_id):
    return _cuerpo(
        _pedir(
            'post',
            settings.INVENTARIO_URL,
            'interno/stock/devolver/',
            json={
                'orden_id': orden_id,
                'usuario_id': usuario_id,
                'motivo': motivo,
                'lineas': lineas,
            },
        )
    )


def registrar_merma(orden_id, repuesto_id, cantidad, motivo, usuario_id):
    return _cuerpo(
        _pedir(
            'post',
            settings.INVENTARIO_URL,
            'interno/stock/merma/',
            json={
                'orden_id': orden_id,
                'usuario_id': usuario_id,
                'repuesto_id': repuesto_id,
                'cantidad': cantidad,
                'motivo': motivo,
            },
        )
    )


def stock_bajo():
    return _cuerpo(_pedir('get', settings.INVENTARIO_URL, 'interno/stock/bajo/'))


def obtener_usuario(usuario_id):
    respuesta = _pedir('get', settings.USUARIOS_URL, f'interno/usuarios/{usuario_id}/')
    if respuesta.status_code == 404:
        return None
    return _cuerpo(respuesta)


def buscar_usuario(username):
    respuesta = _pedir(
        'get',
        settings.USUARIOS_URL,
        'interno/usuarios/buscar/',
        params={'username': username},
    )
    if respuesta.status_code == 404:
        return None
    return _cuerpo(respuesta)
