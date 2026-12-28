"""Pruebas automatizadas unitarias e integración para el Módulo de Reservas FIS (Django)."""

from __future__ import annotations

from datetime import date, time, timedelta

from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from reservas.models import Bloqueo, Equipamiento, Espacio, Reserva, Usuario
from reservas.services import (
    ConflictoAgendaError,
    PermisoDenegadoError,
    ReglaNegocioError,
    calcular_disponibilidad_dia,
    cambiar_estado_reserva,
    crear_bloqueo,
    crear_reserva,
    franjas_se_solapan,
    generar_resumen_uso,
    procesar_aval_profesor,
)


class ReglasNegocioFisTests(TestCase):
    def setUp(self):
        self.est = Usuario(nombre="Estudiante Prueba", correo="est.prueba@epn.edu.ec", rol=Usuario.ROL_ESTUDIANTE)
        self.est.set_password("Fis2026*")
        self.est.save()

        self.prof = Usuario(nombre="Profesor Prueba", correo="prof.prueba@epn.edu.ec", rol=Usuario.ROL_PROFESOR)
        self.prof.set_password("Fis2026*")
        self.prof.save()

        self.enc = Usuario(nombre="Encargado Prueba", correo="enc.prueba@epn.edu.ec", rol=Usuario.ROL_ENCARGADO)
        self.enc.set_password("Fis2026*")
        self.enc.save()

        self.lab3 = Espacio.objects.create(
            codigo="LAB-301",
            nombre="Laboratorio 301",
            tipo=Espacio.TIPO_LABORATORIO,
            piso=3,
            ala=Espacio.ALA_IZQUIERDA,
            posicion=1,
            ubicacion="Edificio FIS, Piso 3",
            aforo_maximo=20,
            alquilable=True,
        )
        self.lab4_no_alq = Espacio.objects.create(
            codigo="LAB-405",
            nombre="Laboratorio Universitario 405",
            tipo=Espacio.TIPO_LABORATORIO,
            piso=4,
            ala=Espacio.ALA_IZQUIERDA,
            posicion=5,
            ubicacion="Edificio FIS, Piso 4",
            aforo_maximo=24,
            alquilable=False,
        )
        self.aula5 = Espacio.objects.create(
            codigo="AULA-501",
            nombre="Aula de Estudio 501",
            tipo=Espacio.TIPO_AREA_ESTUDIO,
            piso=5,
            ala=Espacio.ALA_IZQUIERDA,
            posicion=1,
            ubicacion="Edificio FIS, Piso 5",
            aforo_maximo=10,
            alquilable=True,
        )
        self.hoy = date(2027, 1, 1)
        self.fecha_reg = date(2027, 1, 4)
        self.fecha_soft = date(2027, 1, 11)

    def test_bordes_contiguos_permitidos_y_solapamiento_rechazado(self):
        self.assertFalse(franjas_se_solapan(time(8, 0), time(10, 0), time(10, 0), time(12, 0)))
        self.assertTrue(franjas_se_solapan(time(8, 0), time(10, 0), time(9, 30), time(11, 30)))

        r1 = crear_reserva(
            solicitante=self.est,
            espacio=self.aula5,
            fecha=self.fecha_reg,
            hora_inicio=time(8, 0),
            hora_fin=time(10, 0),
            asistentes=6,
            motivo="Estudio grupal 1",
            fecha_actual=self.hoy,
        )
        self.assertEqual(r1.estado, Reserva.ESTADO_PENDIENTE)

        r2 = crear_reserva(
            solicitante=self.est,
            espacio=self.aula5,
            fecha=self.fecha_reg,
            hora_inicio=time(10, 0),
            hora_fin=time(12, 0),
            asistentes=5,
            motivo="Estudio grupal 2",
            fecha_actual=self.hoy,
        )
        self.assertEqual(r2.estado, Reserva.ESTADO_PENDIENTE)

        with self.assertRaises(ConflictoAgendaError):
            crear_reserva(
                solicitante=self.prof,
                espacio=self.aula5,
                fecha=self.fecha_reg,
                hora_inicio=time(9, 0),
                hora_fin=time(11, 0),
                asistentes=4,
                motivo="Cruce horario",
                fecha_actual=self.hoy,
            )

    def test_duplicidad_mismo_usuario_en_otro_espacio_rechazada(self):
        crear_reserva(
            solicitante=self.prof,
            espacio=self.aula5,
            fecha=self.fecha_reg,
            hora_inicio=time(10, 0),
            hora_fin=time(12, 0),
            asistentes=5,
            motivo="Tutoria en piso 5",
            fecha_actual=self.hoy,
        )
        with self.assertRaises(ConflictoAgendaError):
            crear_reserva(
                solicitante=self.prof,
                espacio=self.lab3,
                fecha=self.fecha_reg,
                hora_inicio=time(11, 0),
                hora_fin=time(13, 0),
                asistentes=10,
                motivo="Reserva duplicada en lab",
                fecha_actual=self.hoy,
            )

    def test_area_estudio_sin_aval_y_rechaza_software(self):
        r = crear_reserva(
            solicitante=self.est,
            espacio=self.aula5,
            fecha=self.fecha_reg,
            hora_inicio=time(14, 0),
            hora_fin=time(16, 0),
            asistentes=8,
            motivo="Estudio examen final",
            fecha_actual=self.hoy,
        )
        self.assertEqual(r.estado, Reserva.ESTADO_PENDIENTE)
        self.assertIsNone(r.profesor_aval)

        with self.assertRaises(ReglaNegocioError):
            crear_reserva(
                solicitante=self.est,
                espacio=self.aula5,
                fecha=self.fecha_soft,
                hora_inicio=time(14, 0),
                hora_fin=time(16, 0),
                asistentes=4,
                motivo="Intento software en aula",
                requiere_software=True,
                software_requerido="Docker",
                fecha_actual=self.hoy,
            )

    def test_laboratorio_estudiante_exige_aval_y_flujo_completo(self):
        with self.assertRaises(ReglaNegocioError):
            crear_reserva(
                solicitante=self.est,
                espacio=self.lab3,
                fecha=self.fecha_reg,
                hora_inicio=time(8, 0),
                hora_fin=time(10, 0),
                asistentes=15,
                motivo="Practica sin aval",
                fecha_actual=self.hoy,
            )

        r = crear_reserva(
            solicitante=self.est,
            espacio=self.lab3,
            fecha=self.fecha_soft,
            hora_inicio=time(8, 0),
            hora_fin=time(10, 0),
            asistentes=15,
            motivo="Practica Django con software",
            requiere_software=True,
            software_requerido="Python y Django",
            profesor_aval=self.prof,
            fecha_actual=self.hoy,
        )
        self.assertEqual(r.estado, Reserva.ESTADO_PENDIENTE_AVAL)

        with self.assertRaises(ReglaNegocioError):
            cambiar_estado_reserva(reserva=r, actor=self.enc, nuevo_estado=Reserva.ESTADO_APROBADA)

        procesar_aval_profesor(reserva=r, profesor=self.prof, aprobar=True, observacion="Avalado")
        r.refresh_from_db()
        self.assertTrue(r.aval_confirmado)
        self.assertEqual(r.estado, Reserva.ESTADO_PENDIENTE)

        cambiar_estado_reserva(reserva=r, actor=self.enc, nuevo_estado=Reserva.ESTADO_APROBADA, observacion="OK")
        r.refresh_from_db()
        self.assertEqual(r.estado, Reserva.ESTADO_APROBADA)

        cambiar_estado_reserva(reserva=r, actor=self.enc, nuevo_estado=Reserva.ESTADO_FINALIZADA)
        r.refresh_from_db()
        self.assertEqual(r.estado, Reserva.ESTADO_FINALIZADA)

        with self.assertRaises(ReglaNegocioError):
            cambiar_estado_reserva(reserva=r, actor=self.enc, nuevo_estado=Reserva.ESTADO_CANCELADA)

    def test_no_alquilable_piso4_aforo_antelacion_y_liberacion_al_cancelar(self):
        with self.assertRaises(ReglaNegocioError):
            crear_reserva(
                solicitante=self.prof,
                espacio=self.lab4_no_alq,
                fecha=self.fecha_reg,
                hora_inicio=time(8, 0),
                hora_fin=time(10, 0),
                asistentes=10,
                motivo="Intento en lab no alquilable",
                fecha_actual=self.hoy,
            )

        with self.assertRaises(ReglaNegocioError):
            crear_reserva(
                solicitante=self.prof,
                espacio=self.aula5,
                fecha=self.fecha_reg,
                hora_inicio=time(8, 0),
                hora_fin=time(10, 0),
                asistentes=11,
                motivo="Sobrecupo",
                fecha_actual=self.hoy,
            )

        with self.assertRaises(ReglaNegocioError):
            crear_reserva(
                solicitante=self.prof,
                espacio=self.lab3,
                fecha=self.fecha_reg,
                hora_inicio=time(8, 0),
                hora_fin=time(10, 0),
                asistentes=10,
                motivo="Software sin 7 dias",
                requiere_software=True,
                software_requerido="MATLAB",
                fecha_actual=self.hoy,
            )

        r = crear_reserva(
            solicitante=self.prof,
            espacio=self.lab3,
            fecha=self.fecha_reg,
            hora_inicio=time(10, 0),
            hora_fin=time(12, 0),
            asistentes=10,
            motivo="Reserva para cancelar",
            fecha_actual=self.hoy,
        )
        cambiar_estado_reserva(reserva=r, actor=self.prof, nuevo_estado=Reserva.ESTADO_CANCELADA)
        r_nueva = crear_reserva(
            solicitante=self.est,
            espacio=self.lab3,
            fecha=self.fecha_reg,
            hora_inicio=time(10, 0),
            hora_fin=time(12, 0),
            asistentes=10,
            motivo="Nueva reserva en franja liberada",
            profesor_aval=self.prof,
            fecha_actual=self.hoy,
        )
        self.assertEqual(r_nueva.estado, Reserva.ESTADO_PENDIENTE_AVAL)

    def test_bloqueo_horario_y_disponibilidad(self):
        crear_bloqueo(
            actor=self.enc,
            espacio=self.lab3,
            fecha=self.fecha_reg,
            hora_inicio=time(13, 0),
            hora_fin=time(15, 0),
            motivo="Mantenimiento",
        )
        with self.assertRaises(ConflictoAgendaError):
            crear_reserva(
                solicitante=self.prof,
                espacio=self.lab3,
                fecha=self.fecha_reg,
                hora_inicio=time(14, 0),
                hora_fin=time(16, 0),
                asistentes=8,
                motivo="Choca con bloqueo",
                fecha_actual=self.hoy,
            )
        disp = calcular_disponibilidad_dia(self.lab3, self.fecha_reg)
        self.assertEqual(len(disp["bloques_visuales"]), 18)
        self.assertTrue(any(b["estado"] == "bloqueado" for b in disp["bloques_visuales"]))


