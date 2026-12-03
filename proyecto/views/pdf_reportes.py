"""Exportación de reportes a PDF con reportlab: estilo minimalista limpio."""
import os
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import CondPageBreak, Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NEGRO = colors.HexColor("#111827")
GRIS_OSCURO = colors.HexColor("#374151")
GRIS_MEDIO = colors.HexColor("#6B7280")
GRIS_LINEA = colors.HexColor("#D1D5DB")
GRIS_SUAVE = colors.HexColor("#F9FAFB")
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def _m(x) -> str:
    return f"${x:,.2f}"


def _e(texto) -> str:
    return escape("" if texto is None else str(texto))


def _ruta_logo() -> str | None:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for carpeta in ("assets", ""):
        for nombre in ("logo-ipr.jpg", "logo-ipr.jpeg", "logo-ipr.png"):
            ruta = os.path.join(base_dir, carpeta, nombre) if carpeta else os.path.join(base_dir, nombre)
            if os.path.exists(ruta):
                return ruta
    return None


class _LienzoNumerado(canvas.Canvas):
    """Pie de página minimalista con numeración."""
    texto_pie = ""
    margen_pie = 1.8 * cm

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
            self.setLineWidth(0.5)
            self.line(self.margen_pie, 1.45 * cm, ancho - self.margen_pie, 1.45 * cm)
            self.setFont("Helvetica", 7.5)
            self.setFillColor(GRIS_MEDIO)
            self.drawString(self.margen_pie, 1.05 * cm, self.texto_pie)
            self.drawRightString(ancho - self.margen_pie, 1.05 * cm, f"Página {self._pageNumber} de {total}")
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)


