"""Reportes de pagos: adeudos de mensualidades y corte de caja."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from models.conexion import Basemodel
from models.configuracion_model import Configuracionmodel
from models.pago_model import CalculadoraRecargo, Pagomodel

CERO = Decimal("0.00")


@dataclass(frozen=True)
class FilaAdeudo:
    id_alumno: int
    matricula: str
    alumno: str
    id_grupo: int
    grupo: str
    turno: str
    mes: int
    ano: int
    base: Decimal
    dias_mora: int
    recargo: Decimal
    total: Decimal


class Reportemodel(Basemodel):
    def __init__(self, db=None, config: Configuracionmodel | None = None):
        super().__init__(db)
        self._config = config or Configuracionmodel(db)

    def periodo_cobro(self) -> tuple[date, date]:
        return self._config.periodo_cobro()

    def parametros_mora(self) -> dict:
        return self._config.parametros_mora()

    # =====================================================================
    # ADEUDOS
    # =====================================================================
    @staticmethod
    def ultimo_mes_vencido(fecha_corte: date, dia_limite: int) -> date:
        """Último mes (día 1) cuyo vencimiento ya pasó a la fecha de corte."""
        mes_actual = fecha_corte.replace(day=1)
        return mes_actual if fecha_corte.day > dia_limite else (mes_actual - timedelta(days=1)).replace(day=1)

    @staticmethod
    def mes_cobrable(fecha_inscripcion: date, mes: int, ano: int, dia_limite: int) -> bool:
        """Un mes se le cobra al alumno solo si ya estaba inscrito a más tardar en su fecha límite."""
        return fecha_inscripcion <= date(ano, mes, dia_limite)

    def _monto_mensualidad(self) -> Decimal:
        fila = self._fetch_one("SELECT monto_base FROM ipr.catalogo_pagos WHERE clave_concepto = %s",
                               (Pagomodel.CLAVE_MENSUALIDAD,))
        if not fila or fila["monto_base"] <= 0:
            raise ValueError("La mensualidad no tiene monto configurado (el Administrador debe asignarlo).")
        return fila["monto_base"]

    def adeudos(self, id_grupo: int | None, desde: date, hasta: date, fecha_corte: date,
                id_solicitante: int) -> list[FilaAdeudo]:
        """Un renglón por (alumno ACTIVO, mes vencido sin mensualidad PAGADA), contando solo desde su inscripción."""
        self._exigir_usuario_activo(id_solicitante)
        desde, hasta = desde.replace(day=1), hasta.replace(day=1)
        if desde > hasta:
            raise ValueError("El mes inicial no puede ser posterior al mes final.")
        calc = CalculadoraRecargo(**self._config.parametros_mora())
        base = self._monto_mensualidad()
        hasta_efectivo = min(hasta, self.ultimo_mes_vencido(fecha_corte, calc.dia_limite))
        if desde > hasta_efectivo:
            return []

        sql = (
            "WITH meses AS ("
            "  SELECT EXTRACT(YEAR FROM d)::int AS ano, EXTRACT(MONTH FROM d)::int AS mes "
            "  FROM generate_series(%(desde)s::date, %(hasta)s::date, interval '1 month') d) "
            "SELECT a.id_alumno, a.matricula, a.fecha_inscripcion, "
            "       a.primer_apellido || ' ' || COALESCE(a.segundo_apellido || ' ', '') || a.nombre AS alumno, "
            "       g.id_grupo, g.grado_grupo, g.turno, m.mes, m.ano "
            "FROM ipr.alumnos a JOIN ipr.grupos g USING (id_grupo) CROSS JOIN meses m "
            "WHERE a.estatus = 'ACTIVO' "
            "  AND NOT EXISTS (SELECT 1 FROM ipr.pagos_alumnos p "
            "                  JOIN ipr.catalogo_pagos c USING (id_concepto) "
            "                  WHERE p.id_alumno = a.id_alumno AND c.clave_concepto = %(clave)s "
            "                    AND p.estatus_pago = 'PAGADO' AND p.mes_pagado = m.mes AND p.ano_pagado = m.ano "
            "                    AND p.fecha_pago < %(corte_fin)s)")
        params = {"desde": desde, "hasta": hasta_efectivo, "clave": Pagomodel.CLAVE_MENSUALIDAD,
                  "corte_fin": fecha_corte + timedelta(days=1)}
        if id_grupo:
            sql += " AND a.id_grupo = %(id_grupo)s"
            params["id_grupo"] = id_grupo
        sql += " ORDER BY g.grado_grupo, g.turno, a.primer_apellido, a.nombre, m.ano, m.mes"

        momento = datetime.combine(fecha_corte, time.min)
        filas = []
        for r in self._fetch_all(sql, params):
            if not self.mes_cobrable(r["fecha_inscripcion"], r["mes"], r["ano"], calc.dia_limite):
                continue  # el alumno aún no estaba inscrito en ese mes
            c = calc.calcular(base, r["mes"], r["ano"], momento, True, r["fecha_inscripcion"])
            filas.append(FilaAdeudo(r["id_alumno"], r["matricula"], r["alumno"], r["id_grupo"], r["grado_grupo"],
                                    r["turno"], r["mes"], r["ano"], c.monto_base, c.dias_mora,
                                    c.monto_recargo, c.monto_total))
        return filas

    # ---- agregaciones puras (sin BD) ----
    @staticmethod
    def agrupar_por_alumno(filas: list[FilaAdeudo]) -> list[dict]:
        por_alumno: dict[int, dict] = {}
        for f in filas:
            a = por_alumno.setdefault(f.id_alumno, {
                "id_alumno": f.id_alumno, "matricula": f.matricula, "alumno": f.alumno, "grupo": f.grupo,
                "turno": f.turno, "meses": [], "base": CERO, "recargo": CERO, "total": CERO})
            a["meses"].append(f)
            a["base"] += f.base
            a["recargo"] += f.recargo
            a["total"] += f.total
        return list(por_alumno.values())

    @staticmethod
    def resumen_por_grupo(filas: list[FilaAdeudo]) -> list[dict]:
        por_grupo: dict[int, dict] = {}
        alumnos: dict[int, set] = {}
        for f in filas:
            g = por_grupo.setdefault(f.id_grupo, {"grupo": f.grupo, "turno": f.turno, "alumnos": 0, "meses": 0,
                                                  "base": CERO, "recargo": CERO, "total": CERO})
            alumnos.setdefault(f.id_grupo, set()).add(f.id_alumno)
            g["meses"] += 1
            g["base"] += f.base
            g["recargo"] += f.recargo
            g["total"] += f.total
        for id_grupo, g in por_grupo.items():
            g["alumnos"] = len(alumnos[id_grupo])
        return list(por_grupo.values())

    @staticmethod
    def totales_adeudo(filas: list[FilaAdeudo]) -> dict:
        return {"alumnos": len({f.id_alumno for f in filas}), "meses": len(filas),
                "base": sum((f.base for f in filas), CERO), "recargo": sum((f.recargo for f in filas), CERO),
                "total": sum((f.total for f in filas), CERO)}

    # =====================================================================
    # CORTE DE CAJA
    # =====================================================================
    def corte_caja(self, desde: date, hasta: date, id_usuario_filtro: int | None, id_solicitante: int) -> dict:
        """Ingresos = pagos con fecha_pago en el rango. Cancelaciones = pagos con fecha_cancelacion en el rango
        (aunque el cobro sea de otro día). Neto = ingresos - cancelaciones. Un no-ADMINISTRADOR solo ve sus cobros."""
        self._exigir_usuario_activo(id_solicitante)
        if desde > hasta:
            raise ValueError("La fecha inicial no puede ser posterior a la final.")
        if not self._es_admin_activo(id_solicitante):
            id_usuario_filtro = id_solicitante
        sql = (
            "SELECT p.id_pago, p.folio, p.fecha_pago, a.matricula, "
            "       a.primer_apellido || ' ' || COALESCE(a.segundo_apellido || ' ', '') || a.nombre AS alumno, "
            "       c.nombre_concepto, p.mes_pagado, p.ano_pagado, p.monto_base, p.monto_recargo, p.monto_total, "
            "       u.username, p.id_usuario_recibe, p.estatus_pago, p.motivo_cancelacion, p.fecha_cancelacion, "
            "       uc.username AS cancelo "
            "FROM ipr.pagos_alumnos p "
            "JOIN ipr.alumnos a USING (id_alumno) "
            "JOIN ipr.catalogo_pagos c USING (id_concepto) "
            "JOIN ipr.usuarios u ON u.id_usuario = p.id_usuario_recibe "
            "LEFT JOIN ipr.usuarios uc ON uc.id_usuario = p.id_usuario_cancela "
            "WHERE ((p.fecha_pago >= %(desde)s AND p.fecha_pago < %(hasta_fin)s) "
            "    OR (p.estatus_pago = 'CANCELADO' "
            "        AND COALESCE(p.fecha_cancelacion, p.fecha_pago) >= %(desde)s "
            "        AND COALESCE(p.fecha_cancelacion, p.fecha_pago) < %(hasta_fin)s))")
        params = {"desde": desde, "hasta_fin": hasta + timedelta(days=1)}
        if id_usuario_filtro:
            sql += " AND p.id_usuario_recibe = %(usuario)s"
            params["usuario"] = id_usuario_filtro
        detalle = self._fetch_all(sql + " ORDER BY p.fecha_pago, p.folio", params)
        return {**self.resumir_corte(detalle, desde, hasta), "id_usuario_filtro": id_usuario_filtro}

    @staticmethod
    def resumir_corte(detalle: list[dict], desde: date, hasta: date) -> dict:
        ini = datetime.combine(desde, time.min)
        fin = datetime.combine(hasta + timedelta(days=1), time.min)
        por_usuario: dict[str, dict] = {}
        por_concepto: dict[str, dict] = {}
        ingresos = {"pagos": 0, "base": CERO, "recargo": CERO, "total": CERO}
        cancelaciones = {"cantidad": 0, "total": CERO}
        filas = []
        for p in detalle:
            fecha_cancel = None
            if p["estatus_pago"] == "CANCELADO":
                # Registros anteriores a la migración no tienen fecha: se anulan el mismo día del cobro.
                fecha_cancel = p.get("fecha_cancelacion") or p["fecha_pago"]
            en_cobro = ini <= p["fecha_pago"] < fin
            en_cancel = fecha_cancel is not None and ini <= fecha_cancel < fin
            if not (en_cobro or en_cancel):
                continue
            movimiento = ("COBRO CANCELADO" if en_cobro and en_cancel else "COBRO" if en_cobro else "CANCELACIÓN")
            filas.append({**p, "fecha_cancelacion_efectiva": fecha_cancel, "en_cobro": en_cobro,
                          "en_cancelacion": en_cancel, "movimiento": movimiento})
            u = por_usuario.setdefault(p["username"], {"usuario": p["username"], "pagos": 0, "ingresos": CERO,
                                                       "cancelaciones": 0, "cancelado": CERO, "neto": CERO})
            c = por_concepto.setdefault(p["nombre_concepto"], {"concepto": p["nombre_concepto"], "pagos": 0,
                                                              "ingresos": CERO, "cancelado": CERO, "neto": CERO})
            if en_cobro:
                u["pagos"] += 1
                u["ingresos"] += p["monto_total"]
                c["pagos"] += 1
                c["ingresos"] += p["monto_total"]
                ingresos["pagos"] += 1
                ingresos["base"] += p["monto_base"]
                ingresos["recargo"] += p["monto_recargo"]
                ingresos["total"] += p["monto_total"]
            if en_cancel:
                u["cancelaciones"] += 1
                u["cancelado"] += p["monto_total"]
                c["cancelado"] += p["monto_total"]
                cancelaciones["cantidad"] += 1
                cancelaciones["total"] += p["monto_total"]
        for d in (*por_usuario.values(), *por_concepto.values()):
            d["neto"] = d["ingresos"] - d["cancelado"]
        return {"detalle": filas, "por_usuario": list(por_usuario.values()),
                "por_concepto": list(por_concepto.values()), "ingresos": ingresos,
                "cancelaciones": cancelaciones, "neto": ingresos["total"] - cancelaciones["total"]}