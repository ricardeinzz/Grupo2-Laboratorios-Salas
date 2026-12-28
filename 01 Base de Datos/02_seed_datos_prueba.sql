USE [DB_Laboratorios_Salas];
GO

INSERT INTO dbo.Usuario (nombre, correo, passwordHash, salt, rol, estadoCuenta)
VALUES
    (N'Ricardo Cisneros',  N'ricardo.cisneros@epn.edu.ec',  REPLICATE('a', 64), REPLICATE('1', 32), N'Estudiante',        N'Activa'),
    (N'Jair Paez',         N'jair.paez@epn.edu.ec',         REPLICATE('b', 64), REPLICATE('2', 32), N'Estudiante',        N'Activa'),
    (N'Ing. Marcos Cordova', N'marcos.cordova@epn.edu.ec',  REPLICATE('c', 64), REPLICATE('3', 32), N'Profesor',          N'Activa'),
    (N'Ing. Ana Morales',  N'ana.morales@epn.edu.ec',       REPLICATE('d', 64), REPLICATE('4', 32), N'Profesor',          N'Activa'),
    (N'Carlos Paredes',    N'carlos.paredes@epn.edu.ec',    REPLICATE('e', 64), REPLICATE('5', 32), N'PersonalEncargado', N'Activa'),
    (N'Lucia Herrera',     N'lucia.herrera@epn.edu.ec',     REPLICATE('f', 64), REPLICATE('6', 32), N'PersonalEncargado', N'Activa');
GO

INSERT INTO dbo.Espacio (codigo, nombre, tipo, ubicacion, aforoMaximo, horarioApertura, horarioCierre, estado)
VALUES
    (N'LAB-FIS-01',  N'Laboratorio de Redes y Sistemas',      N'Laboratorio', N'Edificio FIS, Piso 2', 30, '08:00:00', '17:00:00', N'Activo'),
    (N'LAB-FIS-02',  N'Laboratorio de Ingenieria de Software', N'Laboratorio', N'Edificio FIS, Piso 3', 28, '08:00:00', '17:00:00', N'Activo'),
    (N'LAB-FIS-03',  N'Laboratorio de Computacion Grafica',   N'Laboratorio', N'Edificio FIS, Piso 3', 24, '08:00:00', '17:00:00', N'Mantenimiento'),
    (N'AREA-FIS-01', N'Sala de Estudio Grupal Norte',         N'AreaEstudio', N'Edificio FIS, Piso 1', 10, '08:00:00', '17:00:00', N'Activo'),
    (N'AREA-FIS-02', N'Sala de Estudio Silenciosa Sur',       N'AreaEstudio', N'Edificio FIS, Piso 1',  8, '08:00:00', '17:00:00', N'Activo');
GO

INSERT INTO dbo.Equipamiento (idEspacio, nombre, cantidad, estado)
VALUES
    (1, N'Estaciones de computo Dell OptiPlex', 30, N'Disponible'),
    (1, N'Proyector Epson HDMI',                 1, N'Disponible'),
    (1, N'Switch gestionable Cisco',             2, N'Disponible'),
    (2, N'Estaciones de computo Lenovo ThinkCentre', 28, N'Disponible'),
    (2, N'Proyector Full HD',                    1, N'Disponible'),
    (2, N'Pizarra acrilica de gran formato',     1, N'Disponible'),
    (3, N'Estaciones de trabajo con GPU',       24, N'Mantenimiento'),
    (3, N'Proyector laser',                      1, N'Disponible'),
    (4, N'Mesas modulares de estudio',           3, N'Disponible'),
    (4, N'Pizarra acrilica movil',               1, N'Disponible'),
    (5, N'Mesas individuales de lectura',        8, N'Disponible'),
    (5, N'Puntos de energia y red',              8, N'Disponible');
GO

INSERT INTO dbo.Bloqueo (idEspacio, fecha, horaInicio, horaFin, motivo)
VALUES
    (1, '2027-01-12', '10:00:00', '12:00:00', N'Mantenimiento preventivo de red y actualizacion de equipos');
GO

INSERT INTO dbo.Reserva (
    idEspacio, idUsuario, idProfesorAval, fecha, horaInicio, horaFin,
    asistentes, motivo, requiereSoftware, softwareRequerido, estado, observacionEncargado
)
VALUES
    (4, 1, NULL, '2027-01-12', '08:00:00', '10:00:00', 6, N'Revision grupal de requisitos SRS', 0, NULL, N'Pendiente', NULL),
    (5, 2, NULL, '2027-01-12', '14:00:00', '16:00:00', 4, N'Preparacion de exposicion tecnica', 0, NULL, N'Aprobada', N'Espacio confirmado en horario regular'),
    (2, 1, 3,    '2027-01-14', '09:00:00', '11:00:00', 20, N'Practica guiada de pruebas automatizadas', 0, NULL, N'PendienteAvalProfesor', NULL),
    (2, 2, 4,    '2027-01-19', '14:00:00', '16:00:00', 18, N'Taller de modelado UML y SQL Server', 1, N'StarUML 8 y SQL Server Management Studio', N'Aprobada', N'Aval docente verificado y software listo'),
    (1, 3, NULL, '2027-01-15', '10:00:00', '12:00:00', 25, N'Evaluacion practica del paralelo GR1CC', 1, N'Django 5 y Python 3.12', N'Pendiente', NULL),
    (4, 1, NULL, '2027-01-08', '10:00:00', '12:00:00', 5, N'Reunion de avance semanal Grupo 2', 0, NULL, N'Finalizada', N'Entregada en orden'),
    (2, 2, 3,    '2027-01-09', '15:00:00', '17:00:00', 15, N'Sesion de depuracion de prototipo', 0, NULL, N'Cancelada', N'Cancelada por el solicitante con antelacion');
GO
