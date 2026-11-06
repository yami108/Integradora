#Creacion de la base de datos en su primra fase.
CREATE DATABASE "IPR_durango";

CREATE SCHEMA IF NOT EXISTS sistema;

CREATE TABLE sistema.personal (
    id_personal int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tipo_personal varchar(30) NOT NULL CONSTRAINT chk_tipo_personal CHECK (tipo_personal IN ('DOCENTE', 'ADMINISTRATIVO', 'SECRETARIA', 'DIRECTIVO')),
    nombre varchar(150) NOT NULL,
    primer_apellido varchar(150) NOT NULL,
    segundo_apellido varchar(150) NULL,
    curp varchar(18) NOT NULL UNIQUE CONSTRAINT chk_curp_personal CHECK (length(curp) = 18),
    rfc varchar(13) NOT NULL UNIQUE,
    estatus boolean NOT NULL DEFAULT true,
    curriculum_url varchar(255) NULL,
    acta_nacimiento_url varchar(255) NULL,
    ine_url varchar(255) NULL,
    titulo_url varchar(255) NULL,
    cedula_profesional_url varchar(255) NULL,
    comprobante_domicilio_url varchar(255) NULL
);

CREATE TABLE sistema.usuarios (
    id_usuario int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_personal int NOT NULL UNIQUE REFERENCES sistema.personal(id_personal) ON DELETE RESTRICT,
    username varchar(50) NOT NULL UNIQUE,
    password_hash varchar(255) NOT NULL,
    rol varchar(30) NOT NULL CONSTRAINT chk_rol CHECK (rol IN ('ADMINISTRADOR', 'SECRETARIA')),
    estatus boolean NOT NULL DEFAULT true
);

CREATE TABLE sistema.solicitudes_acceso (
    id_solicitud int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usuario int NOT NULL REFERENCES sistema.usuarios(id_usuario) ON DELETE RESTRICT,
    fecha_solicitud timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
    motivo varchar(255) NOT NULL,
    estatus varchar(20) NOT NULL DEFAULT 'PENDIENTE' CONSTRAINT chk_estatus_solicitud CHECK (estatus IN ('PENDIENTE', 'APROBADA', 'RECHAZADA')),
    fecha_inicio_autorizada timestamp NULL,
    fecha_fin_autorizada timestamp NULL,
    id_admin_autoriza int NULL REFERENCES sistema.usuarios(id_usuario) ON DELETE RESTRICT
);

CREATE SCHEMA IF NOT EXISTS academico;

CREATE TABLE academico.grupos (
    id_grupo int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clave_institucion varchar(50) NULL,
    clave_carrera varchar(50) NULL,
    cct varchar(20) NULL,
    nivel_educativo varchar(50) NULL,
    numero_acuerdo_rvoe varchar(100) NULL,
    fecha_acuerdo_rvoe date NULL,
    modalidad_educativa varchar(30) NOT NULL CONSTRAINT chk_modalidad CHECK (modalidad_educativa IN ('SEMESTRAL', 'CUATRIMESTRAL')),
    grado_grupo varchar(20) NOT NULL,
    turno varchar(20) NOT NULL CONSTRAINT chk_turno CHECK (turno IN ('MATUTINO', 'VESPERTINO', 'SABATINO')),
    año_escolar varchar(20) NULL,
    ciclo_escolar varchar(30) NULL
);

CREATE TABLE academico.alumnos (
    id_alumno int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_grupo int NOT NULL REFERENCES academico.grupos(id_grupo) ON DELETE RESTRICT,
    matricula varchar(30) NOT NULL UNIQUE,
    estatus varchar(20) NOT NULL DEFAULT 'ACTIVO' CONSTRAINT chk_estatus_alumno CHECK (estatus IN ('ACTIVO', 'BAJA', 'EGRESADO')),
    nombre varchar(150) NOT NULL,
    primer_apellido varchar(150) NOT NULL,
    segundo_apellido varchar(150) NULL,
    genero varchar(20) NULL CONSTRAINT chk_genero CHECK (genero IN ('MASCULINO', 'FEMENINO', 'OTRO')),
    curp varchar(18) NULL CONSTRAINT chk_curp_alumno CHECK (curp IS NULL OR length(curp) = 18),
    fecha_nacimiento date NULL,
    pais_nacimiento varchar(100) NULL DEFAULT 'MÉXICO',
    entidad_nacimiento varchar(100) NULL,
    pais_procedencia varchar(100) NULL DEFAULT 'MÉXICO',
    necesidad_educativa_especial boolean NOT NULL DEFAULT false,
    presenta_antecedente_academico boolean NOT NULL DEFAULT true
);

