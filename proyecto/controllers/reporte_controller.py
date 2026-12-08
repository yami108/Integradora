from datetime import date

from controllers.base_controller import BaseController, manejar_errores, parsear_fecha


class ReporteController(BaseController):
    """Reporte de ingresos y corte de caja con exportación a PDF."""

    def __init__(self, view, reporte_model, grupo_model, usuario_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.reporte_model = reporte_model
        self.grupo_model = grupo_model
        self.usuario_model = usuario_model
        self.on_volver = on_volver
        self._usuarios: list[dict] = []
        self._conceptos: list[dict] = []
        self._ult_corte: dict | None = None

    def volver(self):
        self.on_volver()

    def _generado_por(self) -> str:
        return f"{self.sesion.nombre_completo} ({self.sesion.rol})"

    @manejar_errores
    def iniciar(self):
        self.view.vincular(self)
        self.view.set_permisos(self.sesion.es_admin, self.sesion.username)
        self._usuarios = self.usuario_model.listar()
        self.view.cargar_usuarios([u["username"] for u in self._usuarios])
        self._conceptos = self.reporte_model.listar_conceptos()
        self.view.cargar_conceptos([f"{c['clave_concepto']} - {c['nombre_concepto'].upper()}" for c in self._conceptos])
        self.view.set_valores_iniciales(date.today())

    @manejar_errores
    def generar_corte(self):
        f = self.view.filtros_corte()
        desde = parsear_fecha(f["desde"], "La fecha inicial")
        hasta = parsear_fecha(f["hasta"], "La fecha final")
        if not desde or not hasta:
            raise ValueError("Capture la fecha inicial y la final (dd/mm/aaaa).")
        id_usr, nombre_usr = None, "Todos"
        if f["indice_usuario"] is not None:
            id_usr = self._usuarios[f["indice_usuario"]]["id_usuario"]
            nombre_usr = self._usuarios[f["indice_usuario"]]["username"]
        id_con, nombre_con = None, "Todos"
        if f["indice_concepto"] is not None:
            id_con = self._conceptos[f["indice_concepto"]]["id_concepto"]
            nombre_con = self._conceptos[f["indice_concepto"]]["nombre_concepto"].upper()
        res = self.reporte_model.corte_caja(desde, hasta, id_usr, id_con, self.sesion.id_usuario)
        filtros = [
            ("Periodo", f"{desde:%d/%m/%Y} al {hasta:%d/%m/%Y}"),
            ("Recibió", nombre_usr),
            ("Concepto", nombre_con),
        ]
        self._ult_corte = {"res": res, "filtros": filtros, "desde": desde, "hasta": hasta}
        self.view.mostrar_corte(res)

    @manejar_errores
    def exportar_corte(self):
        if not self._ult_corte:
            raise ValueError("Genere primero el reporte de corte de caja.")
        c = self._ult_corte
        ruta = self.view.pedir_ruta_guardado(f"corte_{c['desde']:%Y%m%d}_{c['hasta']:%Y%m%d}.pdf")
        if not ruta:
            return
        self._generador().corte_caja(ruta, c["res"], c["filtros"], self._generado_por())
        self.view.mostrar_info("Exportado", f"PDF guardado:\n{ruta}")

    @staticmethod
    def _generador():
        try:
            from views.pdf_reportes import GeneradorPDF
        except ImportError:
            raise ValueError("Falta la librería 'reportlab'. Instálela con:  pip install reportlab") from None
        return GeneradorPDF()