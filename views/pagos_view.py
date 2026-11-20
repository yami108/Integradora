import tkinter as tk
from datetime import date
from tkinter import ttk, simpledialog

from views.mensajes import MensajesMixin

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]


def dinero(x) -> str:
    return f"${x:,.2f}"


class PagosView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.var_busqueda = tk.StringVar()
        self.var_base = tk.StringVar(value="—")
        self.var_dias = tk.StringVar(value="—")
        self.var_recargo = tk.StringVar(value="—")
        self.var_total = tk.StringVar(value="—")
        self.var_aviso = tk.StringVar()
        self._construir()

    # ---------- construcción ----------
    def _construir(self):
        barra = ttk.Frame(self)
        barra.pack(fill="x")
        self.btn_volver = ttk.Button(barra, text="← Menú")
        self.btn_volver.pack(side="left")
        ttk.Label(barra, text="Pagos", font=("Segoe UI", 15, "bold")).pack(side="left", padx=12)
        self.btn_config = ttk.Button(barra, text="Configurar tarifas (Admin)")
        self.btn_config.pack(side="right")

        # 1. Alumno
        f1 = ttk.LabelFrame(self, text="1. Buscar alumno (matrícula, nombre o CURP)", padding=8)
        f1.pack(fill="x", pady=(8, 4))
        fila = ttk.Frame(f1)
        fila.pack(fill="x")
        self.entry_busqueda = ttk.Entry(fila, textvariable=self.var_busqueda)
        self.entry_busqueda.pack(side="left", fill="x", expand=True)
        self.btn_buscar = ttk.Button(fila, text="Buscar")
        self.btn_buscar.pack(side="left", padx=(6, 0))
        cols = ("matricula", "nombre", "grupo", "turno")
        self.tree_alumnos = ttk.Treeview(f1, columns=cols, show="headings", height=5, selectmode="browse")
        for c, t, w in zip(cols, ("Matrícula", "Alumno", "Grupo", "Turno"), (120, 360, 120, 120)):
            self.tree_alumnos.heading(c, text=t)
            self.tree_alumnos.column(c, width=w)
        self.tree_alumnos.pack(fill="x", pady=(6, 0))

        # 2. Pago
        f2 = ttk.LabelFrame(self, text="2. Datos del pago", padding=8)
        f2.pack(fill="x", pady=4)
        ttk.Label(f2, text="Concepto").grid(row=0, column=0, sticky="w")
        self.combo_concepto = ttk.Combobox(f2, state="readonly", width=38)
        self.combo_concepto.grid(row=1, column=0, padx=(0, 10))
        ttk.Label(f2, text="Mes").grid(row=0, column=1, sticky="w")
        self.combo_mes = ttk.Combobox(f2, state="readonly", values=MESES, width=14)
        self.combo_mes.current(date.today().month - 1)
        self.combo_mes.grid(row=1, column=1, padx=(0, 10))
        ttk.Label(f2, text="Año").grid(row=0, column=2, sticky="w")
        self.spin_ano = ttk.Spinbox(f2, from_=2020, to=2100, width=7)
        self.spin_ano.set(date.today().year)
        self.spin_ano.grid(row=1, column=2, padx=(0, 10))
        ttk.Label(f2, text="Observaciones").grid(row=0, column=3, sticky="w")
        self.entry_obs = ttk.Entry(f2, width=30)
        self.entry_obs.grid(row=1, column=3)

        res = ttk.Frame(f2)
        res.grid(row=2, column=0, columnspan=4, sticky="w", pady=(10, 0))
        for i, (txt, var) in enumerate((("Monto base:", self.var_base), ("Días de mora:", self.var_dias),
                                        ("Recargo:", self.var_recargo), ("TOTAL:", self.var_total))):
            ttk.Label(res, text=txt).grid(row=0, column=i * 2, padx=(0, 4))
            ttk.Label(res, textvariable=var, font=("Segoe UI", 11, "bold")).grid(row=0, column=i * 2 + 1, padx=(0, 18))
        self.lbl_aviso = ttk.Label(f2, textvariable=self.var_aviso, wraplength=800)
        self.lbl_aviso.grid(row=3, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.btn_registrar = ttk.Button(f2, text="Registrar pago")
        self.btn_registrar.grid(row=4, column=0, sticky="w", pady=(8, 0))

        # 3. Historial
        f3 = ttk.LabelFrame(self, text="3. Historial del alumno", padding=8)
        f3.pack(fill="both", expand=True, pady=4)
        cols = ("folio", "concepto", "periodo", "base", "recargo", "total", "fecha", "estatus")
        self.tree_pagos = ttk.Treeview(f3, columns=cols, show="headings", height=7, selectmode="browse")
        for c, t, w in zip(cols, ("Folio", "Concepto", "Periodo", "Base", "Recargo", "Total", "Fecha", "Estatus"),
                           (60, 190, 80, 90, 90, 100, 130, 90)):
            self.tree_pagos.heading(c, text=t)
            self.tree_pagos.column(c, width=w, anchor="w")
        self.tree_pagos.tag_configure("cancelado", foreground="#888888")
        self.tree_pagos.pack(fill="both", expand=True)
        self.btn_cancelar = ttk.Button(f3, text="Cancelar pago seleccionado")
        self.btn_cancelar.pack(anchor="e", pady=(6, 0))

    # ---------- enlace con el controlador ----------
    def vincular(self, ctrl):
        self.btn_buscar.configure(command=ctrl.buscar_alumnos)
        self.entry_busqueda.bind("<Return>", lambda e: ctrl.buscar_alumnos())
        self.tree_alumnos.bind("<<TreeviewSelect>>", lambda e: ctrl.seleccionar_alumno())
        self.combo_concepto.bind("<<ComboboxSelected>>", lambda e: ctrl.actualizar_vista_previa())
        self.combo_mes.bind("<<ComboboxSelected>>", lambda e: ctrl.actualizar_vista_previa())
        self.spin_ano.configure(command=ctrl.actualizar_vista_previa)
        self.spin_ano.bind("<KeyRelease>", lambda e: ctrl.actualizar_vista_previa())
        self.btn_registrar.configure(command=ctrl.registrar_pago)
        self.btn_cancelar.configure(command=ctrl.cancelar_pago)
        self.btn_config.configure(command=ctrl.abrir_configuracion)
        self.btn_volver.configure(command=ctrl.volver)

    def set_permisos(self, es_admin: bool):
        estado = "normal" if es_admin else "disabled"
        self.btn_config.configure(state=estado)  # solo la configuración de tarifas es exclusiva del Admin

    # ---------- lectura ----------
    def texto_busqueda(self) -> str:
        return self.var_busqueda.get().strip()

    def alumno_seleccionado(self) -> int | None:
        sel = self.tree_alumnos.selection()
        return int(sel[0]) if sel else None

    def pago_seleccionado(self) -> tuple[int, bool] | None:
        sel = self.tree_pagos.selection()
        if not sel:
            return None
        return int(sel[0]), "cancelado" in self.tree_pagos.item(sel[0], "tags")

    def datos_formulario(self) -> dict:
        concepto = self.combo_concepto.get()
        try:
            ano = int(self.spin_ano.get())
        except ValueError:
            ano = None
        mes = self.combo_mes.current() + 1 if self.combo_mes.current() >= 0 else None
        return {"clave": concepto.split(" - ")[0] if concepto else None, "mes": mes, "ano": ano,
                "observaciones": self.entry_obs.get().strip() or None}

    # ---------- escritura ----------
    def cargar_alumnos(self, filas):
        self.tree_alumnos.delete(*self.tree_alumnos.get_children())
        for a in filas:
            nombre = f"{a['primer_apellido']} {a['segundo_apellido'] or ''} {a['nombre']}".replace("  ", " ")
            self.tree_alumnos.insert("", "end", iid=str(a["id_alumno"]),
                                     values=(a["matricula"], nombre, a["grado_grupo"], a["turno"]))

    def cargar_conceptos(self, etiquetas: list[str]):
        self.combo_concepto.configure(values=etiquetas)
        if etiquetas and not self.combo_concepto.get():
            self.combo_concepto.current(0)

    def habilitar_periodo(self, habilitar: bool):
        self.combo_mes.configure(state="readonly" if habilitar else "disabled")
        self.spin_ano.configure(state="normal" if habilitar else "disabled")

    def mostrar_calculo(self, calculo, aviso: str = ""):
        if calculo is None:
            for v in (self.var_base, self.var_dias, self.var_recargo, self.var_total):
                v.set("—")
            self.var_aviso.set(aviso)
            self.lbl_aviso.configure(foreground="#b00020")
            return
        self.var_base.set(dinero(calculo.monto_base))
        self.var_dias.set(str(calculo.dias_mora))
        self.var_recargo.set(dinero(calculo.monto_recargo))
        self.var_total.set(dinero(calculo.monto_total))
        if calculo.dias_mora > 0:
            extra = " (se aplicó el tope máximo de recargo)" if calculo.tope_aplicado else ""
            self.var_aviso.set(f"Pago con {calculo.dias_mora} día(s) de mora{extra}.")
            self.lbl_aviso.configure(foreground="#b00020")
        else:
            self.var_aviso.set("Pago en tiempo: sin recargo.")
            self.lbl_aviso.configure(foreground="#2e7d32")

    def cargar_historial(self, filas):
        self.tree_pagos.delete(*self.tree_pagos.get_children())
        for p in filas:
            periodo = f"{p['mes_pagado']:02d}/{p['ano_pagado']}" if p["mes_pagado"] else "—"
            tags = ("cancelado",) if p["estatus_pago"] == "CANCELADO" else ()
            self.tree_pagos.insert("", "end", iid=str(p["id_pago"]), tags=tags, values=(
                p["folio"], p["nombre_concepto"], periodo, dinero(p["monto_base"]),
                dinero(p["monto_recargo"]), dinero(p["monto_total"]),
                p["fecha_pago"].strftime("%d/%m/%Y %H:%M"), p["estatus_pago"]))

    def limpiar_observaciones(self):
        self.entry_obs.delete(0, "end")

    def pedir_texto(self, titulo: str, mensaje: str) -> str | None:
        return simpledialog.askstring(titulo, mensaje, parent=self)


class ConfigTarifasView(tk.Toplevel, MensajesMixin):
    """Ventana solo para ADMINISTRADOR: montos del catálogo y parámetros de mora."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Configuración de tarifas")
        self.geometry("640x520")
        self.transient(parent)
        f1 = ttk.LabelFrame(self, text="Montos por concepto", padding=8)
        f1.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        self.tree_conceptos = ttk.Treeview(f1, columns=("clave", "nombre", "monto"), show="headings",
                                           height=8, selectmode="browse")
        for c, t, w in (("clave", "Clave", 80), ("nombre", "Concepto", 320), ("monto", "Monto base", 120)):
            self.tree_conceptos.heading(c, text=t)
            self.tree_conceptos.column(c, width=w)
        self.tree_conceptos.pack(fill="both", expand=True)
        self.btn_monto = ttk.Button(f1, text="Editar monto")
        self.btn_monto.pack(anchor="e", pady=(6, 0))

        f2 = ttk.LabelFrame(self, text="Parámetros de mora", padding=8)
        f2.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.tree_params = ttk.Treeview(f2, columns=("clave", "valor", "desc"), show="headings",
                                        height=4, selectmode="browse")
        for c, t, w in (("clave", "Parámetro", 190), ("valor", "Valor", 70), ("desc", "Descripción", 330)):
            self.tree_params.heading(c, text=t)
            self.tree_params.column(c, width=w)
        self.tree_params.pack(fill="both", expand=True)
        self.btn_param = ttk.Button(f2, text="Editar parámetro")
        self.btn_param.pack(anchor="e", pady=(6, 0))

    def vincular(self, ctrl):
        self.btn_monto.configure(command=ctrl.editar_monto)
        self.btn_param.configure(command=ctrl.editar_parametro)

    def cargar_conceptos(self, filas):
        self.tree_conceptos.delete(*self.tree_conceptos.get_children())
        for c in filas:
            self.tree_conceptos.insert("", "end", iid=c["clave_concepto"],
                                       values=(c["clave_concepto"], c["nombre_concepto"], dinero(c["monto_base"])))

    def cargar_parametros(self, filas):
        self.tree_params.delete(*self.tree_params.get_children())
        for p in filas:
            self.tree_params.insert("", "end", iid=p["clave"], values=(p["clave"], p["valor"], p["descripcion"]))

    def concepto_seleccionado(self) -> str | None:
        sel = self.tree_conceptos.selection()
        return sel[0] if sel else None

    def parametro_seleccionado(self) -> tuple[str, str] | None:
        sel = self.tree_params.selection()
        return (sel[0], self.tree_params.item(sel[0], "values")[1]) if sel else None

    def pedir_valor(self, titulo: str, mensaje: str, inicial: str = "") -> str | None:
        return simpledialog.askstring(titulo, mensaje, initialvalue=inicial, parent=self)