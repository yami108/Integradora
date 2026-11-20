from datetime import date

from controllers.base_controller import BaseController, manejar_errores, parsear_fecha
from models.reporte_model import ReporteModel
from views.pagos_view import MESES


class ReporteController(BaseController):
    """Reportes con exportación a PDF. Adeudos: ADMINISTRADOR y SECRETARIA. Corte de caja: el ADMINISTRADOR ve todos
    los usuarios; la SECRETARIA solo sus cobros (forzado también en el modelo)."""

    def __init__(self, view, reporte_model, grupo_model, usuario_model, sesion, on_volver):
        super().__init__(view, sesion)
        self.reporte_model = reporte_model
        self.grupo_model = grupo_model
        self.usuario_model = usuario_model
        self.on_volver = on_volver
        self._grupos: list[dict] = []
        self._etiquetas_grupo: list[str] = []
        self._usuarios: list[dict] = []
        self._ult_adeudos: dict | None = None
        self._ult_corte: dict | None = None

    def volver(self):
        self.on_volver()

    @staticmethod
    def _mes(f: date) -> str:
        return f"{MESES[f.month - 1]} {f.year}"

    def _generado_por(self) -> str:
        return f"{self.sesion.nombre_completo} ({self.sesion.rol})"

    @manejar_errores
    def iniciar(self):
        self.view.vincular(self)
        self.view.set_permisos(self.sesion.es_admin, self.sesion.username)
        self._grupos = self.grupo_model.listar()
        self._etiquetas_grupo = [f"{g['grado_grupo']} · {g['turno']} · {g['modalidad_educativa']} · "
                                 f"{g['ciclo_escolar'] or g['anio_escolar'] or 'sin ciclo'}" for g in self._grupos]
        self.view.cargar_grupos(self._etiquetas_grupo)
        if self.sesion.es_admin:
            self._usuarios = self.usuario_model.listar()
            self.view.cargar_usuarios([u["username"] for u in self._usuarios])
        hoy = date.today()
        try:
            desde, hasta = self.reporte_model.periodo_cobro()
        except ValueError as e:
            desde, hasta = date(hoy.year, 1, 1), date(hoy.year, 12, 1)
            self.view.mostrar_advertencia("Ciclo de cobro", f"{e}\n\nSe usa el año calendario actual.")
        self.view.set_valores_iniciales(desde, hasta, hoy)

    # ---------- adeudos ----------
    @manejar_errores
    def generar_adeudos(self):
        f = self.view.filtros_adeudos()
        if f["ano_desde"] is None or f["ano_hasta"] is None:
            raise ValueError("Capture años válidos.")
        corte = parsear_fecha(f["corte"], "La fecha de corte") or date.today()
        desde, hasta = date(f["ano_desde"], f["mes_desde"], 1), date(f["ano_hasta"], f["mes_hasta"], 1)
        id_grupo = self._grupos[f["indice_grupo"]]["id_grupo"] if f["indice_grupo"] is not None else None
        filas = self.reporte_model.adeudos(id_grupo, desde, hasta, corte, self.sesion.id_usuario)
        alumnos = ReporteModel.agrupar_por_alumno(filas)
        grupos = ReporteModel.resumen_por_grupo(filas)
        totales = ReporteModel.totales_adeudo(filas)

        mora = self.reporte_model.parametros_mora()
        hasta_ef = min(hasta, ReporteModel.ultimo_mes_vencido(corte, mora["dia_limite"]))
        filtros = [
            ("Grupo", self._etiquetas_grupo[f["indice_grupo"]] if id_grupo else "Todos los grupos"),
            ("Periodo solicitado", f"{self._mes(desde)} a {self._mes(hasta)}"),
            ("Meses vencidos evaluados", f"{self._mes(desde)} a {self._mes(hasta_ef)}" if desde <= hasta_ef else "Ninguno"),
            ("Fecha de corte", f"{corte:%d/%m/%Y}"),
            ("Regla de mora", f"${mora['recargo_diario']:,.2f} por día natural a partir del día {mora['dia_limite'] + 1} "
                              f"de cada mes; tope: {mora['tope_porcentaje']}% de la mensualidad"),
            ("Alcance", "Solo alumnos ACTIVOS. Cada mes cuenta si el alumno ya estaba inscrito a más tardar en su día límite."),
        ]
        self._ult_adeudos = {"alumnos": alumnos, "grupos": grupos, "totales": totales, "filtros": filtros, "corte": corte}
        self.view.mostrar_adeudos(alumnos, grupos, totales)
        if not filas:
            self.view.mostrar_info("Adeudos", "No hay mensualidades vencidas sin pagar en ese periodo y fecha de corte.")

    @manejar_errores
    def exportar_adeudos(self):
        if not self._ult_adeudos:
            raise ValueError("Genere primero el reporte de adeudos.")
        d = self._ult_adeudos
        ruta = self.view.pedir_ruta_guardado(f"adeudos_{d['corte']:%Y%m%d}.pdf")
        if not ruta:
            return
        self._generador().adeudos(ruta, d["alumnos"], d["grupos"], d["totales"], d["filtros"], self._generado_por())
        self.view.mostrar_info("Exportado", f"PDF guardado:\n{ruta}")

    # ---------- corte de caja ----------
    @manejar_errores
    def generar_corte(self):
        f = self.view.filtros_corte()
        desde = parsear_fecha(f["desde"], "La fecha inicial")
        hasta = parsear_fecha(f["hasta"], "La fecha final")
        if not desde or not hasta:
            raise ValueError("Capture la fecha inicial y la final (dd/mm/aaaa).")
        id_usr, nombre_usr = None, "Todos"
        if self.sesion.es_admin and f["indice_usuario"] is not None:
            id_usr = self._usuarios[f["indice_usuario"]]["id_usuario"]
            nombre_usr = self._usuarios[f["indice_usuario"]]["username"]
        elif not self.sesion.es_admin:
            nombre_usr = f"{self.sesion.username} (solo sus cobros)"
        res = self.reporte_model.corte_caja(desde, hasta, id_usr, self.sesion.id_usuario)
        filtros = [("Periodo", f"{desde:%d/%m/%Y} al {hasta:%d/%m/%Y}"), ("Usuario que recibe", nombre_usr),
                   ("Criterio", "Ingresos por fecha de pago; cancelaciones por fecha de cancelación")]
        self._ult_corte = {"res": res, "filtros": filtros, "desde": desde, "hasta": hasta}
        self.view.mostrar_corte(res)

    @manejar_errores
    def exportar_corte(self):
        if not self._ult_corte:
            raise ValueError("Genere primero el corte de caja.")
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