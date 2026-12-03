"""Pagos y recargos por mora (ipr.pagos_alumnos / ipr.catalogo_pagos)."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from models.conexion import BaseModel
from models.configuracion_model import ConfiguracionModel

CENT = Decimal("0.01")
RECARGO_UNICO_MORA = Decimal("250.00")


@dataclass(frozen=True)
class CalculoPago:
    monto_base: Decimal
    dias_mora: int
    monto_recargo: Decimal
    monto_total: Decimal
    tope_aplicado: bool = False


class CalculadoraRecargo:
    """
    La mensualidad e inscripción se cobran sin recargo del día 1 al `dia_limite` (5) del mes.
    A partir del día siguiente al límite se aplica un recargo fijo único configured en `recargo_diario` ($250.00).
    """

    def __init__(self, recargo_diario: Decimal = RECARGO_UNICO_MORA,
                 tope_porcentaje: Decimal | None = None, dia_limite: int = 5):
        self.recargo_diario = Decimal(recargo_diario)
        self.tope_porcentaje = None if tope_porcentaje is None else Decimal(tope_porcentaje)
        self.dia_limite = dia_limite

    def dias_mora(self, mes: int, ano: int, fecha_pago: date, fecha_inscripcion: date | None = None) -> int:
        vencimiento = date(ano, mes, self.dia_limite)
        if fecha_inscripcion and fecha_inscripcion > vencimiento:
            vencimiento = fecha_inscripcion
        return max(0, (fecha_pago - vencimiento).days)

    def calcular(self, monto_base: Decimal, mes: int | None, ano: int | None,
                 fecha_pago: datetime, aplica_mora: bool = True,
                 fecha_inscripcion: date | None = None) -> CalculoPago:
        base = Decimal(monto_base).quantize(CENT, ROUND_HALF_UP)
        dias = self.dias_mora(mes, ano, fecha_pago.date(), fecha_inscripcion) if aplica_mora and mes and ano else 0
        recargo = self.recargo_diario.quantize(CENT, ROUND_HALF_UP) if dias > 0 else Decimal("0.00")
        return CalculoPago(base, dias, recargo, base + recargo, False)


class PagoModel(BaseModel):
    CLAVE_MENSUALIDAD = "M"
    CLAVE_INSCRIPCION = "I"
    CONCEPTOS_CON_MORA = frozenset({"M", "I"})

    def __init__(self, db=None, config: ConfiguracionModel | None = None):
        super().__init__(db)
        self._config = config or ConfiguracionModel(db)

    def _calculadora(self) -> CalculadoraRecargo:
        return CalculadoraRecargo(**self._config.parametros_mora())

    def fecha_servidor(self) -> datetime:
        """Obtiene la fecha y hora oficial del servidor PostgreSQL para evitar alteraciones en el reloj local."""
        fila = self._fetch_one("SELECT CURRENT_TIMESTAMP::timestamp AS ahora")
        return fila["ahora"] if fila and fila.get("ahora") else datetime.now()

    # ---------- catálogo ----------
    def listar_conceptos(self):
        return self._fetch_all("SELECT * FROM ipr.catalogo_pagos ORDER BY id_concepto")

    def actualizar_monto_concepto(self, clave: str, monto: Decimal) -> bool:
        if Decimal(monto) < 0:
            raise ValueError("El monto no puede ser negativo.")
        return self._execute("UPDATE ipr.catalogo_pagos SET monto_base = %s WHERE clave_concepto = %s",
                             (monto, clave)) > 0

    def crear_concepto(self, clave: str, nombre: str, monto: Decimal) -> int:
        clave_limpia = (clave or "").strip().upper()
        nombre_limpio = (nombre or "").strip()
        if not clave_limpia or len(clave_limpia) > 10:
            raise ValueError("La clave debe tener entre 1 y 10 caracteres (ej. CERT, EX2).")
        if not nombre_limpio:
            raise ValueError("Capture el nombre del concepto de pago.")
        if Decimal(monto) < 0:
            raise ValueError("El monto base no puede ser negativo.")
        if self._fetch_one("SELECT 1 FROM ipr.catalogo_pagos WHERE upper(clave_concepto) = %s", (clave_limpia,)):
            raise ValueError(f"Ya existe un concepto con la clave '{clave_limpia}'.")
        fila = self._fetch_one(
            "INSERT INTO ipr.catalogo_pagos (clave_concepto, nombre_concepto, monto_base) "
            "VALUES (%s, %s, %s) RETURNING id_concepto",
            (clave_limpia, nombre_limpio, Decimal(monto)),
        )
        return fila["id_concepto"]

    def eliminar_concepto(self, clave: str) -> bool:
        clave_limpia = (clave or "").strip().upper()
        if clave_limpia in ("I", "M"):
            raise ValueError("Los conceptos base 'I' (Inscripción) y 'M' (Mensualidad) no pueden eliminarse.")
        usos = self._fetch_one(
            "SELECT count(*) AS n FROM ipr.pagos_alumnos p "
            "JOIN ipr.catalogo_pagos c USING (id_concepto) WHERE upper(c.clave_concepto) = %s",
            (clave_limpia,),
        )["n"]
        if usos:
            raise ValueError(f"No se puede eliminar '{clave_limpia}' porque ya tiene {usos} pago(s) registrado(s).")
        return self._execute("DELETE FROM ipr.catalogo_pagos WHERE upper(clave_concepto) = %s", (clave_limpia,)) > 0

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
            raise ValueError(f"El concepto '{concepto['nombre_concepto']}' no tiene monto configurado.")
        es_mensualidad = clave_concepto == self.CLAVE_MENSUALIDAD
        aplica_mora = clave_concepto in self.CONCEPTOS_CON_MORA
        if es_mensualidad and not (mes and ano):
            raise ValueError("La mensualidad requiere mes y año.")
        referencia = fecha_pago or self.fecha_servidor()
        if clave_concepto == self.CLAVE_INSCRIPCION:
            mes_eval = mes or referencia.month
            ano_eval = ano or referencia.year
        else:
            mes_eval, ano_eval = mes, ano
        inscripcion = self._fecha_inscripcion(id_alumno) if aplica_mora else None
        return self._calculadora().calcular(base, mes_eval, ano_eval, referencia, aplica_mora, inscripcion)

    # ---------- operaciones ----------
    def registrar_pago(self, id_alumno: int, clave_concepto: str, id_usuario_recibe: int,
                       mes: int | None = None, ano: int | None = None,
                       observaciones: str | None = None) -> dict:
        ahora_servidor = self.fecha_servidor()
        calculo = self.previsualizar(clave_concepto, mes, ano, ahora_servidor, id_alumno)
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
                "VALUES (%s,%s,%s,%s,%s,%s,%s,CURRENT_TIMESTAMP,%s,%s) RETURNING id_pago, folio, fecha_pago",
                (id_alumno, concepto["id_concepto"], mes, ano, calculo.monto_base,
                 calculo.monto_recargo, calculo.monto_total, id_usuario_recibe, observaciones))
            recibo = cur.fetchone()
        folio_formateado = f"{concepto['clave_concepto']}{recibo['folio']}"
        return {**recibo, "folio": folio_formateado, "calculo": calculo}

    def cancelar_pago(self, id_pago: int, motivo: str, id_usuario_cancela: int) -> bool:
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
            "SELECT p.id_pago, (c.clave_concepto || p.folio::text) AS folio, c.nombre_concepto, "
            "p.mes_pagado, p.ano_pagado, p.monto_base, p.monto_recargo, p.monto_total, "
            "p.fecha_pago, p.estatus_pago, p.motivo_cancelacion "
            "FROM ipr.pagos_alumnos p JOIN ipr.catalogo_pagos c USING (id_concepto) "
            "WHERE p.id_alumno = %s ORDER BY p.fecha_pago DESC", (id_alumno,))

    def obtener_para_ticket(self, id_pago: int):
        return self._fetch_one(
            "SELECT p.id_pago, (c.clave_concepto || p.folio::text) AS folio, c.clave_concepto, "
            "c.nombre_concepto, p.mes_pagado, p.ano_pagado, p.monto_base, "
            "p.monto_recargo, p.monto_total, p.fecha_pago, p.estatus_pago, p.observaciones, "
            "u.username AS cajero, a.matricula, a.nombre, a.primer_apellido, a.segundo_apellido, "
            "g.grado_grupo, g.turno "
            "FROM ipr.pagos_alumnos p "
            "JOIN ipr.catalogo_pagos c USING (id_concepto) "
            "JOIN ipr.alumnos a USING (id_alumno) "
            "JOIN ipr.grupos g USING (id_grupo) "
            "LEFT JOIN ipr.usuarios u ON u.id_usuario = p.id_usuario_recibe "
            "WHERE p.id_pago = %s", (id_pago,))