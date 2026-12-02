import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.shell_view import MODULOS, SOLO_ADMIN
from views.theme import NAVY, ORO, PAGE, ROJO, VERDE, WHITE, fuente

TARJETAS_ESTILO = {
    "pagos": (VERDE, "#116631"),
    "alumnos": (NAVY, "#101F4D"),
    "grupos": ("#0F766E", "#0B5852"),
    "academico": ("#D97706", "#B45309"),
    "personal": ("#0284C7", "#0369A1"),
    "usuarios": (ROJO, "#9B1620"),
    "solicitudes": ("#475569", "#334155"),
    "reportes": ("#6D28D9", "#5B21B6"),
}


class DashboardView(ttk.Frame, MensajesMixin):
    COLUMNAS = 2

    def __init__(self, parent, nombre: str, rol: str, es_admin: bool):
        super().__init__(parent, padding=(6, 4))
        self._destinos: dict = {}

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
        bg_principal, bg_franja = TARJETAS_ESTILO.get(clave, (NAVY, "#101F4D"))

        card = tk.Frame(rejilla, bg=bg_principal, cursor="hand2")
        card.grid(row=indice // self.COLUMNAS, column=indice % self.COLUMNAS, sticky="nsew", padx=10, pady=10)

        cuerpo = tk.Frame(card, bg=bg_principal, padx=22, pady=18)
        cuerpo.pack(fill="both", expand=True)

        lbl_tit = tk.Label(cuerpo, text=titulo, font=fuente(15, "bold"), bg=bg_principal, fg=WHITE, anchor="w")
        lbl_tit.pack(side="left", anchor="nw")

        lbl_ico = tk.Label(cuerpo, text=icono, font=("Segoe UI Emoji", 30), bg=bg_principal, fg=WHITE)
        lbl_ico.pack(side="right", anchor="ne")

        franja = tk.Frame(card, bg=bg_franja, padx=22, pady=8)
        franja.pack(fill="x", side="bottom")

        lbl_acc = tk.Label(franja, text="Abrir módulo", font=fuente(9, "bold"), bg=bg_franja, fg=WHITE)
        lbl_acc.pack(side="left")

        lbl_arr = tk.Label(franja, text="›", font=fuente(13, "bold"), bg=bg_franja, fg=ORO)
        lbl_arr.pack(side="right")

        todos = (card, cuerpo, lbl_tit, lbl_ico, franja, lbl_acc, lbl_arr)
        for w in todos:
            w.bind("<Button-1>", lambda _e, c=clave: self._destinos[c]())
            w.bind("<Enter>", lambda _e, f=card, col=bg_franja: f.configure(bg=col))
            w.bind("<Leave>", lambda _e, f=card, col=bg_principal: f.configure(bg=col))

    def vincular(self, destinos: dict):
        self._destinos = destinos