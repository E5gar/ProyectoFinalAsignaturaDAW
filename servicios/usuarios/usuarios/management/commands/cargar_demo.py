from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from usuarios import constantes

USUARIOS = [
    ('admin_demo', constantes.ROL_ADMIN, 'Rosa', 'Vargas'),
    ('recepcion_demo', constantes.ROL_RECEPCION, 'Diana', 'Salazar'),
    ('mecanico_demo', constantes.ROL_MECANICO, 'Carlos', 'Ramos'),
]


class Command(BaseCommand):
    help = 'Crea los usuarios de demostración del taller.'

    def add_arguments(self, parser):
        parser.add_argument('--clave', default='demo-taller-2026')

    def handle(self, *args, **opciones):
        if not settings.DEBUG:
            raise CommandError('Este comando solo se ejecuta con DEBUG activo.')
        with transaction.atomic():
            User.objects.filter(username__in=[usuario[0] for usuario in USUARIOS]).delete()
            for nombre, rol, primero, apellido in USUARIOS:
                usuario = User.objects.create_user(
                    username=nombre,
                    password=opciones['clave'],
                    first_name=primero,
                    last_name=apellido,
                )
                usuario.groups.add(Group.objects.get(name=rol))
        self.stdout.write(self.style.SUCCESS('Usuarios de demostración cargados.'))
        nombres = ', '.join(usuario[0] for usuario in USUARIOS)
        self.stdout.write(f'Usuarios: {nombres}. Clave: {opciones["clave"]}')
