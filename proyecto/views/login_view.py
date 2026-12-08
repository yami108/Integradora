import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import (BORDER, FIELD, INK, MUTED, NAVY, ORO, PAGE, RED, SIDEBAR_BG, WHITE,
                         BotonRedondeado, cargar_logo, fuente, rect_redondeado)


class LoginView(ttk.Frame, MensajesMixin):
    ANCHO, ALTO = 440, 560

    def __init__(self, parent):
        super().__init__(parent)
        self.var_usuario = tk.StringVar()
        self.var_password = tk.StringVar()
        self.var_mostrar = tk.BooleanVar(value=False)
        self._bloqueado = False
        self._logo = cargar_logo(84, 84)

        self.card = tk.Canvas(self, width=self.ANCHO, height=self.ALTO, bg=PAGE, highlightthickness=0)
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        rect_redondeado(self.card, 0, 0, self.ANCHO, self.ALTO, 10, BORDER)
        rect_redondeado(self.card, 1, 1, self.ANCHO - 2, self.ALTO - 2, 10, WHITE)

        # Franja superior institucional
        self.card.create_rectangle(1, 1, self.ANCHO - 1, 8, fill=SIDEBAR_BG, outline="")
        self.card.create_rectangle(1, 8, self.ANCHO - 1, 12, fill=ORO, outline="")

        c = self.card
        if self._logo:
            c.create_image(220, 64, image=self._logo)
            y_base = 122
        else:
            c.create_text(220, 44, text="IPR DURANGO  |  CONTROL ESCOLAR", fill=NAVY, font=fuente(9, "bold"))
            y_base = 80

        c.create_text(220, y_base, text="IPR Durango", fill=INK, font=fuente(20, "bold"))
        c.create_text(220, y_base + 28, text="Sistema de Control Escolar y Pagos", fill=MUTED, font=fuente(9))

        y_usr = y_base + 62
        self.entry_usuario = self._campo("Usuario", y_usr, self.var_usuario)
        self.entry_password = self._campo("Contraseña", y_usr + 78, self.var_password, show="•")

        self.chk = tk.Checkbutton(c, text="Mostrar contraseña", variable=self.var_mostrar, command=self._alternar,
                                  font=fuente(9), bg=WHITE, fg=MUTED, activebackground=WHITE, selectcolor=WHITE,
                                  cursor="hand2", bd=0, highlightthickness=0)
        self.chk.place(x=34, y=y_usr + 156)

        self._mensaje = c.create_text(35, y_usr + 188, text="", anchor="nw", width=370, fill=RED, font=fuente(9, "bold"))
        self.btn_ingresar = BotonRedondeado(c, "Iniciar sesión", 370, 46)
        self.btn_ingresar.place(x=35, y=y_usr + 226)

        c.create_text(220, self.ALTO - 28,
                      text="Horario habitual: 07:00 a 15:00 hrs.\nFuera de horario requiere autorización del Administrador.",
                      fill="#64748B", font=fuente(8), justify="center")
        self.entry_usuario.focus_set()

    def _campo(self, etiqueta: str, y: int, variable: tk.StringVar, show: str = "") -> ttk.Entry:
        self.card.create_text(36, y, text=etiqueta, anchor="nw", fill=INK, font=fuente(9, "bold"))
        rect_redondeado(self.card, 34, y + 21, 372, 42, 8, FIELD)
        entry = ttk.Entry(self.card, style="Login.TEntry", font=fuente(10), textvariable=variable, show=show)
        entry.place(x=44, y=y + 26, width=352, height=32)
        return entry

    def _alternar(self):
        self.entry_password.configure(show="" if self.var_mostrar.get() else "•")

    def vincular(self, ctrl):
        self._ctrl = ctrl
        self.btn_ingresar.set_command(ctrl.intentar_login)
        self.entry_usuario.bind("<Return>", lambda e: self.entry_password.focus_set())
        self.entry_password.bind("<Return>", ctrl.intentar_login)

    def set_bloqueado(self, bloqueado: bool, mensaje: str = ""):
        self._bloqueado = bloqueado
        estado = "disabled" if bloqueado else "normal"
        self.entry_usuario.configure(state=estado)
        self.entry_password.configure(state=estado)
        self.mostrar_mensaje(mensaje)
        if not bloqueado:
            self.entry_usuario.focus_set()

    def credenciales(self) -> tuple[str, str]:
        return self.var_usuario.get().strip(), self.var_password.get()

    def mostrar_mensaje(self, texto: str):
        self.card.itemconfigure(self._mensaje, text=texto)

    def limpiar_password(self):
        self.var_password.set("")
        self.entry_password.focus_set()