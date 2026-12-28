"""Vistas del prototipo funcional Django: flujo Gable + estética ESPOL + reglas reales FIS."""

from __future__ import annotations

from datetime import date, time, timedelta

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from reservas.auth_utils import (
    cerrar_sesion_usuario,
    iniciar_sesion_usuario,
    obtener_usuario_sesion,
    requiere_rol,
    requiere_usuario,
)
from reservas.models import Bloqueo, Equipamiento, Espacio, Reserva, Usuario
from reservas.services import (
    ConflictoAgendaError,
    PermisoDenegadoError,
    ReglaNegocioError,
    a_minutos,
    calcular_disponibilidad_dia,
    cambiar_estado_reserva,
    crear_bloqueo,
    crear_reserva,
    desde_minutos,
    exportar_reporte_csv,
    franjas_se_solapan,
    generar_resumen_uso,
    parsear_fecha,
    parsear_hora,
    procesar_aval_profesor,
    proximo_dia_habil,
    validar_correo_institucional,
)


EDIFICIO_FIS_NIVELES = [
    {
        "nivel": "Piso 5",
        "piso_num": 5,
        "titulo": "Aulas y Áreas de Estudio",
        "detalle": "10 aulas alquilables (5 por cada lado) para estudio grupal, tutorías y exposiciones.",
        "alquilable_en_modulo": True,
        "badge": "10 alquilables",
        "tipo_zona": "area",
    },
    {
        "nivel": "Piso 4",
        "piso_num": 4,
        "titulo": "Laboratorios Mixtos",
        "detalle": "10 laboratorios (5 por lado): los 2 primeros habilitados para alquiler y 8 de uso universitario exclusivo.",
        "alquilable_en_modulo": True,
        "badge": "2 alquilables · 8 uso univ.",
        "tipo_zona": "mixto",
    },
    {
        "nivel": "Piso 3",
        "piso_num": 3,
        "titulo": "Laboratorios de Cómputo y Zona de Encargados",
        "detalle": "10 laboratorios alquilables (5 por lado) y oficina del Personal Encargado de permisos.",
        "alquilable_en_modulo": True,
        "badge": "10 alquilables + Encargados",
        "tipo_zona": "lab",
    },
    {
        "nivel": "Piso 2",
        "piso_num": 2,
        "titulo": "Oficinas Administrativas y de Profesores",
        "detalle": "Dirección, oficinas docentes (profesores avales) y gestión académica de la facultad.",
        "alquilable_en_modulo": False,
        "badge": "Referencia FIS",
        "tipo_zona": "ref",
    },
    {
        "nivel": "Piso 1",
        "piso_num": 1,
        "titulo": "Bienestar Politécnico",
        "detalle": "Nutrición, psicología clínica y estudiantil, odontología y medicina general (módulo hermano).",
        "alquilable_en_modulo": False,
        "badge": "Otro módulo",
        "tipo_zona": "ref",
    },
    {
        "nivel": "Planta Baja",
        "piso_num": 0,
        "titulo": "Comedor Universitario",
        "detalle": "Área de alimentación y acceso principal peatonal por las gradas frontales.",
        "alquilable_en_modulo": False,
        "badge": "Área común",
        "tipo_zona": "ref",
    },
    {
        "nivel": "Subsuelo",
        "piso_num": -1,
        "titulo": "Estacionamiento",
        "detalle": "Nivel inferior de parqueadero institucional del edificio de la FIS.",
        "alquilable_en_modulo": False,
        "badge": "Estacionamiento",
        "tipo_zona": "ref",
    },
]


def _fecha_desde_query(request, default_days: int = 3) -> date:
    raw = (request.GET.get("fecha") or "").strip()
    if raw:
        try:
            return parsear_fecha(raw)
        except ReglaNegocioError:
            pass
    return proximo_dia_habil(dias_minimos=default_days)


