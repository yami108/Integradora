-- ============================================================================
-- ARCHIVO: 01_ddl.sql
-- PROYECTO: Sistema de Control Escolar y Finanzas - IPR Durango (Equipo 06)
-- MOTOR: PostgreSQL 15+
-- ESQUEMA: ipr
-- DESCRIPCIÓN: Creación de esquema, tablas, llaves primarias, foráneas,
--              restricciones de integridad y reglas ON DELETE / ON UPDATE.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS ipr;

-- ----------------------------------------------------------------------------
-- 1. TABLA: personal
-- Almacena docentes, administrativos, secretarias y directivos.
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.personal (
    id_personal INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tipo_personal VARCHAR(30) NOT NULL 
        CONSTRAINT chk_tipo_personal CHECK (tipo_personal IN ('DOCENTE', 'ADMINISTRATIVO', 'SECRETARIA', 'DIRECTIVO')),
    nombre VARCHAR(150) NOT NULL,
    primer_apellido VARCHAR(150) NOT NULL,
    segundo_apellido VARCHAR(150) NULL,
    curp VARCHAR(18) NOT NULL UNIQUE 
        CONSTRAINT chk_curp_personal CHECK (length(curp) = 18),
    rfc VARCHAR(13) NOT NULL UNIQUE 
        CONSTRAINT chk_rfc_personal CHECK (length(rfc) BETWEEN 12 AND 13),
    estatus BOOLEAN NOT NULL DEFAULT TRUE,
    curriculum_url VARCHAR(255) NULL,
    acta_nacimiento_url VARCHAR(255) NULL,
    ine_url VARCHAR(255) NULL,
    titulo_url VARCHAR(255) NULL,
    cedula_profesional_url VARCHAR(255) NULL,
    comprobante_domicilio_url VARCHAR(255) NULL
);

-- ----------------------------------------------------------------------------
-- 2. TABLA: usuarios
-- Cuentas de acceso al sistema vinculadas al personal (Secretarias y Director).
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.usuarios (
    id_usuario INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_personal INT NOT NULL UNIQUE 
        REFERENCES ipr.personal(id_personal) ON DELETE RESTRICT ON UPDATE CASCADE,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol VARCHAR(30) NOT NULL 
        CONSTRAINT chk_rol CHECK (rol IN ('ADMINISTRADOR', 'SECRETARIA')),
    estatus BOOLEAN NOT NULL DEFAULT TRUE
);

-- ----------------------------------------------------------------------------
-- 3. TABLA: solicitudes_acceso
-- Control de permisos extraordinarios fuera del horario institucional (8:00-14:00).
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.solicitudes_acceso (
    id_solicitud INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usuario INT NOT NULL 
        REFERENCES ipr.usuarios(id_usuario) ON DELETE RESTRICT ON UPDATE CASCADE,
    fecha_solicitud TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    motivo VARCHAR(255) NOT NULL,
    estatus VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE' 
        CONSTRAINT chk_estatus_solicitud CHECK (estatus IN ('PENDIENTE', 'APROBADA', 'RECHAZADA')),
    fecha_inicio_autorizada TIMESTAMP NULL,
    fecha_fin_autorizada TIMESTAMP NULL,
    id_admin_autoriza INT NULL 
        REFERENCES ipr.usuarios(id_usuario) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_rango_autorizado CHECK (
        fecha_fin_autorizada IS NULL OR fecha_fin_autorizada >= fecha_inicio_autorizada
    )
);

-- ----------------------------------------------------------------------------
-- 4. TABLA: grupos
-- Catálogo de grupos académicos con datos oficiales de RVOE.
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.grupos (
    id_grupo INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clave_institucion VARCHAR(50) NULL,
    clave_carrera VARCHAR(50) NULL,
    cct VARCHAR(20) NULL,
    nivel_educativo VARCHAR(50) NULL,
    numero_acuerdo_rvoe VARCHAR(100) NULL,
    fecha_acuerdo_rvoe DATE NULL,
    modalidad_educativa VARCHAR(30) NOT NULL 
        CONSTRAINT chk_modalidad CHECK (modalidad_educativa IN ('SEMESTRAL', 'CUATRIMESTRAL')),
    grado_grupo VARCHAR(20) NOT NULL,
    turno VARCHAR(20) NOT NULL 
        CONSTRAINT chk_turno CHECK (turno IN ('MATUTINO', 'VESPERTINO', 'SABATINO')),
    año_escolar VARCHAR(20) NULL,
    ciclo_escolar VARCHAR(30) NULL
);

