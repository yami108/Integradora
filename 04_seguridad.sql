-- ============================================================================
-- ARCHIVO: 04_seguridad.sql
-- PROYECTO: Sistema de Control Escolar y Finanzas - IPR Durango (Equipo 06)
-- DESCRIPCIÓN: Creación de rol/usuario de aplicación con principio de
--              privilegios mínimos (sin permisos DDL ni borrado físico de pagos).
-- ============================================================================

-- 1. Crear el usuario con el que se conectará la aplicación de escritorio en Python
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'app_ipr_escritorio') THEN
        CREATE ROLE app_ipr_escritorio LOGIN PASSWORD 'IPR_Dgo_2026$SecureApp!';
    END IF;
END
$$;

-- 2. Revocar permisos por defecto sobre el esquema public
REVOKE ALL ON SCHEMA public FROM app_ipr_escritorio;

-- 3. Otorgar únicamente permiso de uso sobre el esquema institucional 'ipr'
GRANT USAGE ON SCHEMA ipr TO app_ipr_escritorio;

-- 4. Otorgar permisos DML estrictamente necesarios (SELECT, INSERT, UPDATE)
--    Nótese que NO se otorga DELETE, DROP, ALTER ni TRUNCATE para proteger
--    la integridad histórica (los pagos solo cambian de estatus a CANCELADO).
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA ipr TO app_ipr_escritorio;

-- 5. Otorgar uso sobre las secuencias IDENTITY para permitir inserciones con ID automático
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA ipr TO app_ipr_escritorio;

-- 6. Asegurar que futuras tablas o secuencias en el esquema 'ipr' hereden estas mismas reglas
ALTER DEFAULT PRIVILEGES IN SCHEMA ipr
    GRANT SELECT, INSERT, UPDATE ON TABLES TO app_ipr_escritorio;

ALTER DEFAULT PRIVILEGES IN SCHEMA ipr
    GRANT USAGE, SELECT ON SEQUENCES TO app_ipr_escritorio;
