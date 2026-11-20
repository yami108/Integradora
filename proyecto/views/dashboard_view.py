import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin


class DashboardView(ttk.Frame, MensajesMixin):
    def __init__(self, parent, nombre: str, rol: str):
        super().__init__(parent, padding=24)
        ttk.Label(self, text=f"Bienvenido(a), {nombre}", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(self, text=f"Rol: {rol}").pack(anchor="w", pady=(0, 20))
        self._botones: dict[str, ttk.Button] = {}
        rejilla = ttk.Frame(self)
        rejilla.pack(anchor="w")
        for i, (clave, texto) in enumerate([("pagos", "Pagos"), ("reportes", "Reportes de pagos"), ("alumnos", "Alumnos"),
                                            ("academico", "Materias y asignaciones"),
                                            ("personal", "Personal"), ("usuarios", "Cuentas de usuario")]):
            b = ttk.Button(rejilla, text=texto, width=22)
            b.grid(row=i // 2, column=i % 2, padx=6, pady=6, ipady=12)
            self._botones[clave] = b
        self.btn_salir = ttk.Button(self, text="Cerrar sesión")
        self.btn_salir.pack(anchor="w", pady=(24, 0))

    def vincular(self, destinos: dict, on_salir):
        for clave, boton in self._botones.items():
            boton.configure(command=lambda c=clave: destinos[c]())
        self.btn_salir.configure(command=on_salir)

    def set_permisos(self, es_admin: bool):
        estado = "normal" if es_admin else "disabled"
        self._botones["usuarios"].configure(state=estado)