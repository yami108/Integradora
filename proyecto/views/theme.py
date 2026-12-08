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

# Paleta institucional IPR Durango (limpia, sobria y con mejor contraste)
NAVY = "#1E3A8A"
NAVY_OSCURO = "#172554"
NAVY_CLARO = "#2563EB"
TOPBAR_BG = "#172554"
SIDEBAR_BG = "#15224B"
SIDEBAR_HOVER = "#1E3370"
SIDEBAR_ACTIVO = "#27438F"
ORO = "#F59E0B"
ROJO = "#DC2626"
ROJO_OSCURO = "#991B1B"
VERDE = "#15803D"

INK = "#0F172A"
MUTED = "#64748B"
PLACEHOLDER_COLOR = "#94A3B8"
PAGE = "#F1F5F9"
SIDEBAR = "#15224B"
WHITE = "#FFFFFF"
GREEN = "#15803D"
RED = "#DC2626"
RED_OSCURO = "#991B1B"
BORDER = "#CBD5E1"
BORDER_SUAVE = "#E2E8F0"
FIELD = "#F8FAFC"
FILA_PAR = "#F8FAFC"
SELECCION = "#DBEAFE"
FUENTE = "Segoe UI"


def fuente(tamano: int = 9, peso: str = "normal") -> tuple[str, int, str]:
    return (FUENTE, tamano, peso)


def centrar_ventana(ventana: tk.Toplevel | tk.Tk, padre: tk.Misc | None = None) -> None:
    """Centra cualquier ventana emergente exactamente en medio de la ventana principal o pantalla."""
    try:
        ventana.update_idletasks()
        w = max(ventana.winfo_reqwidth(), ventana.winfo_width())
        h = max(ventana.winfo_reqheight(), ventana.winfo_height())
        sw = ventana.winfo_screenwidth()
        sh = ventana.winfo_screenheight()

        if padre is not None and padre.winfo_exists():
            raiz = padre.winfo_toplevel()
            raiz.update_idletasks()
            px, py = raiz.winfo_rootx(), raiz.winfo_rooty()
            pw, ph = raiz.winfo_width(), raiz.winfo_height()
            if pw > 200 and ph > 200:
                x = px + (pw - w) // 2
                y = py + (ph - h) // 2
            else:
                x = (sw - w) // 2
                y = (sh - h) // 2
        else:
            x = (sw - w) // 2
            y = (sh - h) // 2

        x = max(12, min(x, sw - w - 12))
        y = max(12, min(y, sh - h - 48))
        ventana.geometry(f"+{x}+{y}")
    except tk.TclError:
        pass


def aplicar_cebra(tree: ttk.Treeview) -> None:
    """Aplica filas alternadas suaves para mejorar la lectura de tablas."""
    tree.tag_configure("par", background=FILA_PAR)
    tree.tag_configure("impar", background=WHITE)


def cargar_logo(ancho: int, alto: int):
    if not HAS_PIL:
        return None
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for carpeta in ("assets", ""):
        for nombre in ("logo-ipr.jpg", "logo-ipr.jpeg", "logo-ipr.png"):
            ruta = os.path.join(base_dir, carpeta, nombre) if carpeta else os.path.join(base_dir, nombre)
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
        re.compile(r"^[A-Za-z0-9/_-]*$"),
        "Solo letras, números, '/', '-' o '_'.",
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


def _fecha_parcial_posible(texto: str) -> tuple[bool, str]:
    """Valida mientras el usuario escribe una fecha dd/mm/aaaa e impide días/meses imposibles."""
    if len(texto) > 10:
        return False, "Máximo 10 caracteres (dd/mm/aaaa)."
    partes = texto.split("/")
    if len(partes) > 3:
        return False, "Formato dd/mm/aaaa."

    dia_s = partes[0]
    if len(dia_s) > 2 or (dia_s and not dia_s.isdigit()):
        return False, "Día inválido."
    if len(dia_s) == 1 and int(dia_s) > 3:
        return False, "El día no puede empezar con mayor a 3."
    if len(dia_s) == 2:
        dia = int(dia_s)
        if dia < 1 or dia > 31:
            return False, "Día inválido (01 a 31)."

    if len(partes) >= 2:
        mes_s = partes[1]
        if len(mes_s) > 2 or (mes_s and not mes_s.isdigit()):
            return False, "Mes inválido."
        if len(mes_s) == 1 and int(mes_s) > 1:
            return False, "El mes debe ir de 01 a 12."
        if len(mes_s) == 2:
            mes = int(mes_s)
            if mes < 1 or mes > 12:
                return False, "Mes inválido (01 a 12)."
            dia = int(dia_s)
            max_dias = {1: 31, 2: 29, 3: 31, 4: 30, 5: 31, 6: 30,
                        7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}[mes]
            if dia > max_dias:
                return False, f"Ese mes no tiene día {dia:02d}."

    if len(partes) == 3:
        anio_s = partes[2]
        if len(anio_s) > 4 or (anio_s and not anio_s.isdigit()):
            return False, "Año inválido."
        if len(anio_s) == 4:
            try:
                datetime.strptime(texto, "%d/%m/%Y")
            except ValueError:
                return False, "Esa fecha no existe en el calendario."

    return True, ""


