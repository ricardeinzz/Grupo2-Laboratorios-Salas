from django.urls import path

from reservas import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("edificio/", views.edificio, name="edificio"),
    path("planificador/", views.planificador, name="planificador"),
    path("espacios/", views.catalogo, name="catalogo"),
    path("espacios/<str:codigo>/", views.espacio_detalle, name="espacio_detalle"),
    path("api/disponibilidad/<str:codigo>/", views.api_disponibilidad, name="api_disponibilidad"),
    path("mis-reservas/", views.mis_reservas, name="mis_reservas"),
    path("reservas/<int:reserva_id>/cancelar/", views.cancelar_reserva_view, name="cancelar_reserva"),
    path("avales/", views.bandeja_avales, name="bandeja_avales"),
    path("gestion/", views.panel_gestion, name="panel_gestion"),
    path("gestion/reportes/", views.reportes_uso, name="reportes_uso"),
    path("gestion/reportes/csv/", views.reportes_csv, name="reportes_csv"),
    path("acceso/", views.acceso, name="acceso"),
    path("registro/", views.registro, name="registro"),
    path("salir/", views.salir, name="salir"),
]
