# Carpeta de Base de Datos (01 Base de Datos)

Esta carpeta almacena el diseno conceptual, logico y fisico de la base de datos del modulo de **Alquiler de Laboratorios y Salas de Estudio**, junto con los scripts reproducibles para **Microsoft SQL Server**.

## Archivos en esta carpeta

* `01_schema_sqlserver.sql`: Script DDL en T-SQL que crea la base de datos `DB_Laboratorios_Salas`, sus 6 tablas normalizadas hasta Tercera Forma Normal (3FN), claves primarias y foraneas, restricciones `CHECK`/`UNIQUE` e indices no agrupados y filtrados.
* `02_seed_datos_prueba.sql`: Script DML con datos semilla de verificacion (usuarios institucionales `@epn.edu.ec` con los roles `Estudiante`, `Profesor` y `PersonalEncargado`, laboratorios, areas de estudio, equipamiento, bloqueos y reservas representativas).
* `diagramas/mer-laboratorios-salas.png`: Modelo Entidad-Relacion en notacion Chen y Cuadra.
* `diagramas/grafo-relacional-laboratorios-salas.png`: Grafo Relacional en notacion Cuadra con politicas de integridad referencial.

---

## Como replicar la base de datos

### Opcion 1: Microsoft SQL Server (SSMS / Azure Data Studio / sqlcmd)

1. Abrir **SQL Server Management Studio (SSMS)** y conectarse a la instancia local o remota de Microsoft SQL Server.
2. Abrir y ejecutar primero `01_schema_sqlserver.sql` para crear la base de datos `DB_Laboratorios_Salas` y toda su estructura.
3. Abrir y ejecutar `02_seed_datos_prueba.sql` para poblar los registros iniciales de prueba.

Desde consola con `sqlcmd`:

```bash
sqlcmd -S localhost -E -i 01_schema_sqlserver.sql
sqlcmd -S localhost -E -i 02_seed_datos_prueba.sql
```

### Opcion 2: Replicacion automatica desde el prototipo web en Django

Dentro de `02 Codigo/`, Django replica el esquema y los datos iniciales mediante su migracion y el comando `seed_fis`:

```bash
cd "02 Codigo"
python manage.py migrate
python manage.py seed_fis
```

---

## Diccionario de Tablas (Resumen del Esquema Fisico)

### 1. `dbo.Usuario`
Almacena los usuarios verificados mediante correo institucional (`@epn.edu.ec`).
* `idUsuario`: Clave primaria entera autoincremental (`IDENTITY`).
* `nombre`: Nombre completo del usuario.
* `correo`: Correo institucional unico.
* `passwordHash` / `salt`: Credenciales cifradas con sal aleatoria.
* `rol`: Perfil del modulo (`Estudiante`, `Profesor` o `PersonalEncargado`).
* `estadoCuenta`: Control operativo (`Activa` o `Suspendida`).
* `creadoEn`: Marca temporal UTC de creacion.

### 2. `dbo.Sesion`
Controla tokens activos de autenticacion cuando el modulo opera de forma independiente.
* `tokenSesion`: Clave primaria (token aleatorio).
* `idUsuario`: Clave foranea a `dbo.Usuario` (`ON DELETE CASCADE`).
* `expiraEn` / `creadoEn`: Vigencia y creacion en UTC.

### 3. `dbo.Espacio`
Catalogo unificado de ambientes reservables diferenciados por tipo.
* `idEspacio`: Clave primaria entera autoincremental.
* `codigo`: Codigo institucional unico (ejemplo: `LAB-FIS-01`, `AREA-FIS-01`).
* `nombre`: Nombre descriptivo del espacio.
* `tipo`: Clasificacion (`Laboratorio` o `AreaEstudio`).
* `ubicacion`: Edificio y piso dentro de la facultad.
* `aforoMaximo`: Capacidad maxima estricta (`> 0`).
* `horarioApertura` / `horarioCierre`: Franja diaria regular (base `08:00` a `17:00`).
* `estado`: Condicion operativa (`Activo`, `Mantenimiento` o `Inactivo`).

### 4. `dbo.Equipamiento`
Inventario de equipos y mobiliario instalado por espacio.
* `idEquipamiento`: Clave primaria entera autoincremental.
* `idEspacio`: Clave foranea a `dbo.Espacio` (`ON DELETE CASCADE`).
* `nombre`: Descripcion del equipo o recurso.
* `cantidad`: Unidades disponibles (`>= 1`).
* `estado`: Estado operativo (`Disponible`, `Danado` o `Mantenimiento`).

### 5. `dbo.Bloqueo`
Franjas restringidas por mantenimiento preventivo, clases fijas o eventos institucionales.
* `idBloqueo`: Clave primaria entera autoincremental.
* `idEspacio`: Clave foranea a `dbo.Espacio` (`ON DELETE CASCADE`).
* `fecha`, `horaInicio`, `horaFin`: Rango horario bloqueado (`horaInicio < horaFin`).
* `motivo`: Justificacion del bloqueo.
* `creadoEn`: Marca temporal UTC de registro.

### 6. `dbo.Reserva`
Registra las solicitudes y su ciclo de vida completo con auditoria.
* `idReserva`: Clave primaria entera autoincremental.
* `idEspacio`: Clave foranea a `dbo.Espacio` (`ON DELETE NO ACTION` para proteger historial y evitar multiples rutas de cascada en SQL Server).
* `idUsuario`: Clave foranea al solicitante en `dbo.Usuario` (`ON DELETE NO ACTION`).
* `idProfesorAval`: Clave foranea opcional a `dbo.Usuario` para el aval docente obligatorio cuando un `Estudiante` solicita un `Laboratorio`.
* `fecha`, `horaInicio`, `horaFin`: Rango solicitado (`horaInicio < horaFin`).
* `asistentes`: Numero de personas (`> 0`, validado contra `aforoMaximo`).
* `motivo`: Justificacion academica de la actividad.
* `requiereSoftware` / `softwareRequerido`: Indicador y detalle de software especializado (exclusivo de laboratorios, exige 7 dias de antelacion).
* `estado`: Ciclo de estados (`PendienteAvalProfesor`, `Pendiente`, `Aprobada`, `Finalizada`, `Cancelada`).
* `observacionEncargado`: Nota del `PersonalEncargado` al autorizar, finalizar o cancelar.
* `creadoEn` / `actualizadoEn`: Marcas temporales UTC de auditoria.
