# Carpeta de Codigo (02 Codigo)

Esta carpeta contiene el **prototipo funcional web desarrollado en Django 5** correspondiente al **Modulo de Alquiler de Laboratorios y Salas de Estudio (Grupo 2 — EPN FIS)**.

## Caracteristicas Principales

* **Interfaz institucional EPN / FIS:** tema claro por defecto con opcion de modo oscuro, controles de accesibilidad (`A+`/`A-`), logotipos oficiales y fotografias del edificio y campus en `reservas/static/reservas/img/`, buscador rapido y barra lateral de accesos plegable.
* **Exploracion y reserva de espacios:** corte vertical y planos SVG interactivos por piso (`edificio.html`), catalogo filtrable (`catalogo.html`), planificador diario `08:00` a `17:00` (`planificador.html`) y ficha detallada por espacio (`espacio_detalle.html`).
* **Reglas de negocio del modulo (`Alquiler de laboratorios.mdj`):**
  * Roles `Estudiante`, `Profesor` y `PersonalEncargado` con verificacion de correo institucional (`@epn.edu.ec`).
  * Separacion entre **Area de Estudio** (solicitud directa) y **Laboratorio** (aval docente obligatorio para estudiantes en `avales.html` y solicitud opcional de software especializado con 7 dias de antelacion).
  * Control de aforo estricto, prevencion de cruces horarios, bloqueos y duplicados, panel de gestion (`gestion.html`) y reportes exportables en CSV (`reportes.html`).

---

## Estructura Interna de `02 Codigo/`

```text
02 Codigo/
├── config/
│   ├── settings.py        - Configuracion Django (SQLite local por defecto y soporte SQL Server)
│   ├── urls.py            - Enrutador principal
│   └── wsgi.py            - Punto de entrada WSGI
├── reservas/
│   ├── management/commands/
│   │   └── seed_fis.py    - Carga inicial reproducible de usuarios, espacios, equipos y reservas
│   ├── migrations/
│   │   └── 0001_initial.py - Migracion inicial del esquema
│   ├── static/reservas/
│   │   ├── css/epn_fis.css - Hoja de estilos principal
│   │   ├── img/            - Logos oficiales EPN/FIS y fotografias del edificio y pisos (14 archivos)
│   │   └── js/app.js       - Interacciones de tema, accesibilidad, barra lateral y busqueda
│   ├── templates/reservas/ - 12 plantillas HTML (base, inicio, edificio, planificador, catalogo, espacio_detalle, mis_reservas, avales, gestion, reportes, acceso, registro)
│   ├── admin.py           - Registro en el administrador de Django
│   ├── auth_utils.py      - Autenticacion y control de permisos por rol
│   ├── context_processors.py - Contexto global de sesion y contadores
│   ├── models.py          - Modelos de datos del modulo
│   ├── services.py        - Reglas de negocio, validaciones de agenda, aforo y estados
│   ├── tests.py           - Pruebas automatizadas del modulo (9 pruebas)
│   ├── urls.py            - Rutas de la aplicacion reservas
│   └── views.py           - Vistas web, API de disponibilidad y exportacion CSV
└── manage.py              - Utilidad CLI de Django
```

---

## Como Correr la Pagina Web en Local (Paso a Paso)

### Requisitos previos
* **Python 3.10 o superior** (en Windows, asegurarse de haber marcado *Add Python to PATH* al instalarlo).
* **Git** (o descargar el repositorio en ZIP y descomprimirlo).

### Primera ejecucion (instalacion completa)

Abrir **PowerShell** (Windows) o una terminal en la **carpeta raiz del repositorio** y ejecutar en orden:

```powershell
# 1. Crear el entorno virtual
python -m venv .venv

# 2. Activar el entorno virtual
# En Windows PowerShell:
.venv\Scripts\Activate.ps1
# (En Windows CMD usar: .venv\Scripts\activate.bat)
# (En Linux/macOS usar: source .venv/bin/activate)

# 3. Instalar Django y dependencias
pip install -r requirements.txt

# 4. Entrar a la carpeta del codigo Django
cd "02 Codigo"

# 5. Crear la base de datos local y cargar los datos de prueba
python manage.py migrate
python manage.py seed_fis

# 6. Iniciar el servidor web local
python manage.py runserver
```

Cuando aparezca `Starting development server at http://127.0.0.1:8000/`, abrir en el navegador:

http://127.0.0.1:8000/

Para detener el servidor en cualquier momento, presionar **`Ctrl + C`** en la terminal.

### Siguientes veces que quieras abrir la pagina

No hace falta repetir `pip install`, `migrate` ni `seed_fis`. Solo abre PowerShell en la raiz del repositorio y ejecuta:

```powershell
.venv\Scripts\Activate.ps1
cd "02 Codigo"
python manage.py runserver
```

---

## Cuentas de Demostracion Precargadas (`seed_fis`)

Todas las cuentas de prueba usan la contrasena **`Fis2026*`**:

| Perfil | Correo institucional | Contrasena |
| :--- | :--- | :--- |
| Estudiante | `ricardo.cisneros@epn.edu.ec` | `Fis2026*` |
| Profesor | `marcos.cordova@epn.edu.ec` | `Fis2026*` |
| Personal Encargado (Piso 3) | `encargado.fis@epn.edu.ec` | `Fis2026*` |

---

## Solucion Rapida a Problemas Comunes en Local

* **PowerShell bloquea `.venv\Scripts\Activate.ps1` ("la ejecucion de scripts esta deshabilitada"):**
  Ejecutar una sola vez:
  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
  ```
  O correr Django directamente sin activar el entorno:
  ```powershell
  ..\.venv\Scripts\python.exe manage.py runserver
  ```
* **Error "`python` no se reconoce como comando":**
  Reemplazar `python` por `py` en los comandos (por ejemplo `py -m venv .venv` y `py manage.py runserver`).
* **Puerto `8000` ocupado:**
  Levantar en otro puerto y abrir http://127.0.0.1:8001/:
  ```powershell
  python manage.py runserver 8001
  ```
* **Reiniciar la base de datos local desde cero:**
  Detener el servidor (`Ctrl + C`), borrar el archivo `02 Codigo/db.sqlite3` y volver a ejecutar:
  ```powershell
  python manage.py migrate
  python manage.py seed_fis
  ```

---

## Pruebas Automatizadas

```powershell
cd "02 Codigo"
python manage.py test reservas -v 2
```

## Conexion Opcional a Microsoft SQL Server

Por defecto el prototipo usa **SQLite** (`db.sqlite3`, excluido de Git) para levantarse en local sin instalar un motor externo. Para conectarlo a **Microsoft SQL Server**, instalar `mssql-django` y `pyodbc` y definir las variables de entorno:

* `DB_ENGINE=mssql`
* `DB_NAME`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_DRIVER`
