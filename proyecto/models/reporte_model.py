"""Reporte de ingresos y corte de caja."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from models.conexion import BaseModel
from models.configuracion_model import ConfiguracionModel

CERO = Decimal("0.00")


class ReporteModel(BaseModel):
    def __init__(self, db=None, config: ConfiguracionModel | None = None):
        super().__init__(db)
        self._config = config or ConfiguracionModel(db)

    def listar_conceptos(self) -> list[dict]:
        return self._fetch_all("SELECT id_concepto, clave_concepto, nombre_concepto FROM ipr.catalogo_pagos ORDER BY id_concepto")

    def corte_caja(self, desde: date, hasta: date, id_usuario_filtro: int | None,
                   id_concepto_filtro: int | None, id_solicitante: int) -> dict:
        """Ingresos = pagos con fecha_pago en el rango. Cancelaciones = pagos con fecha_cancelacion en el rango
        (aunque el cobro sea de otro día). Neto = ingresos - cancelaciones."""
        self._exigir_usuario_activo(id_solicitante)
        if desde > hasta:
            raise ValueError("La fecha inicial no puede ser posterior a la final.")
        sql = (
            "SELECT p.id_pago, (c.clave_concepto || p.folio::text) AS folio, c.clave_concepto, "
            "       p.fecha_pago, a.matricula, "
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
        if id_concepto_filtro:
            sql += " AND p.id_concepto = %(concepto)s"
            params["concepto"] = id_concepto_filtro
        detalle = self._fetch_all(sql + " ORDER BY p.fecha_pago, p.folio", params)
        return {**self.resumir_corte(detalle, desde, hasta),
                "id_usuario_filtro": id_usuario_filtro, "id_concepto_filtro": id_concepto_filtro}

    @staticmethod
    def resumir_corte(detalle: list[dict], desde: date, hasta: date) -> dict:
        ini = datetime.combine(desde, time.min)
        fin = datetime.combine(hasta + timedelta(days=1), time.min)
        ingresos = {"pagos": 0, "base": CERO, "recargo": CERO, "total": CERO}
        cancelaciones = {"cantidad": 0, "total": CERO}
        filas = []
        for p in detalle:
            fecha_cancel = None
            if p["estatus_pago"] == "CANCELADO":
                fecha_cancel = p.get("fecha_cancelacion") or p["fecha_pago"]
            en_cobro = ini <= p["fecha_pago"] < fin
            en_cancel = fecha_cancel is not None and ini <= fecha_cancel < fin
            if not (en_cobro or en_cancel):
                continue
            movimiento = ("COBRO CANCELADO" if en_cobro and en_cancel else "COBRO" if en_cobro else "CANCELACIÓN")
            filas.append({**p, "fecha_cancelacion_efectiva": fecha_cancel, "en_cobro": en_cobro,
                          "en_cancelacion": en_cancel, "movimiento": movimiento})
            if en_cobro:
                ingresos["pagos"] += 1
                ingresos["base"] += p["monto_base"]
                ingresos["recargo"] += p["monto_recargo"]
                ingresos["total"] += p["monto_total"]
            if en_cancel:
                cancelaciones["cantidad"] += 1
                cancelaciones["total"] += p["monto_total"]
        return {"detalle": filas, "ingresos": ingresos,
                "cancelaciones": cancelaciones, "neto": ingresos["total"] - cancelaciones["total"]}