import tkinter as tk
from tkinter import messagebox
import os
import sys

if getattr(sys, "frozen", False):
    os.chdir(sys._MEIPASS)

from controllers.alumno_controller import AlumnoController
from controllers.asignacion_controller import AsignacionController
from controllers.grupo_controller import GrupoController
from controllers.login_controller import LoginController
from controllers.pago_controller import PagoController
from controllers.personal_controller import PersonalController
from controllers.reporte_controller import ReporteController
from controllers.sesion import Sesion
from controllers.solicitud_controller import SolicitudController
from controllers.tarifas_admin_controller import TarifasAdminController
from controllers.usuario_controller import UsuarioController
from models.alumno_model import AlumnoModel
from models.asignacion_model import AsignacionModel
from models.conexion import Conexion, ErrorBaseDatos, ErrorConexionRed
from models.configuracion_model import ConfiguracionModel
from models.grupo_model import GrupoModel
from models.materia_model import MateriaModel
from models.pago_model import PagoModel
from models.personal_model import PersonalModel, TIPOS_PERSONAL
from models.reporte_model import ReporteModel
from models.solicitud_model import SolicitudModel
from models.usuario_model import UsuarioModel
from views.alumnos_view import AlumnosView
from views.asignaciones_view import AsignacionesView
from views.dashboard_view import DashboardView
from views.grupos_view import GruposView
from views.login_view import LoginView
from views.pagos_view import PagosView
from views.personal_view import PersonalView
from views.reportes_view import ReportesView
from views.shell_view import MODULOS, SOLO_ADMIN, ShellView
from views.solicitudes_view import SolicitudesView
from views.tarifas_admin_view import TarifasAdminView
from views.theme import aplicar_tema, pintar_tarjetas
from views.usuarios_view import UsuariosView


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("IPR Durango")
        aplicar_tema(self)
        self.sesion = Sesion()
        config = ConfiguracionModel()
        self.usuario_model = UsuarioModel()
        self.solicitud_model = SolicitudModel()
        self.alumno_model = AlumnoModel()
        self.config_model = config
        self.pago_model = PagoModel(config=config)
        self.personal_model = PersonalModel()
        self.grupo_model = GrupoModel()
        self.materia_model = MateriaModel()
        self.asignacion_model = AsignacionModel()
        self.reporte_model = ReporteModel(config=config)
        self._shell: ShellView | None = None
        self._controlador = None
        self._constructores = {
            "inicio": self._montar_inicio,
            "pagos": self._montar_pagos,
            "alumnos": self._montar_alumnos,
            "grupos": self._montar_grupos,
            "academico": self._montar_academico,
            "personal": self._montar_personal,
            "usuarios": self._montar_usuarios,
            "solicitudes": self._montar_solicitudes,
            "reportes": self._montar_reportes,
        }
        self.mostrar_login()

    def _geometria(self, ancho: int, alto: int, minimo: tuple[int, int] | None = None, redimensionable=True):
        ancho, alto = min(ancho, self.winfo_screenwidth() - 40), min(alto, self.winfo_screenheight() - 80)
        x, y = (self.winfo_screenwidth() - ancho) // 2, max(0, (self.winfo_screenheight() - alto) // 2 - 20)
        self.minsize(*(minimo or (ancho, alto)))
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.resizable(redimensionable, redimensionable)

    def _vaciar(self):
        for hijo in self.winfo_children():
            hijo.destroy()
        self._shell = None

    def mostrar_login(self):
        self.sesion.cerrar()
        self._vaciar()
        vista = LoginView(self)
        vista.pack(fill="both", expand=True)
        self._geometria(520, 620, redimensionable=False)
        self._controlador = LoginController(vista, self.usuario_model, self.solicitud_model,
                                            self.sesion, self.mostrar_shell)
        self._controlador.iniciar()

    def mostrar_shell(self):
        self._vaciar()
        s = self.sesion
        self._shell = ShellView(self, s.nombre_completo, s.rol, s.username, s.es_admin, self.navegar,
                                self.mostrar_login)
        self._shell.pack(fill="both", expand=True)
        self._geometria(1280, 780, minimo=(1100, 660))
        self.navegar("inicio")

    def navegar(self, clave: str):
        if clave in SOLO_ADMIN and not self.sesion.es_admin:
            messagebox.showwarning("Permiso denegado", "Este módulo es exclusivo del ADMINISTRADOR.")
            return

        if not self.sesion.es_admin and clave != "solicitudes":
            try:
                estado = self.solicitud_model.evaluar_acceso_horario(self.sesion.id_usuario, False)
                if not estado["permitido"]:
                    messagebox.showwarning(
                        "Horario concluido",
                        "Tu horario de operación (07:00 a 15:00 hrs.) ha concluido.\n"
                        "Puedes enviar una solicitud de acceso extra al Administrador."
                    )
                    clave = "solicitudes"
            except ErrorBaseDatos:
                pass

        for hijo in self.winfo_children():
            if isinstance(hijo, tk.Toplevel):
                hijo.destroy()
        self._controlador = None
        self._shell.limpiar()
        self._shell.marcar_activo(clave)
        self._constructores[clave]()

    def _montar(self, vista):
        vista.pack(fill="both", expand=True)
        pintar_tarjetas(vista)
        return vista

    def _inicio(self):
        return lambda: self.navegar("inicio")

    def _montar_inicio(self):
        vista = self._montar(DashboardView(self._shell.contenido, self.sesion.nombre_completo, self.sesion.rol,
                                           self.sesion.es_admin))
        vista.vincular({clave: (lambda c=clave: self.navegar(c)) for clave, _, _ in MODULOS})

    def _montar_pagos(self):
        if self.sesion.es_admin:
            vista = self._montar(TarifasAdminView(self._shell.contenido))
            self._controlador = TarifasAdminController(vista, self.pago_model, self.sesion, self._inicio())
            self._controlador.iniciar()
            return
        vista = self._montar(PagosView(self._shell.contenido))
        self._controlador = PagoController(vista, self.pago_model, self.alumno_model, self.config_model,
                                           self.sesion, self._inicio())
        self._controlador.iniciar()

    def _montar_alumnos(self):
        vista = self._montar(AlumnosView(self._shell.contenido))
        self._controlador = AlumnoController(vista, self.alumno_model, self.grupo_model, self.sesion, self._inicio())
        self._controlador.iniciar()

    def _montar_grupos(self):
        vista = self._montar(GruposView(self._shell.contenido, self.sesion))
        self._controlador = GrupoController(vista, self.grupo_model, self.sesion)
        self._controlador.iniciar()

    def _montar_academico(self):
        vista = self._montar(AsignacionesView(self._shell.contenido))
        self._controlador = AsignacionController(vista, self.asignacion_model, self.materia_model, self.grupo_model,
                                                 self.sesion, self._inicio())
        self._controlador.iniciar()

    def _montar_personal(self):
        vista = self._montar(PersonalView(self._shell.contenido, TIPOS_PERSONAL))
        self._controlador = PersonalController(vista, self.personal_model, self.sesion, self._inicio())
        self._controlador.iniciar()

    def _montar_usuarios(self):
        vista = self._montar(UsuariosView(self._shell.contenido))
        self._controlador = UsuarioController(vista, self.usuario_model, self.sesion, self._inicio())
        self._controlador.iniciar()

    def _montar_solicitudes(self):
        vista = self._montar(SolicitudesView(self._shell.contenido))
        self._controlador = SolicitudController(vista, self.solicitud_model, self.sesion, self._inicio())
        self._controlador.iniciar()

    def _montar_reportes(self):
        vista = self._montar(ReportesView(self._shell.contenido))
        self._controlador = ReporteController(vista, self.reporte_model, self.grupo_model, self.usuario_model,
                                              self.sesion, self._inicio())
        self._controlador.iniciar()


def _iniciar_aplicacion():
    while True:
        try:
            app = App()
            app.mainloop()
            break
        except ErrorConexionRed as e:
            reintentar = messagebox.askretrycancel("Sin conexión a internet", str(e))
            if not reintentar:
                break
        except ErrorBaseDatos as e:
            messagebox.showerror(
                "Error de conexión",
                f"No fue posible conectar con el servidor.\nVerifica tu conexión a internet e intenta de nuevo.\n\nDetalle: {e}",
            )
            break
        except Exception as e:
            messagebox.showerror("Error inesperado", f"Ocurrió un problema al iniciar el sistema:\n{e}")
            break


if __name__ == "__main__":
    try:
        _iniciar_aplicacion()
    finally:
        if Conexion._instancia is not None:
            Conexion.instancia().cerrar()