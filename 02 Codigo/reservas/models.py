"""Modelos relacionales del Módulo de Reservas de Laboratorios y Áreas de Estudio (EPN - FIS).

Alineado con el diseño físico Semana 12 (Microsoft SQL Server / SQLite) y el modelo de casos de uso
actualizado (Alquiler de laboratorios.mdj): Estudiante, Profesor y PersonalEncargado.
"""

from __future__ import annotations

from datetime import time

from django.contrib.auth.hashers import check_password, make_password
from django.db import models


class Usuario(models.Model):
    ROL_ESTUDIANTE = "Estudiante"
    ROL_PROFESOR = "Profesor"
    ROL_ENCARGADO = "PersonalEncargado"
    ROLES = [
        (ROL_ESTUDIANTE, "Estudiante"),
        (ROL_PROFESOR, "Profesor"),
        (ROL_ENCARGADO, "Personal Encargado"),
    ]

    ESTADO_ACTIVA = "Activa"
    ESTADO_SUSPENDIDA = "Suspendida"
    ESTADOS = [
        (ESTADO_ACTIVA, "Activa"),
        (ESTADO_SUSPENDIDA, "Suspendida"),
    ]

    nombre = models.CharField(max_length=120)
    correo = models.EmailField(max_length=160, unique=True)
    password_hash = models.CharField(max_length=256)
    rol = models.CharField(max_length=24, choices=ROLES, default=ROL_ESTUDIANTE)
    estado_cuenta = models.CharField(max_length=20, choices=ESTADOS, default=ESTADO_ACTIVA)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "Usuario"
        ordering = ["rol", "nombre"]

    def set_password(self, raw_password: str) -> None:
        self.password_hash = make_password(raw_password)

    def verify_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password_hash)

    @property
    def etiqueta_rol(self) -> str:
        return dict(self.ROLES).get(self.rol, self.rol)

    def __str__(self) -> str:
        return f"{self.nombre} ({self.correo})"


class Espacio(models.Model):
    TIPO_LABORATORIO = "Laboratorio"
    TIPO_AREA_ESTUDIO = "AreaEstudio"
    TIPOS = [
        (TIPO_LABORATORIO, "Laboratorio"),
        (TIPO_AREA_ESTUDIO, "Área de Estudio"),
    ]

    ALA_IZQUIERDA = "Izquierda"
    ALA_DERECHA = "Derecha"
    ALAS = [
        (ALA_IZQUIERDA, "Ala Izquierda"),
        (ALA_DERECHA, "Ala Derecha"),
    ]

    ESTADO_ACTIVO = "Activo"
    ESTADO_MANTENIMIENTO = "Mantenimiento"
    ESTADO_INACTIVO = "Inactivo"
    ESTADOS = [
        (ESTADO_ACTIVO, "Activo"),
        (ESTADO_MANTENIMIENTO, "Mantenimiento"),
        (ESTADO_INACTIVO, "Inactivo"),
    ]

    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=120)
    tipo = models.CharField(max_length=20, choices=TIPOS)
    piso = models.PositiveSmallIntegerField(default=3)
    ala = models.CharField(max_length=16, choices=ALAS, default=ALA_IZQUIERDA)
    posicion = models.PositiveSmallIntegerField(default=1)
    ubicacion = models.CharField(max_length=160)
    aforo_maximo = models.PositiveIntegerField()
    horario_apertura = models.TimeField(default=time(8, 0))
    horario_cierre = models.TimeField(default=time(17, 0))
    alquilable = models.BooleanField(default=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default=ESTADO_ACTIVO)
    descripcion = models.TextField(blank=True, default="")

    class Meta:
        db_table = "Espacio"
        ordering = ["piso", "ala", "posicion", "codigo"]

    @property
    def etiqueta_tipo(self) -> str:
        return "Laboratorio" if self.tipo == self.TIPO_LABORATORIO else "Área de Estudio"

    @property
    def esta_disponible_general(self) -> bool:
        return self.alquilable and self.estado == self.ESTADO_ACTIVO

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"