class GeneradorPDF:
    INSTITUCION = "IPR DURANGO"

    def __init__(self):
        base = ParagraphStyle("base", fontName="Helvetica", fontSize=8.5, leading=11, textColor=NEGRO)
        self.st = {
            "inst": ParagraphStyle("inst", parent=base, fontName="Helvetica-Bold", fontSize=8.5,
                                   textColor=GRIS_MEDIO, spaceAfter=1),
            "titulo": ParagraphStyle("titulo", parent=base, fontName="Helvetica-Bold", fontSize=14,
                                     leading=17, textColor=NEGRO),
            "meta": ParagraphStyle("meta", parent=base, fontSize=8, textColor=GRIS_MEDIO),
            "h2": ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=9.5, leading=13,
                                 textColor=NEGRO, spaceBefore=14, spaceAfter=4),
            "celda": ParagraphStyle("celda", parent=base, fontSize=7.8, leading=10, textColor=GRIS_OSCURO),
            "celda_b": ParagraphStyle("celda_b", parent=base, fontName="Helvetica-Bold", fontSize=7.8,
                                      leading=10, textColor=NEGRO),
            "celda_g": ParagraphStyle("celda_g", parent=base, fontSize=7.5, leading=9.5, textColor=GRIS_MEDIO),
            "nota": ParagraphStyle("nota", parent=base, fontName="Helvetica-Oblique", fontSize=7.8, textColor=GRIS_MEDIO),
        }

    # ---------- bloques minimalistas ----------
    def _encabezado(self, titulo: str, generado_por: str, filtros: list[tuple[str, str]], ancho: float) -> list:
        filtros_visibles = [
            f"<b>{_e(k)}:</b> {_e(v)}"
            for k, v in filtros
            if not k.lower().startswith("criterio")
        ]
        izq = [
            Paragraph(self.INSTITUCION, self.st["inst"]),
            Paragraph(_e(titulo), self.st["titulo"]),
            Paragraph(f"Generado el {datetime.now():%d/%m/%Y a las %H:%M}  ·  {_e(generado_por)}", self.st["meta"]),
        ]
        if filtros_visibles:
            izq.append(Spacer(1, 3))
            izq.append(Paragraph("   ·   ".join(filtros_visibles), self.st["celda"]))

        logo_path = _ruta_logo()
        if logo_path:
            try:
                img = Image(logo_path, width=1.4 * cm, height=1.4 * cm, kind="proportional")
                t = Table([[izq, img]], colWidths=[ancho - 1.8 * cm, 1.8 * cm], hAlign="LEFT")
                t.setStyle(TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.9, NEGRO),
                ]))
                return [t, Spacer(1, 8)]
            except Exception:
                pass

        t = Table([[izq]], colWidths=[ancho], hAlign="LEFT")
        t.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LINEBELOW", (0, 0), (-1, -1), 0.9, NEGRO),
        ]))
        return [t, Spacer(1, 8)]

    def _resumen_linea(self, items: list[tuple[str, str]], ancho: float) -> Table:
        """Resumen horizontal limpio sin cajas ni bordes cargados."""
        n = len(items)
        fila_etq = [Paragraph(_e(k.upper()), ParagraphStyle("re", parent=self.st["meta"], fontSize=7)) for k, _ in items]
        fila_val = [Paragraph(f"<b>{_e(v)}</b>", ParagraphStyle("rv", parent=self.st["titulo"], fontSize=11.5))
                    for _, v in items]
        t = Table([fila_etq, fila_val], colWidths=[ancho / n] * n, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, 0), 4),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
            ("TOPPADDING", (0, 1), (-1, 1), 1),
            ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
            ("LINEBELOW", (0, 1), (-1, 1), 0.5, GRIS_LINEA),
        ]))
        return t

    def _tabla(self, encabezados, filas, anchos, numericas=(), extra=(), fila_total=False) -> Table:
        """Tabla abierta minimalista: sin rejilla interior para evitar ruido visual."""
        t = Table([encabezados, *filas], colWidths=anchos, repeatRows=1, hAlign="LEFT")
        estilo = [
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 7.8),
            ("TEXTCOLOR", (0, 0), (-1, 0), NEGRO),
            ("LINEABOVE", (0, 0), (-1, 0), 0.8, NEGRO),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, NEGRO),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 7.8),
            ("TEXTCOLOR", (0, 1), (-1, -1), GRIS_OSCURO),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        for c in numericas:
            estilo.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
        if fila_total:
            estilo += [
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, -1), (-1, -1), NEGRO),
                ("LINEABOVE", (0, -1), (-1, -1), 0.6, GRIS_LINEA),
                ("LINEBELOW", (0, -1), (-1, -1), 0.9, NEGRO),
            ]
        else:
            estilo.append(("LINEBELOW", (0, -1), (-1, -1), 0.6, GRIS_LINEA))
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
        story = self._encabezado("Reporte de adeudos de mensualidades", generado_por, filtros, ancho)
        story += [
            self._resumen_linea([
                ("Alumnos con adeudo", str(totales["alumnos"])),
                ("Meses vencidos", str(totales["meses"])),
                ("Importe base", _m(totales["base"])),
                ("Recargos", _m(totales["recargo"])),
                ("Total por cobrar", _m(totales["total"])),
            ], ancho),
        ]
        if not alumnos:
            story += [Spacer(1, 12), Paragraph("No hay mensualidades vencidas sin pagar con los parámetros indicados.",
                                               s["nota"])]
            doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION}  ·  Reporte de adeudos", margen))
            return

        # --- resumen por grupo ---
        filas = [[f"{g['grupo'].upper()} · {g['turno'].upper()}", str(g["alumnos"]), str(g["meses"]), _m(g["base"]),
                  _m(g["recargo"]), _m(g["total"])] for g in grupos]
        filas.append(["TOTAL", str(totales["alumnos"]), str(totales["meses"]), _m(totales["base"]),
                      _m(totales["recargo"]), _m(totales["total"])])
        story += [
            Paragraph("Resumen por grupo", s["h2"]),
            self._tabla(["Grupo", "Alumnos", "Meses", "Base", "Recargo", "Total"], filas,
                        [5.0 * cm, 2.0 * cm, 2.0 * cm, 2.9 * cm, 2.9 * cm, 3.1 * cm],
                        numericas=(1, 2, 3, 4, 5), fila_total=True),
        ]

        # --- detalle por alumno ---
        filas, extra = [], []
        for a in alumnos:
            idx = len(filas) + 1
            extra += [
                ("BACKGROUND", (0, idx), (-1, idx), GRIS_SUAVE),
                ("FONTNAME", (0, idx), (-1, idx), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, idx), (-1, idx), NEGRO),
            ]
            filas.append([a["matricula"].upper(), Paragraph(_e(a["alumno"].upper()), s["celda_b"]),
                          a["grupo"].upper(), _m(a["base"]), "", _m(a["recargo"]), _m(a["total"])])
            for m in a["meses"]:
                filas.append(["", f"    {MESES[m.mes - 1]} {m.ano}", "", _m(m.base), f"{m.dias_mora} d",
                              _m(m.recargo), _m(m.total)])
        filas.append(["", "TOTAL GENERAL", "", _m(totales["base"]), "", _m(totales["recargo"]), _m(totales["total"])])
        story += [
            Paragraph("Detalle por alumno", s["h2"]),
            self._tabla(["Matrícula", "Alumno / Periodo", "Grupo", "Base", "Atraso", "Recargo", "Total"], filas,
                        [2.3 * cm, 5.0 * cm, 1.9 * cm, 2.4 * cm, 1.5 * cm, 2.4 * cm, 2.4 * cm],
                        numericas=(3, 4, 5, 6), extra=extra, fila_total=True),
        ]
        doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION}  ·  Reporte de adeudos", margen))

    # =====================================================================
    # CORTE DE CAJA
    # =====================================================================
    def corte_caja(self, ruta: str, res: dict, filtros: list[tuple[str, str]], generado_por: str) -> None:
        margen, ancho = 1.5 * cm, 24.9 * cm
        doc = SimpleDocTemplate(ruta, pagesize=landscape(letter), leftMargin=margen, rightMargin=margen,
                                topMargin=1.5 * cm, bottomMargin=1.9 * cm, title="Reporte de ingresos y corte de caja",
                                author=self.INSTITUCION)
        s, ing, can = self.st, res["ingresos"], res["cancelaciones"]
        story = self._encabezado("Reporte de ingresos y corte de caja", generado_por, filtros, ancho)
        story += [
            self._resumen_linea([
                ("Pagos cobrados", str(ing["pagos"])),
                ("Total cobrado", _m(ing["total"])),
                ("Recargos incluidos", _m(ing["recargo"])),
                (f"Cancelaciones ({can['cantidad']})", _m(can["total"])),
                ("Neto en caja", _m(res["neto"])),
            ], ancho),
        ]
        if not res["detalle"]:
            story += [Spacer(1, 12), Paragraph("No hay movimientos en el periodo indicado.", s["nota"])]
            doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION}  ·  Corte de caja", margen))
            return

        # --- Dos tablas compactas lado a lado para ahorrar espacio y evitar repetición ---
        gap = 0.8 * cm
        w_mitad = (ancho - gap) / 2

        filas_u = [[u["usuario"], str(u["pagos"]), _m(u["cancelado"]), _m(u["neto"])] for u in res["por_usuario"]]
        filas_u.append(["TOTAL", str(ing["pagos"]), _m(can["total"]), _m(res["neto"])])
        t_u = self._tabla(
            ["Cajero", "Pagos", "Cancelado", "Neto"],
            filas_u,
            [w_mitad * 0.40, w_mitad * 0.16, w_mitad * 0.22, w_mitad * 0.22],
            numericas=(1, 2, 3),
            fila_total=True,
        )

        filas_c = [[c["concepto"].upper(), str(c["pagos"]), _m(c["cancelado"]), _m(c["neto"])]
                   for c in res["por_concepto"]]
        filas_c.append(["TOTAL", str(ing["pagos"]), _m(can["total"]), _m(res["neto"])])
        t_c = self._tabla(
            ["Concepto", "Pagos", "Cancelado", "Neto"],
            filas_c,
            [w_mitad * 0.44, w_mitad * 0.14, w_mitad * 0.21, w_mitad * 0.21],
            numericas=(1, 2, 3),
            fila_total=True,
        )

        bloque_resumen = Table(
            [
                [Paragraph("Por cajero", s["h2"]), "", Paragraph("Por concepto", s["h2"])],
                [t_u, "", t_c],
            ],
            colWidths=[w_mitad, gap, w_mitad],
            hAlign="LEFT",
        )
        bloque_resumen.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(bloque_resumen)

        # --- Detalle de movimientos ---
        filas, extra = [], []
        for p in res["detalle"]:
            gris = p["movimiento"] != "COBRO"
            est = s["celda_g"] if gris else s["celda"]
            est_b = s["celda_g"] if gris else s["celda_b"]
            periodo = f"{MESES[p['mes_pagado'] - 1]} {p['ano_pagado']}" if p["mes_pagado"] else "—"
            mov = f"<b>{_e(p['movimiento'])}</b>"
            if p["estatus_pago"] == "CANCELADO":
                cuando = (f"{p['fecha_cancelacion']:%d/%m/%Y %H:%M}" if p.get("fecha_cancelacion")
                          else "fecha no registrada")
                mov += f"<br/>Canceló: {_e(p.get('cancelo') or '—')} · {cuando}"
                if p.get("motivo_cancelacion"):
                    mov += f"<br/>Motivo: {_e(p['motivo_cancelacion'])}"
            if gris:
                extra.append(("TEXTCOLOR", (0, len(filas) + 1), (-1, len(filas) + 1), GRIS_MEDIO))
            folio_txt = str(p.get("folio") or "—").upper()
            alumno_txt = f"{p['matricula']} · {p['alumno']}".upper()
            concepto_txt = str(p["nombre_concepto"] or "").upper()
            filas.append([
                Paragraph(_e(folio_txt), est_b),
                f"{p['fecha_pago']:%d/%m/%Y %H:%M}",
                Paragraph(_e(alumno_txt), est),
                Paragraph(_e(concepto_txt), est),
                periodo,
                _m(p["monto_base"]),
                _m(p["monto_recargo"]),
                _m(p["monto_total"]),
                Paragraph(_e(p["username"]), est),
                Paragraph(mov, est),
            ])
        story += [
            CondPageBreak(5 * cm),
            Paragraph("Detalle de movimientos", s["h2"]),
            self._tabla(
                ["Folio", "Fecha y hora", "Alumno", "Concepto", "Periodo", "Base", "Recargo", "Total", "Cajero", "Estado"],
                filas,
                [1.5 * cm, 2.5 * cm, 4.9 * cm, 2.8 * cm, 1.5 * cm, 1.8 * cm, 1.6 * cm, 2.0 * cm, 2.0 * cm, 4.3 * cm],
                numericas=(5, 6, 7),
                extra=extra,
            ),
            Spacer(1, 6),
            Paragraph("Nota: Los cobros y cancelaciones se registran en la fecha en que ocurrieron.", s["nota"]),
        ]
        firmas = Table([
            ["____________________________________", "____________________________________"],
            [f"Elaboró: {generado_por}", "Revisó / Autorizó"],
        ], colWidths=[ancho / 2] * 2, hAlign="LEFT")
        firmas.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("TEXTCOLOR", (0, 1), (-1, 1), GRIS_OSCURO),
        ]))
        story += [Spacer(1, 1.4 * cm), KeepTogether(firmas)]
        doc.build(story, canvasmaker=self._lienzo(f"{self.INSTITUCION}  ·  Corte de caja", margen))