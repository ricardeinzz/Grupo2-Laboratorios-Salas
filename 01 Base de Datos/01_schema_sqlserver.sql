IF DB_ID(N'DB_Laboratorios_Salas') IS NULL
BEGIN
    CREATE DATABASE [DB_Laboratorios_Salas];
END
GO

USE [DB_Laboratorios_Salas];
GO

IF OBJECT_ID(N'dbo.Reserva', N'U') IS NOT NULL DROP TABLE dbo.Reserva;
IF OBJECT_ID(N'dbo.Bloqueo', N'U') IS NOT NULL DROP TABLE dbo.Bloqueo;
IF OBJECT_ID(N'dbo.Equipamiento', N'U') IS NOT NULL DROP TABLE dbo.Equipamiento;
IF OBJECT_ID(N'dbo.Sesion', N'U') IS NOT NULL DROP TABLE dbo.Sesion;
IF OBJECT_ID(N'dbo.Espacio', N'U') IS NOT NULL DROP TABLE dbo.Espacio;
IF OBJECT_ID(N'dbo.Usuario', N'U') IS NOT NULL DROP TABLE dbo.Usuario;
GO

CREATE TABLE dbo.Usuario (
    idUsuario      INT            IDENTITY(1,1) NOT NULL,
    nombre         NVARCHAR(120)  NOT NULL,
    correo         NVARCHAR(160)  NOT NULL,
    passwordHash   CHAR(64)       NOT NULL,
    salt           CHAR(32)       NOT NULL,
    rol            NVARCHAR(25)   NOT NULL,
    estadoCuenta   NVARCHAR(20)   NOT NULL CONSTRAINT DF_Usuario_EstadoCuenta DEFAULT (N'Activa'),
    creadoEn       DATETIME2(0)   NOT NULL CONSTRAINT DF_Usuario_CreadoEn DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_Usuario PRIMARY KEY CLUSTERED (idUsuario),
    CONSTRAINT UQ_Usuario_Correo UNIQUE (correo),
    CONSTRAINT CK_Usuario_Rol CHECK (rol IN (N'Estudiante', N'Profesor', N'PersonalEncargado')),
    CONSTRAINT CK_Usuario_EstadoCuenta CHECK (estadoCuenta IN (N'Activa', N'Suspendida'))
);
GO

CREATE TABLE dbo.Sesion (
    tokenSesion    NVARCHAR(128)  NOT NULL,
    idUsuario      INT            NOT NULL,
    expiraEn       DATETIME2(0)   NOT NULL,
    creadoEn       DATETIME2(0)   NOT NULL CONSTRAINT DF_Sesion_CreadoEn DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_Sesion PRIMARY KEY CLUSTERED (tokenSesion),
    CONSTRAINT FK_Sesion_Usuario FOREIGN KEY (idUsuario)
        REFERENCES dbo.Usuario (idUsuario)
        ON DELETE CASCADE
        ON UPDATE NO ACTION
);
GO

CREATE TABLE dbo.Espacio (
    idEspacio        INT            IDENTITY(1,1) NOT NULL,
    codigo           NVARCHAR(30)   NOT NULL,
    nombre           NVARCHAR(120)  NOT NULL,
    tipo             NVARCHAR(20)   NOT NULL,
    ubicacion        NVARCHAR(160)  NOT NULL,
    aforoMaximo      INT            NOT NULL,
    horarioApertura  TIME(0)        NOT NULL CONSTRAINT DF_Espacio_Apertura DEFAULT ('08:00:00'),
    horarioCierre    TIME(0)        NOT NULL CONSTRAINT DF_Espacio_Cierre   DEFAULT ('17:00:00'),
    estado           NVARCHAR(20)   NOT NULL CONSTRAINT DF_Espacio_Estado   DEFAULT (N'Activo'),
    CONSTRAINT PK_Espacio PRIMARY KEY CLUSTERED (idEspacio),
    CONSTRAINT UQ_Espacio_Codigo UNIQUE (codigo),
    CONSTRAINT CK_Espacio_Tipo CHECK (tipo IN (N'Laboratorio', N'AreaEstudio')),
    CONSTRAINT CK_Espacio_Aforo CHECK (aforoMaximo > 0),
    CONSTRAINT CK_Espacio_Horario CHECK (horarioApertura < horarioCierre),
    CONSTRAINT CK_Espacio_Estado CHECK (estado IN (N'Activo', N'Mantenimiento', N'Inactivo'))
);
GO

CREATE TABLE dbo.Equipamiento (
    idEquipamiento   INT            IDENTITY(1,1) NOT NULL,
    idEspacio        INT            NOT NULL,
    nombre           NVARCHAR(120)  NOT NULL,
    cantidad         INT            NOT NULL,
    estado           NVARCHAR(20)   NOT NULL CONSTRAINT DF_Equipamiento_Estado DEFAULT (N'Disponible'),
    CONSTRAINT PK_Equipamiento PRIMARY KEY CLUSTERED (idEquipamiento),
    CONSTRAINT FK_Equipamiento_Espacio FOREIGN KEY (idEspacio)
        REFERENCES dbo.Espacio (idEspacio)
        ON DELETE CASCADE
        ON UPDATE NO ACTION,
    CONSTRAINT CK_Equipamiento_Cantidad CHECK (cantidad >= 1),
    CONSTRAINT CK_Equipamiento_Estado CHECK (estado IN (N'Disponible', N'Danado', N'Mantenimiento'))
);
GO

