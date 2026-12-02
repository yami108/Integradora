import tkinter as tk
from datetime import date
from tkinter import filedialog, ttk

from views.mensajes import MensajesMixin
from views.pagos_view import MESES, dinero
from views.theme import NAVY, SELECCION, encabezado_modulo, fuente

TODOS = "(Todos)"


def _tabla(parent, columnas, anchos, altura=8, con_arbol=False, numericas=()):
    tree = ttk.Treeview(parent, columns=[c for c, _ in columnas], show="tree headings" if con_arbol else "headings",
                        height=altura, selectmode="browse")
    for (c, t), w in zip(columnas, anchos):
        tree.heading(c, text=t)
        tree.column(c, width=w, anchor="e" if c in numericas else "w")
    return tree


class ReportesView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=6)
        self.var_corte_adeudos = tk.StringVar()
        self.var_desde = tk.StringVar()
        self.var_hasta = tk.StringVar()
        enc = encabezado_modulo(self, "Reportes de pagos",
                                "Adeudos de mensualidades y corte de caja, con exportación a PDF")
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, pady=(4, 0))
        self._construir_adeudos()
        self._construir_corte()

    def _construir_adeudos(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Adeudos de mensualidades")
        f = ttk.Frame(tab)
        f.pack(fill="x")
        ttk.Label(f, text="Grupo").grid(row=0, column=0, sticky="w")
        self.combo_grupo = ttk.Combobox(f, state="readonly", width=44, values=[TODOS])
        self.combo_grupo.current(0)
        self.combo_grupo.grid(row=1, column=0, padx=(0, 10))
        ttk.Label(f, text="Desde (mes / año)").grid(row=0, column=1, sticky="w")
        d = ttk.Frame(f)
        d.grid(row=1, column=1, padx=(0, 10))
        self.combo_mes_desde = ttk.Combobox(d, state="readonly", values=MESES, width=11)
        self.combo_mes_desde.pack(side="left")
        self.spin_ano_desde = ttk.Spinbox(d, from_=2020, to=2100, width=6)
        self.spin_ano_desde.pack(side="left", padx=(4, 0))
        ttk.Label(f, text="Hasta (mes / año)").grid(row=0, column=2, sticky="w")
        h = ttk.Frame(f)
        h.grid(row=1, column=2, padx=(0, 10))
        self.combo_mes_hasta = ttk.Combobox(h, state="readonly", values=MESES, width=11)
        self.combo_mes_hasta.pack(side="left")
        self.spin_ano_hasta = ttk.Spinbox(h, from_=2020, to=2100, width=6)
        self.spin_ano_hasta.pack(side="left", padx=(4, 0))
        ttk.Label(f, text="Fecha de corte").grid(row=0, column=3, sticky="w")
        ttk.Entry(f, textvariable=self.var_corte_adeudos, width=12).grid(row=1, column=3, padx=(0, 10))
        self.btn_generar_adeudos = ttk.Button(f, text="Generar", style="Primary.TButton")
        self.btn_generar_adeudos.grid(row=1, column=4, padx=(0, 6))
        self.btn_exportar_adeudos = ttk.Button(f, text="Exportar PDF", style="Dark.TButton")
        self.btn_exportar_adeudos.grid(row=1, column=5)
        ttk.Label(tab, text="Solo cuentan meses con vencimiento ya pasado a la fecha de corte; "
                            "el recargo se calcula a esa fecha.", foreground="#475569").pack(anchor="w", pady=(4, 0))

        sub = ttk.Notebook(tab)
        sub.pack(fill="both", expand=True, pady=(6, 0))
        p1 = ttk.Frame(sub)
        sub.add(p1, text="Por alumno (detalle por mes)")
        cols = (("alumno", "Alumno"), ("grupo", "Grupo"), ("periodo", "Periodo"), ("base", "Base"),
                ("dias", "Días mora"), ("recargo", "Recargo"), ("total", "Total"))
        self.tree_adeudos = _tabla(p1, cols, (300, 90, 110, 100, 80, 100, 110), con_arbol=True,
                                   numericas=("base", "dias", "recargo", "total"))
        self.tree_adeudos.heading("#0", text="Matrícula")
        self.tree_adeudos.column("#0", width=130)
        self.tree_adeudos.tag_configure("alumno", font=("Segoe UI", 9, "bold"))
        self.tree_adeudos.pack(fill="both", expand=True)

        p2 = ttk.Frame(sub)
        sub.add(p2, text="Resumen por grupo")
        cols = (("grupo", "Grupo"), ("turno", "Turno"), ("alumnos", "Alumnos con adeudo"),
                ("meses", "Meses adeudados"), ("base", "Base"), ("recargo", "Recargo"), ("total", "Total"))
        self.tree_grupos = _tabla(p2, cols, (100, 110, 140, 130, 110, 110, 120),
                                  numericas=("alumnos", "meses", "base", "recargo", "total"))
        self.tree_grupos.pack(fill="both", expand=True)

        banner_ad = tk.Frame(tab, bg=SELECCION, highlightbackground=NAVY, highlightthickness=1, padx=10, pady=6)
        banner_ad.pack(fill="x", pady=(6, 0))
        self.lbl_adeudos = tk.Label(banner_ad, text="", font=fuente(9, "bold"), bg=SELECCION, fg=NAVY, anchor="w")
        self.lbl_adeudos.pack(fill="x")

    def _construir_corte(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Corte de caja")
        f = ttk.Frame(tab)
        f.pack(fill="x")
        ttk.Label(f, text="Del (dd/mm/aaaa)").grid(row=0, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.var_desde, width=13).grid(row=1, column=0, padx=(0, 10))
        ttk.Label(f, text="Al (dd/mm/aaaa)").grid(row=0, column=1, sticky="w")
        ttk.Entry(f, textvariable=self.var_hasta, width=13).grid(row=1, column=1, padx=(0, 10))
        ttk.Label(f, text="Recibió").grid(row=0, column=2, sticky="w")
        self.combo_usuario = ttk.Combobox(f, state="readonly", width=24, values=[TODOS])
        self.combo_usuario.current(0)
        self.combo_usuario.grid(row=1, column=2, padx=(0, 10))
        self.btn_generar_corte = ttk.Button(f, text="Generar corte", style="Primary.TButton")
        self.btn_generar_corte.grid(row=1, column=3, padx=(0, 6))
        self.btn_exportar_corte = ttk.Button(f, text="Exportar PDF", style="Dark.TButton")
        self.btn_exportar_corte.grid(row=1, column=4)

        res = ttk.Frame(tab)
        res.pack(fill="x", pady=(8, 0))
        izq = ttk.LabelFrame(res, text="Por usuario que recibe", padding=4)
        izq.pack(side="left", fill="both", expand=True, padx=(0, 6))
        cols = (("usuario", "Usuario"), ("pagos", "Cobros"), ("ingresos", "Ingresos"), ("cancelaciones", "Cancel."),
                ("cancelado", "Cancelado"), ("neto", "Neto"))
        self.tree_usuarios = _tabla(izq, cols, (100, 50, 95, 55, 95, 100), altura=4,
                                    numericas=("pagos", "ingresos", "cancelaciones", "cancelado", "neto"))
        self.tree_usuarios.pack(fill="both", expand=True)

        der = ttk.LabelFrame(res, text="Por concepto", padding=4)
        der.pack(side="left", fill="both", expand=True)
        cols = (("concepto", "Concepto"), ("pagos", "Cobros"), ("ingresos", "Ingresos"), ("cancelado", "Cancelado"),
                ("neto", "Neto"))
        self.tree_conceptos = _tabla(der, cols, (150, 50, 95, 95, 100), altura=4,
                                     numericas=("pagos", "ingresos", "cancelado", "neto"))
        self.tree_conceptos.pack(fill="both", expand=True)

        cols = (("folio", "Folio"), ("fecha", "Fecha de pago"), ("alumno", "Alumno"), ("concepto", "Concepto"),
                ("periodo", "Periodo"), ("base", "Base"), ("recargo", "Recargo"), ("total", "Total"),
                ("recibio", "Recibió"), ("movimiento", "Movimiento"), ("cancelacion", "Cancelación (fecha · usuario)"))
        self.tree_detalle = _tabla(tab, cols, (50, 110, 190, 110, 65, 75, 70, 85, 75, 110, 190), altura=9,
                                   numericas=("folio", "base", "recargo", "total"))
        self.tree_detalle.tag_configure("cancelado", foreground="#888888")
        self.tree_detalle.pack(fill="both", expand=True, pady=(8, 0))

        banner_co = tk.Frame(tab, bg=SELECCION, highlightbackground=NAVY, highlightthickness=1, padx=10, pady=6)
        banner_co.pack(fill="x", pady=(6, 0))
        self.lbl_corte = tk.Label(banner_co, text="", font=fuente(9, "bold"), bg=SELECCION, fg=NAVY, anchor="w")
        self.lbl_corte.pack(fill="x")

    def vincular(self, ctrl):
        self.btn_generar_adeudos.configure(command=ctrl.generar_adeudos)
        self.btn_exportar_adeudos.configure(command=ctrl.exportar_adeudos)
        self.btn_generar_corte.configure(command=ctrl.generar_corte)
        self.btn_exportar_corte.configure(command=ctrl.exportar_corte)

    def set_permisos(self, es_admin: bool, username: str):
        if es_admin:
            self.combo_usuario.configure(state="readonly")
        else:
            self.combo_usuario.configure(values=[username], state="disabled")
            self.combo_usuario.current(0)

    @staticmethod
    def _entero(spin) -> int | None:
        try:
            return int(spin.get())
        except ValueError:
            return None

    def filtros_adeudos(self) -> dict:
        i = self.combo_grupo.current()
        return {"indice_grupo": i - 1 if i > 0 else None,
                "mes_desde": self.combo_mes_desde.current() + 1, "ano_desde": self._entero(self.spin_ano_desde),
                "mes_hasta": self.combo_mes_hasta.current() + 1, "ano_hasta": self._entero(self.spin_ano_hasta),
                "corte": self.var_corte_adeudos.get().strip()}

    def filtros_corte(self) -> dict:
        i = self.combo_usuario.current()
        return {"desde": self.var_desde.get().strip(), "hasta": self.var_hasta.get().strip(),
                "indice_usuario": i - 1 if i > 0 else None}

    def pedir_ruta_guardado(self, sugerido: str) -> str | None:
        return filedialog.asksaveasfilename(parent=self, defaultextension=".pdf", initialfile=sugerido,
                                            filetypes=[("Documento PDF", "*.pdf")]) or None

    def set_valores_iniciales(self, desde: date, hasta: date, hoy: date):
        self.combo_mes_desde.current(desde.month - 1)
        self.spin_ano_desde.set(desde.year)
        self.combo_mes_hasta.current(hasta.month - 1)
        self.spin_ano_hasta.set(hasta.year)
        self.var_corte_adeudos.set(hoy.strftime("%d/%m/%Y"))
        self.var_desde.set(hoy.strftime("%d/%m/%Y"))
        self.var_hasta.set(hoy.strftime("%d/%m/%Y"))

    def cargar_grupos(self, etiquetas: list[str]):
        self.combo_grupo.configure(values=[TODOS, *etiquetas])

    def cargar_usuarios(self, nombres: list[str]):
        self.combo_usuario.configure(values=[TODOS, *nombres])

    def mostrar_adeudos(self, alumnos: list[dict], grupos: list[dict], totales: dict):
        self.tree_adeudos.delete(*self.tree_adeudos.get_children())
        for a in alumnos:
            padre = f"a{a['id_alumno']}"
            self.tree_adeudos.insert("", "end", iid=padre, text=a["matricula"], tags=("alumno",), values=(
                a["alumno"], a["grupo"], f"{len(a['meses'])} mes(es)", dinero(a["base"]), "",
                dinero(a["recargo"]), dinero(a["total"])))
            for m in a["meses"]:
                self.tree_adeudos.insert(padre, "end", iid=f"{padre}-{m.ano}-{m.mes}", values=(
                    "", "", f"{MESES[m.mes - 1][:3]} {m.ano}", dinero(m.base), m.dias_mora,
                    dinero(m.recargo), dinero(m.total)))
        self.tree_grupos.delete(*self.tree_grupos.get_children())
        for g in grupos:
            self.tree_grupos.insert("", "end", values=(g["grupo"], g["turno"], g["alumnos"], g["meses"],
                                                       dinero(g["base"]), dinero(g["recargo"]), dinero(g["total"])))
        self.lbl_adeudos.configure(
            text=f"Alumnos con adeudo: {totales['alumnos']}   |   Meses: {totales['meses']}   |   "
                 f"Base: {dinero(totales['base'])}   |   Recargos: {dinero(totales['recargo'])}   |   "
                 f"TOTAL ADEUDADO: {dinero(totales['total'])}")

    def mostrar_corte(self, res: dict):
        for tree in (self.tree_usuarios, self.tree_conceptos, self.tree_detalle):
            tree.delete(*tree.get_children())
        for u in res["por_usuario"]:
            self.tree_usuarios.insert("", "end", values=(u["usuario"], u["pagos"], dinero(u["ingresos"]),
                                                         u["cancelaciones"], dinero(u["cancelado"]), dinero(u["neto"])))
        for c in res["por_concepto"]:
            self.tree_conceptos.insert("", "end", values=(c["concepto"], c["pagos"], dinero(c["ingresos"]),
                                                          dinero(c["cancelado"]), dinero(c["neto"])))
        for p in res["detalle"]:
            periodo = f"{p['mes_pagado']:02d}/{p['ano_pagado']}" if p["mes_pagado"] else "—"
            cancelacion = ""
            if p["estatus_pago"] == "CANCELADO":
                cuando = p["fecha_cancelacion"].strftime("%d/%m/%Y %H:%M") if p.get("fecha_cancelacion") else "sin fecha registrada"
                cancelacion = f"{cuando} · {p.get('cancelo') or '—'}"
            self.tree_detalle.insert("", "end", iid=str(p["id_pago"]),
                                     tags=() if p["movimiento"] == "COBRO" else ("cancelado",), values=(
                p["folio"], p["fecha_pago"].strftime("%d/%m/%Y %H:%M"), f"{p['matricula']} {p['alumno']}",
                p["nombre_concepto"], periodo, dinero(p["monto_base"]), dinero(p["monto_recargo"]),
                dinero(p["monto_total"]), p["username"], p["movimiento"], cancelacion))
        ing, can = res["ingresos"], res["cancelaciones"]
        self.lbl_corte.configure(
            text=f"Ingresos: {dinero(ing['total'])} ({ing['pagos']} cobros)   |   Recargos incluidos: {dinero(ing['recargo'])}   |   "
                 f"Cancelaciones: {dinero(can['total'])} ({can['cantidad']})   |   NETO EN CAJA: {dinero(res['neto'])}")