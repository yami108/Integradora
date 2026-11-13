from tkinter import messagebox
from model.usuario_model import UsuarioModel


class LoginController:

    def __init__(self, login_view):
        self.login_view = login_view
        self.usuario_model = UsuarioModel()

    def verificar_acceso(self, username, password):
        if not username or not password:
            messagebox.showwarning(
                "Campos vacíos", "Por favor ingresa usuario y contraseña."
            )
            return

        # Consultar en el modelo
        usuario = self.usuario_model.validar_usuario(username, password)

        if usuario:
            messagebox.showinfo(
                "Bienvenido",
                f"Acceso concedido. Rol: {usuario[2]}",  # usuario[2] es el rol
            )
            self.login_view.destruir_ventana()
            # Aquí abrirías la ventana principal (Dashboard)
        else:
            messagebox.showerror(
                "Error de acceso", "Usuario o contraseña incorrectos."
            )