class Equipamiento(models.Model):
    ESTADO_DISPONIBLE = "Disponible"
    ESTADO_DANADO = "Dañado"
    ESTADO_MANTENIMIENTO = "Mantenimiento"
    ESTADOS = [
        (ESTADO_DISPONIBLE, "Disponible"),
        (ESTADO_DANADO, "Dañado"),
        (ESTADO_MANTENIMIENTO, "Mantenimiento"),
    ]

    espacio = models.ForeignKey(Espacio, on_delete=models.CASCADE, related_name="equipamientos")
    nombre = models.CharField(max_length=120)
    cantidad = models.PositiveIntegerField(default=1)
    estado = models.CharField(max_length=20, choices=ESTADOS, default=ESTADO_DISPONIBLE)

    class Meta:
        db_table = "Equipamiento"
        ordering = ["espacio__codigo", "nombre"]

    def __str__(self) -> str:
        return f"{self.nombre} x{self.cantidad} ({self.espacio.codigo})"


class Bloqueo(models.Model):
    espacio = models.ForeignKey(Espacio, on_delete=models.CASCADE, related_name="bloqueos")
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    motivo = models.CharField(max_length=200)
    creado_por = models.ForeignKey(
        Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name="bloqueos_creados"
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "Bloqueo"
        ordering = ["-fecha", "hora_inicio"]
        indexes = [
            models.Index(fields=["espacio", "fecha"], name="IXBloqueoEspacioFecha"),
        ]

    def __str__(self) -> str:
        return f"Bloqueo {self.espacio.codigo} {self.fecha} {self.hora_inicio}-{self.hora_fin}"


class Reserva(models.Model):
    ESTADO_PENDIENTE_AVAL = "PendienteAvalProfesor"
    ESTADO_PENDIENTE = "Pendiente"
    ESTADO_APROBADA = "Aprobada"
    ESTADO_FINALIZADA = "Finalizada"
    ESTADO_CANCELADA = "Cancelada"

    ESTADOS = [
        (ESTADO_PENDIENTE_AVAL, "Pendiente de aval docente"),
        (ESTADO_PENDIENTE, "Pendiente de autorización"),
        (ESTADO_APROBADA, "Aprobada"),
        (ESTADO_FINALIZADA, "Finalizada"),
        (ESTADO_CANCELADA, "Cancelada"),
    ]

    ESTADOS_BLOQUEANTES = (ESTADO_PENDIENTE_AVAL, ESTADO_PENDIENTE, ESTADO_APROBADA)

    espacio = models.ForeignKey(Espacio, on_delete=models.PROTECT, related_name="reservas")
    solicitante = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="reservas")
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    asistentes = models.PositiveIntegerField()
    motivo = models.CharField(max_length=250)

    requiere_software = models.BooleanField(default=False)
    software_requerido = models.CharField(max_length=250, blank=True, default="")

    profesor_aval = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="avales_asignados",
    )
    aval_confirmado = models.BooleanField(default=False)
    fecha_aval = models.DateTimeField(null=True, blank=True)
    observacion_profesor = models.CharField(max_length=250, blank=True, default="")

    estado = models.CharField(max_length=24, choices=ESTADOS, default=ESTADO_PENDIENTE)
    observacion_encargado = models.CharField(max_length=250, blank=True, default="")

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "Reserva"
        ordering = ["-fecha", "hora_inicio", "-creado_en"]
        indexes = [
            models.Index(fields=["espacio", "fecha", "estado"], name="IXReservaEspacioFecha"),
            models.Index(fields=["solicitante", "fecha", "estado"], name="IXReservaUsuarioFecha"),
        ]

    @property
    def duracion_horas(self) -> float:
        mins = (self.hora_fin.hour * 60 + self.hora_fin.minute) - (
            self.hora_inicio.hour * 60 + self.hora_inicio.minute
        )
        return round(max(mins, 0) / 60.0, 2)

    @property
    def etiqueta_estado(self) -> str:
        return dict(self.ESTADOS).get(self.estado, self.estado)

    @property
    def requiere_aval_docente(self) -> bool:
        return (
            self.solicitante.rol == Usuario.ROL_ESTUDIANTE
            and self.espacio.tipo == Espacio.TIPO_LABORATORIO
        )

    def __str__(self) -> str:
        return f"#{self.pk} {self.espacio.codigo} {self.fecha} {self.hora_inicio:%H:%M}-{self.hora_fin:%H:%M}"
