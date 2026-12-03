import time
from datetime import datetime

from controllers.base_controller import BaseController
from models.conexion import ErrorBaseDatos
from views.solicitudes_view import SolicitudExtraDialog


class LoginController(BaseController):
    MAX_INTENTOS = 5
    BLOQUEO_SEGUNDOS = 30

    def __init__(self, view, usuario_model, solicitud_model, sesion, on_login_ok):
        super().__init__(view, sesion)
        self.usuario_model = usuario_model
        self.solicitud_model = solicitud_model
        self.on_login_ok = on_login_ok
        self._fallos = 0
        self._bloqueado_hasta = 0.0
        self._after_id = None

    def iniciar(self):
        self.view.vincular(self)

    def _actualizar_receso(self):
        restante = int(self._bloqueado_hasta - time.monotonic() + 0.99)
        if restante > 0:
            self.view.set_bloqueado(True, f"Receso de seguridad por 5 intentos fallidos: espere {restante} s...")
            self._after_id = self.view.after(250, self._actualizar_receso)
        else:
            self._after_id = None
            self._bloqueado_hasta = 0.0
            self.view.set_bloqueado(False, "")

    def intentar_login(self, _evento=None):
        restante = int(self._bloqueado_hasta - time.monotonic() + 0.99)
        if restante > 0:
            self.view.set_bloqueado(True, f"Receso de seguridad: espere {restante} s...")
            return

        usuario, password = self.view.credenciales()
        if not usuario or not password:
            self.view.mostrar_mensaje("Capture usuario y contraseña.")
            return

        try:
            datos = self.usuario_model.autenticar(usuario, password)
        except ValueError as e:
            self.view.limpiar_password()
            self.view.mostrar_mensaje(str(e))
            return
        except ErrorBaseDatos as e:
            self.view.mostrar_error("Error de base de datos", str(e))
            return

        if datos is None:
            self._fallos += 1
            self.view.limpiar_password()
            if self._fallos >= self.MAX_INTENTOS:
                self._bloqueado_hasta = time.monotonic() + self.BLOQUEO_SEGUNDOS
                self._fallos = 0
                self._actualizar_receso()
            else:
                intentos_rest = self.MAX_INTENTOS - self._fallos
                self.view.mostrar_mensaje(
                    f"Contraseña incorrecta ({intentos_rest} intento(s) restante(s))."
                )
            return

        self._fallos = 0
        es_admin = datos["rol"] == "ADMINISTRADOR"

        try:
            estado = self.solicitud_model.evaluar_acceso_horario(datos["id_usuario"], es_admin)
        except ErrorBaseDatos as e:
            self.view.mostrar_error("Error de base de datos", str(e))
            return

        if not estado["permitido"]:
            self._abrir_dialogo_solicitud_fuera_horario(datos, estado)
            return

        self.sesion.iniciar(datos)
        self.on_login_ok()

    def _abrir_dialogo_solicitud_fuera_horario(self, datos_usuario: dict, estado: dict):
        ahora: datetime = estado["ahora"]
        pendiente = estado.get("pendiente")
        aviso_extra = ""
        if pendiente:
            ini_p = pendiente["fecha_inicio_autorizada"].strftime("%H:%M") if pendiente.get("fecha_inicio_autorizada") else "—"
            fin_p = pendiente["fecha_fin_autorizada"].strftime("%H:%M") if pendiente.get("fecha_fin_autorizada") else "—"
            aviso_extra = f"\nYa tienes una solicitud PENDIENTE hoy ({ini_p} a {fin_p})."

        dlg = SolicitudExtraDialog(
            self.view.winfo_toplevel(),
            nombre_usuario=f"{datos_usuario['nombre']} {datos_usuario['primer_apellido']}",
            ahora_servidor=ahora,
            aviso_previo=aviso_extra,
        )
        self.view.wait_window(dlg)
        if dlg.resultado:
            try:
                self.solicitud_model.crear_solicitud(
                    datos_usuario["id_usuario"],
                    dlg.resultado["motivo"],
                    dlg.resultado["inicio"],
                    dlg.resultado["fin"],
                )
                self.view.mostrar_info(
                    "Solicitud enviada",
                    "Tu solicitud de acceso extra fue enviada al Administrador.\n"
                    "En cuanto sea aprobada podrás iniciar sesión."
                )
            except Exception as e:
                self.view.mostrar_error("No se pudo enviar la solicitud", str(e))