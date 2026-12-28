# Modulo de Alquiler de Laboratorios y Salas de Estudio (Grupo 2)

## Informacion Academica

* Institucion: Escuela Politecnica Nacional (EPN) - Facultad de Ingenieria de Sistemas (FIS)
* Materia: Ingenieria de Software I (ICCD512)
* Paralelo: GR1CC
* Semestre: 2026-B
* Docente: Ing. Marcos Raul Cordova Bayas
* Proyecto Marco: Sistema de Gestion de Recursos y Servicios Universitarios aplicando el estandar ISO/IEC/IEEE 12207:2008
* Integrantes (Grupo 2):
  * Jair Paez
  * Ricardo Cisneros
  * Josue Calvopina
  * Juan Bolanos

---

## Descripcion del Proyecto

Este repositorio corresponde al **Modulo Grupo 2: Laboratorios y Salas de Estudio**, desarrollado bajo el **Modelo Incremental** y los procesos del estandar **ISO/IEC/IEEE 12207:2008**, como parte del sistema modular universitario del curso.

El modulo gestiona las solicitudes, autorizaciones, disponibilidad horaria, equipamiento, bloqueos e historial de uso de dos tipos diferenciados de espacios fisicos dentro de la facultad: **Areas de Estudio** y **Laboratorios de Computo**, con verificacion de identidad mediante correo institucional (`@epn.edu.ec`), diseno fisico en **Microsoft SQL Server** y prototipo funcional web en **Django 5**.

### Actores del Modulo

1. `Estudiante`: solicita, consulta y cancela reservas de areas de estudio de forma directa; para solicitar un laboratorio requiere obligatoriamente el aval de un profesor.
2. `Profesor`: solicita, consulta y cancela reservas de areas de estudio y laboratorios (sin requerir aval adicional) y otorga el aval docente obligatorio a solicitudes estudiantiles de laboratorio.
3. `PersonalEncargado`: evalua y autoriza permisos de alquiler de areas de estudio y laboratorios, registra finalizaciones o cancelaciones operativas, administra espacios, equipamiento de laboratorio, bloqueos horarios y genera reportes de uso con exportacion CSV.

### Reglas Operativas Principales

* **Diferenciacion por tipo de espacio:** las **Areas de Estudio** se solicitan de forma directa sin aval docente ni instalacion de software; los **Laboratorios** requieren aval docente obligatorio cuando el solicitante es `Estudiante` y admiten solicitud opcional de software especializado (`solicitarSoftwareEspecializado`) con al menos 7 dias de antelacion.
* **Control de agenda y aforo:** horario base de lunes a viernes (`08:00` a `17:00`, configurable por espacio), aforo maximo estricto, prevencion automatica de cruces horarios, bloqueos vigentes y reservas duplicadas por un mismo solicitante.
* **Ciclo de estados:** `PendienteAvalProfesor` (solo laboratorio solicitado por estudiante) -> `Pendiente` -> `Aprobada` -> `Finalizada`, con opcion a `Cancelada` liberando de inmediato la franja horaria.

---

## Distribucion y Estructura Organizativa

Para asegurar el orden, el rigor academico y la facilidad de revision, el proyecto esta estructurado bajo un esquema de carpetas numeradas. A continuacion se presenta el mapa visual de directorios:

```text
Grupo2-Laboratorios-Salas/ - Raiz del repositorio
├── 01 Base de Datos/
│   ├── diagramas/
│   │   ├── mer-laboratorios-salas.png - Modelo Entidad-Relacion (Chen y Cuadra)
│   │   └── grafo-relacional-laboratorios-salas.png - Grafo Relacional (Cuadra)
│   ├── 01_schema_sqlserver.sql - Script DDL oficial en Microsoft SQL Server (3FN e indices)
│   ├── 02_seed_datos_prueba.sql - Script DML con datos iniciales de verificacion
│   └── README.md - Guia de replicacion de BD y diccionario tabla por tabla
├── 02 Codigo/
│   ├── config/ - Configuracion principal del proyecto Django (settings, urls, wsgi)
│   ├── reservas/
│   │   ├── management/commands/seed_fis.py - Carga inicial reproducible de datos demo
│   │   ├── migrations/0001_initial.py - Migracion inicial de modelos Django
│   │   ├── static/reservas/ - Estilos epn_fis.css, app.js y 14 imagenes/logos EPN y FIS
│   │   ├── templates/reservas/ - 12 plantillas HTML y planos SVG interactivos por piso
│   │   ├── models.py, services.py, views.py, urls.py, tests.py - Logica, vistas y pruebas
│   ├── manage.py - Utilidad CLI de Django
│   └── README.md - Guia paso a paso para correr en local, cuentas demo y soluciones
├── 03 Informes/
│   ├── diagramas/
│   │   ├── Alquiler de laboratorios.mdj - Modelo editable en StarUML (18 casos de uso)
│   │   └── diagrama-casos-de-uso-modulo.png - Diagrama UML de casos de uso del modulo
│   ├── Grupo 2 - Definicion del Proyecto.docx - Entregable de inicio
│   ├── Grupo 2 - Avance del Proyecto.docx - Planificacion, cronograma y riesgos (Word)
│   ├── Grupo 2 - Avance del Proyecto.pdf - Planificacion, cronograma y riesgos (PDF)
│   ├── Grupo 2 - SRS y Diseno de Base de Datos.docx - SRS y diseno de BD (Word)
│   ├── Grupo 2 - SRS y Diseno de Base de Datos.pdf - SRS y diseno de BD (PDF)
│   └── README.md - Indice de entregables documentales y diagramas UML
├── 04 Presentacion/
│   ├── .gitkeep - Soporte para diapositivas de exposiciones y defensa oral
│   └── README.md - Descripcion de la carpeta de presentaciones
├── 05 Referencias/
│   ├── Material curso/ - Guias, rubricas y diapositivas de la asignatura
│   ├── Material externo/ - Normativas operativas y documentacion tecnica externa
│   └── bibliografia.md - Referencias bibliograficas en formato IEEE
├── .gitignore - Exclusion de entornos virtuales, cache, BD locales y temporales
├── README.md - Este manual general del proyecto
└── requirements.txt - Dependencias de Python y Django necesarias para ejecutar el prototipo
```

