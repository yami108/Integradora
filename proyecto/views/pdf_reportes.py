"""Exportación de reportes a PDF con reportlab: adeudos de mensualidades y corte de caja."""
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

AZUL = colors.HexColor("#1F3864")
AZUL_CLARO = colors.HexColor("#DCE6F5")
GRIS_FILA = colors.HexColor("#F4F6F9")
GRIS_LINEA = colors.HexColor("#C9CED6")
GRIS_TEXTO = colors.HexColor("#6B7280")
ROJO = colors.HexColor("#B00020")
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def _m(x) -> str:
    return f"${x:,.2f}"


def _e(texto) -> str:
    return escape("" if texto is None else str(texto))


class _LienzoNumerado(canvas.Canvas):
    """Lienzo que dibuja el pie con 'Página X de Y' (necesita conocer el total al final)."""
    texto_pie = ""
    margen_pie = 1.5 * cm

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._estados = []

    def showPage(self):
        self._estados.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._estados)
        for estado in self._estados:
            self.__dict__.update(estado)
            ancho = self._pagesize[0]
            self.setStrokeColor(GRIS_LINEA)
            self.line(self.margen_pie, 1.45 * cm, ancho - self.margen_pie, 1.45 * cm)
            self.setFont("Helvetica", 8)
            self.setFillColor(GRIS_TEXTO)
            self.drawString(self.margen_pie, 1.0 * cm, self.texto_pie)
            self.drawRightString(ancho - self.margen_pie, 1.0 * cm, f"Página {self._pageNumber} de {total}")
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)


