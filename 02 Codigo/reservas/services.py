"""Capa de lógica de negocio y validaciones reutilizables (RN-01..RN-08 y casos de uso del módulo)."""

from __future__ import annotations

import csv
import io
from datetime import date, datetime, time, timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from reservas.models import Bloqueo, Equipamiento, Espacio, Reserva, Usuario


class ReglaNegocioError(Exception):
    """Excepción de dominio para validaciones operativas."""


class ConflictoAgendaError(ReglaNegocioError):
    """Excepción de conflicto por cruce horario, bloqueo o reserva duplicada."""


class PermisoDenegadoError(ReglaNegocioError):
    """Excepción cuando un rol intenta ejecutar una acción no autorizada."""


def obtener_config() -> dict[str, Any]:
    return getattr(
        settings,
        "FIS_RESERVAS_CONFIG",
        {
            "DOMINIO_INSTITUCIONAL": "@epn.edu.ec",
            "ANTELACION_DIAS_REGULAR": 2,
            "ANTELACION_DIAS_SOFTWARE": 7,
            "DURACION_MAX_MINUTOS": 120,
            "HORA_APERTURA_DEFECTO": "08:00",
            "HORA_CIERRE_DEFECTO": "17:00",
        },
    )


def a_minutos(valor: time) -> int:
    return valor.hour * 60 + valor.minute


