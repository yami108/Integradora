-- ============================================================================
-- ARCHIVO: 03_consultas.sql
-- PROYECTO: Sistema de Control Escolar y Finanzas - IPR Durango (Equipo 06)
-- DESCRIPCIÓN: Consultas SQL de negocio vinculadas a los casos de uso de A08
--              (incluye JOIN de 4 tablas, GROUP BY + HAVING, subconsulta,
--              LEFT JOIN para casos límite y una Vista financiera).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1 [CU-03 / CU-07]: Historial detallado de tickets y cobros emitidos
-- Tipo: JOIN de 4 tablas (pagos_alumnos, alumnos, catalogo_pagos, usuarios)
-- ----------------------------------------------------------------------------
SELECT 
    p.folio,
    TO_CHAR(p.fecha_pago, 'YYYY-MM-DD HH24:MI') AS fecha_hora,
    a.matricula,
    CONCAT(a.nombre, ' ', a.primer_apellido, ' ', COALESCE(a.segundo_apellido, '')) AS alumno,
    c.clave_concepto,
    c.nombre_concepto,
    p.monto_base,
    p.monto_recargo,
    p.monto_total,
    p.estatus_pago,
    u.username AS cobrado_por
FROM ipr.pagos_alumnos p
JOIN ipr.alumnos a ON p.id_alumno = a.id_alumno
JOIN ipr.catalogo_pagos c ON p.id_concepto = c.id_concepto
JOIN ipr.usuarios u ON p.id_usuario_recibe = u.id_usuario
ORDER BY p.folio DESC;

-- ----------------------------------------------------------------------------
-- Q2 [CU-07]: Corte de caja desglosado por concepto (solo conceptos con > $1,000 recaudados)
-- Tipo: JOIN + GROUP BY + HAVING + funciones de agregación
-- ----------------------------------------------------------------------------
SELECT 
    c.clave_concepto,
    c.nombre_concepto,
    COUNT(p.id_pago) AS total_folios_emitidos,
    SUM(p.monto_base) AS suma_base,
    SUM(p.monto_recargo) AS suma_recargos,
    SUM(p.monto_total) AS total_recaudado
FROM ipr.pagos_alumnos p
JOIN ipr.catalogo_pagos c ON p.id_concepto = c.id_concepto
WHERE p.estatus_pago = 'PAGADO'
GROUP BY c.id_concepto, c.clave_concepto, c.nombre_concepto
HAVING SUM(p.monto_total) > 1000.00
ORDER BY total_recaudado DESC;

-- ----------------------------------------------------------------------------
-- Q3 [CU-02 / CU-03]: Alumnos activos que NO han pagado la mensualidad de octubre 2026
-- Tipo: Subconsulta (NOT IN / NOT EXISTS) + JOIN con grupos
-- ----------------------------------------------------------------------------
SELECT 
    a.matricula,
    CONCAT(a.nombre, ' ', a.primer_apellido, ' ', COALESCE(a.segundo_apellido, '')) AS alumno,
    g.grado_grupo,
    g.turno,
    g.nivel_educativo
FROM ipr.alumnos a
JOIN ipr.grupos g ON a.id_grupo = g.id_grupo
WHERE a.estatus = 'ACTIVO'
  AND a.id_alumno NOT IN (
      SELECT p.id_alumno
      FROM ipr.pagos_alumnos p
      JOIN ipr.catalogo_pagos c ON p.id_concepto = c.id_concepto
      WHERE c.clave_concepto = 'M'
        AND p.mes_pagado = 10
        AND p.ano_pagado = 2026
        AND p.estatus_pago = 'PAGADO'
  )
ORDER BY g.grado_grupo, a.primer_apellido;

-- ----------------------------------------------------------------------------
-- Q4 [CU-02]: Carga académica por grupo (materias y docentes asignados)
-- Tipo: JOIN de 4 tablas (asignaciones_clase, grupos, materias, personal)
-- ----------------------------------------------------------------------------
SELECT 
    g.nivel_educativo,
    g.grado_grupo,
    g.turno,
    m.nombre_materia,
    CONCAT(per.nombre, ' ', per.primer_apellido, ' ', COALESCE(per.segundo_apellido, '')) AS docente
FROM ipr.asignaciones_clase ac
JOIN ipr.grupos g ON ac.id_grupo = g.id_grupo
JOIN ipr.materias m ON ac.id_materia = m.id_materia
JOIN ipr.personal per ON ac.id_docente = per.id_personal
ORDER BY g.id_grupo, m.nombre_materia;

-- ----------------------------------------------------------------------------
-- Q5 [CU-06]: Auditoría de pagos cancelados y solicitudes de acceso fuera de horario
-- Tipo: JOIN múltiple con alias de usuario que recibe vs. usuario que cancela
-- ----------------------------------------------------------------------------
SELECT 
    p.folio,
    p.fecha_pago,
    a.matricula,
    c.nombre_concepto,
    p.monto_total,
    p.motivo_cancelacion,
    ur.username AS usuario_recibio,
    uc.username AS admin_cancelo
FROM ipr.pagos_alumnos p
JOIN ipr.alumnos a ON p.id_alumno = a.id_alumno
JOIN ipr.catalogo_pagos c ON p.id_concepto = c.id_concepto
JOIN ipr.usuarios ur ON p.id_usuario_recibe = ur.id_usuario
LEFT JOIN ipr.usuarios uc ON p.id_usuario_cancela = uc.id_usuario
WHERE p.estatus_pago = 'CANCELADO';

-- ----------------------------------------------------------------------------
-- Q6 [CU-07]: Vista ejecutiva de resumen financiero por alumno
-- Tipo: CREATE VIEW (Vista almacenada para reportes frecuentes)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ipr.vw_resumen_pagos_alumno AS
SELECT 
    a.id_alumno,
    a.matricula,
    CONCAT(a.nombre, ' ', a.primer_apellido, ' ', COALESCE(a.segundo_apellido, '')) AS nombre_completo,
    a.estatus AS estatus_alumno,
    g.grado_grupo,
    g.turno,
    COUNT(p.id_pago) FILTER (WHERE p.estatus_pago = 'PAGADO') AS folios_pagados,
    COALESCE(SUM(p.monto_recargo) FILTER (WHERE p.estatus_pago = 'PAGADO'), 0.00) AS total_recargos_pagados,
    COALESCE(SUM(p.monto_total) FILTER (WHERE p.estatus_pago = 'PAGADO'), 0.00) AS total_aportado
FROM ipr.alumnos a
JOIN ipr.grupos g ON a.id_grupo = g.id_grupo
LEFT JOIN ipr.pagos_alumnos p ON a.id_alumno = p.id_alumno
GROUP BY a.id_alumno, a.matricula, a.nombre, a.primer_apellido, a.segundo_apellido, a.estatus, g.grado_grupo, g.turno;

-- Consulta de prueba sobre la vista creada:
SELECT * FROM ipr.vw_resumen_pagos_alumno ORDER BY total_aportado DESC;
