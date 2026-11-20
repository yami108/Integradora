from datetime import date

from controllers.base_controller import BaseController, manejar_errores, parsear_fecha
from models.grupo_model import MODALIDADES, TURNOS
from views.alumnos_view import AlumnoFormView, GrupoFormView


class AlumnoController(BaseController):
    """Alta, edición, enlace con grupos y estatus de alumnos (ADMINISTRADOR y SECRETARIA).
    La creación de grupos queda reservada al ADMINISTRADOR."""

    def __init__(self, view, alumno_model, grupo_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.alumno_model = alumno_model
        self.grupo_model = grupo_model
        self.on_volver = on_volver
        self._grupos: list[dict] = []
        self._filas: dict[int, dict] = {}
        self._form: AlumnoFormView | None = None
        self._form_grupo: GrupoFormView | None = None
        self._editando_id: int | None = None

    @property
    def ventana_mensajes(self):
        return self._form_grupo or self._form

    @manejar_errores
    def iniciar(self):
        self.view.vincular(self)
        self.view.set_permisos(self.sesion.es_admin)
        self._cargar_grupos()
        self.buscar()

    def volver(self):
        self.cerrar_formulario()
        self.cerrar_formulario_grupo()
        self.on_volver()

    # ---------- grupos ----------
    @staticmethod
    def _etiqueta_grupo(g: dict) -> str:
        ciclo = g["ciclo_escolar"] or g["anio_escolar"] or "sin ciclo"
        return f"{g['grado_grupo']} · {g['turno']} · {g['modalidad_educativa']} · {ciclo} ({g['alumnos_activos']} activos)"

    def _cargar_grupos(self):
        self._grupos = self.grupo_model.listar_con_conteo()
        self.view.cargar_grupos_filtro([self._etiqueta_grupo(g) for g in self._grupos])

    @manejar_errores
    def nuevo_grupo(self):
        self.sesion.requiere_admin("la creación de grupos")
        self.cerrar_formulario_grupo()
        self._form_grupo = GrupoFormView(self.view.winfo_toplevel(), MODALIDADES, TURNOS)
        self._form_grupo.vincular(self)

    def cerrar_formulario_grupo(self):
        if self._form_grupo is not None:
            self._form_grupo.destroy()
            self._form_grupo = None

    @manejar_errores
    def guardar_grupo(self):
        self.sesion.requiere_admin("la creación de grupos")
        d = self._form_grupo.datos()
        d["fecha_acuerdo_rvoe"] = parsear_fecha(d["fecha_acuerdo_rvoe"], "La fecha del RVOE")
        self.grupo_model.crear(d, self.sesion.id_usuario)
        self.cerrar_formulario_grupo()
        self.view.mostrar_info("Grupos", "Grupo creado correctamente.")
        self._cargar_grupos()

    # ---------- listado ----------
    @manejar_errores
    def buscar(self):
        f = self.view.filtros()
        id_grupo = self._grupos[f["indice_grupo"]]["id_grupo"] if f["indice_grupo"] is not None else None
        filas = self.alumno_model.listar(id_grupo=id_grupo, estatus=f["estatus"], texto=f["texto"])
        self._filas = {a["id_alumno"]: a for a in filas}
        self.view.cargar(filas)

    def _seleccion(self) -> dict:
        id_alumno = self.view.seleccionado()
        if id_alumno is None:
            raise ValueError("Seleccione un alumno de la lista.")
        return self._filas[id_alumno]

    # ---------- alta / edición ----------
    def _abrir_formulario(self, titulo: str, fila: dict | None):
        self._cargar_grupos()
        if not self._grupos:
            raise ValueError("No hay grupos registrados. " + (
                "Cree uno con 'Nuevo grupo'." if self.sesion.es_admin else "Pida al Administrador que cree uno."))
        self.cerrar_formulario()
        self._form = AlumnoFormView(self.view.winfo_toplevel(), titulo, [self._etiqueta_grupo(g) for g in self._grupos])
        self._form.vincular(self)
        self._editando_id = fila["id_alumno"] if fila else None
        if fila:
            indice = next((i for i, g in enumerate(self._grupos) if g["id_grupo"] == fila["id_grupo"]), -1)
            self._form.cargar(fila, indice)
        else:  # alta: la inscripción es hoy por defecto, editable
            self._form.set_fecha_inscripcion(date.today().strftime("%d/%m/%Y"))

    @manejar_errores
    def nuevo(self):
        self._abrir_formulario("Nuevo alumno", None)

    @manejar_errores
    def editar(self):
        fila = self._seleccion()
        self._abrir_formulario(f"Editar: {fila['matricula']}", fila)

    def cerrar_formulario(self):
        if self._form is not None:
            self._form.destroy()
            self._form = None
        self._editando_id = None

    @manejar_errores
    def guardar(self):
        d = self._form.datos()
        if d["indice_grupo"] < 0:
            raise ValueError("Seleccione el grupo del alumno.")
        datos = {**d, "id_grupo": self._grupos[d["indice_grupo"]]["id_grupo"],
                 "fecha_nacimiento": parsear_fecha(d["fecha_nacimiento"], "La fecha de nacimiento"),
                 "fecha_inscripcion": parsear_fecha(d["fecha_inscripcion"], "La fecha de inscripción")}
        if self._editando_id is None:
            self.alumno_model.crear(datos, self.sesion.id_usuario)
            self.view.mostrar_info("Alumnos", "Alumno registrado y enlazado a su grupo.")
        else:
            self.alumno_model.actualizar(self._editando_id, datos, self.sesion.id_usuario)
            self.view.mostrar_info("Alumnos", "Datos actualizados.")
        self.cerrar_formulario()
        self._cargar_grupos()
        self.buscar()

    # ---------- estatus ----------
    @manejar_errores
    def cambiar_estatus(self, estatus: str):
        fila = self._seleccion()
        if fila["estatus"] == estatus:
            raise ValueError(f"El alumno ya está en estatus {estatus}.")
        nombre = f"{fila['nombre']} {fila['primer_apellido']}"
        aviso = ("\n\nYa no aparecerá en la búsqueda de cobros." if estatus != "ACTIVO" else "")
        if not self.view.confirmar("Cambiar estatus", f"¿Cambiar a {nombre} de {fila['estatus']} a {estatus}?{aviso}"):
            return
        self.alumno_model.cambiar_estatus(fila["id_alumno"], estatus, self.sesion.id_usuario)
        self._cargar_grupos()
        self.buscar()