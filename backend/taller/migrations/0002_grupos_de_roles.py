from django.db import migrations

ROLES = ('ADMIN', 'RECEPCION', 'MECANICO')


def crear_grupos(apps, schema_editor):
    Grupo = apps.get_model('auth', 'Group')
    for rol in ROLES:
        Grupo.objects.get_or_create(name=rol)


def borrar_grupos(apps, schema_editor):
    Grupo = apps.get_model('auth', 'Group')
    Grupo.objects.filter(name__in=ROLES).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('taller', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(crear_grupos, borrar_grupos),
    ]
