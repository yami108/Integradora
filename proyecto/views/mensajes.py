import tkinter as tk
from tkinter import messagebox

from views.theme import centrar_ventana


class MensajesMixin:
    """Cuadros de diálogo comunes y centrado automático para ventanas hijas (Toplevel)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if isinstance(self, tk.Toplevel):
            self.after_idle(lambda: centrar_ventana(self, self.master))

    def mostrar_info(self, titulo, texto):
        messagebox.showinfo(titulo, texto, parent=self)

    def mostrar_advertencia(self, titulo, texto):
        messagebox.showwarning(titulo, texto, parent=self)

    def mostrar_error(self, titulo, texto):
        messagebox.showerror(titulo, texto, parent=self)

    def confirmar(self, titulo, texto) -> bool:
        return messagebox.askyesno(titulo, texto, parent=self)