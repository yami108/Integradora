import os
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime
from decimal import Decimal

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

MESES_CORTO = ("ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC")


def _dinero(valor) -> str:
    return f"${Decimal(valor):,.2f}"


def _limpiar_pos(texto: str) -> str:
    """Convierte a mayúsculas sin acentos ni caracteres especiales que rompen impresoras térmicas POS."""
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFD", str(texto or ""))
        if unicodedata.category(c) != "Mn"
    )
    return sin_acentos.upper().strip()


def _obtener_logo_bn() -> str | None:
    """Convierte el logo institucional a escala de grises para impresión térmica real."""
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for nombre in ("logo-ipr.jpg", "logo-ipr.jpeg", "logo-ipr.png"):
        for carpeta in ("assets", ""):
            ruta = os.path.join(base_dir, carpeta, nombre) if carpeta else os.path.join(base_dir, nombre)
            if os.path.exists(ruta):
                try:
                    ruta_bn = os.path.join(tempfile.gettempdir(), "logo_ipr_termico.png")
                    with Image.open(ruta) as img:
                        img.convert("L").save(ruta_bn, "PNG")
                    return ruta_bn
                except Exception:
                    return ruta
    return None


def _envolver(texto: str, max_chars: int = 38) -> list[str]:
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
    margen = 4.5 * mm
    x_izq = margen
    x_der = ancho - margen
    centro = ancho / 2

    nombre_crudo = f"{alumno.get('primer_apellido', '')} {alumno.get('segundo_apellido') or ''} {alumno.get('nombre', '')}".replace("  ", " ")
    nombre_alumno = _limpiar_pos(nombre_crudo)
    lineas_alumno = _envolver(nombre_alumno, 36)

    concepto_txt = _limpiar_pos(pago.get("nombre_concepto", ""))
    lineas_concepto = _envolver(concepto_txt, 36)

    obs_txt = _limpiar_pos(pago.get("observaciones") or "")
    lineas_obs = _envolver(f"Observaciones: {obs_txt}", 38) if obs_txt else []

    es_cancelado = str(pago.get("estatus_pago", "")).upper() == "CANCELADO"
    logo = _obtener_logo_bn()

    alto = (116 + (16 if logo else 0) + (len(lineas_alumno) - 1) * 3.8
            + (len(lineas_concepto) - 1) * 3.8 + (len(lineas_obs) * 3.8 + 3 if lineas_obs else 0)
            + (10 if es_cancelado else 0)) * mm

    c = canvas.Canvas(ruta, pagesize=(ancho, alto))
    c.setFillColor(colors.black)
    c.setStrokeColor(colors.black)
    y = alto - 6 * mm

    if logo:
        tam_logo = 13 * mm
        c.drawImage(logo, centro - tam_logo / 2, y - tam_logo, width=tam_logo, height=tam_logo,
                    preserveAspectRatio=True, mask="auto")
        y -= tam_logo + 3.5 * mm

    # Encabezado sobrio tipo POS
    c.setFont("Courier-Bold", 11)
    c.drawCentredString(centro, y, "IPR DURANGO")
    y -= 3.8 * mm
    c.setFont("Courier", 8)
    c.drawCentredString(centro, y, "CONTROL ESCOLAR Y CAJA")
    y -= 3.5 * mm
    c.drawCentredString(centro, y, "COMPROBANTE DE PAGO")
    y -= 4.5 * mm

    c.setFont("Courier", 8)
    c.drawCentredString(centro, y, "=" * 40)
    y -= 4.2 * mm

    # Folio y Fecha/Hora exacta del servidor
    fecha_pago = pago.get("fecha_pago")
    if isinstance(fecha_pago, datetime):
        fecha_str = fecha_pago.strftime("%d/%m/%Y")
        hora_str = fecha_pago.strftime("%H:%M:%S")
    else:
        fecha_str = str(fecha_pago or "")
        hora_str = ""

    c.setFont("Courier-Bold", 9)
    c.drawString(x_izq, y, f"FOLIO: {_limpiar_pos(pago.get('folio', '---'))}")
    c.setFont("Courier", 8)
    c.drawRightString(x_der, y, f"FECHA: {fecha_str}")
    y -= 3.8 * mm
    if hora_str:
        c.drawRightString(x_der, y, f"HORA:  {hora_str}")
        y -= 3.8 * mm

    c.drawCentredString(centro, y, "-" * 40)
    y -= 4.2 * mm

    # Datos del Alumno
    c.setFont("Courier-Bold", 8)
    c.drawString(x_izq, y, "ALUMNO:")
    y -= 3.6 * mm
    c.setFont("Courier", 8)
    for ln in lineas_alumno:
        c.drawString(x_izq, y, ln)
        y -= 3.6 * mm

    grupo_txt = _limpiar_pos(f"{alumno.get('grado_grupo', '')} {alumno.get('turno', '')}")
    c.drawString(x_izq, y, f"MATRICULA: {_limpiar_pos(alumno.get('matricula', '---'))}")
    c.drawRightString(x_der, y, f"GRUPO: {grupo_txt}")
    y -= 4.2 * mm

    c.drawCentredString(centro, y, "-" * 40)
    y -= 4.2 * mm

    # Concepto y periodo / ciclo
    c.setFont("Courier-Bold", 8)
    c.drawString(x_izq, y, "CONCEPTO:")
    y -= 3.6 * mm
    c.setFont("Courier", 8)
    for ln in lineas_concepto:
        c.drawString(x_izq, y, ln)
        y -= 3.6 * mm

    ciclo = _limpiar_pos(alumno.get("ciclo_escolar") or alumno.get("anio_escolar") or "")
    if pago.get("mes_pagado") and pago.get("ano_pagado"):
        mes_idx = int(pago["mes_pagado"]) - 1
        mes_txt = MESES_CORTO[mes_idx] if 0 <= mes_idx < 12 else str(pago["mes_pagado"])
        periodo = f"{mes_txt} {pago['ano_pagado']}"
    elif ciclo:
        periodo = f"CICLO {ciclo}"
    elif isinstance(fecha_pago, datetime):
        periodo = f"{MESES_CORTO[fecha_pago.month - 1]} {fecha_pago.year}"
    else:
        periodo = "TRAMITE UNICO"

    c.drawString(x_izq, y, f"PERIODO: {periodo}")
    y -= 4.5 * mm

    c.drawCentredString(centro, y, "-" * 40)
    y -= 4.5 * mm

    # Importes alineados a la derecha
    c.setFont("Courier", 8.5)
    c.drawString(x_izq, y, "IMPORTE BASE")
    c.drawRightString(x_der, y, _dinero(pago.get("monto_base", 0)))
    y -= 4 * mm

    c.drawString(x_izq, y, "RECARGO MORA")
    c.drawRightString(x_der, y, _dinero(pago.get("monto_recargo", 0)))
    y -= 4.2 * mm

    c.setFont("Courier", 8)
    c.drawCentredString(centro, y, "=" * 40)
    y -= 4.5 * mm

    c.setFont("Courier-Bold", 10.5)
    c.drawString(x_izq, y, "TOTAL MXN")
    c.drawRightString(x_der, y, _dinero(pago.get("monto_total", 0)))
    y -= 4.5 * mm

    c.setFont("Courier", 8)
    c.drawCentredString(centro, y, "=" * 40)
    y -= 4.5 * mm

    if es_cancelado:
        c.setFont("Courier-Bold", 9)
        c.drawCentredString(centro, y, "*** PAGO CANCELADO ***")
        y -= 4.5 * mm

    if lineas_obs:
        c.setFont("Courier", 7.5)
        for ln in lineas_obs:
            c.drawString(x_izq, y, ln)
            y -= 3.6 * mm
        y -= 1.5 * mm

    if cajero:
        c.setFont("Courier", 7.5)
        c.drawString(x_izq, y, f"CAJERO: {_limpiar_pos(cajero)}")
        y -= 4.5 * mm

    c.setFont("Courier", 7.5)
    c.drawCentredString(centro, y, "CONSERVE ESTE COMPROBANTE")
    y -= 3.5 * mm
    c.drawCentredString(centro, y, "GRACIAS POR SU PAGO")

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