-- ============================================================================
-- ARCHIVO: 02_dml.sql
-- PROYECTO: Sistema de Control Escolar y Finanzas - IPR Durango (Equipo 06)
-- DESCRIPCIÓN: Datos de prueba realistas y anónimos (>= 10 registros por tabla
--              principal), incluyendo casos límite (alumnos sin pagos, pagos
--              cancelados, personal inactivo, solicitudes pendientes/aprobadas).
-- ============================================================================

-- 1. PERSONAL (12 registros: 1 Directivo, 2 Secretarias, 8 Docentes, 1 Administrativo inactivo)
INSERT INTO ipr.personal (tipo_personal, nombre, primer_apellido, segundo_apellido, curp, rfc, estatus) VALUES
('DIRECTIVO',      'Roberto',   'Salazar',   'Mendoza',   'SAMR800512HDGLR011', 'SAMR800512AB1', TRUE),
('SECRETARIA',     'Laura',     'Vargas',    'Castro',    'VACL920820MDGSR022', 'VACL920820CD2', TRUE),
('SECRETARIA',     'Sofía',     'Delgado',   'Ríos',      'DERS950314MDGLR033', 'DERS950314EF3', TRUE),
('DOCENTE',        'Fernando',  'Ortega',    'Silva',     'OESF781102HDGTR044', 'OESF781102GH4', TRUE),
('DOCENTE',        'Gabriela',  'Núñez',     'Paredes',   'NUPG840719MDGNR055', 'NUPG840719IJ5', TRUE),
('DOCENTE',        'Héctor',    'Castañeda', 'Luna',      'CALH750228HDGSR066', 'CALH750228KL6', TRUE),
('DOCENTE',        'Patricia',  'Montoya',   'Herrera',   'MOHP880905MDGTR077', 'MOHP880905MN7', TRUE),
('DOCENTE',        'Alejandro', 'Reyes',     'Cervantes', 'RECA820417HDGYR088', 'RECA820417OP8', TRUE),
('DOCENTE',        'Mónica',    'Serrano',   'Vega',      'SEVM901211MDGRR099', 'SEVM901211QR9', TRUE),
('DOCENTE',        'Ricardo',   'Pacheco',   'Guzmán',    'PAGR790630HDGCR100', 'PAGR790630ST0', TRUE),
('DOCENTE',        'Valeria',   'Soto',      'Navarro',   'SONV910125MDGTR111', 'SONV910125UV1', TRUE),
('ADMINISTRATIVO', 'Ernesto',   'Ibarra',    'Fuentes',   'IAFE861009HDGBR122', 'IAFE861009WX2', FALSE); -- Caso límite: personal inactivo

-- 2. USUARIOS (3 cuentas: 1 Administrador + 2 Secretarias con hashes bcrypt simulados)
INSERT INTO ipr.usuarios (id_personal, username, password_hash, rol, estatus) VALUES
(1, 'rsalazar', '$2b$12$KIX9x8Q7Z1w2E3r4T5y6U7i8O9p0A1s2D3f4G5h6J7k8L9z0X1c2V', 'ADMINISTRADOR', TRUE),
(2, 'lvargas',  '$2b$12$MNB8v7C6X5z4L3k2J1h0G9f8D7s6A5p4O3i2U1y0T9r8E7w6Q5m4N', 'SECRETARIA',    TRUE),
(3, 'sdelgado', '$2b$12$QWE1r2T3y4U5i6O7p8A9s0D1f2G3h4J5k6L7z8X9c0V1b2N3m4Q5w', 'SECRETARIA',    TRUE);

