"""Tema visual de IPR Durango: paleta, estilos ttk (tema 'clam') y helpers reutilizables.

Uso: llamar UNA vez a `aplicar_tema(root)`. Las vistas existentes (ttk.Frame, ttk.Treeview, ttk.Entry,
ttk.Combobox, ttk.Notebook, ttk.LabelFrame...) adoptan la apariencia sin cambios; los botones de acción
principal usan style="Primary.TButton", "Dark.TButton" o "Danger.TButton".
"""
import tkinter as tk
from tkinter import ttk

# ---------- paleta ----------
NAVY = "#243E96"
NAVY_OSCURO = "#1D337C"
INK = "#202B3F"
MUTED = "#64748B"
PAGE = "#F6F8FB"
SIDEBAR = "#EEF2F7"
WHITE = "#FFFFFF"
GREEN = "#00875A"
RED = "#B42318"
RED_OSCURO = "#8A1C12"
BORDER = "#DCE4EF"
FIELD = "#EEF2F7"
SELECCION = "#E6EDFF"
FUENTE = "Segoe UI"


def fuente(tamano: int = 9, peso: str = "normal") -> tuple[str, int, str]:
    return (FUENTE, tamano, peso)


# ---------- estilos ttk ----------
def aplicar_tema(root: tk.Misc) -> None:
    root.configure(bg=PAGE)
    root.option_add("*Toplevel.background", PAGE)
    root.option_add("*TCombobox*Listbox.background", WHITE)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", NAVY)
    root.option_add("*TCombobox*Listbox.selectForeground", WHITE)
    root.option_add("*TCombobox*Listbox.font", fuente(9))
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=PAGE, foreground=INK, font=fuente(9))

    # tarjetas: LabelFrame blanco con borde + variantes "Card" para sus hijos
    s.configure("TLabelframe", background=WHITE, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                borderwidth=1, relief="solid")
    s.configure("TLabelframe.Label", background=WHITE, foreground=NAVY, font=fuente(9, "bold"))
    for clase in ("TFrame", "TLabel", "TCheckbutton", "TRadiobutton"):
        s.configure(f"Card.{clase}", background=WHITE)
    s.map("Card.TCheckbutton", background=[("active", WHITE)])

    # campos
    campo = dict(fieldbackground=WHITE, foreground=INK, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                 borderwidth=1)
    s.configure("TEntry", padding=(8, 6), **campo)
    s.configure("TCombobox", padding=(7, 5), arrowcolor=NAVY, **campo)
    s.configure("TSpinbox", padding=(7, 5), arrowcolor=NAVY, **campo)
    for w in ("TEntry", "TCombobox", "TSpinbox"):
        s.map(w, fieldbackground=[("disabled", FIELD), ("readonly", WHITE)], foreground=[("disabled", MUTED)],
              bordercolor=[("focus", NAVY)])
    s.configure("Login.TEntry", padding=(8, 6), fieldbackground=WHITE, foreground=INK, bordercolor=BORDER,
                darkcolor=BORDER, lightcolor=BORDER, borderwidth=1, relief="solid")

    # tablas
    s.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK, rowheight=28,
                bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, font=fuente(9))
    s.configure("Treeview.Heading", background=NAVY, foreground=WHITE, font=fuente(9, "bold"), padding=(8, 8),
                relief="flat")
    s.map("Treeview", background=[("selected", SELECCION)], foreground=[("selected", INK)])
    s.map("Treeview.Heading", background=[("active", NAVY_OSCURO)])

    # botones: secundario (por defecto) + Primary / Dark / Danger
    base = dict(padding=(12, 7), font=fuente(9, "bold"), borderwidth=1, focusthickness=0)
    s.configure("TButton", background=WHITE, foreground=NAVY, bordercolor=BORDER, lightcolor=WHITE,
                darkcolor=WHITE, **base)
    s.map("TButton", background=[("active", SELECCION), ("disabled", FIELD)], foreground=[("disabled", MUTED)])
    s.configure("TMenubutton", background=WHITE, foreground=NAVY, bordercolor=BORDER, padding=(12, 7),
                font=fuente(9, "bold"), arrowcolor=NAVY)
    s.map("TMenubutton", background=[("active", SELECCION), ("disabled", FIELD)])
    for nombre, fondo, activo in (("Primary", NAVY, NAVY_OSCURO), ("Dark", INK, "#111827"),
                                  ("Danger", RED, RED_OSCURO)):
        s.configure(f"{nombre}.TButton", background=fondo, foreground=WHITE, bordercolor=fondo, lightcolor=fondo,
                    darkcolor=fondo, **base)
        s.map(f"{nombre}.TButton", background=[("active", activo), ("disabled", "#B8C2E0")],
              foreground=[("disabled", WHITE)], bordercolor=[("disabled", "#B8C2E0")])

    # pestañas y separadores
    s.configure("TNotebook", background=PAGE, borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", background=SIDEBAR, foreground=MUTED, padding=(16, 8), font=fuente(9, "bold"),
                borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", WHITE)], foreground=[("selected", NAVY)])
    s.configure("TSeparator", background=BORDER)


# ---------- helpers de widgets ----------
_ESTILO_TARJETA = {"TFrame": "Card.TFrame", "TLabel": "Card.TLabel",
                   "TCheckbutton": "Card.TCheckbutton", "TRadiobutton": "Card.TRadiobutton"}


def pintar_tarjetas(raiz: tk.Misc, dentro: bool = False) -> None:
    """Los widgets ttk dentro de un ttk.LabelFrame (tarjeta blanca) toman el fondo blanco de la tarjeta.
    Llamar una vez después de construir cada vista."""
    for hijo in raiz.winfo_children():
        clase = hijo.winfo_class()
        if dentro and clase in _ESTILO_TARJETA:
            try:
                if not str(hijo.cget("style")):
                    hijo.configure(style=_ESTILO_TARJETA[clase])
            except tk.TclError:
                pass
        pintar_tarjetas(hijo, dentro or clase == "TLabelframe")


def tarjeta(parent: tk.Misc, **kwargs) -> tk.Frame:
    """Tarjeta blanca con borde fino."""
    return tk.Frame(parent, bg=WHITE, highlightbackground=BORDER, highlightthickness=1, **kwargs)


def encabezado_modulo(parent: tk.Misc, titulo: str, subtitulo: str = "") -> tk.Frame:
    """Encabezado de módulo (tarjeta con título y subtítulo). Los botones de acción se agregan en `.acciones`."""
    marco = tarjeta(parent, padx=16, pady=12)
    marco.pack(fill="x", pady=(0, 12))
    texto = tk.Frame(marco, bg=WHITE)
    texto.pack(side="left", fill="x", expand=True)
    tk.Label(texto, text=titulo, font=fuente(13, "bold"), bg=WHITE, fg=NAVY).pack(anchor="w")
    if subtitulo:
        tk.Label(texto, text=subtitulo, font=fuente(9), bg=WHITE, fg=MUTED).pack(anchor="w", pady=(3, 0))
    marco.acciones = tk.Frame(marco, bg=WHITE)
    marco.acciones.pack(side="right")
    return marco


def rect_redondeado(canvas: tk.Canvas, x: int, y: int, ancho: int, alto: int, radio: int, color: str) -> None:
    derecha, abajo = x + ancho, y + alto
    canvas.create_rectangle(x + radio, y, derecha - radio, abajo, fill=color, outline="")
    canvas.create_rectangle(x, y + radio, derecha, abajo - radio, fill=color, outline="")
    for ox, oy in ((x, y), (derecha - 2 * radio, y), (x, abajo - 2 * radio), (derecha - 2 * radio, abajo - 2 * radio)):
        canvas.create_oval(ox, oy, ox + 2 * radio, oy + 2 * radio, fill=color, outline="")


class BotonRedondeado(tk.Canvas):
    """Botón con esquinas redondeadas (estilo de la pantalla de acceso)."""

    def __init__(self, parent: tk.Misc, texto: str, ancho: int, alto: int = 44, activo: bool = True,
                 fondo_padre: str = WHITE, command=None):
        super().__init__(parent, width=ancho, height=alto, bg=fondo_padre, highlightthickness=0, cursor="hand2")
        self._ancho, self._alto, self._texto, self._activo = ancho, alto, texto, activo
        self._command = command
        self._dibujar(NAVY if activo else FIELD)
        self.bind("<Button-1>", lambda _e: self._command and self._command())
        self.bind("<Enter>", lambda _e: self._dibujar(NAVY_OSCURO if activo else SELECCION))
        self.bind("<Leave>", lambda _e: self._dibujar(NAVY if activo else FIELD))

    def _dibujar(self, fondo: str) -> None:
        self.delete("all")
        rect_redondeado(self, 0, 0, self._ancho, self._alto, 8, fondo)
        self.create_text(self._ancho // 2, self._alto // 2, text=self._texto, font=fuente(10, "bold"),
                         fill=WHITE if self._activo else NAVY)

    def set_command(self, command) -> None:
        self._command = command