def _hora_parcial_posible(texto: str) -> tuple[bool, str]:
    """Valida mientras el usuario escribe una hora HH:MM de 24 horas (acepta hasta 24:00)."""
    if len(texto) > 5:
        return False, "Máximo 5 caracteres (HH:MM)."
    partes = texto.split(":")
    if len(partes) > 2:
        return False, "Formato HH:MM."

    hora_s = partes[0]
    if len(hora_s) > 2 or (hora_s and not hora_s.isdigit()):
        return False, "Hora inválida."
    if len(hora_s) == 1 and int(hora_s) > 2:
        return False, "La hora debe ir de 00 a 24."
    if len(hora_s) == 2 and int(hora_s) > 24:
        return False, "La hora no puede pasar de 24."

    if len(partes) == 2:
        min_s = partes[1]
        if len(min_s) > 2 or (min_s and not min_s.isdigit()):
            return False, "Minutos inválidos."
        if len(min_s) >= 1 and int(hora_s) == 24 and any(c != "0" for c in min_s):
            return False, "Después de 24:00 use 00:xx."
        if len(min_s) == 1 and int(min_s) > 5:
            return False, "Los minutos van de 00 a 59."
        if len(min_s) == 2 and int(min_s) > 59:
            return False, "Minutos inválidos (00 a 59)."

    return True, ""


