from django.contrib import admin

from reservas.models import Bloqueo, Equipamiento, Espacio, Reserva, Usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "correo", "rol", "estado_cuenta", "creado_en")
    list_filter = ("rol", "estado_cuenta")
    search_fields = ("nombre", "correo")


@admin.register(Espacio)
class EspacioAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "tipo", "piso", "ala", "aforo_maximo", "alquilable", "estado")
    list_filter = ("tipo", "piso", "alquilable", "estado")
    search_fields = ("codigo", "nombre", "ubicacion")


@admin.register(Equipamiento)
class EquipamientoAdmin(admin.ModelAdmin):
    list_display = ("espacio", "nombre", "cantidad", "estado")
    list_filter = ("estado", "espacio__piso")
    search_fields = ("nombre", "espacio__codigo")


@admin.register(Bloqueo)
class BloqueoAdmin(admin.ModelAdmin):
    list_display = ("espacio", "fecha", "hora_inicio", "hora_fin", "motivo")
    list_filter = ("fecha", "espacio__piso")


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ("id", "espacio", "solicitante", "fecha", "hora_inicio", "hora_fin", "estado", "aval_confirmado")
    list_filter = ("estado", "espacio__tipo", "requiere_software")
    search_fields = ("espacio__codigo", "solicitante__correo", "motivo")
