import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin


class LoginView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=30)
        self.var_usuario = tk.StringVar()
        self.var_password = tk.StringVar()
        self.var_mensaje = tk.StringVar()
        self._construir()

    def _construir(self):
        caja = ttk.Frame(self)
        caja.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(caja, text="IPR Durango", font=("Segoe UI", 20, "bold")).grid(row=0, column=0, pady=(0, 2))
        ttk.Label(caja, text="Control escolar y financiero").grid(row=1, column=0, pady=(0, 18))
        ttk.Label(caja, text="Usuario").grid(row=2, column=0, sticky="w")
        self.entry_usuario = ttk.Entry(caja, textvariable=self.var_usuario, width=32)
        self.entry_usuario.grid(row=3, column=0, pady=(0, 10))
        ttk.Label(caja, text="Contraseña").grid(row=4, column=0, sticky="w")
        self.entry_password = ttk.Entry(caja, textvariable=self.var_password, show="•", width=32)
        self.entry_password.grid(row=5, column=0, pady=(0, 10))
        self.btn_ingresar = ttk.Button(caja, text="Ingresar")
        self.btn_ingresar.grid(row=6, column=0, sticky="ew", pady=(4, 8))
        ttk.Label(caja, textvariable=self.var_mensaje, foreground="#b00020",
                  wraplength=260, justify="center").grid(row=7, column=0)
        self.entry_usuario.focus_set()

    def vincular(self, ctrl):
        self.btn_ingresar.configure(command=ctrl.intentar_login)
        self.entry_usuario.bind("<Return>", lambda e: self.entry_password.focus_set())
        self.entry_password.bind("<Return>", ctrl.intentar_login)

    def credenciales(self) -> tuple[str, str]:
        return self.var_usuario.get().strip(), self.var_password.get()

    def mostrar_mensaje(self, texto: str):
        self.var_mensaje.set(texto)

    def limpiar_password(self):
        self.var_password.set("")
        self.entry_password.focus_set()