CREATE TABLE academico.asignaciones_clase (
    id_asignacion int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_grupo int NOT NULL REFERENCES academico.grupos(id_grupo) ON DELETE CASCADE,
    nombre_materia varchar(150) NOT NULL,
    id_docente int NOT NULL REFERENCES sistema.personal(id_personal) ON DELETE RESTRICT
);

CREATE SCHEMA IF NOT EXISTS finanzas;

CREATE TABLE finanzas.catalogo_pagos (
    id_concepto int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clave_concepto varchar(10) NOT NULL UNIQUE,
    nombre_concepto varchar(100) NOT NULL,
    monto_base decimal(10,2) NOT NULL DEFAULT 0.00
);

CREATE TABLE finanzas.pagos_alumnos (
    id_pago int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    folio int GENERATED ALWAYS AS IDENTITY UNIQUE,
    id_alumno int NOT NULL REFERENCES academico.alumnos(id_alumno) ON DELETE RESTRICT,
    id_concepto int NOT NULL REFERENCES finanzas.catalogo_pagos(id_concepto) ON DELETE RESTRICT,
    mes_pagado int NULL CONSTRAINT chk_mes CHECK (mes_pagado BETWEEN 1 AND 12),
    ano_pagado int NULL CONSTRAINT chk_ano CHECK (ano_pagado >= 2020),
    monto_base decimal(10,2) NOT NULL,
    monto_recargo decimal(10,2) NOT NULL DEFAULT 0.00,
    monto_total decimal(10,2) NOT NULL,
    fecha_pago timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estatus_pago varchar(20) NOT NULL DEFAULT 'PAGADO' CONSTRAINT chk_estatus_pago CHECK (estatus_pago IN ('PAGADO', 'CANCELADO')),
    motivo_cancelacion varchar(255) NULL,
    id_usuario_cancela int NULL REFERENCES sistema.usuarios(id_usuario) ON DELETE RESTRICT,
    id_usuario_recibe int NOT NULL REFERENCES sistema.usuarios(id_usuario) ON DELETE RESTRICT,
    observaciones varchar(255) NULL
);

INSERT INTO finanzas.catalogo_pagos (clave_concepto, nombre_concepto, monto_base) VALUES
('I',        'Inscripción', 0.00),
('M',        'Mensualidad', 0.00),
('ES',       'Examen Semestral', 0.00),
('EP',       'Examen Profesional', 0.00),
('EX',       'Examen Extraordinario', 0.00),
('PT',       'Papelería Final', 0.00),
('SS',       'Servicio Social', 0.00),
('PP',       'Prácticas Profesionales', 0.00),
('C',        'Constancias', 0.00),
('TE',       'Título Electrónico', 0.00),
('CR',       'Credenciales', 0.00),
('UNIFORME', 'Uniforme Escolar', 0.00);

#Modificamos los tres esquemaas que teniamos para juntarlos en uno nuevo llamado ipr. (04/11/2026)

ALTER SCHEMA academico RENAME TO ipr;


ALTER TABLE sistema.personal SET SCHEMA ipr;
ALTER TABLE sistema.usuarios SET SCHEMA ipr;
ALTER TABLE sistema.solicitudes_acceso SET SCHEMA ipr;


ALTER TABLE finanzas.catalogo_pagos SET SCHEMA ipr;
ALTER TABLE finanzas.pagos_alumnos SET SCHEMA ipr;


DROP SCHEMA IF EXISTS sistema;
DROP SCHEMA IF EXISTS finanzas;




#Creamos una nueva tabla catalogo de materias y conectamos la llave primaria a la tabla asignaciones_materias haciendola llave foranea dentro. (05/11/2026)
CREATE TABLE IF NOT EXISTS ipr.materias (
    id_materia SERIAL PRIMARY KEY,
    nombre_materia VARCHAR(100) NOT NULL unique
);

ALTER TABLE ipr.asignaciones_clase 
    DROP COLUMN IF EXISTS nombre_materia,
    ADD COLUMN id_materia INT NOT NULL;

ALTER TABLE ipr.asignaciones_clase
    ADD CONSTRAINT fk_asignaciones_materias
    FOREIGN KEY (id_materia) 
    REFERENCES ipr.materias(id_materia)
    ON DELETE RESTRICT
    ON UPDATE CASCADE;