import django.db.models.deletion
import django.utils.timezone
import taller.models
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Bahia',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=60, unique=True)),
                ('activo', models.BooleanField(default=True)),
            ],
        ),
        migrations.CreateModel(
            name='Cliente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
                ('telefono', models.CharField(max_length=20)),
                ('documento', models.CharField(blank=True, max_length=20)),
            ],
        ),
        migrations.CreateModel(
            name='Auditoria',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('accion', models.CharField(max_length=60)),
                ('detalle', models.TextField(blank=True)),
                ('fecha', models.DateTimeField(default=django.utils.timezone.now)),
                ('usuario', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-fecha', '-id'],
            },
        ),
        migrations.CreateModel(
            name='Mecanico',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
                ('activo', models.BooleanField(default=True)),
                ('usuario', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='mecanico', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Orden',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estado', models.CharField(choices=[('RECIBIDO', 'Recibido'), ('DIAGNOSTICO', 'DiagnÃ³stico'), ('PRESUPUESTADO', 'Presupuestado'), ('APROBADO', 'Aprobado'), ('ESPERANDO_REPUESTO', 'Esperando repuesto'), ('EN_REPARACION', 'En reparaciÃ³n'), ('CONTROL_CALIDAD', 'Control de calidad'), ('LISTO', 'Listo'), ('ENTREGADO', 'Entregado'), ('RECHAZADO', 'Rechazado'), ('ENTREGADO_SIN_REPARAR', 'Entregado sin reparar'), ('ANULADA', 'Anulada')], db_index=True, default='RECIBIDO', max_length=30)),
                ('version', models.PositiveIntegerField(default=1)),
                ('checklist', models.JSONField(blank=True, default=dict)),
                ('kilometraje', models.PositiveIntegerField()),
                ('combustible', models.CharField(choices=[('vacio', 'VacÃ­o'), ('un_cuarto', '1/4'), ('medio', '1/2'), ('tres_cuartos', '3/4'), ('lleno', 'Lleno')], default='vacio', max_length=20)),
                ('danios_visibles', models.TextField(blank=True)),
                ('objetos_dejados', models.TextField(blank=True)),
                ('motivo_kilometraje', models.TextField(blank=True)),
                ('diagnostico', models.TextField(blank=True)),
                ('notas_internas', models.TextField(blank=True)),
                ('notas_cliente', models.TextField(blank=True)),
                ('fecha_prometida', models.DateTimeField(blank=True, null=True)),
                ('proximo_mantenimiento_fecha', models.DateField(blank=True, null=True)),
                ('proximo_mantenimiento_km', models.PositiveIntegerField(blank=True, null=True)),
                ('presupuesto_enviado_en', models.DateTimeField(blank=True, null=True)),
                ('presupuesto_vence_en', models.DateTimeField(blank=True, null=True)),
                ('costo_revision', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=10)),
                ('revision_informada', models.BooleanField(default=False)),
                ('token_publico', models.CharField(default=taller.models.generar_token_publico, editable=False, max_length=64, unique=True)),
                ('enlace_expira_en', models.DateTimeField(blank=True, null=True)),
                ('intentos_fallidos', models.PositiveSmallIntegerField(default=0)),
                ('bloqueado_hasta', models.DateTimeField(blank=True, null=True)),
                ('recoge_nombre', models.CharField(blank=True, max_length=120)),
                ('recoge_dni', models.CharField(blank=True, max_length=8)),
                ('fecha_ingreso', models.DateTimeField(default=django.utils.timezone.now)),
                ('fecha_entrega', models.DateTimeField(blank=True, null=True)),
                ('clave_idempotencia', models.CharField(blank=True, max_length=64, null=True, unique=True)),
                ('bahia', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='ordenes', to='taller.bahia')),
                ('cliente', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ordenes', to='taller.cliente')),
                ('mecanico', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='ordenes', to='taller.mecanico')),
            ],
            options={
                'ordering': ['-id'],
            },
        ),
        migrations.CreateModel(
            name='HistorialEstado',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estado_anterior', models.CharField(blank=True, choices=[('RECIBIDO', 'Recibido'), ('DIAGNOSTICO', 'DiagnÃ³stico'), ('PRESUPUESTADO', 'Presupuestado'), ('APROBADO', 'Aprobado'), ('ESPERANDO_REPUESTO', 'Esperando repuesto'), ('EN_REPARACION', 'En reparaciÃ³n'), ('CONTROL_CALIDAD', 'Control de calidad'), ('LISTO', 'Listo'), ('ENTREGADO', 'Entregado'), ('RECHAZADO', 'Rechazado'), ('ENTREGADO_SIN_REPARAR', 'Entregado sin reparar'), ('ANULADA', 'Anulada')], max_length=30)),
                ('estado_nuevo', models.CharField(choices=[('RECIBIDO', 'Recibido'), ('DIAGNOSTICO', 'DiagnÃ³stico'), ('PRESUPUESTADO', 'Presupuestado'), ('APROBADO', 'Aprobado'), ('ESPERANDO_REPUESTO', 'Esperando repuesto'), ('EN_REPARACION', 'En reparaciÃ³n'), ('CONTROL_CALIDAD', 'Control de calidad'), ('LISTO', 'Listo'), ('ENTREGADO', 'Entregado'), ('RECHAZADO', 'Rechazado'), ('ENTREGADO_SIN_REPARAR', 'Entregado sin reparar'), ('ANULADA', 'Anulada')], max_length=30)),
                ('actor', models.CharField(choices=[('personal', 'Personal'), ('cliente', 'Cliente')], default='personal', max_length=10)),
                ('motivo', models.TextField(blank=True)),
                ('fecha', models.DateTimeField(default=django.utils.timezone.now)),
                ('usuario', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('orden', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='historial', to='taller.orden')),
            ],
            options={
                'ordering': ['fecha', 'id'],
            },
        ),
        migrations.CreateModel(
            name='Repuesto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(max_length=40, unique=True)),
                ('nombre', models.CharField(max_length=120)),
                ('precio', models.DecimalField(decimal_places=2, max_digits=10)),
                ('stock', models.PositiveIntegerField(default=0)),
                ('stock_minimo', models.PositiveIntegerField(default=0)),
                ('activo', models.BooleanField(default=True)),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(('precio__gte', 0)), name='repuesto_precio_no_negativo')],
            },
        ),
        migrations.CreateModel(
            name='ServicioCatalogo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
                ('precio_sugerido', models.DecimalField(decimal_places=2, max_digits=10)),
                ('duracion_minutos', models.PositiveIntegerField(default=60)),
                ('activo', models.BooleanField(default=True)),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(('precio_sugerido__gte', 0)), name='servicio_precio_no_negativo')],
            },
        ),
        migrations.CreateModel(
            name='Vehiculo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('placa', models.CharField(max_length=10, unique=True)),
                ('marca', models.CharField(max_length=60)),
                ('modelo', models.CharField(max_length=60)),
                ('anio', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('propietario', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='vehiculos', to='taller.cliente')),
            ],
        ),
        migrations.AddField(
            model_name='orden',
            name='vehiculo',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ordenes', to='taller.vehiculo'),
        ),
        migrations.CreateModel(
            name='OrdenRepuesto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('descripcion', models.CharField(max_length=200)),
                ('cantidad', models.PositiveIntegerField(default=1)),
                ('precio', models.DecimalField(decimal_places=2, max_digits=10)),
                ('descuento', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=10)),
                ('aporta_cliente', models.BooleanField(default=False)),
                ('decision', models.CharField(choices=[('pendiente', 'Pendiente'), ('aprobado', 'Aprobado'), ('rechazado', 'Rechazado')], default='pendiente', max_length=12)),
                ('stock_descontado', models.BooleanField(default=False)),
                ('orden', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='repuestos', to='taller.orden')),
                ('repuesto', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='lineas_orden', to='taller.repuesto')),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(('cantidad__gte', 1)), name='orden_repuesto_cantidad_minima'), models.CheckConstraint(condition=models.Q(('precio__gte', 0)), name='orden_repuesto_precio_no_negativo'), models.CheckConstraint(condition=models.Q(('descuento__gte', 0)), name='orden_repuesto_descuento_no_negativo')],
            },
        ),
        migrations.CreateModel(
            name='MovimientoStock',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo', models.CharField(choices=[('ingreso', 'Ingreso'), ('salida', 'Salida'), ('devolucion', 'DevoluciÃ³n'), ('merma', 'Merma')], max_length=12)),
                ('cantidad', models.PositiveIntegerField()),
                ('motivo', models.TextField(blank=True)),
                ('fecha', models.DateTimeField(default=django.utils.timezone.now)),
                ('usuario', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('orden', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='movimientos_stock', to='taller.orden')),
                ('repuesto', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='movimientos', to='taller.repuesto')),
            ],
            options={
                'ordering': ['-fecha', '-id'],
                'constraints': [models.CheckConstraint(condition=models.Q(('cantidad__gte', 1)), name='movimiento_stock_cantidad_minima')],
            },
        ),
        migrations.CreateModel(
            name='ManoObra',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('descripcion', models.CharField(max_length=200)),
                ('precio', models.DecimalField(decimal_places=2, max_digits=10)),
                ('decision', models.CharField(choices=[('pendiente', 'Pendiente'), ('aprobado', 'Aprobado'), ('rechazado', 'Rechazado')], default='pendiente', max_length=12)),
                ('orden', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mano_obra', to='taller.orden')),
                ('servicio', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='lineas_orden', to='taller.serviciocatalogo')),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(('precio__gte', 0)), name='mano_obra_precio_no_negativo')],
            },
        ),
        migrations.AddConstraint(
            model_name='orden',
            constraint=models.UniqueConstraint(condition=models.Q(('estado__in', ('ENTREGADO', 'ENTREGADO_SIN_REPARAR', 'ANULADA')), _negated=True), fields=('vehiculo',), name='una_orden_abierta_por_vehiculo'),
        ),
        migrations.AddConstraint(
            model_name='orden',
            constraint=models.UniqueConstraint(condition=models.Q(('estado__in', ('EN_REPARACION', 'CONTROL_CALIDAD'))), fields=('bahia',), name='una_orden_en_bahia_a_la_vez'),
        ),
        migrations.AddConstraint(
            model_name='orden',
            constraint=models.CheckConstraint(condition=models.Q(('costo_revision__gte', 0)), name='orden_costo_revision_no_negativo'),
        ),
    ]