class WebIntegracionFisTests(TestCase):
    def setUp(self):
        call_command("seed_fis")
        self.client = Client()

    def test_seed_fis_conteos_exactos_edificio(self):
        self.assertEqual(Espacio.objects.filter(piso=3, alquilable=True).count(), 10)
        self.assertEqual(Espacio.objects.filter(piso=4, alquilable=True).count(), 2)
        self.assertEqual(Espacio.objects.filter(piso=4, alquilable=False).count(), 8)
        self.assertEqual(Espacio.objects.filter(piso=5, alquilable=True).count(), 10)
        call_command("seed_fis")
        self.assertEqual(Espacio.objects.count(), 30)

    def test_paginas_publicas_y_api_disponibilidad(self):
        for url in [
            reverse("inicio"),
            reverse("edificio"),
            reverse("edificio") + "?piso=4",
            reverse("edificio") + "?piso=5",
            reverse("planificador"),
            reverse("catalogo"),
            reverse("espacio_detalle", args=["LAB-301"]),
            reverse("espacio_detalle", args=["LAB-405"]),
            reverse("acceso"),
            reverse("registro"),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Fallo en {url}")

        api_resp = self.client.get(reverse("api_disponibilidad", args=["LAB-301"]))
        self.assertEqual(api_resp.status_code, 200)
        self.assertEqual(len(api_resp.json()["bloques_visuales"]), 18)

    def test_rbac_y_reporte_csv_por_rol(self):
        self.client.post(reverse("acceso"), {"demo_correo": "ricardo.cisneros@epn.edu.ec"})
        self.assertEqual(self.client.get(reverse("mis_reservas")).status_code, 200)
        self.assertEqual(self.client.get(reverse("bandeja_avales")).status_code, 302)
        self.assertEqual(self.client.get(reverse("panel_gestion")).status_code, 302)

        self.client.post(reverse("acceso"), {"demo_correo": "marcos.cordova@epn.edu.ec"})
        self.assertEqual(self.client.get(reverse("bandeja_avales")).status_code, 200)
        self.assertEqual(self.client.get(reverse("panel_gestion")).status_code, 302)

        self.client.post(reverse("acceso"), {"demo_correo": "encargado.fis@epn.edu.ec"})
        self.assertEqual(self.client.get(reverse("panel_gestion")).status_code, 200)
        self.assertEqual(self.client.get(reverse("reportes_uso")).status_code, 200)
        csv_resp = self.client.get(reverse("reportes_csv"))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp["Content-Type"])
        self.assertIn("Codigo Espacio", csv_resp.content.decode("utf-8"))
