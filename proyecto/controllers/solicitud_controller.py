from datetime import datetime

from controllers.base_controller import BaseController, manejar_errores


class SolicitudController(BaseController):
    def __init__(self, view, solicitud_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.solicitud_model = solicitud_model
        self.on_volver = on_volver

    @manejar_errores
    def iniciar(self):
        self.view.vincular(self)
        ahora = self.solicitud_model.hora_servidor()
        self.view.configurar_rol(self.sesion.es_admin, ahora)
        self.refrescar()

    def volver(self):
        self.on_volver()

    @manejar_errores
    def refrescar(self):
        ahora = self.solicitud_model.hora_servidor()
        self.view.actualizar_reloj(ahora)
        if self.sesion.es_admin:
            estatus = self.view.filtro_estatus()
            self.view.cargar_solicitudes(self.solicitud_model.listar_todas(estatus))
        else:
            self.view.cargar_solicitudes(self.solicitud_model.listar_por_usuario(self.sesion.id_usuario))

    @manejar_errores
    def enviar_solicitud(self):
        self.sesion.requiere_sesion()
        datos = self.view.datos_nueva_solicitud()
        self.solicitud_model.crear_solicitud(
            self.sesion.id_usuario,
            datos["motivo"],
            datos["inicio"],
            datos["fin"],
        )
        self.view.limpiar_formulario()
        self.view.mostrar_info("Solicitud registrada", "Tu solicitud de acceso extra quedó en estatus PENDIENTE.")
        self.refrescar()

    @manejar_errores
    def aprobar_solicitud(self):
        self.sesion.requiere_admin("aprobar solicitudes de acceso")
        sel = self.view.solicitud_seleccionada()
        if not sel:
            raise ValueError("Seleccione una solicitud de la tabla.")
        datos_aprob = self.view.pedir_horario_aprobacion(sel)
        if not datos_aprob:
            return
        self.solicitud_model.resolver_solicitud(
            sel["id_solicitud"],
            aprobar=True,
            id_admin=self.sesion.id_usuario,
            inicio_autorizado=datos_aprob["inicio"],
            fin_autorizado=datos_aprob["fin"],
        )
        self.view.mostrar_info("Acceso autorizado", "La solicitud fue APROBADA con el horario indicado.")
        self.refrescar()

    @manejar_errores
    def rechazar_solicitud(self):
        self.sesion.requiere_admin("rechazar solicitudes de acceso")
        sel = self.view.solicitud_seleccionada()
        if not sel:
            raise ValueError("Seleccione una solicitud de la tabla.")
        motivo = self.view.pedir_motivo_rechazo()
        if motivo is None:
            return
        self.solicitud_model.resolver_solicitud(
            sel["id_solicitud"],
            aprobar=False,
            id_admin=self.sesion.id_usuario,
            nota_admin=motivo,
        )
        self.view.mostrar_info("Solicitud rechazada", "La solicitud quedó marcada como RECHAZADA.")
        self.refrescar()