def inicio(request):
    fecha_ref = proximo_dia_habil(dias_minimos=3)
    labs_alquilables = Espacio.objects.filter(tipo=Espacio.TIPO_LABORATORIO, alquilable=True).count()
    aulas_alquilables = Espacio.objects.filter(tipo=Espacio.TIPO_AREA_ESTUDIO, alquilable=True).count()
    labs_no_alquilables = Espacio.objects.filter(alquilable=False).count()
    reservas_activas = Reserva.objects.filter(estado__in=Reserva.ESTADOS_BLOQUEANTES).count()

    destacados_codigos = ["LAB-301", "LAB-303", "LAB-401", "AULA-501", "AULA-505", "AULA-510"]
    destacados_qs = Espacio.objects.filter(codigo__in=destacados_codigos).prefetch_related("equipamientos")
    espacios_por_cod = {e.codigo: e for e in destacados_qs}
    tablero_libre = []
    for cod in destacados_codigos:
        esp = espacios_por_cod.get(cod)
        if esp:
            disp = calcular_disponibilidad_dia(esp, fecha_ref)
            tablero_libre.append(disp)

    return render(
        request,
        "reservas/inicio.html",
        {
            "fecha_defecto": fecha_ref.isoformat(),
            "fecha_defecto_legible": fecha_ref.strftime("%d/%m/%Y"),
            "fecha_minima_regular": proximo_dia_habil(dias_minimos=2).isoformat(),
            "stats": {
                "labs_alquilables": labs_alquilables,
                "aulas_alquilables": aulas_alquilables,
                "total_alquilables": labs_alquilables + aulas_alquilables,
                "labs_no_alquilables": labs_no_alquilables,
                "reservas_activas": reservas_activas,
            },
            "tablero_libre": tablero_libre,
            "niveles_fis": EDIFICIO_FIS_NIVELES,
        },
    )


def edificio(request):
    try:
        piso_activo = int(request.GET.get("piso", 3))
    except ValueError:
        piso_activo = 3
    if piso_activo not in (3, 4, 5):
        piso_activo = 3

    fecha = _fecha_desde_query(request, default_days=3)
    espacios_piso = list(
        Espacio.objects.filter(piso=piso_activo)
        .prefetch_related("equipamientos")
        .order_by("ala", "posicion", "codigo")
    )

    izquierda = []
    derecha = []
    for esp in espacios_piso:
        disp = calcular_disponibilidad_dia(esp, fecha)
        if not esp.alquilable:
            clase_plano = "no-alquilable"
            etiqueta_estado = "Uso universitario"
        elif esp.estado != Espacio.ESTADO_ACTIVO:
            clase_plano = "mantenimiento"
            etiqueta_estado = esp.estado
        elif not disp["tiene_cupo_hoy"]:
            clase_plano = "ocupado"
            etiqueta_estado = "Sin cupo"
        elif disp["porcentaje_libre"] < 100:
            clase_plano = "parcial"
            etiqueta_estado = f"{disp['porcentaje_libre']}% libre"
        else:
            clase_plano = "libre"
            etiqueta_estado = "100% libre"

        item = {
            "espacio": esp,
            "disp": disp,
            "clase_plano": clase_plano,
            "etiqueta_estado": etiqueta_estado,
            "x_svg": 40 + (esp.posicion - 1) * 184,
        }
        if esp.ala == Espacio.ALA_IZQUIERDA:
            izquierda.append(item)
        else:
            derecha.append(item)

    info_piso = next((n for n in EDIFICIO_FIS_NIVELES if n["piso_num"] == piso_activo), EDIFICIO_FIS_NIVELES[2])

    return render(
        request,
        "reservas/edificio.html",
        {
            "niveles_fis": EDIFICIO_FIS_NIVELES,
            "piso_activo": piso_activo,
            "info_piso": info_piso,
            "fecha": fecha,
            "fecha_str": fecha.isoformat(),
            "ala_izquierda": izquierda,
            "ala_derecha": derecha,
        },
    )


