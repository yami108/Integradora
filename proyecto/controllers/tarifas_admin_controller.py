from controllers.base_controller import BaseController, manejar_errores


class TarifasAdminController(BaseController):
    def __init__(self, view, pago_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.pago_model = pago_model
        self.on_volver = on_volver

    @manejar_errores
    def iniciar(self):
        self.sesion.requiere_admin("administrar tarifas y conceptos")
        self.view.vincular(self)
        self.refrescar()

    def refrescar(self):
        self.view.cargar_conceptos(self.pago_model.listar_conceptos())
        try:
            self.view.cargar_mora(self.pago_model._config.parametros_mora())
        except ValueError:
            pass

    @manejar_errores
    def actualizar_tarifa(self):
        self.sesion.requiere_admin("actualizar tarifas")
        clave, monto = self.view.datos_edicion()
        self.pago_model.actualizar_monto_concepto(clave, monto)
        self.view.mostrar_info("Tarifa actualizada", f"Se actualizó el monto del concepto '{clave}'.")
        self.refrescar()

    @manejar_errores
    def agregar_concepto(self):
        self.sesion.requiere_admin("agregar conceptos de pago")
        clave, nombre, monto = self.view.datos_nuevo()
        self.pago_model.crear_concepto(clave, nombre, monto)
        self.view.limpiar_nuevo()
        self.view.mostrar_info("Concepto agregado", f"El concepto '{nombre}' quedó disponible en el catálogo.")
        self.refrescar()

    @manejar_errores
    def eliminar_concepto(self):
        self.sesion.requiere_admin("eliminar conceptos de pago")
        clave = self.view.clave_seleccionada()
        if not self.view.confirmar("Eliminar concepto", f"¿Seguro que deseas eliminar el concepto '{clave}' del catálogo?"):
            return
        self.pago_model.eliminar_concepto(clave)
        self.view.mostrar_info("Concepto eliminado", f"Se eliminó '{clave}' del catálogo.")
        self.refrescar()

    @manejar_errores
    def actualizar_mora(self):
        self.sesion.requiere_admin("modificar los parámetros de recargo por mora")
        monto_mensualidad, monto_inscripcion, dia_limite = self.view.datos_mora()
        cfg = self.pago_model._config
        id_admin = self.sesion.id_usuario
        cfg.actualizar(cfg.RECARGO_DIARIO, str(monto_mensualidad), id_admin)
        cfg.actualizar(cfg.RECARGO_INSCRIPCION, str(monto_inscripcion), id_admin)
        cfg.actualizar(cfg.DIA_LIMITE, str(dia_limite), id_admin)
        self.view.mostrar_info(
            "Recargos actualizados",
            f"Después del día {dia_limite} de cada mes se aplicará:\n"
            f"• Mensualidad: ${monto_mensualidad:,.2f}\n"
            f"• Inscripción: ${monto_inscripcion:,.2f}",
        )
        self.refrescar()