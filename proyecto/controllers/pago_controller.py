from decimal import Decimal, InvalidOperation

from controllers.base_controller import BaseController, manejar_errores
from models.pago_model import PagoModel
from utils.ticket_impresion import imprimir_ticket
from views.pagos_view import ConfigTarifasView, dinero


class PagoController(BaseController):
    CONCEPTOS_EDITABLES = PagoModel.CONCEPTOS_MONTO_EDITABLE

    def __init__(self, view, pago_model, alumno_model, config_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.pago_model = pago_model
        self.alumno_model = alumno_model
        self.config_model = config_model
        self.on_volver = on_volver
        self._vista_config: ConfigTarifasView | None = None
        self._montos_catalogo: dict[str, Decimal] = {}

    @manejar_errores
    def iniciar(self):
        self.view.vincular(self)
        self.view.set_permisos(self.sesion.es_admin)
        ahora_srv = self.pago_model.fecha_servidor()
        self.view.set_fecha_servidor(ahora_srv)
        self._cargar_conceptos()
        self.buscar_alumnos()
        self.al_cambiar_concepto()

    def volver(self):
        self.on_volver()

    # ---------- carga ----------
    def _cargar_conceptos(self):
        filas = self.pago_model.listar_conceptos()
        self._montos_catalogo = {c["clave_concepto"]: Decimal(c["monto_base"]) for c in filas}
        self.view.cargar_conceptos([f"{c['clave_concepto']} - {c['nombre_concepto']} ({dinero(c['monto_base'])})"
                                    for c in filas])

    def _seleccionar_concepto_por_clave(self, clave_objetivo: str):
        valores = list(self.view.combo_concepto.cget("values") or ())
        for idx, etiqueta in enumerate(valores):
            if etiqueta.startswith(f"{clave_objetivo} - "):
                self.view.combo_concepto.current(idx)
                break

    def al_cambiar_concepto(self):
        d = self.view.datos_formulario()
        clave = d["clave"]
        if clave and clave in self._montos_catalogo:
            self.view.set_monto_cobrar(self._montos_catalogo[clave])
        self.view.set_monto_editable(clave in self.CONCEPTOS_EDITABLES)
        self.actualizar_vista_previa()

    @manejar_errores
    def buscar_alumnos(self):
        self.view.set_bloqueo_adeudo(bloquear_concepto=False, bloquear_periodo=False)
        self.view.cargar_alumnos(self.alumno_model.listar(estatus="ACTIVO", texto=self.view.texto_busqueda()))
        self.view.cargar_historial([])

    def _aplicar_estado_adeudos(self, id_alumno: int | None, mostrar_popup: bool = False):
        if not id_alumno:
            self.view.set_bloqueo_adeudo(bloquear_concepto=False, bloquear_periodo=False)
            self.actualizar_vista_previa()
            return

        adeudos = self.pago_model.adeudos_obligatorios_pendientes(id_alumno)
        if not adeudos:
            self.view.set_bloqueo_adeudo(bloquear_concepto=False, bloquear_periodo=False)
            self.actualizar_vista_previa()
            return

        primero = adeudos[0]
        self.view.set_bloqueo_adeudo(bloquear_concepto=False, bloquear_periodo=False)
        self._seleccionar_concepto_por_clave(primero["clave"])
        if primero["mes"] and primero["ano"]:
            self.view.combo_mes.current(primero["mes"] - 1)
            self.view.spin_ano.set(primero["ano"])
        self.al_cambiar_concepto()
        self.view.set_bloqueo_adeudo(bloquear_concepto=True, bloquear_periodo=True)

        if mostrar_popup:
            detalle = "\n".join(f"• {a['descripcion']}" for a in adeudos)
            self.view.mostrar_advertencia(
                "Adeudos pendientes",
                f"Este alumno tiene los siguientes adeudos obligatorios pendientes:\n\n"
                f"{detalle}\n\n"
                f"Los campos quedarán bloqueados en orden hasta liquidarlos por completo."
            )

    @manejar_errores
    def seleccionar_alumno(self, mostrar_popup: bool = True):
        alumno = self.view.info_alumno_seleccionado()
        self.view.actualizar_banner_alumno(alumno)
        id_alumno = self.view.alumno_seleccionado()
        if id_alumno:
            self.view.cargar_historial(self.pago_model.listar_por_alumno(id_alumno))
        self._aplicar_estado_adeudos(id_alumno, mostrar_popup=mostrar_popup)

    # ---------- cálculo en vivo ----------
    def _entrada_pago(self):
        d = self.view.datos_formulario()
        usa_periodo = d["clave"] in (PagoModel.CLAVE_MENSUALIDAD, PagoModel.CLAVE_INSCRIPCION)
        return d, (d["mes"] if usa_periodo else None), (d["ano"] if usa_periodo else None)

    def actualizar_vista_previa(self):
        d, mes, ano = self._entrada_pago()
        if not d["clave"]:
            return
        es_editable = d["clave"] in self.CONCEPTOS_EDITABLES
        if es_editable and (d["monto"] is None or d["monto"] <= 0):
            self.view.mostrar_calculo(None, "Capture un monto válido mayor a $0.00.")
            return
        monto_custom = d["monto"] if es_editable else None
        try:
            ahora_srv = self.pago_model.fecha_servidor()
            self.view.set_fecha_servidor(ahora_srv)
            self.view.mostrar_calculo(self.pago_model.previsualizar(
                d["clave"], mes, ano, ahora_srv, self.view.alumno_seleccionado(),
                monto_personalizado=monto_custom
            ))
        except ValueError as e:
            self.view.mostrar_calculo(None, str(e))
        except Exception as e:
            self.view.mostrar_calculo(None, f"No se pudo calcular: {e}")

    @manejar_errores
    def registrar_pago(self):
        if self.sesion.es_admin:
            raise ValueError("El Administrador únicamente gestiona tarifas y conceptos; el cobro corresponde a Administrativo.")
        id_alumno = self.view.alumno_seleccionado()
        if not id_alumno:
            raise ValueError("Seleccione un alumno.")
        d, mes, ano = self._entrada_pago()
        es_editable = d["clave"] in self.CONCEPTOS_EDITABLES
        if es_editable and (d["monto"] is None or d["monto"] <= 0):
            raise ValueError("Capture un monto a cobrar válido mayor a $0.00.")
        monto_custom = d["monto"] if es_editable else None
        ahora_srv = self.pago_model.fecha_servidor()
        calculo = self.pago_model.previsualizar(
            d["clave"], mes, ano, ahora_srv, id_alumno, monto_personalizado=monto_custom
        )
        alumno = self.view.info_alumno_seleccionado()
        grupo_txt = f"\nGrupo: {alumno['grado_grupo']} ({alumno['turno']})" if alumno else ""
        if not self.view.confirmar(
                "Confirmar pago",
                f"Alumno: {alumno['nombre']} {alumno['primer_apellido']}{grupo_txt}\n"
                f"Base: {dinero(calculo.monto_base)}\nRecargo: {dinero(calculo.monto_recargo)}\n"
                f"TOTAL A COBRAR: {dinero(calculo.monto_total)}\n\n¿Registrar el pago?"):
            return
        recibo = self.pago_model.registrar_pago(
            id_alumno, d["clave"], self.sesion.id_usuario, mes, ano, d["observaciones"],
            monto_personalizado=monto_custom
        )
        c = recibo["calculo"]
        if self.view.confirmar(
                "Pago registrado",
                f"Folio: {recibo['folio']}\nTotal cobrado: {dinero(c.monto_total)} "
                f"(recargo {dinero(c.monto_recargo)})\n\n¿Desea imprimir el ticket ahora?"):
            datos_ticket = self.pago_model.obtener_para_ticket(recibo["id_pago"])
            if datos_ticket:
                imprimir_ticket(datos_ticket, datos_ticket, datos_ticket.get("cajero") or self.sesion.username)
        self.view.limpiar_observaciones()
        self.seleccionar_alumno(mostrar_popup=False)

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
        self.seleccionar_alumno(mostrar_popup=True)

    # configuración de tarifas (solo ADMIN)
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
        self.al_cambiar_concepto()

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