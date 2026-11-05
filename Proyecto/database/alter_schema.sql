ALTER SCHEMA academico RENAME TO ipr;


ALTER TABLE sistema.personal SET SCHEMA ipr;
ALTER TABLE sistema.usuarios SET SCHEMA ipr;
ALTER TABLE sistema.solicitudes_acceso SET SCHEMA ipr;


ALTER TABLE finanzas.catalogo_pagos SET SCHEMA ipr;
ALTER TABLE finanzas.pagos_alumnos SET SCHEMA ipr;


DROP SCHEMA IF EXISTS sistema;
DROP SCHEMA IF EXISTS finanzas;