-- 3. SOLICITUDES DE ACCESO (Control de horario fuera de 8:00 a 14:00)
INSERT INTO ipr.solicitudes_acceso (id_usuario, fecha_solicitud, motivo, estatus, fecha_inicio_autorizada, fecha_fin_autorizada, id_admin_autoriza) VALUES
(2, '2026-10-15 13:45:00', 'Cierre de inscripciones de nuevo ingreso',           'APROBADA',  '2026-10-15 14:00:00', '2026-10-15 18:00:00', 1),
(3, '2026-10-20 13:50:00', 'Captura de recibos rezagados del turno vespertino',  'APROBADA',  '2026-10-20 14:00:00', '2026-10-20 17:00:00', 1),
(2, '2026-11-05 14:05:00', 'Revisión de corte mensual con contabilidad externa', 'RECHAZADA', NULL,                  NULL,                  1),
(3, '2026-11-11 13:55:00', 'Emisión de constancias urgentes para servicio social', 'PENDIENTE', NULL,                  NULL,                  NULL);

-- 4. GRUPOS (10 grupos académicos)
INSERT INTO ipr.grupos (clave_institucion, clave_carrera, cct, nivel_educativo, numero_acuerdo_rvoe, fecha_acuerdo_rvoe, modalidad_educativa, grado_grupo, turno, año_escolar, ciclo_escolar) VALUES
('10PSU0045X', 'RAD-01', '10PSU0045X', 'TÉCNICO SUPERIOR', 'RVOE-DGO-012/2021', '2021-08-15', 'SEMESTRAL',     '1° A', 'MATUTINO',   '2026', '2026-2'),
('10PSU0045X', 'RAD-01', '10PSU0045X', 'TÉCNICO SUPERIOR', 'RVOE-DGO-012/2021', '2021-08-15', 'SEMESTRAL',     '1° B', 'VESPERTINO', '2026', '2026-2'),
('10PSU0045X', 'RAD-01', '10PSU0045X', 'TÉCNICO SUPERIOR', 'RVOE-DGO-012/2021', '2021-08-15', 'SEMESTRAL',     '2° A', 'MATUTINO',   '2026', '2026-2'),
('10PSU0045X', 'RAD-01', '10PSU0045X', 'TÉCNICO SUPERIOR', 'RVOE-DGO-012/2021', '2021-08-15', 'SEMESTRAL',     '2° B', 'SABATINO',   '2026', '2026-2'),
('10PSU0045X', 'RAD-01', '10PSU0045X', 'TÉCNICO SUPERIOR', 'RVOE-DGO-012/2021', '2021-08-15', 'SEMESTRAL',     '3° A', 'MATUTINO',   '2026', '2026-2'),
('10PSU0045X', 'RAD-01', '10PSU0045X', 'TÉCNICO SUPERIOR', 'RVOE-DGO-012/2021', '2021-08-15', 'SEMESTRAL',     '3° B', 'VESPERTINO', '2026', '2026-2'),
('10PSU0045X', 'IMG-02', '10PSU0045X', 'LICENCIATURA',     'RVOE-DGO-034/2023', '2023-03-10', 'CUATRIMESTRAL', '1° A', 'MATUTINO',   '2026', '2026-3'),
('10PSU0045X', 'IMG-02', '10PSU0045X', 'LICENCIATURA',     'RVOE-DGO-034/2023', '2023-03-10', 'CUATRIMESTRAL', '2° A', 'MATUTINO',   '2026', '2026-3'),
('10PSU0045X', 'IMG-02', '10PSU0045X', 'LICENCIATURA',     'RVOE-DGO-034/2023', '2023-03-10', 'CUATRIMESTRAL', '3° A', 'SABATINO',   '2026', '2026-3'),
('10PSU0045X', 'IMG-02', '10PSU0045X', 'LICENCIATURA',     'RVOE-DGO-034/2023', '2023-03-10', 'CUATRIMESTRAL', '4° A', 'SABATINO',   '2026', '2026-3');

-- 5. MATERIAS (10 materias de Radiología e Imagenología)
INSERT INTO ipr.materias (nombre_materia) VALUES
('Anatomía Radiológica I'),
('Física de las Radiaciones'),
('Protección Radiológica y Bioseguridad'),
('Técnicas Radiográficas Convencionales'),
('Tomografía Computarizada'),
('Resonancia Magnética'),
('Ultrasonografía Diagnóstica'),
('Patología Básica para Imagenología'),
('Ética Médica y Atención al Paciente'),
('Prácticas Clínicas Hospitalarias');

