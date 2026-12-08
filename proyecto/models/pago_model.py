"""Pagos y recargos por mora (ipr.pagos_alumnos / ipr.catalogo_pagos)."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from models.conexion import BaseModel
from models.configuracion_model import ConfiguracionModel

CENT = Decimal("0.01")
RECARGO_UNICO_MORA = Decimal("250.00")
RECARGO_UNICO_INSCRIPCION = Decimal("500.00")

NOMBRES_MESES = (
    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)


def formato_periodo(mes: int, ano: int) -> str:
    nombre = NOMBRES_MESES[mes] if 1 <= mes <= 12 else f"{mes:02d}"
    return f"{nombre} {ano}"


def _sumar_meses(ano: int, mes: int, delta: int) -> tuple[int, int]:
    total = (ano * 12 + (mes - 1)) + delta
    return total // 12, (total % 12) + 1


def _bloque_calendario(ano: int, mes: int, modalidad: str) -> tuple[int, int, int, int, str]:
    """
    Devuelve (ano_ini, mes_ini, ano_fin, mes_fin, etiqueta_rango) según calendario escolar:
    - SEMESTRAL: Ene-May (1-5) y Jun-Dic (6-12)
    - CUATRIMESTRAL: Ene-Abr (1-4), May-Ago (5-8) y Sep-Dic (9-12)
    """
    mod = (modalidad or "CUATRIMESTRAL").upper()
    if mod == "SEMESTRAL":
        if mes <= 5:
            m_ini, m_fin = 1, 5
        else:
            m_ini, m_fin = 6, 12
    else:
        if mes <= 4:
            m_ini, m_fin = 1, 4
        elif mes <= 8:
            m_ini, m_fin = 5, 8
        else:
            m_ini, m_fin = 9, 12
    etiqueta = f"{NOMBRES_MESES[m_ini][:3]} - {NOMBRES_MESES[m_fin][:3]} {ano}"
    return ano, m_ini, ano, m_fin, etiqueta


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
    A partir del día siguiente al límite se aplica el recargo fijo correspondiente:
    - Mensualidad: `recargo_diario` ($250.00 por defecto)
    - Inscripción: `recargo_inscripcion` ($500.00 por defecto)
    """

    def __init__(self, recargo_diario: Decimal = RECARGO_UNICO_MORA,
                 recargo_inscripcion: Decimal = RECARGO_UNICO_INSCRIPCION,
                 tope_porcentaje: Decimal | None = None, dia_limite: int = 5):
        self.recargo_diario = Decimal(recargo_diario)
        self.recargo_inscripcion = Decimal(recargo_inscripcion)
        self.tope_porcentaje = None if tope_porcentaje is None else Decimal(tope_porcentaje)
        self.dia_limite = dia_limite

    def dias_mora(self, mes: int, ano: int, fecha_pago: date, fecha_inscripcion: date | None = None) -> int:
        vencimiento = date(ano, mes, self.dia_limite)
        if fecha_inscripcion and fecha_inscripcion > vencimiento:
            vencimiento = fecha_inscripcion
        return max(0, (fecha_pago - vencimiento).days)

    def calcular(self, monto_base: Decimal, mes: int | None, ano: int | None,
                 fecha_pago: datetime, aplica_mora: bool = True,
                 fecha_inscripcion: date | None = None,
                 es_inscripcion: bool = False) -> CalculoPago:
        base = Decimal(monto_base).quantize(CENT, ROUND_HALF_UP)
        dias = self.dias_mora(mes, ano, fecha_pago.date(), fecha_inscripcion) if aplica_mora and mes and ano else 0
        tarifa_mora = self.recargo_inscripcion if es_inscripcion else self.recargo_diario
        recargo = tarifa_mora.quantize(CENT, ROUND_HALF_UP) if dias > 0 else Decimal("0.00")
        return CalculoPago(base, dias, recargo, base + recargo, False)


