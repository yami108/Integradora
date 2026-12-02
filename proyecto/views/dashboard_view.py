import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.shell_view import MODULOS, SOLO_ADMIN
from views.theme import (BORDER_SUAVE, INK, MUTED, NAVY, ORO, PAGE, ROJO,
                         VERDE, WHITE, fuente, rect_redondeado)

TARJETAS_INFO = {
    "pagos": (VERDE, "#DCFCE7", "Cobro de colegiaturas, inscripciones y emisión de folios."),
    "alumnos": (NAVY, "#DBEAFE", "Expediente escolar, matrículas, grupos y estatus."),
    "grupos": ("#0F766E", "#CCFBF1", "Apertura de grupos, turnos y periodos cuatrimestrales."),
    "academico": ("#D97706", "#FEF3C7", "Catálogo de materias y carga horaria de docentes."),
    "personal": ("#0284C7", "#E0F2FE", "Docentes, directivos, administrativos y expedientes."),
    "usuarios": (ROJO, "#FEE2E2", "Cuentas de acceso al sistema y permisos por rol."),
    "solicitudes": ("#475569", "#F1F5F9", "Autorizaciones de horario extendido para captura."),
    "reportes": ("#6D28D9", "#EDE9FE", "Adeudos por grupo, corte de caja y exportación PDF."),
}


class DashboardView(ttk.Frame, MensajesMixin):
    COLUMNAS = 2

    def __init__(self, parent, nombre: str, rol: str, es_admin: bool):
        super().__init__(parent, padding=(8, 6))
        self._destinos: dict = {}

        encabezado = tk.Frame(self, bg=PAGE)
        encabezado.pack(fill="x", padx=8, pady=(2, 10))
        tk.Label(encabezado, text=f"Bienvenido, {nombre}", font=fuente(14, "bold"),
                 bg=PAGE, fg=INK).pack(anchor="w")
        tk.Label(encabezado, text="Selecciona un módulo para comenzar a trabajar.",
                 font=fuente(9), bg=PAGE, fg=MUTED).pack(anchor="w", pady=(2, 0))

        rejilla = tk.Frame(self, bg=PAGE)
        rejilla.pack(fill="both", expand=True)
        for c in range(self.COLUMNAS):
            rejilla.columnconfigure(c, weight=1, uniform="mosaico")

        visibles = []
        for k, t, icono in MODULOS:
            if k in SOLO_ADMIN and not es_admin:
                continue
            if k == "pagos" and es_admin:
                t = "Tarifas y conceptos"
            elif k == "solicitudes" and not es_admin:
                t = "Solicitar acceso extra"
            visibles.append((k, t, icono))

        filas_totales = (len(visibles) + 1) // self.COLUMNAS
        for r in range(filas_totales):
            rejilla.rowconfigure(r, weight=1, uniform="filas")

        for i, (clave, titulo, icono) in enumerate(visibles):
            self._tile(rejilla, i, clave, titulo, icono)

    def _tile(self, rejilla, indice: int, clave: str, titulo: str, icono: str):
        acento, fondo_icono, desc = TARJETAS_INFO.get(
            clave, (NAVY, "#DBEAFE", "Acceder al módulo.")
        )

        canvas = tk.Canvas(rejilla, bg=PAGE, highlightthickness=0, cursor="hand2")
        canvas.grid(row=indice // self.COLUMNAS, column=indice % self.COLUMNAS,
                    sticky="nsew", padx=8, pady=7)

        estado = {"hover": False}

        def _dibujar(_evento=None):
            canvas.delete("all")
            w = canvas.winfo_width()
            h = canvas.winfo_height()
            if w < 20 or h < 20:
                return
            borde = acento if estado["hover"] else BORDER_SUAVE
            fondo = "#F8FAFC" if estado["hover"] else WHITE

            # Tarjeta con esquinas redondeadas suaves
            rect_redondeado(canvas, 1, 1, w - 2, h - 2, 14, borde)
            rect_redondeado(canvas, 2, 2, w - 4, h - 4, 13, fondo)

            # Pastilla redondeada para el icono
            tam_ico = min(52, max(40, h - 44))
            ix, iy = 20, (h - tam_ico) // 2
            rect_redondeado(canvas, ix, iy, tam_ico, tam_ico, 12, fondo_icono)
            canvas.create_text(ix + tam_ico // 2, iy + tam_ico // 2, text=icono,
                               font=("Segoe UI Emoji", 18), fill=acento)

            # Título y descripción limpia
            tx = ix + tam_ico + 16
            canvas.create_text(tx, h // 2 - 12, text=titulo, font=fuente(12, "bold"),
                               fill=INK, anchor="w")
            canvas.create_text(tx, h // 2 + 12, text=desc, font=fuente(9),
                               fill=MUTED, anchor="w", width=max(140, w - tx - 44))

            # Flecha discreta a la derecha
            canvas.create_text(w - 22, h // 2, text="›", font=fuente(16, "bold"),
                               fill=acento if estado["hover"] else ORO)

        def _entrar(_e):
            estado["hover"] = True
            _dibujar()

        def _salir(_e):
            estado["hover"] = False
            _dibujar()

        canvas.bind("<Configure>", _dibujar)
        canvas.bind("<Enter>", _entrar)
        canvas.bind("<Leave>", _salir)
        canvas.bind("<Button-1>", lambda _e, c=clave: self._destinos[c]())

    def vincular(self, destinos: dict):
        self._destinos = destinos