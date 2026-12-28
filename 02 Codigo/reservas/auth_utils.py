"""Gestión de sesiones y control de acceso por roles (Estudiante, Profesor, PersonalEncargado)."""

from __future__ import annotations

from functools import wraps
from urllib.parse import quote

from django.contrib import messages
from django.shortcuts import redirect

from reservas.models import Usuario

SESSION_USER_KEY = "fis_usuario_id"


def obtener_usuario_sesion(request) -> Usuario | None:
    uid = request.session.get(SESSION_USER_KEY)
    if not uid:
        return None
    try:
        user = Usuario.objects.get(pk=uid)
    except Usuario.DoesNotExist:
        request.session.pop(SESSION_USER_KEY, None)
        return None
    if user.estado_cuenta != Usuario.ESTADO_ACTIVA:
        request.session.pop(SESSION_USER_KEY, None)
        return None
    return user


def iniciar_sesion_usuario(request, usuario: Usuario) -> None:
    request.session[SESSION_USER_KEY] = usuario.pk
    request.session.set_expiry(60 * 60 * 12)


def cerrar_sesion_usuario(request) -> None:
    request.session.pop(SESSION_USER_KEY, None)


def requiere_usuario(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        usuario = obtener_usuario_sesion(request)
        if usuario is None:
            messages.warning(request, "Ingresa con tu correo institucional @epn.edu.ec para continuar.")
            destino = quote(request.get_full_path())
            return redirect(f"/acceso/?next={destino}")
        request.usuario_fis = usuario
        return view_func(request, *args, **kwargs)

    return _wrapped


def requiere_rol(*roles_permitidos: str):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            usuario = obtener_usuario_sesion(request)
            if usuario is None:
                messages.warning(request, "Debes iniciar sesión con tu cuenta institucional.")
                destino = quote(request.get_full_path())
                return redirect(f"/acceso/?next={destino}")
            if usuario.rol not in roles_permitidos:
                messages.error(request, "No cuentas con permisos para acceder a esta sección.")
                return redirect("inicio")
            request.usuario_fis = usuario
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
