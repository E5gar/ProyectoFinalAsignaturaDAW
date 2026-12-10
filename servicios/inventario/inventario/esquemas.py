from drf_spectacular.extensions import OpenApiAuthenticationExtension


class EsquemaAutenticacionRemota(OpenApiAuthenticationExtension):
    target_class = 'inventario.autenticacion.AutenticacionRemota'
    name = 'tokenAuth'

    def get_security_definition(self, auto_schema):
        return {
            'type': 'apiKey',
            'in': 'header',
            'name': 'Authorization',
            'description': 'Token de sesión con el formato: Token <tu_token>',
        }
