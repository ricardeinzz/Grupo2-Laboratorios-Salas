"""Comando idempotente para poblar el edificio real de la FIS (EPN) y datos de demostración."""

from __future__ import annotations

from datetime import time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from reservas.models import Bloqueo, Equipamiento, Espacio, Reserva, Usuario
from reservas.services import proximo_dia_habil


class Command(BaseCommand):
    help = "Carga usuarios demo @epn.edu.ec, los 30 recintos reales de los Pisos 3, 4 y 5 de la FIS y reservas de prueba."

    def handle(self, *args, **options):
        usuarios_def = [
            ("Ricardo Cisneros", "ricardo.cisneros@epn.edu.ec", Usuario.ROL_ESTUDIANTE),
            ("Juan Bolaños", "juan.bolanos@epn.edu.ec", Usuario.ROL_ESTUDIANTE),
            ("Ing. Marcos Córdova", "marcos.cordova@epn.edu.ec", Usuario.ROL_PROFESOR),
            ("Dra. Ana Valencia", "ana.valencia@epn.edu.ec", Usuario.ROL_PROFESOR),
            ("Jair Paez (Encargado Piso 3)", "encargado.fis@epn.edu.ec", Usuario.ROL_ENCARGADO),
            ("Josue Calvopiña (Encargado Piso 3)", "josue.calvopina@epn.edu.ec", Usuario.ROL_ENCARGADO),
        ]
        usuarios: dict[str, Usuario] = {}
        for nombre, correo, rol in usuarios_def:
            u, created = Usuario.objects.get_or_create(
                correo=correo,
                defaults={"nombre": nombre, "rol": rol, "estado_cuenta": Usuario.ESTADO_ACTIVA},
            )
            if created:
                u.set_password("Fis2026*")
                u.save()
            usuarios[correo] = u

        piso3_labs = [
            ("LAB-301", "Laboratorio de Programación I", Espacio.ALA_IZQUIERDA, 1, 28, "Estaciones con Python, Java y Git para prácticas de desarrollo."),
            ("LAB-302", "Laboratorio de Programación II", Espacio.ALA_IZQUIERDA, 2, 28, "Laboratorio multipropósito con proyector HD y red gigabit."),
            ("LAB-303", "Laboratorio de Bases de Datos", Espacio.ALA_IZQUIERDA, 3, 24, "Equipos preparados para SQL Server, PostgreSQL y modelado."),
            ("LAB-304", "Laboratorio de Ingeniería de Software", Espacio.ALA_IZQUIERDA, 4, 24, "Ambiente colaborativo para pruebas, integración y arquitectura."),
            ("LAB-305", "Laboratorio de Redes y Conectividad", Espacio.ALA_IZQUIERDA, 5, 20, "Estaciones equipadas para simulación y prácticas de red."),
            ("LAB-306", "Laboratorio de Sistemas Operativos", Espacio.ALA_DERECHA, 1, 24, "Entornos virtuales Linux/Windows para prácticas de sistemas."),
            ("LAB-307", "Laboratorio de Desarrollo Web", Espacio.ALA_DERECHA, 2, 26, "Estaciones con soporte para Django, Node y despliegue local."),
            ("LAB-308", "Laboratorio de Inteligencia Artificial", Espacio.ALA_DERECHA, 3, 20, "Estaciones con aceleración para modelos y análisis de datos."),
            ("LAB-309", "Laboratorio de Seguridad Informática", Espacio.ALA_DERECHA, 4, 20, "Ambiente aislado para auditoría y pruebas controladas."),
            ("LAB-310", "Laboratorio de Computación Gráfica", Espacio.ALA_DERECHA, 5, 22, "Monitores calibrados para diseño 3D, CAD y visualización."),
        ]

        piso4_labs = [
            ("LAB-401", "Laboratorio de Investigación Aplicada A", Espacio.ALA_IZQUIERDA, 1, 22, "Laboratorio del Piso 4 habilitado para alquiler académico.", True),
            ("LAB-402", "Laboratorio de Innovación y Prototipado B", Espacio.ALA_IZQUIERDA, 2, 22, "Laboratorio del Piso 4 habilitado para alquiler y talleres.", True),
            ("LAB-403", "Laboratorio Universitario 403", Espacio.ALA_IZQUIERDA, 3, 24, "Reservado para docencia regular e investigación interna.", False),
            ("LAB-404", "Laboratorio Universitario 404", Espacio.ALA_IZQUIERDA, 4, 24, "Reservado para docencia regular e investigación interna.", False),
            ("LAB-405", "Laboratorio Universitario 405", Espacio.ALA_IZQUIERDA, 5, 24, "Reservado para docencia regular e investigación interna.", False),
            ("LAB-406", "Laboratorio Universitario 406", Espacio.ALA_DERECHA, 1, 24, "Reservado para docencia regular e investigación interna.", False),
            ("LAB-407", "Laboratorio Universitario 407", Espacio.ALA_DERECHA, 2, 24, "Reservado para docencia regular e investigación interna.", False),
            ("LAB-408", "Laboratorio Universitario 408", Espacio.ALA_DERECHA, 3, 24, "Reservado para docencia regular e investigación interna.", False),
            ("LAB-409", "Laboratorio Universitario 409", Espacio.ALA_DERECHA, 4, 24, "Reservado para docencia regular e investigación interna.", False),
            ("LAB-410", "Laboratorio Universitario 410", Espacio.ALA_DERECHA, 5, 24, "Reservado para docencia regular e investigación interna.", False),
        ]

        piso5_aulas = [
            ("AULA-501", "Aula de Estudio 501", Espacio.ALA_IZQUIERDA, 1, 12, "Sala luminosa para estudio grupal y revisión de proyectos."),
            ("AULA-502", "Aula de Estudio 502", Espacio.ALA_IZQUIERDA, 2, 12, "Espacio con pizarra acrílica amplia y mesas modulares."),
            ("AULA-503", "Aula de Estudio 503", Espacio.ALA_IZQUIERDA, 3, 16, "Sala mediana para tutorías y trabajo colaborativo."),
            ("AULA-504", "Aula de Estudio 504", Espacio.ALA_IZQUIERDA, 4, 16, "Equipada con pantalla HDMI y conectividad inalámbrica."),
            ("AULA-505", "Aula de Estudio 505", Espacio.ALA_IZQUIERDA, 5, 20, "Aula amplia para exposiciones y ensayos de defensa."),
            ("AULA-506", "Aula de Estudio 506", Espacio.ALA_DERECHA, 1, 10, "Sala silenciosa para grupos pequeños de estudio."),
            ("AULA-507", "Aula de Estudio 507", Espacio.ALA_DERECHA, 2, 10, "Espacio compacto con pizarra y tomas de energía."),
            ("AULA-508", "Aula de Estudio 508", Espacio.ALA_DERECHA, 3, 16, "Aula flexible para sesiones de estudio y talleres teóricos."),
            ("AULA-509", "Aula de Estudio 509", Espacio.ALA_DERECHA, 4, 20, "Equipada con proyector y pizarra para presentaciones."),
            ("AULA-510", "Aula de Estudio 510", Espacio.ALA_DERECHA, 5, 24, "Aula de mayor aforo del Piso 5 para reuniones académicas."),
        ]

        espacios: dict[str, Espacio] = {}

        for codigo, nombre, ala, pos, aforo, desc in piso3_labs:
            esp, created = Espacio.objects.get_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "tipo": Espacio.TIPO_LABORATORIO,
                    "piso": 3,
                    "ala": ala,
                    "posicion": pos,
                    "ubicacion": f"Edificio FIS, Piso 3, Ala {ala}",
                    "aforo_maximo": aforo,
                    "horario_apertura": time(8, 0),
                    "horario_cierre": time(17, 0),
                    "alquilable": True,
                    "estado": Espacio.ESTADO_ACTIVO,
                    "descripcion": desc,
                },
            )
            espacios[codigo] = esp
            if created:
                Equipamiento.objects.bulk_create(
                    [
                        Equipamiento(espacio=esp, nombre="Estaciones de cómputo", cantidad=aforo, estado=Equipamiento.ESTADO_DISPONIBLE),
                        Equipamiento(espacio=esp, nombre="Proyector HD", cantidad=1, estado=Equipamiento.ESTADO_DISPONIBLE),
                        Equipamiento(espacio=esp, nombre="Pizarra acrílica", cantidad=1, estado=Equipamiento.ESTADO_DISPONIBLE),
                        Equipamiento(espacio=esp, nombre="Puntos de red cableada", cantidad=aforo, estado=Equipamiento.ESTADO_DISPONIBLE),
                    ]
                )

        for codigo, nombre, ala, pos, aforo, desc, alq in piso4_labs:
            esp, created = Espacio.objects.get_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "tipo": Espacio.TIPO_LABORATORIO,
                    "piso": 4,
                    "ala": ala,
                    "posicion": pos,
                    "ubicacion": f"Edificio FIS, Piso 4, Ala {ala}",
                    "aforo_maximo": aforo,
                    "horario_apertura": time(8, 0),
                    "horario_cierre": time(17, 0),
                    "alquilable": alq,
                    "estado": Espacio.ESTADO_ACTIVO,
                    "descripcion": desc,
                },
            )
            espacios[codigo] = esp
            if created:
                Equipamiento.objects.bulk_create(
                    [
                        Equipamiento(espacio=esp, nombre="Estaciones de cómputo", cantidad=aforo, estado=Equipamiento.ESTADO_DISPONIBLE),
                        Equipamiento(espacio=esp, nombre="Proyector interactivo", cantidad=1, estado=Equipamiento.ESTADO_DISPONIBLE),
                    ]
                )

        for codigo, nombre, ala, pos, aforo, desc in piso5_aulas:
            esp, created = Espacio.objects.get_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "tipo": Espacio.TIPO_AREA_ESTUDIO,
                    "piso": 5,
                    "ala": ala,
                    "posicion": pos,
                    "ubicacion": f"Edificio FIS, Piso 5, Ala {ala}",
                    "aforo_maximo": aforo,
                    "horario_apertura": time(8, 0),
                    "horario_cierre": time(17, 0),
                    "alquilable": True,
                    "estado": Espacio.ESTADO_ACTIVO,
                    "descripcion": desc,
                },
            )
            espacios[codigo] = esp
            if created:
                Equipamiento.objects.bulk_create(
                    [
                        Equipamiento(espacio=esp, nombre="Mesas de estudio grupal", cantidad=max(2, aforo // 4), estado=Equipamiento.ESTADO_DISPONIBLE),
                        Equipamiento(espacio=esp, nombre="Pizarra acrílica", cantidad=1, estado=Equipamiento.ESTADO_DISPONIBLE),
                        Equipamiento(espacio=esp, nombre="Pantalla / Proyector HDMI", cantidad=1, estado=Equipamiento.ESTADO_DISPONIBLE),
                    ]
                )

        hoy = timezone.localdate()
        fecha_reg = proximo_dia_habil(hoy, 3)
        fecha_soft = proximo_dia_habil(hoy, 8)
        fecha_pasada = hoy - timedelta(days=4)
        while fecha_pasada.weekday() >= 5:
            fecha_pasada -= timedelta(days=1)

        if not Bloqueo.objects.exists():
            Bloqueo.objects.create(
                espacio=espacios["LAB-303"],
                fecha=fecha_reg,
                hora_inicio=time(13, 0),
                hora_fin=time(15, 0),
                motivo="Mantenimiento preventivo de imágenes SQL Server",
                creado_por=usuarios["encargado.fis@epn.edu.ec"],
            )

        if not Reserva.objects.exists():
            est1 = usuarios["ricardo.cisneros@epn.edu.ec"]
            est2 = usuarios["juan.bolanos@epn.edu.ec"]
            prof1 = usuarios["marcos.cordova@epn.edu.ec"]
            prof2 = usuarios["ana.valencia@epn.edu.ec"]

            Reserva.objects.create(
                espacio=espacios["LAB-301"],
                solicitante=est1,
                fecha=fecha_soft,
                hora_inicio=time(9, 0),
                hora_fin=time(11, 0),
                asistentes=18,
                motivo="Práctica grupal de Django e integración continua",
                requiere_software=True,
                software_requerido="Python 3.12, Django 5 y SQL Server Management Studio",
                profesor_aval=prof1,
                aval_confirmado=False,
                estado=Reserva.ESTADO_PENDIENTE_AVAL,
            )
            Reserva.objects.create(
                espacio=espacios["LAB-401"],
                solicitante=est2,
                fecha=fecha_reg,
                hora_inicio=time(10, 0),
                hora_fin=time(12, 0),
                asistentes=12,
                motivo="Ensayo de prototipo Grupo 2 Ingeniería de Software",
                profesor_aval=prof1,
                aval_confirmado=True,
                fecha_aval=timezone.now(),
                observacion_profesor="Avalado para práctica evaluada del curso ICCD512.",
                estado=Reserva.ESTADO_PENDIENTE,
            )
            Reserva.objects.create(
                espacio=espacios["AULA-501"],
                solicitante=est1,
                fecha=fecha_reg,
                hora_inicio=time(8, 0),
                hora_fin=time(10, 0),
                asistentes=6,
                motivo="Revisión grupal de documentación SRS y diagramas UML",
                estado=Reserva.ESTADO_PENDIENTE,
            )
            Reserva.objects.create(
                espacio=espacios["LAB-301"],
                solicitante=prof1,
                fecha=fecha_reg,
                hora_inicio=time(8, 0),
                hora_fin=time(10, 0),
                asistentes=24,
                motivo="Taller práctico de pruebas unitarias y arquitectura",
                estado=Reserva.ESTADO_APROBADA,
                observacion_encargado="Permiso autorizado en Piso 3.",
            )
            Reserva.objects.create(
                espacio=espacios["AULA-505"],
                solicitante=prof2,
                fecha=fecha_reg,
                hora_inicio=time(14, 0),
                hora_fin=time(16, 0),
                asistentes=15,
                motivo="Sesión de tutoría colectiva de diseño de software",
                estado=Reserva.ESTADO_APROBADA,
                observacion_encargado="Aula preparada con proyector.",
            )
            Reserva.objects.create(
                espacio=espacios["LAB-304"],
                solicitante=est1,
                fecha=fecha_pasada,
                hora_inicio=time(10, 0),
                hora_fin=time(12, 0),
                asistentes=16,
                motivo="Revisión de modelo entidad-relación y diccionario físico",
                profesor_aval=prof1,
                aval_confirmado=True,
                fecha_aval=timezone.now() - timedelta(days=5),
                estado=Reserva.ESTADO_FINALIZADA,
                observacion_encargado="Espacio entregado en óptimas condiciones.",
            )
            Reserva.objects.create(
                espacio=espacios["AULA-503"],
                solicitante=est2,
                fecha=fecha_pasada,
                hora_inicio=time(14, 0),
                hora_fin=time(16, 0),
                asistentes=8,
                motivo="Reunión reprogramada por cambio de horario académico",
                estado=Reserva.ESTADO_CANCELADA,
                observacion_encargado="Cancelada con antelación; franja liberada.",
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"SEED_FIS_OK: usuarios={Usuario.objects.count()}, espacios={Espacio.objects.count()} "
                f"(alquilables={Espacio.objects.filter(alquilable=True).count()}), "
                f"equipos={Equipamiento.objects.count()}, reservas={Reserva.objects.count()}"
            )
        )