### Descripcion de las Carpetas

1. `01 Base de Datos/`
   * Almacena los diagramas conceptuales y logicos (`MER` y `Grafo Relacional`), los scripts reproducibles para **Microsoft SQL Server** (`01_schema_sqlserver.sql` y `02_seed_datos_prueba.sql`) y un `README.md` con las instrucciones de replicacion y el diccionario de tablas.
2. `02 Codigo/`
   * Contiene el **prototipo funcional web completo en Django 5** (`config/`, `reservas/`, migraciones, comando `seed_fis`, estilos `epn_fis.css`, recursos graficos institucionales EPN/FIS, planos SVG interactivos por piso, vistas por rol y pruebas automatizadas en `tests.py`), junto con su `README.md` detallado.
3. `03 Informes/`
   * Reune los entregables academicos aprobados (Definicion del Proyecto, Avance y SRS + Diseno de BD en Word y PDF) junto con la subcarpeta `diagramas/` que contiene el archivo editable de StarUML (`.mdj`) y la imagen del diagrama de casos de uso.
4. `04 Presentacion/`
   * Carpeta destinada a las diapositivas en PDF/PPTX para las exposiciones de ISO/IEC/IEEE 12207 (Clausula 6.3) y la defensa final del prototipo.
5. `05 Referencias/`
   * Organiza el material de curso, fuentes externas y el archivo `bibliografia.md` con las referencias del proyecto en formato IEEE.

---

## Guia Rapida para Correr la Pagina Web en Local

Cualquier integrante puede clonar este repositorio y levantar la pagina en pocos minutos sin instalar Microsoft SQL Server (el prototipo usa SQLite local automaticamente y crea la base de datos con dos comandos).

### Requisitos previos
* Tener instalado **Python 3.10 o superior** (en Windows marcar *Add Python to PATH*).
* Tener instalado **Git** (o descargar el repositorio como ZIP).

### Paso 1: Entrar a la raiz del repositorio y crear el entorno virtual

En **PowerShell** (Windows):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(En Linux/macOS activar con `source .venv/bin/activate`. Si PowerShell bloquea `Activate.ps1`, ejecutar una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)*

### Paso 2: Crear la base de datos local, cargar datos demo y levantar el servidor

```powershell
cd "02 Codigo"
python manage.py migrate
python manage.py seed_fis
python manage.py runserver
```

Abrir en el navegador: http://127.0.0.1:8000/ (para detener el servidor usar **`Ctrl + C`**).

### Cuentas de demostracion (`Fis2026*`)

| Perfil | Correo institucional | Contrasena |
| :--- | :--- | :--- |
| Estudiante | `ricardo.cisneros@epn.edu.ec` | `Fis2026*` |
| Profesor | `marcos.cordova@epn.edu.ec` | `Fis2026*` |
| Personal Encargado | `encargado.fis@epn.edu.ec` | `Fis2026*` |

*(Las siguientes veces solo activa `.venv`, entra a `"02 Codigo"` y ejecuta `python manage.py runserver`. Mas detalles y solucion de errores comunes en `02 Codigo/README.md`.)*

### Ejecutar Pruebas Automatizadas

```powershell
cd "02 Codigo"
python manage.py test reservas -v 2
```

### Replicar el Esquema Oficial en Microsoft SQL Server (opcional)

```powershell
sqlcmd -S localhost -E -i "01 Base de Datos/01_schema_sqlserver.sql"
sqlcmd -S localhost -E -i "01 Base de Datos/02_seed_datos_prueba.sql"
```

Para enlazar Django directamente con Microsoft SQL Server, instalar `mssql-django` y `pyodbc` y configurar `DB_ENGINE=mssql` junto con `DB_NAME`, `DB_HOST`, `DB_USER`, `DB_PASSWORD` y `DB_DRIVER`.
