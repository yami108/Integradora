import tkinter as tk
from tkinter import messagebox, ttk

from controllers.login_controller import LoginController
from controllers.alumno_controller import AlumnoController
from controllers.asignacion_controller import AsignacionController
from controllers.pago_controller import PagoController
from controllers.reporte_controller import ReporteController
from controllers.personal_controller import PersonalController
from controllers.usuario_controller import UsuarioController
from controllers.sesion import Sesion
from models.alumno_model import Alumnomodel
from models.asignacion_model import Asignacionmodel
from models.configuracion_model import Configuracionmodel
from models.grupo_model import Grupomodel
from models.materia_model import Materiamodel
from models.conexion import Conexion, ErrorBaseDatos
from models.pago_model import Pagomodel
from models.reporte_model import Reportemodel
from models.personal_model import Personalmodel, TIPOS_PERSONAL
from models.usuario_model import Usuariomodel
from views.alumnos_view import AlumnosView
from views.asignaciones_view import AsignacionesView
from views.dashboard_view import DashboardView
from views.login_view import LoginView
from views.pagos_view import PagosView
from views.personal_view import PersonalView
from views.reportes_view import ReportesView
from views.usuarios_view import UsuariosView


class App(tk.Tk):
    """Raíz de la aplicación: crea modelos, y navega entre vistas conectando cada una a su controlador."""

    def __init__(self):
        super().__init__()
        self.title("IPR Durango - Control escolar y financiero")
        ttk.Style(self).theme_use("clam")
        self.sesion = Sesion()
        config = Configuracionmodel()
        self.usuario_model = Usuariomodel()
        self.alumno_model = Alumnomodel()
        self.config_model = config
        self.pago_model = Pagomodel(config=config)
        self.personal_model = Personalmodel()
        self.grupo_model = Grupomodel()
        self.materia_model = Materiamodel()
        self.asignacion_model = Asignacionmodel()
        self.reporte_model = Reportemodel(config=config)
        self._vista = None
        self._controlador = None  # evita que el recolector libere el controlador activo
        self.mostrar_login()

    def _cambiar(self, vista, tamano: str):
        if self._vista is not None:
            self._vista.destroy()
        self._vista = vista
        self._vista.pack(fill="both", expand=True)
        self.geometry(tamano)

    def mostrar_login(self):
        self.sesion.cerrar()
        vista = LoginView(self)
        self._cambiar(vista, "420x380")
        self._controlador = LoginController(vista, self.usuario_model, self.sesion, self.mostrar_dashboard)
        self._controlador.iniciar()

    def mostrar_dashboard(self):
        vista = DashboardView(self, self.sesion.nombre_completo, self.sesion.rol)
        self._cambiar(vista, "560x450")
        vista.set_permisos(self.sesion.es_admin)
        vista.vincular({
            "pagos": self.mostrar_pagos,
            "alumnos": self.mostrar_alumnos,
            "academico": self.mostrar_academico,
            "reportes": self.mostrar_reportes,
            "personal": self.mostrar_personal,
            "usuarios": self._solo_admin(self.mostrar_usuarios, "la gestión de cuentas"),
        }, self.mostrar_login)

    def mostrar_pagos(self):
        vista = PagosView(self)
        self._cambiar(vista, "1020x760")
        self._controlador = PagoController(vista, self.pago_model, self.alumno_model, self.config_model,
                                           self.sesion, self.mostrar_dashboard)
        self._controlador.iniciar()

    def mostrar_alumnos(self):
        vista = AlumnosView(self)
        self._cambiar(vista, "1100x640")
        self._controlador = AlumnoController(vista, self.alumno_model, self.grupo_model, self.sesion,
                                             self.mostrar_dashboard)
        self._controlador.iniciar()

    def mostrar_academico(self):
        vista = AsignacionesView(self)
        self._cambiar(vista, "1000x620")
        self._controlador = AsignacionController(vista, self.asignacion_model, self.materia_model,
                                                 self.grupo_model, self.sesion, self.mostrar_dashboard)
        self._controlador.iniciar()

    def mostrar_reportes(self):
        vista = ReportesView(self)
        self._cambiar(vista, "1180x740")
        self._controlador = ReporteController(vista, self.reporte_model, self.grupo_model, self.usuario_model,
                                              self.sesion, self.mostrar_dashboard)
        self._controlador.iniciar()

    def _solo_admin(self, destino, descripcion: str):
        """Compuerta de navegación: la pantalla ni siquiera se construye si no es ADMINISTRADOR."""
        def abrir():
            if not self.sesion.es_admin:
                messagebox.showwarning("Permiso denegado", f"Solo el ADMINISTRADOR puede acceder a {descripcion}.")
                return
            destino()
        return abrir

    def mostrar_personal(self):
        vista = PersonalView(self, TIPOS_PERSONAL)
        self._cambiar(vista, "1100x620")
        self._controlador = PersonalController(vista, self.personal_model, self.sesion, self.mostrar_dashboard)
        self._controlador.iniciar()

    def mostrar_usuarios(self):
        vista = UsuariosView(self)
        self._cambiar(vista, "900x500")
        self._controlador = UsuarioController(vista, self.usuario_model, self.sesion, self.mostrar_dashboard)
        self._controlador.iniciar()


if __name__ == "__main__":
    try:
        App().mainloop()
    except ErrorBaseDatos as e:
        messagebox.showerror("Base de datos", f"No se pudo conectar:\n{e}")
    except Exception as e:  # p. ej. psycopg2.OperationalError al crear el pool
        messagebox.showerror("Error al iniciar", str(e))
    finally:
        if Conexion._instancia is not None:
            Conexion.instancia().cerrar()