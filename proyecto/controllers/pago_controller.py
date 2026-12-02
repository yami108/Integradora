from decimal import Decimal, InvalidOperation

from controllers.base_controller import BaseController, manejar_errores
from models.pago_model import PagoModel
from utils.ticket_impresion import imprimir_ticket
from views.pagos_view import ConfigTarifasView, dinero


class PagoController(BaseController):
    def __init__(self, view, pago_model, alumno_model, config_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.pago_model = pago_model
        self.alumno_model = alumno_model
        self.config_model = config_model
        self.on_volver = on_volver
        self._vista_config: ConfigTarifasView | None = None

    @manejar_errores
    def iniciar(self):
        self.view.vincular(self)
        self.view.set_permisos(self.sesion.es_admin)
        ahora_srv = self.pago_model.fecha_servidor()
        self.view.set_fecha_servidor(ahora_srv)
        self._cargar_conceptos()
        self.buscar_alumnos()
        self.actualizar_vista_previa()

    def volver(self):
        self.on_volver()

    # ---------- carga ----------
    def _cargar_conceptos(self):
        filas = self.pago_model.listar_conceptos()
        self.view.cargar_conceptos([f"{c['clave_concepto']} - {c['nombre_concepto']} ({dinero(c['monto_base'])})"
                                    for c in filas])

    @manejar_errores
    def buscar_alumnos(self):
        self.view.cargar_alumnos(self.alumno_model.listar(estatus="ACTIVO", texto=self.view.texto_busqueda()))
        self.view.cargar_historial([])

    @manejar_errores
    def seleccionar_alumno(self):
        id_alumno = self.view.alumno_seleccionado()
        if id_alumno:
            self.view.cargar_historial(self.pago_model.listar_por_alumno(id_alumno))
        self.actualizar_vista_previa()

    # ---------- cálculo en vivo ----------
    def _entrada_pago(self):
        d = self.view.datos_formulario()
        es_mensualidad = d["clave"] == PagoModel.CLAVE_MENSUALIDAD
        return d, (d["mes"] if es_mensualidad else None), (d["ano"] if es_mensualidad else None)

    def actualizar_vista_previa(self):
        d, mes, ano = self._entrada_pago()
        if not d["clave"]:
            return
        try:
            ahora_srv = self.pago_model.fecha_servidor()
            self.view.set_fecha_servidor(ahora_srv)
            self.view.mostrar_calculo(self.pago_model.previsualizar(d["clave"], mes, ano, ahora_srv,
                                                                    self.view.alumno_seleccionado()))
        except ValueError as e:
            self.view.mostrar_calculo(None, str(e))
        except Exception as e:
            self.view.mostrar_calculo(None, f"No se pudo calcular: {e}")

    @manejar_errores
    def registrar_pago(self):
        if self.sesion.es_admin:
            raise ValueError("El Administrador únicamente gestiona tarifas y conceptos; el cobro corresponde a Secretaría.")
        id_alumno = self.view.alumno_seleccionado()
        if not id_alumno:
            raise ValueError("Seleccione un alumno.")
        d, mes, ano = self._entrada_pago()
        ahora_srv = self.pago_model.fecha_servidor()
        calculo = self.pago_model.previsualizar(d["clave"], mes, ano, ahora_srv, id_alumno)
        if not self.view.confirmar(
                "Confirmar pago",
                f"Base: {dinero(calculo.monto_base)}\nRecargo: {dinero(calculo.monto_recargo)}\n"
                f"TOTAL A COBRAR: {dinero(calculo.monto_total)}\n\n¿Registrar el pago?"):
            return
        recibo = self.pago_model.registrar_pago(id_alumno, d["clave"], self.sesion.id_usuario,
                                                mes, ano, d["observaciones"])
        c = recibo["calculo"]
        if self.view.confirmar(
                "Pago registrado",
                f"Folio: {recibo['folio']}\nTotal cobrado: {dinero(c.monto_total)} "
                f"(recargo {dinero(c.monto_recargo)})\n\n¿Desea imprimir el ticket ahora?"):
            datos_ticket = self.pago_model.obtener_para_ticket(recibo["id_pago"])
            if datos_ticket:
                imprimir_ticket(datos_ticket, datos_ticket, datos_ticket.get("cajero") or self.sesion.username)
        self.view.limpiar_observaciones()
        self.seleccionar_alumno()

    @manejar_errores
    def imprimir_ticket_seleccionado(self):
        self.sesion.requiere_sesion()
        sel = self.view.pago_seleccionado()
        if not sel:
            raise ValueError("Seleccione un pago del historial para imprimir su ticket.")
        id_pago, _ = sel
        datos_ticket = self.pago_model.obtener_para_ticket(id_pago)
        if not datos_ticket:
            raise ValueError("No se encontró la información del pago seleccionado.")
        imprimir_ticket(datos_ticket, datos_ticket, datos_ticket.get("cajero") or self.sesion.username)
        self.view.mostrar_info("Ticket listo", f"Comprobante del folio {datos_ticket['folio']} enviado a impresión.")

    @manejar_errores
    def cancelar_pago(self):
        self.sesion.requiere_sesion()
        sel = self.view.pago_seleccionado()
        if not sel:
            raise ValueError("Seleccione un pago del historial.")
        id_pago, ya_cancelado = sel
        if ya_cancelado:
            raise ValueError("Ese pago ya está cancelado.")
        motivo = self.view.pedir_texto("Cancelar pago", "Motivo de la cancelación:")
        if motivo is None:
            return
        if not self.view.confirmar("Cancelar pago", "Esta acción no se puede deshacer. ¿Continuar?"):
            return
        if self.pago_model.cancelar_pago(id_pago, motivo, self.sesion.id_usuario):
            self.view.mostrar_info("Listo", "Pago cancelado.")
        self.seleccionar_alumno()

    #configurción de tarifas (solo ADMIN) 
    @manejar_errores
    def abrir_configuracion(self):
        self.sesion.requiere_admin("la configuración de tarifas")
        self._vista_config = ConfigTarifasView(self.view.winfo_toplevel())
        self._vista_config.vincular(self)
        self._refrescar_config()

    def _refrescar_config(self):
        self._vista_config.cargar_conceptos(self.pago_model.listar_conceptos())
        self._vista_config.cargar_parametros(self.config_model.listar())

    def _requiere_config(self):
        self.sesion.requiere_admin("la configuración de tarifas")
        return self._vista_config

    @manejar_errores
    def editar_monto(self):
        cfg = self._requiere_config()
        clave = cfg.concepto_seleccionado()
        if not clave:
            raise ValueError("Seleccione un concepto.")
        texto = cfg.pedir_valor("Editar monto", f"Nuevo monto base para '{clave}':")
        if texto is None:
            return
        try:
            monto = Decimal(texto.replace(",", "").replace("$", "").strip())
        except InvalidOperation:
            raise ValueError("Capture un monto numérico válido.") from None
        self.pago_model.actualizar_monto_concepto(clave, monto)
        self._refrescar_config()
        self._cargar_conceptos()
        self.actualizar_vista_previa()

    @manejar_errores
    def editar_parametro(self):
        cfg = self._requiere_config()
        sel = cfg.parametro_seleccionado()
        if not sel:
            raise ValueError("Seleccione un parámetro.")
        clave, actual = sel
        texto = cfg.pedir_valor("Editar parámetro", f"Nuevo valor para {clave}:", actual)
        if texto is None:
            return
        self.config_model.actualizar(clave, texto, self.sesion.id_usuario)
        self._refrescar_config()
        self.actualizar_vista_previa()