def planificador(request):
    """Planificador diario inspirado en /book de template-gable con barra visual 08:00-17:00."""
    fecha = _fecha_desde_query(request, default_days=3)
    tipo = (request.GET.get("tipo") or "").strip()
    piso = (request.GET.get("piso") or "").strip()
    hora_inicio_str = (request.GET.get("hora_inicio") or "10:00").strip()
    duracion_raw = (request.GET.get("duracion") or "120").strip()
    asistentes_raw = (request.GET.get("asistentes") or "6").strip()
    equipamiento_q = (request.GET.get("equipamiento") or "").strip()
    solo_disponibles = request.GET.get("solo_disponibles") == "1"

    try:
        hora_inicio_t = parsear_hora(hora_inicio_str)
    except ReglaNegocioError:
        hora_inicio_t = time(10, 0)
        hora_inicio_str = "10:00"

    try:
        duracion_min = int(duracion_raw)
        if duracion_min not in (60, 90, 120):
            duracion_min = 120
    except ValueError:
        duracion_min = 120

    fin_min = min(a_minutos(hora_inicio_t) + duracion_min, 17 * 60)
    hora_fin_t = desde_minutos(fin_min)
    hora_fin_str = hora_fin_t.strftime("%H:%M")

    try:
        asistentes = max(1, int(asistentes_raw))
    except ValueError:
        asistentes = 6

    qs = Espacio.objects.filter(alquilable=True).prefetch_related("equipamientos")
    if tipo in (Espacio.TIPO_LABORATORIO, Espacio.TIPO_AREA_ESTUDIO):
        qs = qs.filter(tipo=tipo)
    if piso in ("3", "4", "5"):
        qs = qs.filter(piso=int(piso))
    if asistentes > 1:
        qs = qs.filter(aforo_maximo__gte=asistentes)
    if equipamiento_q:
        qs = qs.filter(equipamientos__nombre__icontains=equipamiento_q).distinct()

    resultados = []
    for esp in qs:
        disp = calcular_disponibilidad_dia(esp, fecha)
        encaja = disp["operativo"] and a_minutos(hora_inicio_t) < a_minutos(hora_fin_t)
        if encaja:
            if (
                a_minutos(hora_inicio_t) < a_minutos(esp.horario_apertura)
                or a_minutos(hora_fin_t) > a_minutos(esp.horario_cierre)
            ):
                encaja = False
        if encaja:
            for r in disp["reservas_activas"]:
                if franjas_se_solapan(hora_inicio_t, hora_fin_t, r.hora_inicio, r.hora_fin):
                    encaja = False
                    break
        if encaja:
            for b in disp["bloqueos"]:
                if franjas_se_solapan(hora_inicio_t, hora_fin_t, b.hora_inicio, b.hora_fin):
                    encaja = False
                    break

        if solo_disponibles and not encaja:
            continue

        resultados.append(
            {
                "espacio": esp,
                "disp": disp,
                "encaja": encaja,
                "equipos_disponibles": [
                    eq for eq in esp.equipamientos.all() if eq.estado == Equipamiento.ESTADO_DISPONIBLE
                ],
            }
        )

    resultados.sort(key=lambda x: (not x["encaja"], x["espacio"].piso, x["espacio"].codigo))

    dias_semana_corto = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    meses_corto = ["", "ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

    dias_strip = []
    dias_strip_items = []
    cursor = proximo_dia_habil(dias_minimos=2)
    while len(dias_strip) < 7:
        if cursor.weekday() < 5:
            dias_strip.append(cursor)
            dias_strip_items.append(
                {
                    "fecha": cursor,
                    "iso": cursor.isoformat(),
                    "dia_corto": dias_semana_corto[cursor.weekday()],
                    "numero": cursor.day,
                    "mes_corto": meses_corto[cursor.month],
                }
            )
        cursor += timedelta(days=1)

    horas_opciones = [f"{m // 60:02d}:{m % 60:02d}" for m in range(8 * 60, 16 * 60 + 1, 30)]
    total_disponibles = sum(1 for item in resultados if item["encaja"])

    return render(
        request,
        "reservas/planificador.html",
        {
            "resultados": resultados,
            "total_disponibles": total_disponibles,
            "fecha": fecha,
            "fecha_str": fecha.isoformat(),
            "tipo": tipo,
            "piso": piso,
            "hora_inicio": hora_inicio_str,
            "hora_fin": hora_fin_str,
            "duracion": duracion_min,
            "asistentes": asistentes,
            "equipamiento_q": equipamiento_q,
            "solo_disponibles": solo_disponibles,
            "dias_strip": dias_strip,
            "dias_strip_items": dias_strip_items,
            "horas_opciones": horas_opciones,
        },
    )


def catalogo(request):
    q = (request.GET.get("q") or "").strip()
    tipo = (request.GET.get("tipo") or "").strip()
    piso = (request.GET.get("piso") or "").strip()
    aforo_min = (request.GET.get("aforo_min") or "").strip()
    equipamiento = (request.GET.get("equipamiento") or "").strip()
    mostrar_no_alquilables = request.GET.get("todos") == "1"

    qs = Espacio.objects.all().prefetch_related("equipamientos")
    if not mostrar_no_alquilables:
        qs = qs.filter(alquilable=True)
    if tipo in (Espacio.TIPO_LABORATORIO, Espacio.TIPO_AREA_ESTUDIO):
        qs = qs.filter(tipo=tipo)
    if piso in ("3", "4", "5"):
        qs = qs.filter(piso=int(piso))
    if aforo_min.isdigit():
        qs = qs.filter(aforo_maximo__gte=int(aforo_min))
    if equipamiento:
        qs = qs.filter(equipamientos__nombre__icontains=equipamiento).distinct()
    if q:
        qs = qs.filter(
            Q(codigo__icontains=q) | Q(nombre__icontains=q) | Q(ubicacion__icontains=q) | Q(descripcion__icontains=q)
        )

    return render(
        request,
        "reservas/catalogo.html",
        {
            "espacios": list(qs),
            "q": q,
            "tipo": tipo,
            "piso": piso,
            "aforo_min": aforo_min,
            "equipamiento": equipamiento,
            "mostrar_no_alquilables": mostrar_no_alquilables,
        },
    )


def espacio_detalle(request, codigo: str):
    espacio = get_object_or_404(Espacio.objects.prefetch_related("equipamientos"), codigo__iexact=codigo)
    usuario = obtener_usuario_sesion(request)
    fecha = _fecha_desde_query(request, default_days=3)
    hora_inicio_pre = (request.GET.get("hora_inicio") or "10:00").strip()
    hora_fin_pre = (request.GET.get("hora_fin") or "12:00").strip()
    asistentes_pre = (request.GET.get("asistentes") or str(min(6, espacio.aforo_maximo))).strip()

    profesores = Usuario.objects.filter(rol=Usuario.ROL_PROFESOR, estado_cuenta=Usuario.ESTADO_ACTIVA)

    if request.method == "POST":
        if usuario is None:
            messages.warning(request, "Inicia sesión con tu correo @epn.edu.ec para registrar una solicitud.")
            return redirect(f"/acceso/?next={request.get_full_path()}")
        try:
            fecha_p = parsear_fecha(request.POST.get("fecha", ""))
            ini_p = parsear_hora(request.POST.get("hora_inicio", ""))
            fin_p = parsear_hora(request.POST.get("hora_fin", ""))
            try:
                asist_p = int(request.POST.get("asistentes", "0"))
            except ValueError as exc:
                raise ReglaNegocioError("La cantidad de asistentes debe ser un número entero.") from exc
            motivo_p = request.POST.get("motivo", "")
            req_soft = request.POST.get("requiere_software") == "on"
            soft_txt = request.POST.get("software_requerido", "")
            prof_id = request.POST.get("profesor_aval") or ""
            prof_obj = Usuario.objects.filter(pk=prof_id, rol=Usuario.ROL_PROFESOR).first() if prof_id.isdigit() else None

            reserva = crear_reserva(
                solicitante=usuario,
                espacio=espacio,
                fecha=fecha_p,
                hora_inicio=ini_p,
                hora_fin=fin_p,
                asistentes=asist_p,
                motivo=motivo_p,
                requiere_software=req_soft,
                software_requerido=soft_txt,
                profesor_aval=prof_obj,
            )
            if reserva.estado == Reserva.ESTADO_PENDIENTE_AVAL:
                messages.success(
                    request,
                    f"Solicitud #{reserva.id} registrada en espera del aval obligatorio de {reserva.profesor_aval.nombre}.",
                )
            else:
                messages.success(
                    request,
                    f"Solicitud #{reserva.id} registrada en estado Pendiente para autorización del Personal Encargado.",
                )
            return redirect("mis_reservas")
        except (ReglaNegocioError, ConflictoAgendaError, PermisoDenegadoError) as exc:
            messages.error(request, str(exc))
            if request.POST.get("fecha"):
                try:
                    fecha = parsear_fecha(request.POST["fecha"])
                except ReglaNegocioError:
                    pass
            hora_inicio_pre = request.POST.get("hora_inicio", hora_inicio_pre)
            hora_fin_pre = request.POST.get("hora_fin", hora_fin_pre)
            asistentes_pre = request.POST.get("asistentes", asistentes_pre)

    disp = calcular_disponibilidad_dia(espacio, fecha)
    necesita_aval = bool(
        usuario and usuario.rol == Usuario.ROL_ESTUDIANTE and espacio.tipo == Espacio.TIPO_LABORATORIO
    )

    return render(
        request,
        "reservas/espacio_detalle.html",
        {
            "espacio": espacio,
            "disp": disp,
            "fecha_str": fecha.isoformat(),
            "fecha_minima_regular": proximo_dia_habil(dias_minimos=2).isoformat(),
            "fecha_minima_software": proximo_dia_habil(dias_minimos=7).isoformat(),
            "hora_inicio_pre": hora_inicio_pre,
            "hora_fin_pre": hora_fin_pre,
            "asistentes_pre": asistentes_pre,
            "profesores": profesores,
            "necesita_aval": necesita_aval,
        },
    )


def api_disponibilidad(request, codigo: str):
    espacio = get_object_or_404(Espacio, codigo__iexact=codigo)
    fecha = _fecha_desde_query(request, default_days=3)
    disp = calcular_disponibilidad_dia(espacio, fecha)
    return JsonResponse(
        {
            "codigo": espacio.codigo,
            "nombre": espacio.nombre,
            "fecha": fecha.isoformat(),
            "operativo": disp["operativo"],
            "porcentaje_libre": disp["porcentaje_libre"],
            "franjas_libres": disp["franjas_libres"],
            "bloques_visuales": disp["bloques_visuales"],
        }
    )


@requiere_usuario
def mis_reservas(request):
    usuario = request.usuario_fis
    tipo_filtro = (request.GET.get("tipo") or "").strip()
    estado_filtro = (request.GET.get("estado") or "").strip()

    qs = Reserva.objects.filter(solicitante=usuario).select_related("espacio", "profesor_aval")
    if tipo_filtro in (Espacio.TIPO_LABORATORIO, Espacio.TIPO_AREA_ESTUDIO):
        qs = qs.filter(espacio__tipo=tipo_filtro)
    if estado_filtro:
        qs = qs.filter(estado=estado_filtro)

    reservas_lista = list(qs)
    reservas_areas = [r for r in reservas_lista if r.espacio.tipo == Espacio.TIPO_AREA_ESTUDIO]
    reservas_labs = [r for r in reservas_lista if r.espacio.tipo == Espacio.TIPO_LABORATORIO]

    raw_sem = (request.GET.get("semana") or "").strip()
    if raw_sem:
        try:
            ref_sem = parsear_fecha(raw_sem)
        except ReglaNegocioError:
            ref_sem = proximo_dia_habil(dias_minimos=2)
    else:
        proxima = (
            Reserva.objects.filter(
                solicitante=usuario,
                fecha__gte=timezone.localdate(),
                estado__in=Reserva.ESTADOS_BLOQUEANTES,
            )
            .order_by("fecha")
            .first()
        )
        ref_sem = proxima.fecha if proxima else proximo_dia_habil(dias_minimos=2)

    lunes = ref_sem - timedelta(days=ref_sem.weekday())
    dias_semana = []
    nombres_dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    semana_reservas = list(
        Reserva.objects.filter(
            solicitante=usuario,
            fecha__gte=lunes,
            fecha__lte=lunes + timedelta(days=4),
        )
        .select_related("espacio")
        .order_by("fecha", "hora_inicio")
    )
    for i in range(5):
        dia_d = lunes + timedelta(days=i)
        dias_semana.append(
            {
                "nombre": nombres_dias[i],
                "fecha": dia_d,
                "reservas": [r for r in semana_reservas if r.fecha == dia_d],
            }
        )

    return render(
        request,
        "reservas/mis_reservas.html",
        {
            "reservas_areas": reservas_areas,
            "reservas_labs": reservas_labs,
            "tipo_filtro": tipo_filtro,
            "estado_filtro": estado_filtro,
            "estados_choices": Reserva.ESTADOS,
            "dias_semana": dias_semana,
            "lunes": lunes,
            "semana_anterior": (lunes - timedelta(days=7)).isoformat(),
            "semana_siguiente": (lunes + timedelta(days=7)).isoformat(),
        },
    )


@require_POST
@requiere_usuario
def cancelar_reserva_view(request, reserva_id: int):
    reserva = get_object_or_404(Reserva.objects.select_related("espacio", "solicitante"), pk=reserva_id)
    try:
        cambiar_estado_reserva(
            reserva=reserva,
            actor=request.usuario_fis,
            nuevo_estado=Reserva.ESTADO_CANCELADA,
            observacion=request.POST.get("observacion", ""),
        )
        messages.success(request, f"Reserva #{reserva.id} cancelada. La franja horaria quedó liberada de inmediato.")
    except (ReglaNegocioError, PermisoDenegadoError) as exc:
        messages.error(request, str(exc))
    next_url = request.POST.get("next") or "mis_reservas"
    return redirect(next_url)


@requiere_rol(Usuario.ROL_PROFESOR)
def bandeja_avales(request):
    profesor = request.usuario_fis
    if request.method == "POST":
        reserva = get_object_or_404(Reserva, pk=request.POST.get("reserva_id"))
        accion = request.POST.get("accion")
        obs = request.POST.get("observacion", "")
        try:
            procesar_aval_profesor(
                reserva=reserva,
                profesor=profesor,
                aprobar=(accion == "avalar"),
                observacion=obs,
            )
            if accion == "avalar":
                messages.success(
                    request,
                    f"Aval docente confirmado para la solicitud #{reserva.id}. Ya pasó al Personal Encargado.",
                )
            else:
                messages.info(request, f"Solicitud #{reserva.id} rechazada por el docente; franja liberada.")
        except (ReglaNegocioError, PermisoDenegadoError) as exc:
            messages.error(request, str(exc))
        return redirect("bandeja_avales")

    pendientes = Reserva.objects.filter(
        profesor_aval=profesor, estado=Reserva.ESTADO_PENDIENTE_AVAL
    ).select_related("espacio", "solicitante")
    historial = (
        Reserva.objects.filter(profesor_aval=profesor)
        .exclude(estado=Reserva.ESTADO_PENDIENTE_AVAL)
        .select_related("espacio", "solicitante")[:25]
    )

    return render(
        request,
        "reservas/avales.html",
        {"pendientes": pendientes, "historial": historial},
    )


@requiere_rol(Usuario.ROL_ENCARGADO)
def panel_gestion(request):
    encargado = request.usuario_fis
    tab = (request.GET.get("tab") or request.POST.get("tab") or "permisos").strip()

    if request.method == "POST":
        accion = request.POST.get("accion", "")
        try:
            if accion == "estado_reserva":
                reserva = get_object_or_404(Reserva.objects.select_related("espacio", "solicitante"), pk=request.POST.get("reserva_id"))
                nuevo = request.POST.get("nuevo_estado", "")
                obs = request.POST.get("observacion", "")
                cambiar_estado_reserva(reserva=reserva, actor=encargado, nuevo_estado=nuevo, observacion=obs)
                messages.success(request, f"Reserva #{reserva.id} actualizada a {reserva.etiqueta_estado}.")

            elif accion == "actualizar_espacio":
                esp = get_object_or_404(Espacio, pk=request.POST.get("espacio_id"))
                aforo = int(request.POST.get("aforo_maximo", esp.aforo_maximo))
                if aforo < 1:
                    raise ReglaNegocioError("El aforo máximo debe ser mayor que cero.")
                esp.estado = request.POST.get("estado", esp.estado)
                esp.aforo_maximo = aforo
                esp.alquilable = request.POST.get("alquilable") == "on"
                esp.save()
                messages.success(request, f"Espacio {esp.codigo} actualizado correctamente.")

            elif accion == "crear_espacio":
                codigo = (request.POST.get("codigo") or "").strip().upper()
                nombre = (request.POST.get("nombre") or "").strip()
                tipo = request.POST.get("tipo", Espacio.TIPO_LABORATORIO)
                piso = int(request.POST.get("piso", 3))
                ala = request.POST.get("ala", Espacio.ALA_IZQUIERDA)
                aforo = int(request.POST.get("aforo_maximo", 20))
                if not codigo or not nombre or aforo < 1:
                    raise ReglaNegocioError("Complete código, nombre y un aforo válido.")
                if Espacio.objects.filter(codigo__iexact=codigo).exists():
                    raise ReglaNegocioError(f"Ya existe un espacio con el código {codigo}.")
                Espacio.objects.create(
                    codigo=codigo,
                    nombre=nombre,
                    tipo=tipo,
                    piso=piso,
                    ala=ala,
                    posicion=Espacio.objects.filter(piso=piso, ala=ala).count() + 1,
                    ubicacion=f"Edificio FIS, Piso {piso}, Ala {ala}",
                    aforo_maximo=aforo,
                    alquilable=request.POST.get("alquilable") == "on",
                    descripcion=(request.POST.get("descripcion") or "").strip(),
                )
                messages.success(request, f"Espacio {codigo} agregado al catálogo.")

            elif accion == "crear_equipamiento":
                esp = get_object_or_404(Espacio, pk=request.POST.get("espacio_id"))
                nombre = (request.POST.get("nombre") or "").strip()
                cantidad = int(request.POST.get("cantidad", 1))
                estado = request.POST.get("estado", Equipamiento.ESTADO_DISPONIBLE)
                if not nombre or cantidad < 1:
                    raise ReglaNegocioError("Indique nombre del equipo y cantidad igual o superior a 1.")
                Equipamiento.objects.create(espacio=esp, nombre=nombre, cantidad=cantidad, estado=estado)
                messages.success(request, f"Equipamiento agregado a {esp.codigo}.")

            elif accion == "estado_equipamiento":
                eq = get_object_or_404(Equipamiento, pk=request.POST.get("equipamiento_id"))
                eq.estado = request.POST.get("estado", eq.estado)
                eq.cantidad = max(1, int(request.POST.get("cantidad", eq.cantidad)))
                eq.save()
                messages.success(request, f"Equipo '{eq.nombre}' actualizado.")

            elif accion == "eliminar_equipamiento":
                eq = get_object_or_404(Equipamiento, pk=request.POST.get("equipamiento_id"))
                eq.delete()
                messages.info(request, "Registro de equipamiento eliminado.")

            elif accion == "crear_bloqueo":
                esp = get_object_or_404(Espacio, pk=request.POST.get("espacio_id"))
                crear_bloqueo(
                    actor=encargado,
                    espacio=esp,
                    fecha=parsear_fecha(request.POST.get("fecha", "")),
                    hora_inicio=parsear_hora(request.POST.get("hora_inicio", "")),
                    hora_fin=parsear_hora(request.POST.get("hora_fin", "")),
                    motivo=request.POST.get("motivo", ""),
                )
                messages.success(request, f"Bloqueo horario registrado en {esp.codigo}.")

            elif accion == "eliminar_bloqueo":
                blq = get_object_or_404(Bloqueo, pk=request.POST.get("bloqueo_id"))
                blq.delete()
                messages.info(request, "Bloqueo horario eliminado.")

        except (ReglaNegocioError, ConflictoAgendaError, PermisoDenegadoError, ValueError) as exc:
            messages.error(request, str(exc))

        return redirect(f"/gestion/?tab={tab}")

    pendientes_autorizacion = Reserva.objects.filter(estado=Reserva.ESTADO_PENDIENTE).select_related(
        "espacio", "solicitante", "profesor_aval"
    )
    en_espera_aval = Reserva.objects.filter(estado=Reserva.ESTADO_PENDIENTE_AVAL).select_related(
        "espacio", "solicitante", "profesor_aval"
    )
    aprobadas_activas = Reserva.objects.filter(estado=Reserva.ESTADO_APROBADA).select_related(
        "espacio", "solicitante", "profesor_aval"
    )
    espacios_todos = Espacio.objects.all().prefetch_related("equipamientos")
    equipamientos_todos = Equipamiento.objects.select_related("espacio").all()[:80]
    bloqueos_todos = Bloqueo.objects.select_related("espacio", "creado_por").all()

    return render(
        request,
        "reservas/gestion.html",
        {
            "tab": tab,
            "pendientes_autorizacion": pendientes_autorizacion,
            "en_espera_aval": en_espera_aval,
            "aprobadas_activas": aprobadas_activas,
            "espacios_todos": espacios_todos,
            "equipamientos_todos": equipamientos_todos,
            "bloqueos_todos": bloqueos_todos,
            "fecha_bloqueo_default": proximo_dia_habil(dias_minimos=3).isoformat(),
        },
    )


@requiere_rol(Usuario.ROL_ENCARGADO)
def reportes_uso(request):
    desde_str = (request.GET.get("desde") or "").strip()
    hasta_str = (request.GET.get("hasta") or "").strip()
    tipo = (request.GET.get("tipo") or "").strip()

    fecha_desde = None
    fecha_hasta = None
    try:
        if desde_str:
            fecha_desde = parsear_fecha(desde_str)
        if hasta_str:
            fecha_hasta = parsear_fecha(hasta_str)
        resumen = generar_resumen_uso(fecha_desde=fecha_desde, fecha_hasta=fecha_hasta, tipo=tipo)
    except ReglaNegocioError as exc:
        messages.error(request, str(exc))
        resumen = generar_resumen_uso()

    return render(
        request,
        "reservas/reportes.html",
        {
            "resumen": resumen,
            "desde": desde_str,
            "hasta": hasta_str,
            "tipo": tipo,
        },
    )


@requiere_rol(Usuario.ROL_ENCARGADO)
def reportes_csv(request):
    desde_str = (request.GET.get("desde") or "").strip()
    hasta_str = (request.GET.get("hasta") or "").strip()
    tipo = (request.GET.get("tipo") or "").strip()
    fecha_desde = parsear_fecha(desde_str) if desde_str else None
    fecha_hasta = parsear_fecha(hasta_str) if hasta_str else None
    resumen = generar_resumen_uso(fecha_desde=fecha_desde, fecha_hasta=fecha_hasta, tipo=tipo)
    csv_data = exportar_reporte_csv(resumen)
    resp = HttpResponse(csv_data, content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="reporte_uso_fis.csv"'
    return resp


def acceso(request):
    next_url = request.GET.get("next") or request.POST.get("next") or "inicio"
    if request.method == "POST":
        demo_correo = (request.POST.get("demo_correo") or "").strip().lower()
        if demo_correo:
            usuario = Usuario.objects.filter(correo=demo_correo, estado_cuenta=Usuario.ESTADO_ACTIVA).first()
            if usuario:
                iniciar_sesion_usuario(request, usuario)
                messages.success(request, f"Sesión iniciada como {usuario.nombre} ({usuario.etiqueta_rol}).")
                return redirect(next_url)

        try:
            correo = validar_correo_institucional(request.POST.get("correo", ""))
            password = request.POST.get("password", "")
            usuario = Usuario.objects.filter(correo=correo).first()
            if usuario is None or not usuario.verify_password(password):
                raise ReglaNegocioError("Correo institucional o contraseña incorrectos.")
            if usuario.estado_cuenta != Usuario.ESTADO_ACTIVA:
                raise PermisoDenegadoError("Tu cuenta institucional se encuentra suspendida.")
            iniciar_sesion_usuario(request, usuario)
            messages.success(request, f"Bienvenido, {usuario.nombre} ({usuario.etiqueta_rol}).")
            return redirect(next_url)
        except (ReglaNegocioError, PermisoDenegadoError) as exc:
            messages.error(request, str(exc))

    demo_usuarios = Usuario.objects.filter(
        correo__in=[
            "ricardo.cisneros@epn.edu.ec",
            "marcos.cordova@epn.edu.ec",
            "encargado.fis@epn.edu.ec",
        ]
    )
    return render(request, "reservas/acceso.html", {"next_url": next_url, "demo_usuarios": demo_usuarios})


def registro(request):
    if request.method == "POST":
        try:
            nombre = (request.POST.get("nombre") or "").strip()
            correo = validar_correo_institucional(request.POST.get("correo", ""))
            password = request.POST.get("password", "")
            if len(nombre) < 3:
                raise ReglaNegocioError("Ingrese su nombre completo.")
            if len(password) < 6:
                raise ReglaNegocioError("La contraseña debe tener al menos 6 caracteres.")
            if Usuario.objects.filter(correo=correo).exists():
                raise ReglaNegocioError("Ese correo institucional ya se encuentra registrado.")
            usuario = Usuario(nombre=nombre, correo=correo, rol=Usuario.ROL_ESTUDIANTE)
            usuario.set_password(password)
            usuario.save()
            iniciar_sesion_usuario(request, usuario)
            messages.success(request, "Cuenta estudiantil institucional creada correctamente.")
            return redirect("inicio")
        except ReglaNegocioError as exc:
            messages.error(request, str(exc))
    return render(request, "reservas/registro.html")


def salir(request):
    cerrar_sesion_usuario(request)
    messages.info(request, "Sesión institucional cerrada correctamente.")
    return redirect("inicio")
