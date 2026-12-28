"""Context processor para exponer usuario autenticado y contadores en el header ESPOL."""

from __future__ import annotations

from reservas.auth_utils import obtener_usuario_sesion
from reservas.models import Reserva, Usuario


def usuario_actual(request):
    usuario = obtener_usuario_sesion(request)
    pendientes_aval = 0
    pendientes_permiso = 0
    if usuario:
        if usuario.rol == Usuario.ROL_PROFESOR:
            pendientes_aval = Reserva.objects.filter(
                profesor_aval=usuario, estado=Reserva.ESTADO_PENDIENTE_AVAL
            ).count()
        elif usuario.rol == Usuario.ROL_ENCARGADO:
            pendientes_permiso = Reserva.objects.filter(
                estado=Reserva.ESTADO_PENDIENTE
            ).count()
    return {
        "usuario_fis": usuario,
        "badge_avales_pendientes": pendientes_aval,
        "badge_permisos_pendientes": pendientes_permiso,
    }
