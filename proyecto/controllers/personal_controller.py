from controllers.base_controller import BaseController, manejar_errores
from models.personal_model import Personal, TIPOS_PERSONAL
from views.personal_view import PersonalFormView


class PersonalController(BaseController):
    """Gestión de personal (ADMINISTRATIVO). El ADMINISTRADOR tiene vista de solo lectura."""

    def __init__(self, view, personal_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.personal_model = personal_model
        self.on_volver = on_volver
        self._filas: dict[int, dict] = {}
        self._form: PersonalFormView | None = None
        self._editando_id: int | None = None

    @property
    def ventana_mensajes(self):
        return self._form

    @manejar_errores
    def iniciar(self):
        self.sesion.requiere_sesion()
        self.view.vincular(self)
        self.view.set_permisos(self.sesion.es_admin)
        self.buscar()

    def volver(self):
        self.cerrar_formulario()
        self.on_volver()

    # ---------- listado ----------
    @manejar_errores
    def buscar(self):
        f = self.view.filtros()
        filas = self.personal_model.listar(tipo=f["tipo"], solo_activos=not f["inactivos"], texto=f["texto"])
        self._filas = {p["id_personal"]: p for p in filas}
        self.view.cargar(filas)

    def _seleccion(self) -> dict:
        id_personal = self.view.seleccionado()
        if id_personal is None:
            raise ValueError("Seleccione a una persona de la lista.")
        return self._filas[id_personal]

    # ---------- alta / edición / consulta ----------
    @manejar_errores
    def nuevo(self):
        if self.sesion.es_admin:
            raise ValueError("El Administrador tiene vista de solo lectura en Personal.")
        self._abrir_formulario("Nuevo personal", None, solo_lectura=False)

    @manejar_errores
    def editar(self):
        fila = self._seleccion()
        if self.sesion.es_admin:
            self._abrir_formulario(f"Consulta de expediente: {fila['nombre']} {fila['primer_apellido']}",
                                   fila, solo_lectura=True)
        else:
            self._abrir_formulario(f"Editar: {fila['nombre']} {fila['primer_apellido']}",
                                   fila, solo_lectura=False)

    def _abrir_formulario(self, titulo: str, fila: dict | None, solo_lectura: bool = False):
        self.cerrar_formulario()
        self._form = PersonalFormView(self.view.winfo_toplevel(), titulo, TIPOS_PERSONAL, solo_lectura=solo_lectura)
        self._form.vincular(self)
        self._editando_id = fila["id_personal"] if fila else None
        if fila:
            self._form.cargar(fila)

    def cerrar_formulario(self):
        if self._form is not None:
            self._form.destroy()
            self._form = None
        self._editando_id = None

    @manejar_errores
    def guardar(self):
        if self.sesion.es_admin:
            raise ValueError("El Administrador tiene vista de solo lectura en Personal.")
        d = self._form.datos()
        persona = Personal(id_personal=self._editando_id, **d)
        if self._editando_id is None:
            self.personal_model.crear(persona, self.sesion.id_usuario)
            self.view.mostrar_info("Personal", "Persona registrada correctamente.")
        else:
            self.personal_model.actualizar(persona, self.sesion.id_usuario)
            self.view.mostrar_info("Personal", "Datos actualizados.")
        self.cerrar_formulario()
        self.buscar()

    # ---------- baja lógica ----------
    @manejar_errores
    def alternar_estatus(self):
        if self.sesion.es_admin:
            raise ValueError("El Administrador tiene vista de solo lectura en Personal.")
        fila = self._seleccion()
        activar = not fila["estatus"]
        nombre = f"{fila['nombre']} {fila['primer_apellido']}"
        aviso = ""
        if not activar:
            aviso = "\n\nSi tiene cuenta de usuario, ya no podrá iniciar sesión."
            n = self.personal_model.contar_asignaciones(fila["id_personal"]) if fila["tipo_personal"] == "DOCENTE" else 0
            if n:
                aviso += f"\n\n⚠ Tiene {n} asignación(es) de clase vigente(s); quedarán con un docente inactivo."
        if not self.view.confirmar("Confirmar", f"¿{'Activar' if activar else 'Desactivar'} a {nombre}?{aviso}"):
            return
        self.personal_model.cambiar_estatus(fila["id_personal"], activar, self.sesion.id_usuario)
        self.buscar()