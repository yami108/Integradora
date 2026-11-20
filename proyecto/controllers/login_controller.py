import time

from controllers.base_controller import BaseController
from models.conexion import ErrorBaseDatos


class LoginController(BaseController):
    MAX_INTENTOS = 5
    BLOQUEO_SEGUNDOS = 30

    def __init__(self, view, usuario_model, sesion, on_login_ok):
        super().__init__(view, sesion)
        self.usuario_model = usuario_model
        self.on_login_ok = on_login_ok
        self._fallos = 0
        self._bloqueado_hasta = 0.0

    def iniciar(self):
        self.view.vincular(self)

    def intentar_login(self, _evento=None):
        restante = int(self._bloqueado_hasta - time.monotonic())
        if restante > 0:
            self.view.mostrar_mensaje(f"Demasiados intentos. Espere {restante} s.")
            return
        usuario, password = self.view.credenciales()
        if not usuario or not password:
            self.view.mostrar_mensaje("Capture usuario y contraseña.")
            return
        try:
            datos = self.usuario_model.autenticar(usuario, password)
        except ErrorBaseDatos as e:
            self.view.mostrar_error("Error de base de datos", str(e))
            return
        if datos is None:
            self._fallos += 1
            self.view.limpiar_password()
            if self._fallos >= self.MAX_INTENTOS:
                self._bloqueado_hasta = time.monotonic() + self.BLOQUEO_SEGUNDOS
                self._fallos = 0
                self.view.mostrar_mensaje(f"Acceso bloqueado {self.BLOQUEO_SEGUNDOS} s por intentos fallidos.")
            else:
                # Mensaje genérico: no revela si el usuario existe.
                self.view.mostrar_mensaje("Usuario o contraseña incorrectos.")
            return
        self._fallos = 0
        self.sesion.iniciar(datos)
        self.on_login_ok()