-- 6. ASIGNACIONES DE CLASE (10 asignaciones grupo-materia-docente)
INSERT INTO ipr.asignaciones_clase (id_grupo, id_materia, id_docente) VALUES
(1, 1, 4),
(1, 2, 5),
(1, 3, 6),
(2, 1, 4),
(3, 4, 7),
(3, 8, 8),
(5, 5, 9),
(5, 6, 10),
(7, 7, 11),
(8, 9, 6);

-- 7. ALUMNOS (12 alumnos anónimos; los últimos 2 son casos límite sin pagos registrados aún)
INSERT INTO ipr.alumnos (id_grupo, matricula, estatus, nombre, primer_apellido, segundo_apellido, genero, curp, fecha_nacimiento, entidad_nacimiento, necesidad_educativa_especial, presenta_antecedente_academico) VALUES
(1, '2026RAD001', 'ACTIVO',   'Carlos',    'Méndez',    'Ruiz',      'MASCULINO', 'MERC040215HDGDN011', '2004-02-15', 'DURANGO',   FALSE, TRUE),
(1, '2026RAD002', 'ACTIVO',   'Andrea',    'Jiménez',   'Solís',     'FEMENINO',  'JISA050622MDGML022', '2005-06-22', 'DURANGO',   FALSE, TRUE),
(1, '2026RAD003', 'ACTIVO',   'Luis',      'Morales',   'Pineda',    'MASCULINO', 'MOPL031108HDGRN033', '2003-11-08', 'ZACATECAS', FALSE, TRUE),
(2, '2026RAD004', 'ACTIVO',   'Fernanda',  'Cruz',      'Aguilar',   'FEMENINO',  'CUAF040912MDGGL044', '2004-09-12', 'DURANGO',   TRUE,  TRUE),
(3, '2025RAD015', 'ACTIVO',   'Diego',     'Herrera',   'Campos',    'MASCULINO', 'HECD020430HDGMR055', '2002-04-30', 'DURANGO',   FALSE, TRUE),
(3, '2025RAD016', 'ACTIVO',   'Mariana',   'Torres',    'Espinoza',  'FEMENINO',  'TOEM030719MDGRR066', '2003-07-19', 'COAHUILA',  FALSE, TRUE),
(5, '2024RAD022', 'ACTIVO',   'Jorge',     'Ramírez',   'Peña',      'MASCULINO', 'RAPJ011203HDGMR077', '2001-12-03', 'DURANGO',   FALSE, TRUE),
(5, '2024RAD023', 'BAJA',     'Paola',     'Gómez',     'Téllez',    'FEMENINO',  'GOTP020814MDGML088', '2002-08-14', 'DURANGO',   FALSE, TRUE), -- Caso límite: baja
(7, '2026IMG001', 'ACTIVO',   'Daniel',    'Flores',    'Medina',    'MASCULINO', 'FLMD040127HDGLR099', '2004-01-27', 'SINALOA',   FALSE, TRUE),
(8, '2025IMG009', 'ACTIVO',   'Camila',    'Rojas',     'Vázquez',   'FEMENINO',  'ROVC030509MDGJL100', '2003-05-09', 'DURANGO',   FALSE, TRUE),
(2, '2026RAD005', 'ACTIVO',   'Sebastián', 'Alvarado',  'Chávez',    'MASCULINO', 'AACS050318HDGLR111', '2005-03-18', 'DURANGO',   FALSE, TRUE), -- Caso límite: sin pagos aún
(4, '2025RAD019', 'EGRESADO', 'Natalia',   'Contreras', 'Sánchez',   'FEMENINO',  'COSN011021MDGNN122', '2001-10-21', 'DURANGO',   FALSE, TRUE); -- Caso límite: egresada sin pagos en ciclo

