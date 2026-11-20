from tkinter import messagebox


class MensajesMixin:
    """Cuadros de diálogo comunes; el controlador nunca importa tkinter."""

    def mostrar_info(self, titulo, texto):
        messagebox.showinfo(titulo, texto, parent=self)

    def mostrar_advertencia(self, titulo, texto):
        messagebox.showwarning(titulo, texto, parent=self)

    def mostrar_error(self, titulo, texto):
        messagebox.showerror(titulo, texto, parent=self)

    def confirmar(self, titulo, texto) -> bool:
        return messagebox.askyesno(titulo, texto, parent=self)