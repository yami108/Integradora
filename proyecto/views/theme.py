import os
import re
import tkinter as tk
from datetime import datetime
from decimal import Decimal, InvalidOperation
from tkinter import ttk

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Paleta institucional IPR Durango
NAVY = "#182D6B"
NAVY_OSCURO = "#101F4D"
TOPBAR_BG = "#162A63"
SIDEBAR_BG = "#12214D"
SIDEBAR_HOVER = "#1C3270"
SIDEBAR_ACTIVO = "#25418F"
ORO = "#F5B800"
ROJO = "#C81E2B"
ROJO_OSCURO = "#9B1620"
VERDE = "#15803D"

INK = "#0F172A"
MUTED = "#64748B"
PLACEHOLDER_COLOR = "#94A3B8"
PAGE = "#F4F6F9"
SIDEBAR = "#12214D"
WHITE = "#FFFFFF"
GREEN = "#15803D"
RED = "#C81E2B"
RED_OSCURO = "#9B1620"
BORDER = "#CBD5E1"
FIELD = "#F8FAFC"
SELECCION = "#E0E7FF"
FUENTE = "Segoe UI"


def fuente(tamano: int = 9, peso: str = "normal") -> tuple[str, int, str]:
    return (FUENTE, tamano, peso)


def centrar_ventana(ventana: tk.Toplevel | tk.Tk, padre: tk.Misc | None = None) -> None:
    """Centra cualquier ventana emergente en medio de la ventana principal."""
    try:
        ventana.update_idletasks()
        w = max(ventana.winfo_reqwidth(), ventana.winfo_width())
        h = max(ventana.winfo_reqheight(), ventana.winfo_height())
        if padre is not None and padre.winfo_exists():
            raiz = padre.winfo_toplevel()
            px, py = raiz.winfo_rootx(), raiz.winfo_rooty()
            pw, ph = raiz.winfo_width(), raiz.winfo_height()
            x = px + max(0, (pw - w) // 2)
            y = py + max(0, (ph - h) // 2)
        else:
            x = max(0, (ventana.winfo_screenwidth() - w) // 2)
            y = max(0, (ventana.winfo_screenheight() - h) // 2)
        ventana.geometry(f"+{x}+{y}")
    except tk.TclError:
        pass


def cargar_logo(ancho: int, alto: int):
    if not HAS_PIL:
        return None
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for nombre in ("logo-ipr.jpg", "logo-ipr.jpeg", "logo-ipr.png"):
        ruta = os.path.join(base_dir, nombre)
        if os.path.exists(ruta):
            try:
                img = Image.open(ruta).convert("RGBA")
                img.thumbnail((ancho, alto), Image.Resampling.LANCZOS)
                return ImageTk.PhotoImage(img)
            except Exception:
                return None
    return None


def agregar_placeholder(entry: ttk.Entry, variable: tk.StringVar, texto: str) -> None:
    lbl = tk.Label(entry, text=texto, font=fuente(9), bg=WHITE, fg=PLACEHOLDER_COLOR, cursor="xterm")

    def _actualizar(*_args):
        if variable.get():
            lbl.place_forget()
        else:
            lbl.place(x=9, rely=0.5, anchor="w")

    lbl.bind("<Button-1>", lambda _e: entry.focus_set())
    variable.trace_add("write", _actualizar)
    _actualizar()


_REGLAS_VALIDACION = {
    "letras": (
        re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s.'-]*$"),
        "Solo letras y espacios.",
    ),
    "entero": (
        re.compile(r"^\d*$"),
        "Solo números enteros.",
    ),
    "decimal": (
        re.compile(r"^\d*(\.\d{0,2})?$"),
        "Solo números válidos (ej. 1500.00).",
    ),
    "fecha": (
        re.compile(r"^[\d/]*$"),
        "Formato dd/mm/aaaa.",
    ),
    "hora": (
        re.compile(r"^[\d:]*$"),
        "Formato HH:MM (24 hrs).",
    ),
    "alfanum": (
        re.compile(r"^[A-Za-z0-9]*$"),
        "Solo letras y números.",
    ),
    "clave": (
        re.compile(r"^[A-Za-z0-9_-]*$"),
        "Solo letras, números, '-' o '_'.",
    ),
    "usuario": (
        re.compile(r"^[A-Za-z0-9._-]*$"),
        "Solo letras, números, '.', '-' o '_'.",
    ),
    "texto": (
        re.compile(r"^[^<>\"';\\]*$"),
        "Caracteres no permitidos.",
    ),
}


def vincular_validacion(
    entry: ttk.Entry | ttk.Spinbox,
    variable: tk.StringVar,
    label_error: tk.Label | None = None,
    tipo: str = "texto",
    obligatorio: bool = False,
    min_len: int = 0,
    max_len: int = 0,
    es_fecha: bool = False,
) -> callable:
    """
    Bloquea físicamente cualquier tecla que no corresponda al tipo de campo
    y valida longitud, obligatoriedad y formato de fecha antes de guardar.
    """
    patron, msg_formato = _REGLAS_VALIDACION.get(tipo, _REGLAS_VALIDACION["texto"])

    def _al_teclear(propuesto: str) -> bool:
        if propuesto == "":
            if label_error:
                label_error.configure(text="")
            return True
        if max_len and len(propuesto) > max_len:
            if label_error:
                label_error.configure(text=f"Máximo {max_len} caracteres.")
            return False
        if not patron.match(propuesto):
            if label_error:
                label_error.configure(text=msg_formato)
            entry.bell()
            return False
        if label_error:
            label_error.configure(text="")
        return True

    vcmd = (entry.register(_al_teclear), "%P")
    entry.configure(validate="key", validatecommand=vcmd)

    def _validar(_evento=None) -> bool:
        limpio = variable.get().strip()
        if not limpio:
            if obligatorio:
                if label_error:
                    label_error.configure(text="Campo obligatorio.")
                return False
            if label_error:
                label_error.configure(text="")
            return True

        if not patron.match(limpio):
            if label_error:
                label_error.configure(text=msg_formato)
            return False

        if min_len and len(limpio) < min_len:
            if label_error:
                label_error.configure(text=f"Mínimo {min_len} caracteres.")
            return False

        if es_fecha:
            try:
                datetime.strptime(limpio, "%d/%m/%Y")
            except ValueError:
                if label_error:
                    label_error.configure(text="Fecha inválida (dd/mm/aaaa).")
                return False

        if tipo == "decimal":
            try:
                Decimal(limpio)
            except InvalidOperation:
                if label_error:
                    label_error.configure(text="Monto inválido.")
                return False

        if label_error:
            label_error.configure(text="")
        return True

    entry.bind("<FocusOut>", _validar)
    return _validar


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

    s.configure("TLabelframe", background=WHITE, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                borderwidth=1, relief="solid")
    s.configure("TLabelframe.Label", background=WHITE, foreground=NAVY, font=fuente(9, "bold"))
    for clase in ("TFrame", "TLabel", "TCheckbutton", "TRadiobutton"):
        s.configure(f"Card.{clase}", background=WHITE)
    s.map("Card.TCheckbutton", background=[("active", WHITE)])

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

    s.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK, rowheight=30,
                bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, font=fuente(9))
    s.configure("Treeview.Heading", background=NAVY, foreground=WHITE, font=fuente(9, "bold"), padding=(8, 8),
                relief="flat")
    s.map("Treeview", background=[("selected", SELECCION)], foreground=[("selected", NAVY)])
    s.map("Treeview.Heading", background=[("active", NAVY_OSCURO)])

    base = dict(padding=(12, 7), font=fuente(9, "bold"), borderwidth=1, focusthickness=0)
    s.configure("TButton", background=WHITE, foreground=NAVY, bordercolor=BORDER, lightcolor=WHITE,
                darkcolor=WHITE, **base)
    s.map("TButton", background=[("active", SELECCION), ("disabled", FIELD)], foreground=[("disabled", MUTED)])
    s.configure("TMenubutton", background=WHITE, foreground=NAVY, bordercolor=BORDER, padding=(12, 7),
                font=fuente(9, "bold"), arrowcolor=NAVY)
    s.map("TMenubutton", background=[("active", SELECCION), ("disabled", FIELD)])

    for nombre, fondo, activo in (("Primary", NAVY, NAVY_OSCURO), ("Dark", INK, "#1E293B"),
                                  ("Danger", RED, RED_OSCURO)):
        s.configure(f"{nombre}.TButton", background=fondo, foreground=WHITE, bordercolor=fondo, lightcolor=fondo,
                    darkcolor=fondo, **base)
        s.map(f"{nombre}.TButton", background=[("active", activo), ("disabled", "#94A3B8")],
              foreground=[("disabled", WHITE)], bordercolor=[("disabled", "#94A3B8")])

    s.configure("TNotebook", background=PAGE, borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", background="#E2E8F0", foreground=MUTED, padding=(16, 8), font=fuente(9, "bold"),
                borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", WHITE)], foreground=[("selected", NAVY)])
    s.configure("TSeparator", background=BORDER)


_ESTILO_TARJETA = {"TFrame": "Card.TFrame", "TLabel": "Card.TLabel",
                   "TCheckbutton": "Card.TCheckbutton", "TRadiobutton": "Card.TRadiobutton"}


def pintar_tarjetas(raiz: tk.Misc, dentro: bool = False) -> None:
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
    return tk.Frame(parent, bg=WHITE, highlightbackground=BORDER, highlightthickness=1, **kwargs)


def encabezado_modulo(parent: tk.Misc, titulo: str, subtitulo: str = "") -> tk.Frame:
    """Barra compacta de acciones superiores (sin textos largos redundantes)."""
    marco = tk.Frame(parent, bg=PAGE)
    marco.pack(fill="x", pady=(0, 8))
    marco.acciones = tk.Frame(marco, bg=PAGE)
    marco.acciones.pack(side="right")
    return marco


def rect_redondeado(canvas: tk.Canvas, x: int, y: int, ancho: int, alto: int, radio: int, color: str) -> None:
    derecha, abajo = x + ancho, y + alto
    canvas.create_rectangle(x + radio, y, derecha - radio, abajo, fill=color, outline="")
    canvas.create_rectangle(x, y + radio, derecha, abajo - radio, fill=color, outline="")
    for ox, oy in ((x, y), (derecha - 2 * radio, y), (x, abajo - 2 * radio), (derecha - 2 * radio, abajo - 2 * radio)):
        canvas.create_oval(ox, oy, ox + 2 * radio, oy + 2 * radio, fill=color, outline="")


class BotonRedondeado(tk.Canvas):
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