-- 8. CATÁLOGO DE PAGOS (12 conceptos institucionales)
INSERT INTO ipr.catalogo_pagos (clave_concepto, nombre_concepto, monto_base) VALUES
('I',        'Inscripción',             1500.00),
('M',        'Mensualidad',             1200.00),
('ES',       'Examen Semestral',         350.00),
('EP',       'Examen Profesional',      2800.00),
('EX',       'Examen Extraordinario',    450.00),
('PT',       'Papelería Final',          600.00),
('SS',       'Servicio Social',          500.00),
('PP',       'Prácticas Profesionales',  500.00),
('C',        'Constancias',              150.00),
('TE',       'Título Electrónico',      3200.00),
('CR',       'Credenciales',             120.00),
('UNIFORME', 'Uniforme Escolar',         750.00);

-- 9. PAGOS DE ALUMNOS (14 transacciones: incluye pagos puntuales, con recargo de $250 después del día 5 y cancelados)
INSERT INTO ipr.pagos_alumnos (id_alumno, id_concepto, mes_pagado, ano_pagado, monto_base, monto_recargo, monto_total, fecha_pago, estatus_pago, motivo_cancelacion, id_usuario_cancela, id_usuario_recibe, observaciones) VALUES
(1,  1,  NULL, 2026, 1500.00,   0.00, 1500.00, '2026-08-18 09:15:00', 'PAGADO',    NULL,                              NULL, 2, 'Inscripción nuevo ingreso'),
(1,  11, NULL, 2026,  120.00,   0.00,  120.00, '2026-08-18 09:16:00', 'PAGADO',    NULL,                              NULL, 2, 'Credencial inicial'),
(1,  2,  9,    2026, 1200.00,   0.00, 1200.00, '2026-09-03 10:20:00', 'PAGADO',    NULL,                              NULL, 2, 'Mensualidad septiembre puntual'),
(1,  2,  10,   2026, 1200.00, 250.00, 1450.00, '2026-10-09 11:05:00', 'PAGADO',    NULL,                              NULL, 3, 'Pago posterior al día 5 con recargo'),
(2,  1,  NULL, 2026, 1500.00,   0.00, 1500.00, '2026-08-19 10:00:00', 'PAGADO',    NULL,                              NULL, 2, 'Inscripción nuevo ingreso'),
(2,  12, NULL, 2026,  750.00,   0.00,  750.00, '2026-08-22 12:30:00', 'PAGADO',    NULL,                              NULL, 3, 'Uniforme clínico completo'),
(2,  2,  10,   2026, 1200.00,   0.00, 1200.00, '2026-10-04 09:40:00', 'PAGADO',    NULL,                              NULL, 2, 'Mensualidad octubre puntual'),
(3,  2,  10,   2026, 1200.00, 250.00, 1450.00, '2026-10-12 13:10:00', 'PAGADO',    NULL,                              NULL, 3, 'Recargo automático aplicado'),
(4,  9,  NULL, 2026,  150.00,   0.00,  150.00, '2026-10-15 11:45:00', 'CANCELADO', 'Error de captura en matrícula',   1,    2, 'Se reexpidió con folio correcto'),
(5,  2,  10,   2026, 1200.00,   0.00, 1200.00, '2026-10-02 08:50:00', 'PAGADO',    NULL,                              NULL, 2, 'Mensualidad octubre'),
(6,  2,  10,   2026, 1200.00, 250.00, 1450.00, '2026-10-18 12:15:00', 'PAGADO',    NULL,                              NULL, 3, 'Mensualidad con mora'),
(7,  7,  NULL, 2026,  500.00,   0.00,  500.00, '2026-11-02 10:30:00', 'PAGADO',    NULL,                              NULL, 2, 'Trámite de Servicio Social'),
(9,  1,  NULL, 2026, 1500.00,   0.00, 1500.00, '2026-11-03 09:25:00', 'PAGADO',    NULL,                              NULL, 3, 'Inscripción Licenciatura'),
(10, 5,  NULL, 2026,  450.00,   0.00,  450.00, '2026-11-06 11:50:00', 'CANCELADO', 'Alumno solicitó baja temporal',   1,    3, 'Devolución autorizada por dirección');
