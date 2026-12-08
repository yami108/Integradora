import tkinter as tk
from datetime import date
from tkinter import filedialog, ttk

from views.mensajes import MensajesMixin
from views.pagos_view import dinero
from views.theme import (MUTED, NAVY, SELECCION, WHITE, aplicar_cebra,
                         encabezado_modulo, fuente, vincular_validacion)

TODOS = "(Todos)"


def _tabla_con_scroll(parent, columnas, anchos, altura=14, numericas=()):
    """Crea un contenedor con Treeview + Scrollbar vertical y horizontal sin empujar el layout."""
    contenedor = ttk.Frame(parent)
    tree = ttk.Treeview(
        contenedor,
        columns=[c for c, _ in columnas],
        show="headings",
        height=altura,
        selectmode="browse",
    )
    scroll_y = ttk.Scrollbar(contenedor, orient="vertical", command=tree.yview)
    scroll_x = ttk.Scrollbar(contenedor, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

    for (c, t), w in zip(columnas, anchos):
        tree.heading(c, text=t)
        tree.column(c, width=w, minwidth=w, stretch=True, anchor="e" if c in numericas else "w")

    aplicar_cebra(tree)

    contenedor.rowconfigure(0, weight=1)
    contenedor.columnconfigure(0, weight=1)
    tree.grid(row=0, column=0, sticky="nsew")
    scroll_y.grid(row=0, column=1, sticky="ns")
    scroll_x.grid(row=1, column=0, sticky="ew")

    return contenedor, tree


class ReportesView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=6)
        self.var_desde = tk.StringVar()
        self.var_hasta = tk.StringVar()
        encabezado_modulo(self, "Reportes de ingresos y cobros",
                          "Detalle de ventas y cobros realizados, con exportación a PDF")
        self._construir_corte()

    def _construir_corte(self):
        cuerpo = ttk.Frame(self, padding=(4, 8, 4, 4))
        cuerpo.pack(fill="both", expand=True)

        f = ttk.Frame(cuerpo)
        f.pack(fill="x")

        ttk.Label(f, text="Del (dd/mm/aaaa)").grid(row=0, column=0, sticky="w")
        ent_desde = ttk.Entry(f, textvariable=self.var_desde, width=13)
        ent_desde.grid(row=1, column=0, padx=(0, 10))
        vincular_validacion(ent_desde, self.var_desde, tipo="fecha", obligatorio=True, es_fecha=True)

        ttk.Label(f, text="Al (dd/mm/aaaa)").grid(row=0, column=1, sticky="w")
        ent_hasta = ttk.Entry(f, textvariable=self.var_hasta, width=13)
        ent_hasta.grid(row=1, column=1, padx=(0, 10))
        vincular_validacion(ent_hasta, self.var_hasta, tipo="fecha", obligatorio=True, es_fecha=True)

        ttk.Label(f, text="Recibió").grid(row=0, column=2, sticky="w")
        self.combo_usuario = ttk.Combobox(f, state="readonly", width=22, values=[TODOS])
        self.combo_usuario.current(0)
        self.combo_usuario.grid(row=1, column=2, padx=(0, 10))

        ttk.Label(f, text="Concepto de pago").grid(row=0, column=3, sticky="w")
        self.combo_concepto = ttk.Combobox(f, state="readonly", width=26, values=[TODOS])
        self.combo_concepto.current(0)
        self.combo_concepto.grid(row=1, column=3, padx=(0, 10))

        self.btn_generar_corte = ttk.Button(f, text="Generar reporte", style="Primary.TButton")
        self.btn_generar_corte.grid(row=1, column=4, padx=(0, 6))
        self.btn_exportar_corte = ttk.Button(f, text="Exportar PDF", style="Dark.TButton")
        self.btn_exportar_corte.grid(row=1, column=5)

        banner_co = tk.Frame(cuerpo, bg=SELECCION, highlightbackground=NAVY, highlightthickness=1, padx=10, pady=6)
        banner_co.pack(side="bottom", fill="x", pady=(8, 0))
        self.lbl_corte = tk.Label(banner_co, text="", font=fuente(9, "bold"), bg=SELECCION, fg=NAVY, anchor="w")
        self.lbl_corte.pack(fill="x")

        cols = (
            ("folio", "Folio"),
            ("fecha", "Fecha de pago"),
            ("alumno", "Alumno que pagó"),
            ("concepto", "Concepto"),
            ("periodo", "Periodo"),
            ("base", "Base"),
            ("recargo", "Recargo"),
            ("total", "Total"),
            ("recibio", "Recibió"),
            ("movimiento", "Movimiento"),
            ("cancelacion", "Cancelación (fecha · usuario)"),
        )
        cont_tabla, self.tree_detalle = _tabla_con_scroll(
            cuerpo,
            cols,
            (55, 105, 165, 105, 65, 70, 65, 75, 75, 95, 165),
            altura=14,
            numericas=("base", "recargo", "total"),
        )
        self.tree_detalle.tag_configure("cancelado", foreground="#888888")
        cont_tabla.pack(fill="both", expand=True, pady=(10, 0))

        self.lbl_sin_registros = tk.Label(
            self.tree_detalle,
            text="No se encontraron registros con los filtros seleccionados.",
            font=fuente(10, "italic"),
            bg=WHITE,
            fg=MUTED,
        )

    def vincular(self, ctrl):
        self.btn_generar_corte.configure(command=ctrl.generar_corte)
        self.btn_exportar_corte.configure(command=ctrl.exportar_corte)

    def set_permisos(self, es_admin: bool, username: str):
        self.combo_usuario.configure(state="readonly")

    def filtros_corte(self) -> dict:
        i_usr = self.combo_usuario.current()
        i_con = self.combo_concepto.current()
        return {
            "desde": self.var_desde.get().strip(),
            "hasta": self.var_hasta.get().strip(),
            "indice_usuario": i_usr - 1 if i_usr > 0 else None,
            "indice_concepto": i_con - 1 if i_con > 0 else None,
        }

    def pedir_ruta_guardado(self, sugerido: str) -> str | None:
        return filedialog.asksaveasfilename(parent=self, defaultextension=".pdf", initialfile=sugerido,
                                            filetypes=[("Documento PDF", "*.pdf")]) or None

    def set_valores_iniciales(self, hoy: date):
        self.var_desde.set(hoy.strftime("%d/%m/%Y"))
        self.var_hasta.set(hoy.strftime("%d/%m/%Y"))

    def cargar_usuarios(self, nombres: list[str]):
        self.combo_usuario.configure(values=[TODOS, *nombres])
        self.combo_usuario.current(0)

    def cargar_conceptos(self, etiquetas: list[str]):
        self.combo_concepto.configure(values=[TODOS, *etiquetas])
        self.combo_concepto.current(0)

    def mostrar_corte(self, res: dict):
        self.tree_detalle.delete(*self.tree_detalle.get_children())

        if not res["detalle"]:
            self.lbl_sin_registros.place(relx=0.5, rely=0.55, anchor="center")
        else:
            self.lbl_sin_registros.place_forget()

        for idx, p in enumerate(res["detalle"]):
            cebra = "par" if idx % 2 == 0 else "impar"
            periodo = f"{p['mes_pagado']:02d}/{p['ano_pagado']}" if p["mes_pagado"] else "—"
            cancelacion = ""
            if p["estatus_pago"] == "CANCELADO":
                cuando = p["fecha_cancelacion"].strftime("%d/%m/%Y %H:%M") if p.get("fecha_cancelacion") else "sin fecha"
                cancelacion = f"{cuando} · {p.get('cancelo') or '—'}"
            extra = () if p["movimiento"] == "COBRO" else ("cancelado",)
            self.tree_detalle.insert("", "end", iid=str(p["id_pago"]),
                                     tags=(cebra, *extra), values=(
                str(p["folio"]).upper(), p["fecha_pago"].strftime("%d/%m/%Y %H:%M"),
                f"{p['matricula']} {p['alumno']}", p["nombre_concepto"], periodo,
                dinero(p["monto_base"]), dinero(p["monto_recargo"]),
                dinero(p["monto_total"]), p["username"], p["movimiento"], cancelacion
            ))
        ing, can = res["ingresos"], res["cancelaciones"]
        self.lbl_corte.configure(
            text=f"Ingresos: {dinero(ing['total'])} ({ing['pagos']} cobros)   |   Recargos incluidos: {dinero(ing['recargo'])}   |   "
                 f"Cancelaciones: {dinero(can['total'])} ({can['cantidad']})   |   NETO EN CAJA: {dinero(res['neto'])}"
        )