class PagoModel(BaseModel):
    CLAVE_MENSUALIDAD = "M"
    CLAVE_INSCRIPCION = "I"
    CONCEPTOS_CON_MORA = frozenset({"M", "I"})
    CONCEPTOS_MONTO_EDITABLE = frozenset({"M", "I"})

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

    def _info_academica_alumno(self, id_alumno: int | None) -> tuple[date | None, str, str]:
        """Devuelve (fecha_inscripcion, modalidad_educativa, etiqueta_periodo)."""
        if not id_alumno:
            return None, "CUATRIMESTRAL", "Cuatrimestre"
        fila = self._fetch_one(
            "SELECT a.fecha_inscripcion, g.modalidad_educativa "
            "FROM ipr.alumnos a "
            "JOIN ipr.grupos g USING (id_grupo) "
            "WHERE a.id_alumno = %s",
            (id_alumno,),
        )
        if not fila:
            return None, "CUATRIMESTRAL", "Cuatrimestre"
        mod = (fila.get("modalidad_educativa") or "CUATRIMESTRAL").upper()
        etiqueta = "Semestre" if mod == "SEMESTRAL" else "Cuatrimestre"
        return fila["fecha_inscripcion"], mod, etiqueta

    def _fecha_inscripcion(self, id_alumno: int | None):
        fecha_ins, _, _ = self._info_academica_alumno(id_alumno)
        return fecha_ins

    # ---------- validación de adeudos anteriores (calendario escolar fijo) ----------
    def adeudos_obligatorios_pendientes(
        self, id_alumno: int | None, referencia: datetime | None = None
    ) -> list[dict]:
        """
        Evalúa cronológicamente desde `fecha_inscripcion` del alumno usando bloques fijos:
        - SEMESTRAL: Ene-May y Jun-Dic
        - CUATRIMESTRAL: Ene-Abr, May-Ago y Sep-Dic
        Para cada bloque desde que ingresó hasta el periodo actual:
        1. Exige Inscripción ('I') correspondiente a ese bloque.
        2. Exige Mensualidades ('M') de los meses ya concluidos (anteriores al mes en curso)
           a partir del mes en que el alumno ingresó.
        """
        if not id_alumno:
            return []

        inicio, modalidad, etiqueta_mod = self._info_academica_alumno(id_alumno)
        ref_date = (referencia or self.fecha_servidor()).date()

        filas_pagos = self._fetch_all(
            "SELECT c.clave_concepto, p.mes_pagado, p.ano_pagado "
            "FROM ipr.pagos_alumnos p "
            "JOIN ipr.catalogo_pagos c USING (id_concepto) "
            "WHERE p.id_alumno = %s AND p.estatus_pago = 'PAGADO' "
            "AND c.clave_concepto IN (%s, %s)",
            (id_alumno, self.CLAVE_INSCRIPCION, self.CLAVE_MENSUALIDAD),
        )

        inscripciones_pagadas: set[tuple[int, int]] = set()
        inscripciones_sin_periodo = 0
        mensualidades_pagadas: set[tuple[int, int]] = set()

        for f in filas_pagos:
            clave = f["clave_concepto"]
            m_pag = f["mes_pagado"]
            a_pag = f["ano_pagado"]
            if clave == self.CLAVE_INSCRIPCION:
                if m_pag is not None and a_pag is not None:
                    inscripciones_pagadas.add((int(a_pag), int(m_pag)))
                else:
                    inscripciones_sin_periodo += 1
            elif clave == self.CLAVE_MENSUALIDAD and m_pag is not None and a_pag is not None:
                mensualidades_pagadas.add((int(a_pag), int(m_pag)))

        if not inicio:
            if not inscripciones_pagadas and inscripciones_sin_periodo == 0:
                b_ano, b_mes, _, _, rango_txt = _bloque_calendario(ref_date.year, ref_date.month, modalidad)
                return [{
                    "clave": self.CLAVE_INSCRIPCION,
                    "mes": b_mes,
                    "ano": b_ano,
                    "descripcion": f"Inscripción ({etiqueta_mod} {rango_txt})",
                }]
            return []

        if ref_date.month == 1:
            lim_mens_ano, lim_mens_mes = ref_date.year - 1, 12
        else:
            lim_mens_ano, lim_mens_mes = ref_date.year, ref_date.month - 1

        adeudos: list[dict] = []
        actual_ym = (ref_date.year, ref_date.month)
        inicio_ym = (inicio.year, inicio.month)
        lim_mens_ym = (lim_mens_ano, lim_mens_mes)

        b_ano, b_mes, _, _, _ = _bloque_calendario(inicio.year, inicio.month, modalidad)

        while (b_ano, b_mes) <= actual_ym:
            _, m_ini, _, m_fin, rango_txt = _bloque_calendario(b_ano, b_mes, modalidad)

            # 1. Verificar Inscripción de este semestre/cuatrimestre
            cubierta = False
            for m in range(m_ini, m_fin + 1):
                if (b_ano, m) in inscripciones_pagadas:
                    cubierta = True
                    break
            if not cubierta and inscripciones_sin_periodo > 0:
                cubierta = True
                inscripciones_sin_periodo -= 1

            if not cubierta:
                # Si ingresó a mitad del bloque, el mes de referencia de inscripción es max(inicio_ym, (b_ano, m_ini))
                mes_cobro_ins = max(inicio_ym, (b_ano, m_ini))
                adeudos.append({
                    "clave": self.CLAVE_INSCRIPCION,
                    "mes": mes_cobro_ins[1],
                    "ano": mes_cobro_ins[0],
                    "descripcion": f"Inscripción ({etiqueta_mod} {rango_txt})",
                })

            # 2. Verificar mensualidades concluidas dentro de este bloque (desde fecha_inscripcion)
            for m in range(m_ini, m_fin + 1):
                if (b_ano, m) < inicio_ym:
                    continue
                if (b_ano, m) > lim_mens_ym:
                    break
                if (b_ano, m) not in mensualidades_pagadas:
                    adeudos.append({
                        "clave": self.CLAVE_MENSUALIDAD,
                        "mes": m,
                        "ano": b_ano,
                        "descripcion": f"Mensualidad de {formato_periodo(m, b_ano)}",
                    })

            b_ano, b_mes = _sumar_meses(b_ano, m_fin, 1)

        return adeudos

    def adeudo_obligatorio_pendiente(
        self, id_alumno: int | None, referencia: datetime | None = None
    ) -> dict | None:
        lista = self.adeudos_obligatorios_pendientes(id_alumno, referencia)
        return lista[0] if lista else None

    def _validar_sin_adeudo_previo(
        self, id_alumno: int | None, clave_concepto: str,
        mes: int | None, ano: int | None, referencia: datetime
    ) -> None:
        adeudo = self.adeudo_obligatorio_pendiente(id_alumno, referencia)
        if not adeudo:
            return
        if adeudo["clave"] == self.CLAVE_INSCRIPCION:
            if (
                clave_concepto == self.CLAVE_INSCRIPCION
                and (mes is None or mes == adeudo["mes"])
                and (ano is None or ano == adeudo["ano"])
            ):
                return
            raise ValueError(
                f"El alumno tiene pendiente: {adeudo['descripcion']}. "
                f"Debe liquidar primero ese concepto antes de registrar otro pago."
            )
        if (
            clave_concepto == self.CLAVE_MENSUALIDAD
            and mes == adeudo["mes"]
            and ano == adeudo["ano"]
        ):
            return
        raise ValueError(
            f"El alumno tiene pendiente: {adeudo['descripcion']}. "
            f"Debe liquidar primero ese mes antes de registrar otro pago."
        )

    def _validar_reglas_negocio_previas(
        self, id_alumno: int | None, clave_concepto: str,
        mes: int | None, ano: int | None, referencia: datetime
    ) -> None:
        """Valida todo antes de confirmar el pago para evitar pedir confirmación innecesaria."""
        if not id_alumno:
            return
        alumno = self._fetch_one("SELECT estatus, fecha_inscripcion FROM ipr.alumnos WHERE id_alumno = %s", (id_alumno,))
        if not alumno or alumno["estatus"] != "ACTIVO":
            raise ValueError("El alumno no existe o no está ACTIVO.")

        fecha_ins: date | None = alumno["fecha_inscripcion"]
        concepto = self._concepto(clave_concepto)

        if clave_concepto == self.CLAVE_MENSUALIDAD and mes and ano:
            if fecha_ins and (ano, mes) < (fecha_ins.year, fecha_ins.month):
                raise ValueError(
                    f"No se puede cobrar {formato_periodo(mes, ano)} porque el alumno "
                    f"ingresó hasta {formato_periodo(fecha_ins.month, fecha_ins.year)}."
                )
            ya_pagada = self._fetch_one(
                "SELECT 1 FROM ipr.pagos_alumnos WHERE id_alumno=%s AND id_concepto=%s "
                "AND mes_pagado=%s AND ano_pagado=%s AND estatus_pago='PAGADO'",
                (id_alumno, concepto["id_concepto"], mes, ano),
            )
            if ya_pagada:
                raise ValueError(f"La mensualidad de {formato_periodo(mes, ano)} ya fue pagada.")

        if clave_concepto == self.CLAVE_INSCRIPCION:
            mes_eval = mes or referencia.month
            ano_eval = ano or referencia.year
            _, modalidad, etiqueta_mod = self._info_academica_alumno(id_alumno)
            if fecha_ins:
                b_ins_ano, b_ins_ini, _, _, _ = _bloque_calendario(fecha_ins.year, fecha_ins.month, modalidad)
                b_sel_ano, b_sel_ini, _, b_sel_fin, rango_txt = _bloque_calendario(ano_eval, mes_eval, modalidad)
                if (b_sel_ano, b_sel_ini) < (b_ins_ano, b_ins_ini):
                    raise ValueError(
                        f"No se puede cobrar inscripción de {rango_txt} porque es anterior al ingreso del alumno."
                    )
                ya_pagada_ins = self._fetch_one(
                    "SELECT 1 FROM ipr.pagos_alumnos WHERE id_alumno=%s AND id_concepto=%s "
                    "AND ano_pagado=%s AND mes_pagado BETWEEN %s AND %s AND estatus_pago='PAGADO'",
                    (id_alumno, concepto["id_concepto"], b_sel_ano, b_sel_ini, b_sel_fin),
                )
                if ya_pagada_ins:
                    raise ValueError(f"La inscripción del {etiqueta_mod} {rango_txt} ya fue pagada.")

        self._validar_sin_adeudo_previo(id_alumno, clave_concepto, mes, ano, referencia)

    # ---------- cálculo ----------
    def previsualizar(self, clave_concepto: str, mes: int | None, ano: int | None,
                      fecha_pago: datetime | None = None, id_alumno: int | None = None,
                      monto_personalizado: Decimal | None = None) -> CalculoPago:
        referencia = fecha_pago or self.fecha_servidor()
        concepto = self._concepto(clave_concepto)
        permite_editar = clave_concepto in self.CONCEPTOS_MONTO_EDITABLE
        base = (
            Decimal(monto_personalizado)
            if (permite_editar and monto_personalizado is not None)
            else Decimal(concepto["monto_base"])
        )
        if base <= 0:
            raise ValueError("Capture un monto base mayor a $0.00.")

        es_mensualidad = clave_concepto == self.CLAVE_MENSUALIDAD
        es_inscripcion = clave_concepto == self.CLAVE_INSCRIPCION
        aplica_mora = clave_concepto in self.CONCEPTOS_CON_MORA
        if es_mensualidad and not (mes and ano):
            raise ValueError("La mensualidad requiere mes y año.")

        self._validar_reglas_negocio_previas(id_alumno, clave_concepto, mes, ano, referencia)

        if es_inscripcion:
            mes_eval = mes or referencia.month
            ano_eval = ano or referencia.year
        else:
            mes_eval, ano_eval = mes, ano
        inscripcion = self._fecha_inscripcion(id_alumno) if aplica_mora else None
        return self._calculadora().calcular(
            base, mes_eval, ano_eval, referencia, aplica_mora, inscripcion, es_inscripcion=es_inscripcion
        )

    # ---------- operaciones ----------
    def registrar_pago(self, id_alumno: int, clave_concepto: str, id_usuario_recibe: int,
                       mes: int | None = None, ano: int | None = None,
                       observaciones: str | None = None,
                       monto_personalizado: Decimal | None = None) -> dict:
        ahora_servidor = self.fecha_servidor()
        if clave_concepto == self.CLAVE_INSCRIPCION and (not mes or not ano):
            adeudo = self.adeudo_obligatorio_pendiente(id_alumno, ahora_servidor)
            if adeudo and adeudo["clave"] == self.CLAVE_INSCRIPCION:
                mes, ano = adeudo["mes"], adeudo["ano"]
            else:
                mes, ano = ahora_servidor.month, ahora_servidor.year

        calculo = self.previsualizar(
            clave_concepto, mes, ano, ahora_servidor, id_alumno, monto_personalizado=monto_personalizado
        )
        concepto = self._concepto(clave_concepto)

        with self._db.transaccion() as cur:
            cur.execute("SELECT estatus FROM ipr.usuarios WHERE id_usuario = %s", (id_usuario_recibe,))
            usr = cur.fetchone()
            if not usr or not usr["estatus"]:
                raise ValueError("El usuario que recibe el pago no está activo.")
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