def desde_minutos(minutos: int) -> time:
    return time(minutos // 60, minutos % 60)


def parsear_hora(texto: str) -> time:
    try:
        return datetime.strptime(texto.strip(), "%H:%M").time()
    except ValueError as exc:
        raise ReglaNegocioError("El formato de hora debe ser HH:MM.") from exc


def parsear_fecha(texto: str) -> date:
    try:
        return datetime.strptime(texto.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ReglaNegocioError("El formato de fecha debe ser AAAA-MM-DD.") from exc


def proximo_dia_habil(desde: date | None = None, dias_minimos: int = 2) -> date:
    base = (desde or timezone.localdate()) + timedelta(days=dias_minimos)
    while base.weekday() >= 5:
        base += timedelta(days=1)
    return base


def validar_correo_institucional(correo: str) -> str:
    limpio = (correo or "").strip().lower()
    dominio = obtener_config()["DOMINIO_INSTITUCIONAL"]
    if not limpio or "@" not in limpio or not limpio.endswith(dominio):
        raise ReglaNegocioError(f"Debe ingresar un correo institucional válido terminado en {dominio}.")
    return limpio


def franjas_se_solapan(ini_a: time, fin_a: time, ini_b: time, fin_b: time) -> bool:
    """Solapamiento estricto semiabierto [ini, fin): permite bordes contiguos exactos."""
    return a_minutos(ini_a) < a_minutos(fin_b) and a_minutos(ini_b) < a_minutos(fin_a)


def calcular_disponibilidad_dia(espacio: Espacio, fecha: date) -> dict[str, Any]:
    """Calcula franjas ocupadas, bloqueos, franjas libres y bloques visuales de 30 min (estilo Gable)."""
    ap_min = a_minutos(espacio.horario_apertura)
    ci_min = a_minutos(espacio.horario_cierre)

    reservas_activas = list(
        Reserva.objects.filter(
            espacio=espacio,
            fecha=fecha,
            estado__in=Reserva.ESTADOS_BLOQUEANTES,
        )
        .select_related("solicitante", "profesor_aval")
        .order_by("hora_inicio")
    )
    bloqueos = list(
        Bloqueo.objects.filter(espacio=espacio, fecha=fecha).order_by("hora_inicio")
    )

    es_fin_semana = fecha.weekday() >= 5
    operativo = espacio.alquilable and espacio.estado == Espacio.ESTADO_ACTIVO and not es_fin_semana

    ocupados: list[tuple[int, int]] = []
    for r in reservas_activas:
        s = max(ap_min, a_minutos(r.hora_inicio))
        e = min(ci_min, a_minutos(r.hora_fin))
        if s < e:
            ocupados.append((s, e))
    for b in bloqueos:
        s = max(ap_min, a_minutos(b.hora_inicio))
        e = min(ci_min, a_minutos(b.hora_fin))
        if s < e:
            ocupados.append((s, e))

    ocupados.sort()
    fusionados: list[tuple[int, int]] = []
    for s, e in ocupados:
        if not fusionados or s > fusionados[-1][1]:
            fusionados.append((s, e))
        else:
            fusionados[-1] = (fusionados[-1][0], max(fusionados[-1][1], e))

    franjas_libres: list[dict[str, str]] = []
    if operativo:
        cursor = ap_min
        for s, e in fusionados:
            if cursor < s:
                franjas_libres.append(
                    {
                        "inicio": desde_minutos(cursor).strftime("%H:%M"),
                        "fin": desde_minutos(s).strftime("%H:%M"),
                    }
                )
            cursor = max(cursor, e)
        if cursor < ci_min:
            franjas_libres.append(
                {
                    "inicio": desde_minutos(cursor).strftime("%H:%M"),
                    "fin": desde_minutos(ci_min).strftime("%H:%M"),
                }
            )

    bloques_visuales: list[dict[str, Any]] = []
    paso = 30
    actual = ap_min
    while actual < ci_min:
        sig = min(actual + paso, ci_min)
        ini_t = desde_minutos(actual)
        fin_t = desde_minutos(sig)
        etiqueta_hora = ini_t.strftime("%H:%M")

        if not espacio.alquilable:
            estado_seg = "no_alquilable"
            detalle = "Uso exclusivo universitario (no alquilable)"
        elif espacio.estado != Espacio.ESTADO_ACTIVO:
            estado_seg = "inactivo"
            detalle = f"Espacio en estado {espacio.estado}"
        elif es_fin_semana:
            estado_seg = "inactivo"
            detalle = "Sin atención en fin de semana"
        else:
            estado_seg = "libre"
            detalle = f"Libre {etiqueta_hora} - {fin_t.strftime('%H:%M')}"
            for b in bloqueos:
                if franjas_se_solapan(ini_t, fin_t, b.hora_inicio, b.hora_fin):
                    estado_seg = "bloqueado"
                    detalle = f"Bloqueo: {b.motivo} ({b.hora_inicio:%H:%M}-{b.hora_fin:%H:%M})"
                    break
            if estado_seg == "libre":
                for r in reservas_activas:
                    if franjas_se_solapan(ini_t, fin_t, r.hora_inicio, r.hora_fin):
                        estado_seg = "ocupado"
                        detalle = (
                            f"Ocupado ({r.etiqueta_estado}) "
                            f"{r.hora_inicio:%H:%M}-{r.hora_fin:%H:%M}"
                        )
                        break

        bloques_visuales.append(
            {
                "inicio": etiqueta_hora,
                "fin": fin_t.strftime("%H:%M"),
                "estado": estado_seg,
                "detalle": detalle,
                "mostrar_marca": (actual % 60 == 0),
            }
        )
        actual = sig

    total_slots = max(len(bloques_visuales), 1)
    libres_count = sum(1 for s in bloques_visuales if s["estado"] == "libre")

    return {
        "espacio": espacio,
        "fecha": fecha,
        "operativo": operativo,
        "es_fin_semana": es_fin_semana,
        "reservas_activas": reservas_activas,
        "bloqueos": bloqueos,
        "franjas_libres": franjas_libres,
        "bloques_visuales": bloques_visuales,
        "porcentaje_libre": int(round((libres_count / total_slots) * 100)),
        "tiene_cupo_hoy": libres_count > 0,
    }


def crear_reserva(
    *,
    solicitante: Usuario,
    espacio: Espacio,
    fecha: date,
    hora_inicio: time,
    hora_fin: time,
    asistentes: int,
    motivo: str,
    requiere_software: bool = False,
    software_requerido: str = "",
    profesor_aval: Usuario | None = None,
    fecha_actual: date | None = None,
) -> Reserva:
    """Registra una solicitud aplicando todas las reglas ESPOL y del módulo FIS en transacción atómica."""
    cfg = obtener_config()
    hoy = fecha_actual or timezone.localdate()

    if solicitante.estado_cuenta != Usuario.ESTADO_ACTIVA:
        raise PermisoDenegadoError("Su cuenta institucional se encuentra suspendida y no puede registrar reservas.")

    if not espacio.alquilable:
        raise ReglaNegocioError(
            f"El espacio {espacio.codigo} es de uso exclusivo universitario y no está habilitado para alquiler."
        )
    if espacio.estado != Espacio.ESTADO_ACTIVO:
        raise ReglaNegocioError(
            f"El espacio {espacio.codigo} no recibe reservas porque se encuentra en estado {espacio.estado}."
        )

    if fecha < hoy:
        raise ReglaNegocioError("No se pueden registrar reservas en fechas pasadas.")
    if fecha.weekday() >= 5:
        raise ReglaNegocioError("Las reservas operan únicamente de lunes a viernes.")

    ini_m = a_minutos(hora_inicio)
    fin_m = a_minutos(hora_fin)
    if ini_m >= fin_m:
        raise ReglaNegocioError("La hora de inicio debe ser estrictamente menor que la hora de fin.")

    if ini_m < a_minutos(espacio.horario_apertura) or fin_m > a_minutos(espacio.horario_cierre):
        raise ReglaNegocioError(
            f"El horario solicitado debe ubicarse entre {espacio.horario_apertura:%H:%M} y {espacio.horario_cierre:%H:%M}."
        )

    duracion_max = int(cfg["DURACION_MAX_MINUTOS"])
    if (fin_m - ini_m) > duracion_max:
        raise ReglaNegocioError(
            f"La duración máxima permitida por turno es de {duracion_max // 60} horas ({duracion_max} minutos)."
        )

    if asistentes < 1 or asistentes > espacio.aforo_maximo:
        raise ReglaNegocioError(
            f"La cantidad de asistentes debe estar entre 1 y el aforo máximo autorizado ({espacio.aforo_maximo} personas)."
        )

    motivo_limpio = (motivo or "").strip()
    if len(motivo_limpio) < 5:
        raise ReglaNegocioError("Debe indicar un motivo académico claro de al menos 5 caracteres.")

    software_limpio = (software_requerido or "").strip()
    if requiere_software:
        if espacio.tipo != Espacio.TIPO_LABORATORIO:
            raise ReglaNegocioError("La solicitud de software especializado aplica únicamente a laboratorios.")
        if not software_limpio:
            raise ReglaNegocioError("Debe detallar el software especializado que requiere instalación.")
    else:
        software_limpio = ""

    dias_antelacion = (fecha - hoy).days
    min_dias = int(cfg["ANTELACION_DIAS_SOFTWARE"]) if requiere_software else int(cfg["ANTELACION_DIAS_REGULAR"])
    if dias_antelacion < min_dias:
        if requiere_software:
            raise ReglaNegocioError(
                f"Las reservas con software especializado requieren al menos {min_dias} días de antelación."
            )
        raise ReglaNegocioError(
            f"Las reservas regulares requieren al menos {min_dias} días de antelación según normativa ESPOL."
        )

    necesita_aval = (
        solicitante.rol == Usuario.ROL_ESTUDIANTE and espacio.tipo == Espacio.TIPO_LABORATORIO
    )
    if necesita_aval:
        if profesor_aval is None:
            raise ReglaNegocioError(
                "Para solicitar un laboratorio como Estudiante es obligatorio seleccionar un Profesor aval."
            )
        if profesor_aval.rol != Usuario.ROL_PROFESOR or profesor_aval.estado_cuenta != Usuario.ESTADO_ACTIVA:
            raise ReglaNegocioError("El profesor seleccionado para el aval no es válido o no está activo.")
        estado_inicial = Reserva.ESTADO_PENDIENTE_AVAL
    else:
        profesor_aval = None
        estado_inicial = Reserva.ESTADO_PENDIENTE

    with transaction.atomic():
        bloqueos_dia = Bloqueo.objects.filter(espacio=espacio, fecha=fecha)
        for blq in bloqueos_dia:
            if franjas_se_solapan(hora_inicio, hora_fin, blq.hora_inicio, blq.hora_fin):
                raise ConflictoAgendaError(
                    f"La franja solicitada choca con un bloqueo horario ({blq.hora_inicio:%H:%M}-{blq.hora_fin:%H:%M}: {blq.motivo})."
                )

        reservas_espacio = Reserva.objects.filter(
            espacio=espacio,
            fecha=fecha,
            estado__in=Reserva.ESTADOS_BLOQUEANTES,
        )
        for res in reservas_espacio:
            if franjas_se_solapan(hora_inicio, hora_fin, res.hora_inicio, res.hora_fin):
                raise ConflictoAgendaError(
                    f"El espacio {espacio.codigo} ya cuenta con una reserva activa de {res.hora_inicio:%H:%M} a {res.hora_fin:%H:%M}."
                )

        reservas_usuario = Reserva.objects.filter(
            solicitante=solicitante,
            fecha=fecha,
            estado__in=Reserva.ESTADOS_BLOQUEANTES,
        ).select_related("espacio")
        for res in reservas_usuario:
            if franjas_se_solapan(hora_inicio, hora_fin, res.hora_inicio, res.hora_fin):
                raise ConflictoAgendaError(
                    f"Ya tienes una reserva activa en ese mismo horario ({res.espacio.codigo} de {res.hora_inicio:%H:%M} a {res.hora_fin:%H:%M})."
                )

        return Reserva.objects.create(
            espacio=espacio,
            solicitante=solicitante,
            fecha=fecha,
            hora_inicio=hora_inicio,
            hora_fin=hora_fin,
            asistentes=asistentes,
            motivo=motivo_limpio,
            requiere_software=requiere_software,
            software_requerido=software_limpio,
            profesor_aval=profesor_aval,
            aval_confirmado=False,
            estado=estado_inicial,
        )


def procesar_aval_profesor(
    *,
    reserva: Reserva,
    profesor: Usuario,
    aprobar: bool,
    observacion: str = "",
) -> Reserva:
    """CU avalarSolicitudLaboratorio: el Profesor asignado avala o rechaza la solicitud estudiantil."""
    if profesor.rol != Usuario.ROL_PROFESOR:
        raise PermisoDenegadoError("Solo un Profesor puede emitir avales docentes.")
    if reserva.profesor_aval_id != profesor.id:
        raise PermisoDenegadoError("Esta solicitud está asignada a otro docente.")
    if reserva.estado != Reserva.ESTADO_PENDIENTE_AVAL:
        raise ReglaNegocioError("La solicitud ya no se encuentra pendiente de aval docente.")

    with transaction.atomic():
        reserva.observacion_profesor = (observacion or "").strip()
        if aprobar:
            reserva.aval_confirmado = True
            reserva.fecha_aval = timezone.now()
            reserva.estado = Reserva.ESTADO_PENDIENTE
        else:
            reserva.aval_confirmado = False
            reserva.estado = Reserva.ESTADO_CANCELADA
        reserva.save()
    return reserva


def cambiar_estado_reserva(
    *,
    reserva: Reserva,
    actor: Usuario,
    nuevo_estado: str,
    observacion: str = "",
) -> Reserva:
    """Control estricto de máquina de estados y segregación por rol."""
    if reserva.estado in (Reserva.ESTADO_FINALIZADA, Reserva.ESTADO_CANCELADA):
        raise ReglaNegocioError(f"Una reserva en estado {reserva.etiqueta_estado} no admite modificaciones.")

    obs = (observacion or "").strip()

    if actor.rol == Usuario.ROL_ENCARGADO:
        transiciones_validas = {
            Reserva.ESTADO_PENDIENTE_AVAL: {Reserva.ESTADO_CANCELADA},
            Reserva.ESTADO_PENDIENTE: {Reserva.ESTADO_APROBADA, Reserva.ESTADO_CANCELADA},
            Reserva.ESTADO_APROBADA: {Reserva.ESTADO_FINALIZADA, Reserva.ESTADO_CANCELADA},
        }
        if nuevo_estado not in transiciones_validas.get(reserva.estado, set()):
            raise ReglaNegocioError(
                f"Transición no permitida de {reserva.etiqueta_estado} hacia {nuevo_estado}."
            )
        if nuevo_estado == Reserva.ESTADO_APROBADA and reserva.requiere_aval_docente and not reserva.aval_confirmado:
            raise ReglaNegocioError(
                "No se puede autorizar un laboratorio solicitado por un Estudiante sin el aval confirmado del Profesor."
            )
        with transaction.atomic():
            reserva.estado = nuevo_estado
            if obs:
                reserva.observacion_encargado = obs
            reserva.save()
        return reserva

    if reserva.solicitante_id != actor.id:
        raise PermisoDenegadoError("Solo puede cancelar sus propias reservas.")
    if nuevo_estado != Reserva.ESTADO_CANCELADA:
        raise PermisoDenegadoError("Su perfil solo permite cancelar reservas activas.")

    with transaction.atomic():
        reserva.estado = Reserva.ESTADO_CANCELADA
        if obs:
            reserva.observacion_encargado = f"Cancelada por solicitante: {obs}"
        reserva.save()
    return reserva


def crear_bloqueo(
    *,
    actor: Usuario,
    espacio: Espacio,
    fecha: date,
    hora_inicio: time,
    hora_fin: time,
    motivo: str,
) -> Bloqueo:
    if actor.rol != Usuario.ROL_ENCARGADO:
        raise PermisoDenegadoError("Solo el Personal Encargado puede registrar bloqueos horarios.")
    if a_minutos(hora_inicio) >= a_minutos(hora_fin):
        raise ReglaNegocioError("La hora de inicio del bloqueo debe ser menor que la hora de fin.")
    motivo_limpio = (motivo or "").strip()
    if len(motivo_limpio) < 3:
        raise ReglaNegocioError("Debe ingresar el motivo del bloqueo.")

    with transaction.atomic():
        for res in Reserva.objects.filter(
            espacio=espacio, fecha=fecha, estado__in=Reserva.ESTADOS_BLOQUEANTES
        ):
            if franjas_se_solapan(hora_inicio, hora_fin, res.hora_inicio, res.hora_fin):
                raise ConflictoAgendaError(
                    f"Existe una reserva activa ({res.hora_inicio:%H:%M}-{res.hora_fin:%H:%M}) en esa franja; cancélela primero."
                )
        return Bloqueo.objects.create(
            espacio=espacio,
            fecha=fecha,
            hora_inicio=hora_inicio,
            hora_fin=hora_fin,
            motivo=motivo_limpio,
            creado_por=actor,
        )


def generar_resumen_uso(
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    tipo: str = "",
) -> dict[str, Any]:
    """CU generarReporteUso: indicadores consolidados por estado, tipo de espacio y equipamiento."""
    if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
        raise ReglaNegocioError("La fecha inicial no puede ser mayor que la fecha final.")

    qs = Reserva.objects.select_related("espacio", "solicitante", "profesor_aval")
    if fecha_desde:
        qs = qs.filter(fecha__gte=fecha_desde)
    if fecha_hasta:
        qs = qs.filter(fecha__lte=fecha_hasta)
    if tipo in (Espacio.TIPO_LABORATORIO, Espacio.TIPO_AREA_ESTUDIO):
        qs = qs.filter(espacio__tipo=tipo)

    reservas = list(qs)
    por_estado = {code: 0 for code, _ in Reserva.ESTADOS}
    horas_totales = 0.0
    horas_lab = 0.0
    horas_area = 0.0
    reservas_lab = 0
    reservas_area = 0
    por_espacio: dict[str, dict[str, Any]] = {}

    for r in reservas:
        por_estado[r.estado] = por_estado.get(r.estado, 0) + 1
        hrs = r.duracion_horas if r.estado != Reserva.ESTADO_CANCELADA else 0.0
        horas_totales += hrs
        if r.espacio.tipo == Espacio.TIPO_LABORATORIO:
            reservas_lab += 1
            horas_lab += hrs
        else:
            reservas_area += 1
            horas_area += hrs

        item = por_espacio.setdefault(
            r.espacio.codigo,
            {
                "codigo": r.espacio.codigo,
                "nombre": r.espacio.nombre,
                "tipo": r.espacio.etiqueta_tipo,
                "piso": r.espacio.piso,
                "total": 0,
                "activas_finalizadas": 0,
                "horas": 0.0,
            },
        )
        item["total"] += 1
        if r.estado != Reserva.ESTADO_CANCELADA:
            item["activas_finalizadas"] += 1
            item["horas"] = round(item["horas"] + hrs, 2)

    ranking_espacios = sorted(por_espacio.values(), key=lambda x: (-x["horas"], -x["total"], x["codigo"]))
    max_horas = max((x["horas"] for x in ranking_espacios), default=1.0) or 1.0
    for x in ranking_espacios:
        x["barra_pct"] = int(round((x["horas"] / max_horas) * 100))

    eq_disponible = (
        Equipamiento.objects.filter(estado=Equipamiento.ESTADO_DISPONIBLE).aggregate(total=Sum("cantidad"))["total"]
        or 0
    )
    eq_mantenimiento = (
        Equipamiento.objects.filter(estado=Equipamiento.ESTADO_MANTENIMIENTO).aggregate(total=Sum("cantidad"))["total"]
        or 0
    )
    eq_danado = (
        Equipamiento.objects.filter(estado=Equipamiento.ESTADO_DANADO).aggregate(total=Sum("cantidad"))["total"]
        or 0
    )

    return {
        "total_reservas": len(reservas),
        "por_estado": por_estado,
        "horas_totales": round(horas_totales, 2),
        "reservas_lab": reservas_lab,
        "horas_lab": round(horas_lab, 2),
        "reservas_area": reservas_area,
        "horas_area": round(horas_area, 2),
        "ranking_espacios": ranking_espacios,
        "equipamiento_resumen": {
            "disponible": eq_disponible,
            "mantenimiento": eq_mantenimiento,
            "danado": eq_danado,
            "total": eq_disponible + eq_mantenimiento + eq_danado,
        },
        "reservas": reservas,
    }


def exportar_reporte_csv(resumen: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Fecha",
            "Hora Inicio",
            "Hora Fin",
            "Duracion (h)",
            "Codigo Espacio",
            "Tipo",
            "Piso",
            "Solicitante",
            "Rol",
            "Asistentes",
            "Software",
            "Profesor Aval",
            "Aval Confirmado",
            "Estado",
            "Motivo",
        ]
    )
    for r in resumen["reservas"]:
        writer.writerow(
            [
                r.id,
                r.fecha.isoformat(),
                r.hora_inicio.strftime("%H:%M"),
                r.hora_fin.strftime("%H:%M"),
                r.duracion_horas,
                r.espacio.codigo,
                r.espacio.etiqueta_tipo,
                r.espacio.piso,
                r.solicitante.correo,
                r.solicitante.rol,
                r.asistentes,
                r.software_requerido if r.requiere_software else "No",
                r.profesor_aval.correo if r.profesor_aval else "-",
                "Si" if r.aval_confirmado else "No",
                r.estado,
                r.motivo,
            ]
        )
    return buf.getvalue()
