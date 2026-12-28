import datetime
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Espacio',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(max_length=30, unique=True)),
                ('nombre', models.CharField(max_length=120)),
                ('tipo', models.CharField(choices=[('Laboratorio', 'Laboratorio'), ('AreaEstudio', 'Área de Estudio')], max_length=20)),
                ('piso', models.PositiveSmallIntegerField(default=3)),
                ('ala', models.CharField(choices=[('Izquierda', 'Ala Izquierda'), ('Derecha', 'Ala Derecha')], default='Izquierda', max_length=16)),
                ('posicion', models.PositiveSmallIntegerField(default=1)),
                ('ubicacion', models.CharField(max_length=160)),
                ('aforo_maximo', models.PositiveIntegerField()),
                ('horario_apertura', models.TimeField(default=datetime.time(8, 0))),
                ('horario_cierre', models.TimeField(default=datetime.time(17, 0))),
                ('alquilable', models.BooleanField(default=True)),
                ('estado', models.CharField(choices=[('Activo', 'Activo'), ('Mantenimiento', 'Mantenimiento'), ('Inactivo', 'Inactivo')], default='Activo', max_length=20)),
                ('descripcion', models.TextField(blank=True, default='')),
            ],
            options={
                'db_table': 'Espacio',
                'ordering': ['piso', 'ala', 'posicion', 'codigo'],
            },
        ),
        migrations.CreateModel(
            name='Usuario',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
                ('correo', models.EmailField(max_length=160, unique=True)),
                ('password_hash', models.CharField(max_length=256)),
                ('rol', models.CharField(choices=[('Estudiante', 'Estudiante'), ('Profesor', 'Profesor'), ('PersonalEncargado', 'Personal Encargado')], default='Estudiante', max_length=24)),
                ('estado_cuenta', models.CharField(choices=[('Activa', 'Activa'), ('Suspendida', 'Suspendida')], default='Activa', max_length=20)),
                ('creado_en', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'Usuario',
                'ordering': ['rol', 'nombre'],
            },
        ),
        migrations.CreateModel(
            name='Equipamiento',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
                ('cantidad', models.PositiveIntegerField(default=1)),
                ('estado', models.CharField(choices=[('Disponible', 'Disponible'), ('Dañado', 'Dañado'), ('Mantenimiento', 'Mantenimiento')], default='Disponible', max_length=20)),
                ('espacio', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='equipamientos', to='reservas.espacio')),
            ],
            options={
                'db_table': 'Equipamiento',
                'ordering': ['espacio__codigo', 'nombre'],
            },
        ),
        migrations.CreateModel(
            name='Reserva',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha', models.DateField()),
                ('hora_inicio', models.TimeField()),
                ('hora_fin', models.TimeField()),
                ('asistentes', models.PositiveIntegerField()),
                ('motivo', models.CharField(max_length=250)),
                ('requiere_software', models.BooleanField(default=False)),
                ('software_requerido', models.CharField(blank=True, default='', max_length=250)),
                ('aval_confirmado', models.BooleanField(default=False)),
                ('fecha_aval', models.DateTimeField(blank=True, null=True)),
                ('observacion_profesor', models.CharField(blank=True, default='', max_length=250)),
                ('estado', models.CharField(choices=[('PendienteAvalProfesor', 'Pendiente de aval docente'), ('Pendiente', 'Pendiente de autorización'), ('Aprobada', 'Aprobada'), ('Finalizada', 'Finalizada'), ('Cancelada', 'Cancelada')], default='Pendiente', max_length=24)),
                ('observacion_encargado', models.CharField(blank=True, default='', max_length=250)),
                ('creado_en', models.DateTimeField(auto_now_add=True)),
                ('actualizado_en', models.DateTimeField(auto_now=True)),
                ('espacio', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reservas', to='reservas.espacio')),
                ('profesor_aval', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='avales_asignados', to='reservas.usuario')),
                ('solicitante', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reservas', to='reservas.usuario')),
            ],
            options={
                'db_table': 'Reserva',
                'ordering': ['-fecha', 'hora_inicio', '-creado_en'],
                'indexes': [models.Index(fields=['espacio', 'fecha', 'estado'], name='IXReservaEspacioFecha'), models.Index(fields=['solicitante', 'fecha', 'estado'], name='IXReservaUsuarioFecha')],
            },
        ),
        migrations.CreateModel(
            name='Bloqueo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha', models.DateField()),
                ('hora_inicio', models.TimeField()),
                ('hora_fin', models.TimeField()),
                ('motivo', models.CharField(max_length=200)),
                ('creado_en', models.DateTimeField(auto_now_add=True)),
                ('espacio', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='bloqueos', to='reservas.espacio')),
                ('creado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='bloqueos_creados', to='reservas.usuario')),
            ],
            options={
                'db_table': 'Bloqueo',
                'ordering': ['-fecha', 'hora_inicio'],
                'indexes': [models.Index(fields=['espacio', 'fecha'], name='IXBloqueoEspacioFecha')],
            },
        ),
    ]
