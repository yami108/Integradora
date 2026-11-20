"""Pagos y recargos por mora (ipr.pagos_alumnos / ipr.catalogo_pagos)."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from models.conexion import BaseModel
from models.configuracion_model import ConfiguracionModel

CENT = Decimal("0.01")


@dataclass(frozen=True)
class CalculoPago:
    monto_base: Decimal
    dias_mora: int
    monto_recargo: Decimal
    monto_total: Decimal
    tope_aplicado: bool = False


class CalculadoraRecargo:
    """
    La mensualidad vence el día `dia_limite` (5) del mes que se paga. Hasta ese día (inclusive)
    no hay recargo; después se cobra `recargo_diario` por día natural de atraso, contado desde
    el vencimiento del mes pagado. El recargo total no puede exceder `tope_porcentaje`% del monto base.
    """

    def __init__(self, recargo_diario: Decimal, tope_porcentaje: Decimal | None, dia_limite: int = 5):
        self.recargo_diario = Decimal(recargo_diario)
        self.tope_porcentaje = None if tope_porcentaje is None else Decimal(tope_porcentaje)
        self.dia_limite = dia_limite

    def dias_mora(self, mes: int, ano: int, fecha_pago: date, fecha_inscripcion: date | None = None) -> int:
        vencimiento = date(ano, mes, self.dia_limite)
        if fecha_inscripcion and fecha_inscripcion > vencimiento:
            vencimiento = fecha_inscripcion  # no pudo pagar antes de inscribirse: la mora corre desde su ingreso
        return max(0, (fecha_pago - vencimiento).days)

    def calcular(self, monto_base: Decimal, mes: int | None, ano: int | None,
                 fecha_pago: datetime, aplica_mora: bool = True,
                 fecha_inscripcion: date | None = None) -> CalculoPago:
        base = Decimal(monto_base).quantize(CENT, ROUND_HALF_UP)
        dias = self.dias_mora(mes, ano, fecha_pago.date(), fecha_inscripcion) if aplica_mora and mes and ano else 0
        recargo = (self.recargo_diario * dias).quantize(CENT, ROUND_HALF_UP)
        topado = False
        if self.tope_porcentaje is not None:
            tope = (base * self.tope_porcentaje / 100).quantize(CENT, ROUND_HALF_UP)
            if recargo > tope:
                recargo, topado = tope, True
        return CalculoPago(base, dias, recargo, base + recargo, topado)


class PagoModel(BaseModel):
    CLAVE_MENSUALIDAD = "M"

    def __init__(self, db=None, config: ConfiguracionModel | None = None):
        super().__init__(db)
        self._config = config or ConfiguracionModel(db)

    def _calculadora(self) -> CalculadoraRecargo:
        # Se lee en cada cálculo: si el Administrador cambia la tarifa, aplica de inmediato.
        return CalculadoraRecargo(**self._config.parametros_mora())

    # ---------- catálogo ----------
    def listar_conceptos(self):
        return self._fetch_all("SELECT * FROM ipr.catalogo_pagos ORDER BY id_concepto")

    def actualizar_monto_concepto(self, clave: str, monto: Decimal) -> bool:
        if Decimal(monto) < 0:
            raise ValueError("El monto no puede ser negativo.")
        return self._execute("UPDATE ipr.catalogo_pagos SET monto_base = %s WHERE clave_concepto = %s",
                             (monto, clave)) > 0

    def _concepto(self, clave: str):
        c = self._fetch_one("SELECT * FROM ipr.catalogo_pagos WHERE clave_concepto = %s", (clave,))
        if not c:
            raise ValueError(f"Concepto '{clave}' no existe en el catálogo.")
        return c

    def _fecha_inscripcion(self, id_alumno: int | None):
        if not id_alumno:
            return None
        fila = self._fetch_one("SELECT fecha_inscripcion FROM ipr.alumnos WHERE id_alumno = %s", (id_alumno,))
        return fila["fecha_inscripcion"] if fila else None

    # ---------- cálculo ----------
    def previsualizar(self, clave_concepto: str, mes: int | None, ano: int | None,
                      fecha_pago: datetime | None = None, id_alumno: int | None = None) -> CalculoPago:
        concepto = self._concepto(clave_concepto)
        base = concepto["monto_base"]
        if base <= 0:
            raise ValueError(f"El concepto '{concepto['nombre_concepto']}' no tiene monto configurado "
                             "(el Administrador debe asignarlo).")
        es_mensualidad = clave_concepto == self.CLAVE_MENSUALIDAD
        if es_mensualidad and not (mes and ano):
            raise ValueError("La mensualidad requiere mes y año.")
        inscripcion = self._fecha_inscripcion(id_alumno) if es_mensualidad else None
        return self._calculadora().calcular(base, mes, ano, fecha_pago or datetime.now(), es_mensualidad, inscripcion)

    # ---------- operaciones ----------
    def registrar_pago(self, id_alumno: int, clave_concepto: str, id_usuario_recibe: int,
                       mes: int | None = None, ano: int | None = None,
                       observaciones: str | None = None) -> dict:
        ahora = datetime.now()  # misma marca para calcular y guardar
        calculo = self.previsualizar(clave_concepto, mes, ano, ahora, id_alumno)
        concepto = self._concepto(clave_concepto)

        with self._db.transaccion() as cur:
            cur.execute("SELECT estatus FROM ipr.alumnos WHERE id_alumno = %s", (id_alumno,))
            alumno = cur.fetchone()
            if not alumno or alumno["estatus"] != "ACTIVO":
                raise ValueError("El alumno no existe o no está ACTIVO.")
            cur.execute("SELECT estatus FROM ipr.usuarios WHERE id_usuario = %s", (id_usuario_recibe,))
            usr = cur.fetchone()
            if not usr or not usr["estatus"]:
                raise ValueError("El usuario que recibe el pago no está activo.")
            if clave_concepto == self.CLAVE_MENSUALIDAD:
                cur.execute(
                    "SELECT 1 FROM ipr.pagos_alumnos WHERE id_alumno=%s AND id_concepto=%s "
                    "AND mes_pagado=%s AND ano_pagado=%s AND estatus_pago='PAGADO'",
                    (id_alumno, concepto["id_concepto"], mes, ano))
                if cur.fetchone():
                    raise ValueError("Esa mensualidad ya fue pagada.")
            cur.execute(
                "INSERT INTO ipr.pagos_alumnos (id_alumno, id_concepto, mes_pagado, ano_pagado, "
                "monto_base, monto_recargo, monto_total, fecha_pago, id_usuario_recibe, observaciones) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id_pago, folio",
                (id_alumno, concepto["id_concepto"], mes, ano, calculo.monto_base,
                 calculo.monto_recargo, calculo.monto_total, ahora, id_usuario_recibe, observaciones))
            recibo = cur.fetchone()
        return {**recibo, "calculo": calculo}

    def cancelar_pago(self, id_pago: int, motivo: str, id_usuario_cancela: int) -> bool:
        """ADMINISTRADOR o SECRETARIA con cuenta activa. Queda registrado quién (id_usuario_cancela)
        y cuándo (fecha_cancelacion); el corte de caja usa esa fecha."""
        if not motivo or len(motivo.strip()) < 5:
            raise ValueError("Capture un motivo de cancelación (mín. 5 caracteres).")
        self._exigir_usuario_activo(id_usuario_cancela)
        with self._db.transaccion() as cur:
            cur.execute(
                "UPDATE ipr.pagos_alumnos SET estatus_pago='CANCELADO', motivo_cancelacion=%s, "
                "id_usuario_cancela=%s, fecha_cancelacion=CURRENT_TIMESTAMP WHERE id_pago=%s AND estatus_pago='PAGADO' RETURNING id_pago",
                (motivo.strip(), id_usuario_cancela, id_pago))
            return cur.fetchone() is not None

    def listar_por_alumno(self, id_alumno: int):
        return self._fetch_all(
            "SELECT p.id_pago, p.folio, c.nombre_concepto, p.mes_pagado, p.ano_pagado, p.monto_base, "
            "p.monto_recargo, p.monto_total, p.fecha_pago, p.estatus_pago, p.motivo_cancelacion "
            "FROM ipr.pagos_alumnos p JOIN ipr.catalogo_pagos c USING (id_concepto) "
            "WHERE p.id_alumno = %s ORDER BY p.fecha_pago DESC", (id_alumno,))