import tkinter as tk
from tkinter import ttk
from controllers.login_controller import LoginController


class LoginView:

    def __init__(self, root):
        self.root = root
        self.root.title("IPR Durango - Iniciar Sesión")
        self.root.geometry("400x350")
        self.root.config(bg="#f3e8ff")  # Fondo con tono morado claro minimalista

        self.controller = LoginController(self)

        # Título
        titulo = tk.Label(
            root,
            text="Sistema IPR Durango",
            font=("Arial", 16, "bold"),
            bg="#f3e8ff",
            fg="#581c87",
        )
        titulo.pack(pady=20)

        # Usuario
        lbl_usuario = tk.Label(
            root, text="Usuario:", bg="#f3e8ff", fg="#3b0764", font=("Arial", 10)
        )
        lbl_usuario.pack(anchor="w", padx=50)
        self.txt_usuario = ttk.Entry(root, width=30)
        self.txt_usuario.pack(pady=5, padx=50)

        # Contraseña
        lbl_password = tk.Label(
            root,
            text="Contraseña:",
            bg="#f3e8ff",
            fg="#3b0764",
            font=("Arial", 10),
        )
        lbl_password.pack(anchor="w", padx=50)
        self.txt_password = ttk.Entry(root, width=30, show="*")
        self.txt_password.pack(pady=5, padx=50)

        # Botón Entrar
        btn_entrar = tk.Button(
            root,
            text="Ingresar",
            bg="#7c3aed",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            command=self.intentar_login,
        )
        btn_entrar.pack(pady=20)

    def intentar_login(self):
        user = self.txt_usuario.get()
        pwd = self.txt_password.get()
        self.controller.verificar_acceso(user, pwd)

    def destruir_ventana(self):
        self.root.destroy()