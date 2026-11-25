import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.shell_view import MODULOS, SOLO_ADMIN
from views.theme import BORDER, INK, MUTED, NAVY, PAGE, WHITE, fuente, tarjeta


class DashboardView(ttk.Frame, MensajesMixin):
    """Página de Inicio: saludo y tarjetas de acceso a los módulos permitidos por el rol."""

    COLUMNAS = 3

    def __init__(self, parent, nombre: str, rol: str, es_admin: bool):
        super().__init__(parent, padding=(10, 6))
        self._destinos: dict = {}
        tk.Label(self, text=f"¡Hola, {nombre}!", font=fuente(24, "bold"), bg=PAGE, fg=INK, anchor="w").pack(
            anchor="w", pady=(6, 4))
        tk.Label(self, text=f"Sesión como {rol}. Selecciona un módulo para comenzar.", font=fuente(11),
                 bg=PAGE, fg=MUTED, anchor="w").pack(anchor="w", pady=(0, 22))
        rejilla = tk.Frame(self, bg=PAGE)
        rejilla.pack(fill="both", expand=True, anchor="n")
        for c in range(self.COLUMNAS):
            rejilla.columnconfigure(c, weight=1, uniform="tarjetas")
        for i, (clave, titulo, descripcion) in enumerate(MODULOS):
            restringido = clave in SOLO_ADMIN and not es_admin
            self._tarjeta(rejilla, i, clave, titulo, descripcion, restringido)

    def _tarjeta(self, rejilla, indice: int, clave: str, titulo: str, descripcion: str, restringido: bool):
        t = tarjeta(rejilla, padx=18, pady=16)
        t.grid(row=indice // self.COLUMNAS, column=indice % self.COLUMNAS, sticky="nsew", padx=8, pady=8)
        color_titulo = "#A0AEC0" if restringido else NAVY
        etiquetas = [
            tk.Label(t, text=titulo, font=fuente(12, "bold"), bg=WHITE, fg=color_titulo, anchor="w"),
            tk.Label(t, text="Solo el Administrador" if restringido else descripcion, font=fuente(9), bg=WHITE,
                     fg="#A0AEC0" if restringido else MUTED, anchor="w", justify="left", wraplength=230)]
        etiquetas[0].pack(anchor="w")
        etiquetas[1].pack(anchor="w", pady=(6, 0))
        if restringido:
            return
        t.configure(cursor="hand2")
        for w in (t, *etiquetas):
            w.configure(cursor="hand2")
            w.bind("<Button-1>", lambda _e, c=clave: self._destinos[c]())
            w.bind("<Enter>", lambda _e, f=t: f.configure(highlightbackground=NAVY))
            w.bind("<Leave>", lambda _e, f=t: f.configure(highlightbackground=BORDER))

    def vincular(self, destinos: dict):
        self._destinos = destinos