def vincular_validacion(
    entry: ttk.Entry | ttk.Spinbox,
    variable: tk.StringVar,
    label_error: tk.Label | None = None,
    tipo: str = "texto",
    obligatorio: bool = False,
    min_len: int = 0,
    max_len: int = 0,
    es_fecha: bool = False,
    es_hora: bool = False,
) -> callable:
    """
    Bloquea físicamente cualquier tecla que no corresponda al tipo de campo,
    pone diagonales/dos puntos automáticos en fechas/horas y valida antes de guardar.
    """
    patron, msg_formato = _REGLAS_VALIDACION.get(tipo, _REGLAS_VALIDACION["texto"])
    actualizando_auto = False

    def _al_teclear(propuesto: str, accion: str) -> bool:
        if actualizando_auto:
            return True
        if propuesto == "":
            if label_error:
                label_error.configure(text="")
            return True
        if es_fecha:
            ok, msg = _fecha_parcial_posible(propuesto)
            if not ok:
                if label_error:
                    label_error.configure(text=msg)
                entry.bell()
                return False
            if label_error:
                label_error.configure(text="")
            if accion == "1" and len(propuesto) in (2, 5) and not propuesto.endswith("/"):
                def _poner_barra():
                    nonlocal actualizando_auto
                    actualizando_auto = True
                    try:
                        val = variable.get()
                        if len(val) in (2, 5) and not val.endswith("/"):
                            variable.set(val + "/")
                            entry.icursor("end")
                    finally:
                        actualizando_auto = False
                entry.after_idle(_poner_barra)
            return True

        if es_hora:
            ok, msg = _hora_parcial_posible(propuesto)
            if not ok:
                if label_error:
                    label_error.configure(text=msg)
                entry.bell()
                return False
            if label_error:
                label_error.configure(text="")
            if accion == "1" and len(propuesto) == 2 and not propuesto.endswith(":"):
                def _poner_dos_puntos():
                    nonlocal actualizando_auto
                    actualizando_auto = True
                    try:
                        val = variable.get()
                        if len(val) == 2 and not val.endswith(":"):
                            variable.set(val + ":")
                            entry.icursor("end")
                    finally:
                        actualizando_auto = False
                entry.after_idle(_poner_dos_puntos)
            return True

        if max_len and len(propuesto) > max_len:
            if label_error:
                label_error.configure(text=f"Máximo {max_len} caracteres.")
            entry.bell()
            return False
        if not patron.match(propuesto):
            if label_error:
                label_error.configure(text=msg_formato)
            entry.bell()
            return False
        if label_error:
            label_error.configure(text="")
        return True

    vcmd = (entry.register(_al_teclear), "%P", "%d")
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

        if es_hora and limpio.isdigit() and len(limpio) in (3, 4):
            dig = limpio.zfill(4)
            limpio = f"{dig[:2]}:{dig[2:]}"
            variable.set(limpio)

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

        if es_hora and limpio != "24:00":
            try:
                datetime.strptime(limpio, "%H:%M")
            except ValueError:
                if label_error:
                    label_error.configure(text="Hora inválida (HH:MM).")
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

    s.configure("TLabelframe", background=WHITE, bordercolor=BORDER_SUAVE, lightcolor=BORDER_SUAVE,
                darkcolor=BORDER_SUAVE, borderwidth=1, relief="solid")
    s.configure("TLabelframe.Label", background=WHITE, foreground=NAVY, font=fuente(9, "bold"))
    for clase in ("TFrame", "TLabel", "TCheckbutton", "TRadiobutton"):
        s.configure(f"Card.{clase}", background=WHITE)
    s.map("Card.TCheckbutton", background=[("active", WHITE)])

    campo = dict(fieldbackground=WHITE, foreground=INK, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                 borderwidth=1)
    s.configure("TEntry", padding=(9, 6), **campo)
    s.configure("TCombobox", padding=(8, 5), arrowcolor=NAVY, **campo)
    s.configure("TSpinbox", padding=(8, 5), arrowcolor=NAVY, **campo)
    for w in ("TEntry", "TCombobox", "TSpinbox"):
        s.map(w, fieldbackground=[("disabled", FIELD), ("readonly", WHITE)], foreground=[("disabled", MUTED)],
              bordercolor=[("focus", NAVY_CLARO)])
    s.configure("Login.TEntry", padding=(9, 6), fieldbackground=WHITE, foreground=INK, bordercolor=BORDER,
                darkcolor=BORDER, lightcolor=BORDER, borderwidth=1, relief="solid")

    s.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK, rowheight=32,
                bordercolor=BORDER_SUAVE, lightcolor=BORDER_SUAVE, darkcolor=BORDER_SUAVE, font=fuente(9))
    s.configure("Treeview.Heading", background=NAVY, foreground=WHITE, font=fuente(9, "bold"), padding=(10, 9),
                relief="flat")
    s.map("Treeview", background=[("selected", SELECCION)], foreground=[("selected", NAVY_OSCURO)])
    s.map("Treeview.Heading", background=[("active", NAVY_OSCURO)])

    base = dict(padding=(14, 7), font=fuente(9, "bold"), borderwidth=1, focusthickness=0)
    s.configure("TButton", background=WHITE, foreground=NAVY, bordercolor=BORDER, lightcolor=WHITE,
                darkcolor=WHITE, **base)
    s.map("TButton", background=[("active", SELECCION), ("disabled", FIELD)], foreground=[("disabled", MUTED)])
    s.configure("TMenubutton", background=WHITE, foreground=NAVY, bordercolor=BORDER, padding=(14, 7),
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
    s.configure("TSeparator", background=BORDER_SUAVE)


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
    return tk.Frame(parent, bg=WHITE, highlightbackground=BORDER_SUAVE, highlightthickness=1, **kwargs)


def encabezado_modulo(parent: tk.Misc, titulo: str, subtitulo: str = "") -> tk.Frame:
    """Barra compacta de acciones superiores."""
    marco = tk.Frame(parent, bg=PAGE)
    marco.pack(fill="x", pady=(0, 8))
    if subtitulo:
        tk.Label(marco, text=subtitulo, font=fuente(9), bg=PAGE, fg=MUTED).pack(side="left", pady=4)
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
        rect_redondeado(self, 0, 0, self._ancho, self._alto, 10, fondo)
        self.create_text(self._ancho // 2, self._alto // 2, text=self._texto, font=fuente(10, "bold"),
                         fill=WHITE if self._activo else NAVY)

    def set_command(self, command) -> None:
        self._command = command