class GeneradorPDF:
    INSTITUCION = "IPR Durango"

    def __init__(self):
        base = ParagraphStyle("base", fontName="Helvetica", fontSize=9, leading=11)
        self.st = {
            "inst": ParagraphStyle("inst", parent=base, fontName="Helvetica-Bold", fontSize=9, textColor=GRIS_TEXTO),
            "titulo": ParagraphStyle("titulo", parent=base, fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=AZUL),
            "meta": ParagraphStyle("meta", parent=base, fontSize=8.5, textColor=GRIS_TEXTO),
            "h2": ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=11, leading=14,
                                 textColor=AZUL, spaceBefore=12, spaceAfter=4),
            "celda": ParagraphStyle("celda", parent=base, fontSize=8, leading=9.5),
            "celda_b": ParagraphStyle("celda_b", parent=base, fontName="Helvetica-Bold", fontSize=8, leading=9.5),
            "celda_g": ParagraphStyle("celda_g", parent=base, fontSize=8, leading=9.5, textColor=GRIS_TEXTO),
            "etq": ParagraphStyle("etq", parent=base, fontSize=7.5, leading=9, textColor=GRIS_TEXTO, alignment=1),
            "valor": ParagraphStyle("valor", parent=base, fontName="Helvetica-Bold", fontSize=12, leading=15,
                                    textColor=AZUL, alignment=1),
            "nota": ParagraphStyle("nota", parent=base, fontName="Helvetica-Oblique", fontSize=9, textColor=GRIS_TEXTO),
        }

    # ---------- bloques comunes ----------
    def _encabezado(self, titulo: str, generado_por: str) -> list:
        return [Paragraph(self.INSTITUCION.upper(), self.st["inst"]),
                Paragraph(_e(titulo), self.st["titulo"]),
                Paragraph(f"Generado el {datetime.now():%d/%m/%Y a las %H:%M} por {_e(generado_por)}", self.st["meta"]),
                Spacer(1, 6)]

    def _filtros(self, filtros: list[tuple[str, str]], ancho: float) -> Table:
        datos = [[Paragraph(f"<b>{_e(k)}</b>", self.st["celda"]), Paragraph(_e(v), self.st["celda"])] for k, v in filtros]
        t = Table(datos, colWidths=[4.2 * cm, ancho - 4.2 * cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), GRIS_FILA), ("BOX", (0, 0), (-1, -1), 0.5, GRIS_LINEA),
            ("LINEBELOW", (0, 0), (-1, -2), 0.25, GRIS_LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        return t

    def _tarjetas(self, items: list[tuple[str, str]], ancho: float) -> Table:
        n = len(items)
        t = Table([[Paragraph(_e(k), self.st["etq"]) for k, _ in items],
                   [Paragraph(_e(v), self.st["valor"]) for _, v in items]], colWidths=[ancho / n] * n)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), AZUL_CLARO), ("BOX", (0, 0), (-1, -1), 0.5, GRIS_LINEA),
            ("LINEAFTER", (0, 0), (-2, -1), 0.5, colors.white), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        return t

    def _tabla(self, encabezados, filas, anchos, numericas=(), extra=(), zebra=True, fila_total=False) -> Table:
        t = Table([encabezados, *filas], colWidths=anchos, repeatRows=1)
        estilo = [("BACKGROUND", (0, 0), (-1, 0), AZUL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                  ("FONTSIZE", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                  ("GRID", (0, 0), (-1, -1), 0.25, GRIS_LINEA),
                  ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
        if zebra:
            estilo.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_FILA]))
        for c in numericas:
            estilo.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
        if fila_total:
            estilo += [("BACKGROUND", (0, -1), (-1, -1), AZUL_CLARO), ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")]
        t.setStyle(TableStyle([*estilo, *extra]))
        return t

    @staticmethod
    def _lienzo(texto: str, margen: float):
        class Lienzo(_LienzoNumerado):
            texto_pie = texto
            margen_pie = margen
        return Lienzo

    # =====================================================================
    # ADEUDOS
    # =====================================================================
    def adeudos(self, ruta: str, alumnos: list[dict], grupos: list[dict], totales: dict,
                filtros: list[tuple[str, str]], generado_por: str) -> None:
        margen, ancho = 1.8 * cm, 17.9 * cm
        doc = SimpleDocTemplate(ruta, pagesize=letter, leftMargin=margen, rightMargin=margen, topMargin=1.6 * cm,
                                bottomMargin=1.9 * cm, title="Reporte de adeudos de mensualidades",
                                author=self.INSTITUCION)
        s = self.st
        story = self._encabezado("Reporte de adeudos de mensualidades", generado_por)
        story += [Paragraph("Parámetros del reporte", s["h2"]), self._filtros(filtros, ancho),
                  Paragraph("Resumen general", s["h2"]),
                  self._tarjetas([("Alumnos con adeudo", str(totales["alumnos"])),
                                  ("Meses adeudados", str(totales["meses"])),
                                  ("Base", _m(totales["base"])), ("Recargos por mora", _m(totales["recargo"])),
                                  ("TOTAL ADEUDADO", _m(totales["total"]))], ancho)]
        if not alumnos:
            story += [Spacer(1, 12), Paragraph("No hay mensualidades vencidas sin pagar con los parámetros indicados.",
                                               s["nota"])]
            doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION} · Reporte de adeudos", margen))
            return

        # --- resumen por grupo ---
        filas = [[f"{g['grupo']} · {g['turno']}", str(g["alumnos"]), str(g["meses"]), _m(g["base"]),
                  _m(g["recargo"]), _m(g["total"])] for g in grupos]
        filas.append(["TOTAL", str(totales["alumnos"]), str(totales["meses"]), _m(totales["base"]),
                      _m(totales["recargo"]), _m(totales["total"])])
        story += [Paragraph("Resumen por grupo", s["h2"]),
                  self._tabla(["Grupo", "Alumnos", "Meses", "Base", "Recargo", "Total"], filas,
                              [5.0 * cm, 2.0 * cm, 2.0 * cm, 2.9 * cm, 2.9 * cm, 3.1 * cm],
                              numericas=(1, 2, 3, 4, 5), fila_total=True)]

        # --- detalle por alumno ---
        filas, extra = [], []
        for a in alumnos:
            extra += [("BACKGROUND", (0, len(filas) + 1), (-1, len(filas) + 1), AZUL_CLARO),
                      ("FONTNAME", (0, len(filas) + 1), (-1, len(filas) + 1), "Helvetica-Bold")]
            filas.append([a["matricula"], Paragraph(_e(a["alumno"]), s["celda_b"]), a["grupo"], _m(a["base"]), "",
                          _m(a["recargo"]), _m(a["total"])])
            for m in a["meses"]:
                filas.append(["", f"      {MESES[m.mes - 1]} {m.ano}", "", _m(m.base), str(m.dias_mora),
                              _m(m.recargo), _m(m.total)])
        filas.append(["", "TOTAL GENERAL", "", _m(totales["base"]), "", _m(totales["recargo"]), _m(totales["total"])])
        story += [Paragraph("Detalle por alumno", s["h2"]),
                  self._tabla(["Matrícula", "Alumno / periodo", "Grupo", "Base", "Días", "Recargo", "Total"], filas,
                              [2.3 * cm, 5.0 * cm, 1.9 * cm, 2.4 * cm, 1.5 * cm, 2.4 * cm, 2.4 * cm],
                              numericas=(3, 4, 5, 6), extra=extra, zebra=False, fila_total=True)]
        doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION} · Reporte de adeudos", margen))

    # =====================================================================
    # CORTE DE CAJA
    # =====================================================================
    def corte_caja(self, ruta: str, res: dict, filtros: list[tuple[str, str]], generado_por: str) -> None:
        margen, ancho = 1.5 * cm, 24.9 * cm
        doc = SimpleDocTemplate(ruta, pagesize=landscape(letter), leftMargin=margen, rightMargin=margen,
                                topMargin=1.5 * cm, bottomMargin=1.9 * cm, title="Corte de caja",
                                author=self.INSTITUCION)
        s, ing, can = self.st, res["ingresos"], res["cancelaciones"]
        story = self._encabezado("Corte de caja", generado_por)
        story += [Paragraph("Parámetros del reporte", s["h2"]), self._filtros(filtros, ancho),
                  Paragraph("Resumen general", s["h2"]),
                  self._tarjetas([("Cobros del periodo", str(ing["pagos"])), ("Ingresos", _m(ing["total"])),
                                  ("Recargos incluidos", _m(ing["recargo"])),
                                  (f"Cancelaciones ({can['cantidad']})", _m(can["total"])),
                                  ("NETO EN CAJA", _m(res["neto"]))], ancho)]
        if not res["detalle"]:
            story += [Spacer(1, 12), Paragraph("No hay movimientos en el periodo indicado.", s["nota"])]
            doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION} · Corte de caja", margen))
            return

        filas = [[u["usuario"], str(u["pagos"]), _m(u["ingresos"]), str(u["cancelaciones"]), _m(u["cancelado"]),
                  _m(u["neto"])] for u in res["por_usuario"]]
        filas.append(["TOTAL", str(ing["pagos"]), _m(ing["total"]), str(can["cantidad"]), _m(can["total"]), _m(res["neto"])])
        story += [Paragraph("Por usuario que recibe", s["h2"]),
                  self._tabla(["Usuario", "Cobros", "Ingresos", "Cancelaciones", "Cancelado", "Neto"], filas,
                              [6.0 * cm, 2.6 * cm, 4.0 * cm, 3.4 * cm, 4.0 * cm, 4.9 * cm],
                              numericas=(1, 2, 3, 4, 5), fila_total=True)]

        filas = [[c["concepto"], str(c["pagos"]), _m(c["ingresos"]), _m(c["cancelado"]), _m(c["neto"])]
                 for c in res["por_concepto"]]
        filas.append(["TOTAL", str(ing["pagos"]), _m(ing["total"]), _m(can["total"]), _m(res["neto"])])
        story += [Paragraph("Por concepto", s["h2"]),
                  self._tabla(["Concepto", "Cobros", "Ingresos", "Cancelado", "Neto"], filas,
                              [8.0 * cm, 2.6 * cm, 4.8 * cm, 4.8 * cm, 4.7 * cm],
                              numericas=(1, 2, 3, 4), fila_total=True)]

        filas, extra = [], []
        for p in res["detalle"]:
            gris = p["movimiento"] != "COBRO"
            est = s["celda_g"] if gris else s["celda"]
            periodo = f"{p['mes_pagado']:02d}/{p['ano_pagado']}" if p["mes_pagado"] else "—"
            mov = f"<b>{_e(p['movimiento'])}</b>"
            if p["estatus_pago"] == "CANCELADO":
                cuando = (f"{p['fecha_cancelacion']:%d/%m/%Y %H:%M}" if p.get("fecha_cancelacion")
                          else "fecha no registrada")
                mov += f"<br/>Canceló: {_e(p.get('cancelo') or '—')} · {cuando}"
                if p.get("motivo_cancelacion"):
                    mov += f"<br/>Motivo: {_e(p['motivo_cancelacion'])}"
            if gris:
                extra.append(("TEXTCOLOR", (0, len(filas) + 1), (-1, len(filas) + 1), GRIS_TEXTO))
            filas.append([str(p["folio"]), f"{p['fecha_pago']:%d/%m/%Y %H:%M}",
                          Paragraph(f"{_e(p['matricula'])} · {_e(p['alumno'])}", est),
                          Paragraph(_e(p["nombre_concepto"]), est), periodo, _m(p["monto_base"]),
                          _m(p["monto_recargo"]), _m(p["monto_total"]), Paragraph(_e(p["username"]), est),
                          Paragraph(mov, est)])
        story += [CondPageBreak(5 * cm), Paragraph("Detalle de movimientos", s["h2"]),
                  self._tabla(["Folio", "Fecha de pago", "Alumno", "Concepto", "Periodo", "Base", "Recargo", "Total",
                               "Recibió", "Movimiento"], filas,
                              [1.3 * cm, 2.5 * cm, 4.6 * cm, 2.8 * cm, 1.5 * cm, 1.8 * cm, 1.7 * cm, 2.0 * cm,
                               1.9 * cm, 4.8 * cm], numericas=(5, 6, 7), extra=extra),
                  Spacer(1, 4),
                  Paragraph("Ingresos: cobros por fecha de pago. Cancelaciones: por fecha de cancelación, aunque el cobro "
                            "sea de otro día. Neto = ingresos - cancelaciones.", s["nota"])]
        firmas = Table([["______________________________", "______________________________"],
                        [f"Elaboró: {generado_por}", "Revisó"]], colWidths=[ancho / 2] * 2)
        firmas.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("FONTSIZE", (0, 0), (-1, -1), 8),
                                    ("TEXTCOLOR", (0, 1), (-1, 1), GRIS_TEXTO)]))
        story += [Spacer(1, 1.4 * cm), KeepTogether(firmas)]
        doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION} · Corte de caja", margen))