-- ----------------------------------------------------------------------------
-- 5. TABLA: alumnos
-- Expediente escolar de los estudiantes inscritos en el instituto.
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.alumnos (
    id_alumno INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_grupo INT NOT NULL 
        REFERENCES ipr.grupos(id_grupo) ON DELETE RESTRICT ON UPDATE CASCADE,
    matricula VARCHAR(30) NOT NULL UNIQUE,
    estatus VARCHAR(20) NOT NULL DEFAULT 'ACTIVO' 
        CONSTRAINT chk_estatus_alumno CHECK (estatus IN ('ACTIVO', 'BAJA', 'EGRESADO')),
    nombre VARCHAR(150) NOT NULL,
    primer_apellido VARCHAR(150) NOT NULL,
    segundo_apellido VARCHAR(150) NULL,
    genero VARCHAR(20) NULL 
        CONSTRAINT chk_genero CHECK (genero IN ('MASCULINO', 'FEMENINO', 'OTRO')),
    curp VARCHAR(18) NULL UNIQUE 
        CONSTRAINT chk_curp_alumno CHECK (curp IS NULL OR length(curp) = 18),
    fecha_nacimiento DATE NULL 
        CONSTRAINT chk_fecha_nac CHECK (fecha_nacimiento IS NULL OR fecha_nacimiento <= CURRENT_DATE),
    pais_nacimiento VARCHAR(100) NULL DEFAULT 'MÉXICO',
    entidad_nacimiento VARCHAR(100) NULL,
    pais_procedencia VARCHAR(100) NULL DEFAULT 'MÉXICO',
    necesidad_educativa_especial BOOLEAN NOT NULL DEFAULT FALSE,
    presenta_antecedente_academico BOOLEAN NOT NULL DEFAULT TRUE
);

-- ----------------------------------------------------------------------------
-- 6. TABLA: materias
-- Catálogo normalizado de asignaturas impartidas.
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.materias (
    id_materia INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre_materia VARCHAR(100) NOT NULL UNIQUE
);

-- ----------------------------------------------------------------------------
-- 7. TABLA: asignaciones_clase
-- Tabla intermedia que relaciona Grupos, Materias y Docentes (N:M).
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.asignaciones_clase (
    id_asignacion INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_grupo INT NOT NULL 
        REFERENCES ipr.grupos(id_grupo) ON DELETE CASCADE ON UPDATE CASCADE,
    id_materia INT NOT NULL 
        REFERENCES ipr.materias(id_materia) ON DELETE RESTRICT ON UPDATE CASCADE,
    id_docente INT NOT NULL 
        REFERENCES ipr.personal(id_personal) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT uq_grupo_materia UNIQUE (id_grupo, id_materia)
);

-- ----------------------------------------------------------------------------
-- 8. TABLA: catalogo_pagos
-- Catálogo oficial de conceptos cobrables y tarifas base.
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.catalogo_pagos (
    id_concepto INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clave_concepto VARCHAR(10) NOT NULL UNIQUE,
    nombre_concepto VARCHAR(100) NOT NULL,
    monto_base DECIMAL(10,2) NOT NULL DEFAULT 0.00 
        CONSTRAINT chk_catalogo_monto CHECK (monto_base >= 0)
);

-- ----------------------------------------------------------------------------
-- 9. TABLA: pagos_alumnos
-- Registro transaccional de cobros, folios de ticket, recargos y cancelaciones.
-- ----------------------------------------------------------------------------
CREATE TABLE ipr.pagos_alumnos (
    id_pago INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    folio INT GENERATED ALWAYS AS IDENTITY UNIQUE,
    id_alumno INT NOT NULL 
        REFERENCES ipr.alumnos(id_alumno) ON DELETE RESTRICT ON UPDATE CASCADE,
    id_concepto INT NOT NULL 
        REFERENCES ipr.catalogo_pagos(id_concepto) ON DELETE RESTRICT ON UPDATE CASCADE,
    mes_pagado INT NULL 
        CONSTRAINT chk_mes CHECK (mes_pagado IS NULL OR mes_pagado BETWEEN 1 AND 12),
    ano_pagado INT NULL 
        CONSTRAINT chk_ano CHECK (ano_pagado IS NULL OR ano_pagado >= 2020),
    monto_base DECIMAL(10,2) NOT NULL 
        CONSTRAINT chk_pago_base CHECK (monto_base >= 0),
    monto_recargo DECIMAL(10,2) NOT NULL DEFAULT 0.00 
        CONSTRAINT chk_pago_recargo CHECK (monto_recargo >= 0),
    monto_total DECIMAL(10,2) NOT NULL 
        CONSTRAINT chk_pago_total CHECK (monto_total = monto_base + monto_recargo),
    fecha_pago TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estatus_pago VARCHAR(20) NOT NULL DEFAULT 'PAGADO' 
        CONSTRAINT chk_estatus_pago CHECK (estatus_pago IN ('PAGADO', 'CANCELADO')),
    motivo_cancelacion VARCHAR(255) NULL,
    id_usuario_cancela INT NULL 
        REFERENCES ipr.usuarios(id_usuario) ON DELETE RESTRICT ON UPDATE CASCADE,
    id_usuario_recibe INT NOT NULL 
        REFERENCES ipr.usuarios(id_usuario) ON DELETE RESTRICT ON UPDATE CASCADE,
    observaciones VARCHAR(255) NULL
);
