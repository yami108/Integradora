import os
import subprocess
import sys
import tempfile
from datetime import datetime
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

MESES_CORTO = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")
NAVY = colors.HexColor("#182D6B")
ORO = colors.HexColor("#F5B800")
GRIS = colors.HexColor("#475569")
FONDO_SUAVE = colors.HexColor("#F1F5F9")
ROJO = colors.HexColor("#C81E2B")


def _dinero(valor) -> str:
    return f"${Decimal(valor):,.2f}"


def _ruta_logo() -> str | None:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for nombre in ("logo-ipr.jpg", "logo-ipr.jpeg", "logo-ipr.png"):
        ruta = os.path.join(base_dir, nombre)
        if os.path.exists(ruta):
            return ruta
    return None


def _partir_linea(texto: str, max_chars: int = 34) -> list[str]:
    palabras = texto.split()
    lineas, actual = [], ""
    for p in palabras:
        if len(actual) + len(p) + (1 if actual else 0) <= max_chars:
            actual = f"{actual} {p}".strip()
        else:
            if actual:
                lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return lineas or [""]


def generar_ticket_pdf(pago: dict, alumno: dict, cajero: str = "") -> str:
    folio_limpio = str(pago.get("folio", "ticket")).replace("/", "-")
    ruta = os.path.join(tempfile.gettempdir(), f"ticket_ipr_{folio_limpio}.pdf")

    ancho = 80 * mm
    margen = 5 * mm
    x_izq = margen
    x_der = ancho - margen
    centro = ancho / 2

    nombre_alumno = f"{alumno.get('primer_apellido', '')} {alumno.get('segundo_apellido') or ''} {alumno.get('nombre', '')}".replace("  ", " ").strip()
    lineas_alumno = _partir_linea(nombre_alumno, 32)
    concepto_txt = str(pago.get("nombre_concepto", ""))
    lineas_concepto = _partir_linea(concepto_txt, 32)
    obs_txt = str(pago.get("observaciones") or "").strip()
    lineas_obs = _partir_linea(f"Obs: {obs_txt}", 34) if obs_txt else []

    es_cancelado = pago.get("estatus_pago") == "CANCELADO"
    logo = _ruta_logo()

    # Altura dinámica ajustada al contenido del ticket
    alto = (138 + (18 if logo else 0) + (len(lineas_alumno) - 1) * 4.2
            + (len(lineas_concepto) - 1) * 4.2 + (len(lineas_obs) * 4.2 + 4 if lineas_obs else 0)
            + (12 if es_cancelado else 0)) * mm

    c = canvas.Canvas(ruta, pagesize=(ancho, alto))
    y = alto - 6 * mm

    # Franja superior institucional
    c.setFillColor(NAVY)
    c.rect(0, alto - 3 * mm, ancho, 3 * mm, fill=1, stroke=0)
    c.setFillColor(ORO)
    c.rect(0, alto - 4.2 * mm, ancho, 1.2 * mm, fill=1, stroke=0)
    y -= 3 * mm

    if logo:
        tam_logo = 14 * mm
        c.drawImage(logo, centro - tam_logo / 2, y - tam_logo, width=tam_logo, height=tam_logo,
                    preserveAspectRatio=True, mask="auto")
        y -= tam_logo + 3.5 * mm

    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(centro, y, "IPR DURANGO")
    y -= 4 * mm
    c.setFillColor(GRIS)
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(centro, y, "COMPROBANTE OFICIAL DE PAGO")
    y -= 5 * mm

    # Caja de Folio y Fecha
    c.setFillColor(FONDO_SUAVE)
    c.roundRect(x_izq, y - 10 * mm, ancho - 2 * margen, 10 * mm, 2 * mm, fill=1, stroke=0)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(x_izq + 2.5 * mm, y - 4.2 * mm, f"FOLIO: {pago.get('folio', '—')}")

    fecha_pago = pago.get("fecha_pago")
    fecha_str = fecha_pago.strftime("%d/%m/%Y %H:%M") if isinstance(fecha_pago, datetime) else str(fecha_pago or "")
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 7.5)
    c.drawString(x_izq + 2.5 * mm, y - 8.2 * mm, f"Fecha: {fecha_str}")
    y -= 14 * mm

    # Datos del Alumno
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(x_izq, y, "DATOS DEL ALUMNO")
    y -= 3.8 * mm
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 8.5)
    for ln in lineas_alumno:
        c.drawString(x_izq, y, ln)
        y -= 4 * mm

    c.setFont("Helvetica", 8)
    c.setFillColor(GRIS)
    grupo_txt = f"{alumno.get('grado_grupo', '')} · {alumno.get('turno', '')}".strip(" ·")
    c.drawString(x_izq, y, f"Matrícula: {alumno.get('matricula', '—')}   |   {grupo_txt}")
    y -= 4.5 * mm

    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setDash(2, 2)
    c.line(x_izq, y, x_der, y)
    c.setDash()
    y -= 4.5 * mm

    # Detalle del Cobro
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(x_izq, y, "CONCEPTO DE PAGO")
    y -= 3.8 * mm
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 8.5)
    for ln in lineas_concepto:
        c.drawString(x_izq, y, ln)
        y -= 4 * mm

    periodo = "Pago único / trámite"
    if pago.get("mes_pagado") and pago.get("ano_pagado"):
        mes_idx = int(pago["mes_pagado"]) - 1
        mes_txt = MESES_CORTO[mes_idx] if 0 <= mes_idx < 12 else str(pago["mes_pagado"])
        periodo = f"{mes_txt} {pago['ano_pagado']}"
    c.setFont("Helvetica", 8)
    c.setFillColor(GRIS)
    c.drawString(x_izq, y, f"Periodo: {periodo}")
    y -= 5 * mm

    # Desglose numérico
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 8.5)
    c.drawString(x_izq, y, "Monto base:")
    c.drawRightString(x_der, y, _dinero(pago.get("monto_base", 0)))
    y -= 4.2 * mm

    c.drawString(x_izq, y, "Recargo por mora:")
    c.drawRightString(x_der, y, _dinero(pago.get("monto_recargo", 0)))
    y -= 5.5 * mm

    # Caja Total Pagado
    c.setFillColor(NAVY)
    c.roundRect(x_izq, y - 7.5 * mm, ancho - 2 * margen, 8.5 * mm, 2 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(x_izq + 2.5 * mm, y - 4.8 * mm, "TOTAL PAGADO")
    c.drawRightString(x_der - 2.5 * mm, y - 4.8 * mm, _dinero(pago.get("monto_total", 0)))
    y -= 11.5 * mm

    if es_cancelado:
        c.setFillColor(ROJO)
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(centro, y, "*** COMPROBANTE CANCELADO ***")
        y -= 5 * mm

    if lineas_obs:
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 7.5)
        for ln in lineas_obs:
            c.drawString(x_izq, y, ln)
            y -= 3.8 * mm
        y -= 1 * mm

    if cajero:
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 7.5)
        c.drawString(x_izq, y, f"Atendió: {cajero}")
        y -= 5 * mm

    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.line(x_izq, y, x_der, y)
    y -= 4.5 * mm
    c.setFillColor(GRIS)
    c.setFont("Helvetica", 7.2)
    c.drawCentredString(centro, y, "Conserve este ticket para cualquier aclaración.")
    y -= 3.5 * mm
    c.setFont("Helvetica-Bold", 7.5)
    c.setFillColor(NAVY)
    c.drawCentredString(centro, y, "¡Gracias por su pago!")

    c.save()
    return ruta


def imprimir_ticket(pago: dict, alumno: dict, cajero: str = "") -> str:
    """Genera el ticket PDF térmico y lo envía a la impresora predeterminada (o lo abre si no hay impresora)."""
    ruta = generar_ticket_pdf(pago, alumno, cajero)
    if sys.platform.startswith("win"):
        try:
            os.startfile(ruta, "print")
        except OSError:
            os.startfile(ruta)
    else:
        subprocess.run(["lp", ruta], check=False)
    return ruta