from controllers.base_controller import BaseController, manejar_errores, parsear_fecha
from models.grupo_model import MODALIDADES, TURNOS, formatear_ciclo


class GrupoController(BaseController):
    """Controlador mediador entre GruposView y GrupoModel."""

    def __init__(self, view, grupo_model, sesion):
        super().__init__(view, sesion)
        self.grupo_model = grupo_model

    def iniciar(self):
        self.view.configurar_catalogos(MODALIDADES, TURNOS)
        self.view.vincular_eventos(
            on_guardar=self.guardar,
            on_eliminar=self.eliminar,
            on_limpiar=self.limpiar,
            on_seleccionar=self.seleccionar,
        )
        self.cargar()

    @manejar_errores
    def cargar(self):
        filas = self.grupo_model.listar_con_conteo()
        items = [
            {
                **g,
                "ciclo_visual": formatear_ciclo(g.get("ciclo_escolar"), g.get("modalidad_educativa")),
            }
            for g in filas
        ]
        self.view.renderizar_tabla(items)

    def seleccionar(self, id_grupo: int):
        g = self.view.obtener_grupo_cache(id_grupo)
        if g:
            self.view.cargar_formulario(g)

    def limpiar(self):
        self.view.limpiar_formulario()

    @manejar_errores
    def guardar(self):
        if self.sesion.es_admin:
            raise PermissionError("El perfil ADMINISTRADOR solo tiene acceso de lectura en este módulo.")
        datos, id_editando = self.view.leer_formulario()
        if datos["fecha_acuerdo_rvoe"]:
            datos["fecha_acuerdo_rvoe"] = parsear_fecha(datos["fecha_acuerdo_rvoe"], "La fecha del RVOE")
        else:
            datos["fecha_acuerdo_rvoe"] = None

        if id_editando is None:
            self.grupo_model.crear(datos, self.sesion.id_usuario)
            self.view.mostrar_info("Grupos", "Grupo creado correctamente.")
        else:
            self.grupo_model.actualizar(id_editando, datos, self.sesion.id_usuario)
            self.view.mostrar_info("Grupos", "Grupo actualizado.")
        self.view.limpiar_formulario()
        self.cargar()

    @manejar_errores
    def eliminar(self):
        if self.sesion.es_admin:
            raise PermissionError("El perfil ADMINISTRADOR solo tiene acceso de lectura en este módulo.")
        id_grupo = self.view.obtener_id_seleccionado()
        if id_grupo is None:
            self.view.mostrar_advertencia("Grupos", "Selecciona un grupo de la tabla.")
            return
        if not self.view.confirmar("Eliminar grupo", "¿Eliminar el grupo seleccionado?"):
            return
        self.grupo_model.eliminar(id_grupo, self.sesion.id_usuario)
        self.view.limpiar_formulario()
        self.cargar()
        self.view.mostrar_info("Grupos", "Grupo eliminado.")