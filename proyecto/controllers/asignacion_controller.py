from controllers.base_controller import BaseController, manejar_errores
from models.grupo_model import formatear_ciclo
from views.asignaciones_view import AsignacionFormView


class AsignacionController(BaseController):
    """Materias y asignaciones de clase. Consulta: ADMINISTRADOR y SECRETARIA. Modificación: ADMINISTRADOR y SECRETARIA."""

    def __init__(self, view, asignacion_model, materia_model, grupo_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.asignacion_model = asignacion_model
        self.materia_model = materia_model
        self.grupo_model = grupo_model
        self.on_volver = on_volver
        self._grupos: list[dict] = []
        self._materias: list[dict] = []
        self._docentes_todos: list[dict] = []
        self._docentes_activos: list[dict] = []
        self._filas: dict[int, dict] = {}
        self._form: AsignacionFormView | None = None
        self._editando_id: int | None = None

    @property
    def ventana_mensajes(self):
        return self._form

    # ---------- etiquetas ----------
    @staticmethod
    def _etiqueta_grupo(g: dict) -> str:
        ciclo = formatear_ciclo(g["ciclo_escolar"] or g["anio_escolar"], g.get("modalidad_educativa"))
        return f"{g['grado_grupo']} · {g['turno']} · {g['modalidad_educativa']} · {ciclo}"

    @staticmethod
    def _nombre_docente(d: dict) -> str:
        nombre = f"{d['primer_apellido']} {d['segundo_apellido'] or ''} {d['nombre']}".replace("  ", " ").upper()
        return nombre if d["estatus"] else f"{nombre} (INACTIVO)"

    # ---------- carga ----------
    @manejar_errores
    def iniciar(self):
        self.view.vincular(self)
        self._cargar_catalogos()
        self.buscar()

    def volver(self):
        self.cerrar_formulario()
        self.on_volver()

    def _cargar_catalogos(self):
        self._grupos = self.grupo_model.listar()
        self._materias = self.materia_model.listar_con_uso()
        self._docentes_todos = self.asignacion_model.docentes(solo_activos=False)
        self._docentes_activos = [d for d in self._docentes_todos if d["estatus"]]
        self.view.cargar_filtros([self._etiqueta_grupo(g) for g in self._grupos],
                                 [self._nombre_docente(d) for d in self._docentes_todos])
        self.view.cargar_materias(self._materias)

    @manejar_errores
    def buscar(self):
        f = self.view.filtros()
        id_grupo = self._grupos[f["indice_grupo"]]["id_grupo"] if f["indice_grupo"] is not None else None
        id_doc = self._docentes_todos[f["indice_docente"]]["id_personal"] if f["indice_docente"] is not None else None
        filas = self.asignacion_model.listar(id_grupo, id_doc)
        self._filas = {a["id_asignacion"]: a for a in filas}
        self.view.cargar_asignaciones(filas)

    def _refrescar(self):
        self._cargar_catalogos()
        self.buscar()

    def _asignacion_seleccionada(self) -> dict:
        id_asig = self.view.asignacion_seleccionada()
        if id_asig is None:
            raise ValueError("Seleccione una asignación de la lista.")
        return self._filas[id_asig]

    # ---------- asignaciones ----------
    @manejar_errores
    def nueva_asignacion(self):
        self.sesion.requiere_sesion()
        self._cargar_catalogos()
        if not self._grupos:
            raise ValueError("No hay grupos. Créelos en Grupos.")
        if not self._materias:
            raise ValueError("No hay materias. Regístrelas en la pestaña 'Catálogo de materias'.")
        if not self._docentes_activos:
            raise ValueError("No hay docentes activos. Registre personal de tipo DOCENTE.")
        self.cerrar_formulario()
        self._form = AsignacionFormView(
            self.view.winfo_toplevel(), "Nueva asignación",
            [self._etiqueta_grupo(g) for g in self._grupos],
            [m["nombre_materia"].upper() for m in self._materias],
            [self._nombre_docente(d) for d in self._docentes_activos])
        self._form.vincular(self)

    @manejar_errores
    def guardar_asignacion(self):
        self._guardar(otra=False)

    @manejar_errores
    def guardar_y_otra(self):
        self._guardar(otra=True)

    def _guardar(self, otra: bool):
        self.sesion.requiere_sesion()
        d = self._form.datos()
        if min(d["indice_grupo"], d["indice_materia"], d["indice_docente"]) < 0:
            raise ValueError("Seleccione grupo, materia y docente.")
        self.asignacion_model.asignar(self._grupos[d["indice_grupo"]]["id_grupo"],
                                      self._materias[d["indice_materia"]]["id_materia"],
                                      self._docentes_activos[d["indice_docente"]]["id_personal"],
                                      self.sesion.id_usuario)
        self._refrescar()
        if otra:
            self._form.preparar_siguiente()
        else:
            self.cerrar_formulario()
            self.view.mostrar_info("Asignaciones", "Asignación registrada.")

    @manejar_errores
    def cambiar_docente(self):
        self.sesion.requiere_sesion()
        fila = self._asignacion_seleccionada()
        self._docentes_activos = [d for d in self.asignacion_model.docentes() if d["estatus"]]
        if not self._docentes_activos:
            raise ValueError("No hay docentes activos disponibles.")
        self.cerrar_formulario()
        resumen = f"{fila['nombre_materia']} — Grupo {fila['grado_grupo']} ({fila['turno']})\nDocente actual: {fila['docente']}"
        self._form = AsignacionFormView(self.view.winfo_toplevel(), "Cambiar docente", [], [],
                                        [self._nombre_docente(d) for d in self._docentes_activos], resumen)
        self._form.vincular(self)
        self._editando_id = fila["id_asignacion"]

    @manejar_errores
    def guardar_cambio_docente(self):
        self.sesion.requiere_sesion()
        d = self._form.datos()
        if d["indice_docente"] < 0:
            raise ValueError("Seleccione al nuevo docente.")
        self.asignacion_model.cambiar_docente(self._editando_id, self._docentes_activos[d["indice_docente"]]["id_personal"],
                                              self.sesion.id_usuario)
        self.cerrar_formulario()
        self._refrescar()

    @manejar_errores
    def quitar_asignacion(self):
        self.sesion.requiere_sesion()
        fila = self._asignacion_seleccionada()
        if not self.view.confirmar("Quitar asignación",
                                   f"¿Quitar {fila['nombre_materia']} del grupo {fila['grado_grupo']} ({fila['turno']})?"):
            return
        self.asignacion_model.eliminar(fila["id_asignacion"], self.sesion.id_usuario)
        self._refrescar()

    def cerrar_formulario(self):
        if self._form is not None:
            self._form.destroy()
            self._form = None
        self._editando_id = None

    # ---------- catálogo de materias ----------
    def _materia_seleccionada(self) -> dict:
        id_mat = self.view.materia_seleccionada()
        if id_mat is None:
            raise ValueError("Seleccione una materia de la lista.")
        return next(m for m in self._materias if m["id_materia"] == id_mat)

    @manejar_errores
    def nueva_materia(self):
        self.sesion.requiere_sesion()
        nombre = self.view.pedir_texto("Nueva materia", "Nombre de la materia:")
        if nombre is None:
            return
        self.materia_model.crear(nombre.strip().upper(), self.sesion.id_usuario)
        self._refrescar()

    @manejar_errores
    def renombrar_materia(self):
        self.sesion.requiere_sesion()
        m = self._materia_seleccionada()
        nombre = self.view.pedir_texto("Renombrar materia", "Nuevo nombre:", m["nombre_materia"])
        if nombre is None:
            return
        self.materia_model.renombrar(m["id_materia"], nombre.strip().upper(), self.sesion.id_usuario)
        self._refrescar()

    @manejar_errores
    def eliminar_materia(self):
        self.sesion.requiere_sesion()
        m = self._materia_seleccionada()
        if not self.view.confirmar("Eliminar materia", f"¿Eliminar '{m['nombre_materia']}' del catálogo?"):
            return
        self.materia_model.eliminar(m["id_materia"], self.sesion.id_usuario)
        self._refrescar()