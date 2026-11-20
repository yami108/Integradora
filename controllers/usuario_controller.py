from controllers.base_controller import BaseController, manejar_errores
from models.usuario_model import ROLES
from views.usuarios_view import UsuarioFormView


class UsuarioController(BaseController):
    """Gestión de cuentas de usuario. Acceso exclusivo del ADMINISTRADOR."""

    def __init__(self, view, usuario_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.usuario_model = usuario_model
        self.on_volver = on_volver
        self._filas: dict[int, dict] = {}
        self._disponibles: list[dict] = []
        self._form: UsuarioFormView | None = None

    @property
    def ventana_mensajes(self):
        return self._form

    @manejar_errores
    def iniciar(self):
        self.sesion.requiere_admin("la gestión de cuentas")
        self.view.vincular(self)
        self.refrescar()

    def volver(self):
        self.cerrar_formulario()
        self.on_volver()

    def refrescar(self):
        filas = self.usuario_model.listar()
        self._filas = {u["id_usuario"]: u for u in filas}
        self.view.cargar(filas)

    def _seleccion(self) -> dict:
        id_usuario = self.view.seleccionado()
        if id_usuario is None:
            raise ValueError("Seleccione una cuenta de la lista.")
        return self._filas[id_usuario]

    # ---------- alta ----------
    @manejar_errores
    def nueva_cuenta(self):
        self.sesion.requiere_admin("la creación de cuentas")
        self._disponibles = self.usuario_model.personal_disponible()
        if not self._disponibles:
            raise ValueError("No hay personal activo sin cuenta. Registre personal primero.")
        etiquetas = [f"{p['primer_apellido']} {p['segundo_apellido'] or ''} {p['nombre']} — {p['tipo_personal']}"
                     .replace("  ", " ") for p in self._disponibles]
        self.cerrar_formulario()
        self._form = UsuarioFormView(self.view.winfo_toplevel(), etiquetas, ROLES)
        self._form.vincular(self)

    def cerrar_formulario(self):
        if self._form is not None:
            self._form.destroy()
            self._form = None

    @manejar_errores
    def guardar(self):
        self.sesion.requiere_admin("la creación de cuentas")
        d = self._form.datos()
        if d["indice"] < 0:
            raise ValueError("Seleccione a la persona dueña de la cuenta.")
        if d["password"] != d["confirmacion"]:
            raise ValueError("Las contraseñas no coinciden.")
        persona = self._disponibles[d["indice"]]
        self.usuario_model.crear(persona["id_personal"], d["username"], d["password"], d["rol"],
                                 self.sesion.id_usuario)
        self.cerrar_formulario()
        self.view.mostrar_info("Cuentas", f"Cuenta '{d['username']}' creada con rol {d['rol']}.")
        self.refrescar()

    # ---------- administración ----------
    @manejar_errores
    def cambiar_rol(self):
        self.sesion.requiere_admin("el cambio de rol")
        u = self._seleccion()
        nuevo = "SECRETARIA" if u["rol"] == "ADMINISTRADOR" else "ADMINISTRADOR"
        if not self.view.confirmar("Cambiar rol", f"¿Cambiar el rol de '{u['username']}' de {u['rol']} a {nuevo}?"):
            return
        self.usuario_model.cambiar_rol(u["id_usuario"], nuevo, self.sesion.id_usuario)
        self.refrescar()

    @manejar_errores
    def restablecer_password(self):
        self.sesion.requiere_admin("el restablecimiento de contraseñas")
        u = self._seleccion()
        nueva = self.view.pedir_password("Restablecer contraseña", f"Nueva contraseña para '{u['username']}':")
        if nueva is None:
            return
        if nueva != self.view.pedir_password("Restablecer contraseña", "Confirme la nueva contraseña:"):
            raise ValueError("Las contraseñas no coinciden.")
        self.usuario_model.restablecer_password(u["id_usuario"], nueva, self.sesion.id_usuario)
        self.view.mostrar_info("Cuentas", "Contraseña restablecida.")

    @manejar_errores
    def alternar_estatus(self):
        self.sesion.requiere_admin("activar o desactivar cuentas")
        u = self._seleccion()
        activar = not u["estatus"]
        if not self.view.confirmar("Confirmar", f"¿{'Activar' if activar else 'Desactivar'} la cuenta '{u['username']}'?"):
            return
        self.usuario_model.cambiar_estatus(u["id_usuario"], activar, self.sesion.id_usuario)
        self.refrescar()