import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import (BORDER, FIELD, INK, MUTED, NAVY, PAGE, RED, WHITE, BotonRedondeado, fuente,
                         rect_redondeado)


class LoginView(ttk.Frame, MensajesMixin):
    """Acceso: tarjeta centrada con campos redondeados. Sin auto-registro: las cuentas las crea el Administrador."""

    ANCHO, ALTO = 430, 500

    def __init__(self, parent):
        super().__init__(parent)
        self.var_usuario = tk.StringVar()
        self.var_password = tk.StringVar()
        self.var_mostrar = tk.BooleanVar(value=False)

        self.card = tk.Canvas(self, width=self.ANCHO, height=self.ALTO, bg=PAGE, highlightthickness=0)
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        rect_redondeado(self.card, 0, 0, self.ANCHO, self.ALTO, 8, BORDER)
        rect_redondeado(self.card, 1, 1, self.ANCHO - 2, self.ALTO - 2, 8, WHITE)

        c = self.card
        c.create_text(215, 30, text="IPR DURANGO  |  CONTROL ESCOLAR", fill=NAVY, font=fuente(8, "bold"))
        c.create_text(215, 70, text="Bienvenido", fill=INK, font=fuente(25, "bold"))
        c.create_text(215, 108, text="Inicia sesión para continuar", fill=MUTED, font=fuente(10))

        self.entry_usuario = self._campo("Usuario", 144, self.var_usuario)
        self.entry_password = self._campo("Contraseña", 224, self.var_password, show="•")
        self.chk = tk.Checkbutton(c, text="Mostrar contraseña", variable=self.var_mostrar, command=self._alternar,
                                  font=fuente(9), bg=WHITE, fg=MUTED, activebackground=WHITE, selectcolor=WHITE,
                                  cursor="hand2", bd=0, highlightthickness=0)
        self.chk.place(x=31, y=304)
        self._mensaje = c.create_text(32, 340, text="", anchor="nw", width=366, fill=RED, font=fuente(9))
        self.btn_ingresar = BotonRedondeado(c, "Iniciar sesión", 370, 48)
        self.btn_ingresar.place(x=30, y=382)
        c.create_text(215, 462, text="El acceso es solo para personal autorizado.\n"
                                     "Si necesitas una cuenta, solicítala al Administrador.",
                      fill="#8493A1", font=fuente(8), justify="center")
        self.entry_usuario.focus_set()

    def _campo(self, etiqueta: str, y: int, variable: tk.StringVar, show: str = "") -> ttk.Entry:
        self.card.create_text(34, y, text=etiqueta, anchor="nw", fill=INK, font=fuente(10, "bold"))
        rect_redondeado(self.card, 30, y + 23, 370, 44, 11, FIELD)
        entry = ttk.Entry(self.card, style="Login.TEntry", font=fuente(11), textvariable=variable, show=show)
        entry.place(x=42, y=y + 28, width=346, height=34)
        return entry

    def _alternar(self):
        self.entry_password.configure(show="" if self.var_mostrar.get() else "•")

    # ---------- contrato con LoginController ----------
    def vincular(self, ctrl):
        self.btn_ingresar.set_command(ctrl.intentar_login)
        self.entry_usuario.bind("<Return>", lambda e: self.entry_password.focus_set())
        self.entry_password.bind("<Return>", ctrl.intentar_login)

    def credenciales(self) -> tuple[str, str]:
        return self.var_usuario.get().strip(), self.var_password.get()

    def mostrar_mensaje(self, texto: str):
        self.card.itemconfigure(self._mensaje, text=texto)

    def limpiar_password(self):
        self.var_password.set("")
        self.entry_password.focus_set()