CREATE TABLE dbo.Bloqueo (
    idBloqueo        INT            IDENTITY(1,1) NOT NULL,
    idEspacio        INT            NOT NULL,
    fecha            DATE           NOT NULL,
    horaInicio       TIME(0)        NOT NULL,
    horaFin          TIME(0)        NOT NULL,
    motivo           NVARCHAR(200)  NOT NULL,
    creadoEn         DATETIME2(0)   NOT NULL CONSTRAINT DF_Bloqueo_CreadoEn DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_Bloqueo PRIMARY KEY CLUSTERED (idBloqueo),
    CONSTRAINT FK_Bloqueo_Espacio FOREIGN KEY (idEspacio)
        REFERENCES dbo.Espacio (idEspacio)
        ON DELETE CASCADE
        ON UPDATE NO ACTION,
    CONSTRAINT CK_Bloqueo_Horario CHECK (horaInicio < horaFin)
);
GO

CREATE TABLE dbo.Reserva (
    idReserva          INT            IDENTITY(1,1) NOT NULL,
    idEspacio          INT            NOT NULL,
    idUsuario          INT            NOT NULL,
    idProfesorAval     INT            NULL,
    fecha              DATE           NOT NULL,
    horaInicio         TIME(0)        NOT NULL,
    horaFin            TIME(0)        NOT NULL,
    asistentes         INT            NOT NULL,
    motivo             NVARCHAR(250)  NOT NULL,
    requiereSoftware   BIT            NOT NULL CONSTRAINT DF_Reserva_RequiereSoftware DEFAULT (0),
    softwareRequerido  NVARCHAR(250)  NULL,
    estado             NVARCHAR(30)   NOT NULL CONSTRAINT DF_Reserva_Estado DEFAULT (N'Pendiente'),
    observacionEncargado NVARCHAR(250) NULL,
    creadoEn           DATETIME2(0)   NOT NULL CONSTRAINT DF_Reserva_CreadoEn      DEFAULT (SYSUTCDATETIME()),
    actualizadoEn      DATETIME2(0)   NOT NULL CONSTRAINT DF_Reserva_ActualizadoEn DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_Reserva PRIMARY KEY CLUSTERED (idReserva),
    CONSTRAINT FK_Reserva_Espacio FOREIGN KEY (idEspacio)
        REFERENCES dbo.Espacio (idEspacio)
        ON DELETE NO ACTION
        ON UPDATE NO ACTION,
    CONSTRAINT FK_Reserva_Usuario FOREIGN KEY (idUsuario)
        REFERENCES dbo.Usuario (idUsuario)
        ON DELETE NO ACTION
        ON UPDATE NO ACTION,
    CONSTRAINT FK_Reserva_ProfesorAval FOREIGN KEY (idProfesorAval)
        REFERENCES dbo.Usuario (idUsuario)
        ON DELETE NO ACTION
        ON UPDATE NO ACTION,
    CONSTRAINT CK_Reserva_Horario CHECK (horaInicio < horaFin),
    CONSTRAINT CK_Reserva_Asistentes CHECK (asistentes > 0),
    CONSTRAINT CK_Reserva_Estado CHECK (
        estado IN (N'PendienteAvalProfesor', N'Pendiente', N'Aprobada', N'Finalizada', N'Cancelada')
    ),
    CONSTRAINT CK_Reserva_Software CHECK (
        (requiereSoftware = 0) OR (requiereSoftware = 1 AND LEN(LTRIM(RTRIM(ISNULL(softwareRequerido, N'')))) > 0)
    )
);
GO

CREATE NONCLUSTERED INDEX IX_Sesion_Usuario
    ON dbo.Sesion (idUsuario);
GO

CREATE NONCLUSTERED INDEX IX_Equipamiento_Espacio
    ON dbo.Equipamiento (idEspacio);
GO

CREATE NONCLUSTERED INDEX IX_Bloqueo_Espacio_Fecha
    ON dbo.Bloqueo (idEspacio, fecha)
    INCLUDE (horaInicio, horaFin);
GO

CREATE NONCLUSTERED INDEX IX_Reserva_Espacio_Fecha_Activa
    ON dbo.Reserva (idEspacio, fecha, horaInicio, horaFin)
    WHERE estado IN (N'PendienteAvalProfesor', N'Pendiente', N'Aprobada');
GO

CREATE NONCLUSTERED INDEX IX_Reserva_Usuario_Fecha_Activa
    ON dbo.Reserva (idUsuario, fecha, horaInicio, horaFin)
    WHERE estado IN (N'PendienteAvalProfesor', N'Pendiente', N'Aprobada');
GO
