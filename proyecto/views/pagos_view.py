import tkinter as tk
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from tkinter import ttk, simpledialog

from views.mensajes import MensajesMixin
from views.theme import (BORDER, INK, MUTED, NAVY, ROJO, SELECCION, VERDE, WHITE,
                         agregar_placeholder, aplicar_cebra, centrar_ventana,
                         encabezado_modulo, fuente, vincular_validacion)

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]


def dinero(x) -> str:
    return f"${x:,.2f}"


class PagosView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=6)
        self._alumnos_cache: dict[int, dict] = {}
        self.var_busqueda = tk.StringVar()
        self.var_alumno_info = tk.StringVar(value="Ningún alumno seleccionado")
        self.var_grupo_info = tk.StringVar(value="Selecciona un alumno de la lista para ver su grupo")
        self.var_monto_cobrar = tk.StringVar(value="")
        self.var_obs = tk.StringVar()
        self.var_fecha_servidor = tk.StringVar(value="—")
        self.var_base = tk.StringVar(value="—")
        self.var_dias = tk.StringVar(value="—")
        self.var_recargo = tk.StringVar(value="—")
        self.var_total = tk.StringVar(value="—")
        self.var_aviso = tk.StringVar()
        self._construir()

    def _construir(self):
        enc = encabezado_modulo(self, "Caja y Pagos", "Cobro de mensualidades y conceptos con recargo automático por mora")
        self.btn_config = ttk.Button(enc.acciones, text="Configurar tarifas", style="Dark.TButton")
        self.btn_config.pack(side="right")

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(0, weight=3)
        cuerpo.columnconfigure(1, weight=2)
        cuerpo.rowconfigure(0, weight=1)

        col_izq = ttk.Frame(cuerpo)
        col_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        col_der = ttk.Frame(cuerpo)
        col_der.grid(row=0, column=1, sticky="nsew")

        # 1. Localizar alumno (arriba izquierda)
        f1 = ttk.LabelFrame(col_izq, text="1. Seleccionar alumno", padding=10)
        f1.pack(fill="x", pady=(0, 8))
        fila = ttk.Frame(f1)
        fila.pack(fill="x")
        self.entry_busqueda = ttk.Entry(fila, textvariable=self.var_busqueda)
        self.entry_busqueda.pack(side="left", fill="x", expand=True)
        agregar_placeholder(self.entry_busqueda, self.var_busqueda, "Matrícula, nombre o CURP...")
        self.btn_buscar = ttk.Button(fila, text="Buscar", style="Primary.TButton")
        self.btn_buscar.pack(side="left", padx=(6, 0))

        cols_a = ("matricula", "nombre", "grupo", "turno")
        self.tree_alumnos = ttk.Treeview(f1, columns=cols_a, show="headings", height=4, selectmode="browse")
        for c, t, w, st in zip(cols_a, ("Matrícula", "Alumno", "Grupo", "Turno"),
                               (100, 230, 75, 95), (False, True, False, False)):
            self.tree_alumnos.heading(c, text=t)
            self.tree_alumnos.column(c, width=w, stretch=st)
        aplicar_cebra(self.tree_alumnos)
        self.tree_alumnos.pack(fill="x", pady=(8, 0))

        # 3. Historial del alumno (abajo izquierda)
        f3 = ttk.LabelFrame(col_izq, text="3. Historial de pagos del alumno", padding=10)
        f3.pack(fill="both", expand=True)

        tabla_wrap = ttk.Frame(f3)
        tabla_wrap.pack(fill="both", expand=True)
        cols_p = ("folio", "concepto", "periodo", "base", "recargo", "total", "fecha", "estatus")
        self.tree_pagos = ttk.Treeview(tabla_wrap, columns=cols_p, show="headings", height=8, selectmode="browse")
        for c, t, w, st in zip(cols_p,
                               ("Folio", "Concepto", "Periodo", "Base", "Recargo", "Total", "Fecha", "Estatus"),
                               (55, 130, 68, 75, 70, 80, 112, 82),
                               (False, True, False, False, False, False, False, False)):
            self.tree_pagos.heading(c, text=t)
            self.tree_pagos.column(c, width=w, anchor="w", stretch=st)
        aplicar_cebra(self.tree_pagos)
        self.tree_pagos.tag_configure("cancelado", foreground="#888888")

        scroll_p = ttk.Scrollbar(tabla_wrap, orient="vertical", command=self.tree_pagos.yview)
        self.tree_pagos.configure(yscrollcommand=scroll_p.set)
        self.tree_pagos.pack(side="left", fill="both", expand=True)
        scroll_p.pack(side="right", fill="y")

        pie_hist = ttk.Frame(f3)
        pie_hist.pack(fill="x", pady=(8, 0))
        self.btn_imprimir_ticket = ttk.Button(pie_hist, text="Imprimir ticket", style="Primary.TButton")
        self.btn_imprimir_ticket.pack(side="left")
        self.btn_cancelar = ttk.Button(pie_hist, text="Cancelar pago seleccionado", style="Danger.TButton")
        self.btn_cancelar.pack(side="right")

        # 2. Panel de cobro (columna derecha)
        f2 = ttk.LabelFrame(col_der, text="2. Datos del cobro", padding=12)
        f2.pack(fill="both", expand=True)

        barra_fecha = tk.Frame(f2, bg="#F8FAFC", highlightbackground=BORDER, highlightthickness=1, padx=10, pady=5)
        barra_fecha.pack(fill="x", pady=(0, 8))
        tk.Label(barra_fecha, text="Fecha oficial de cobro:", font=fuente(8, "bold"), bg="#F8FAFC", fg=MUTED).pack(
            side="left")
        tk.Label(barra_fecha, textvariable=self.var_fecha_servidor, font=fuente(9, "bold"), bg="#F8FAFC", fg=NAVY).pack(
            side="right")

        # Tarjeta de alumno y grupo seleccionado
        card_alu = tk.Frame(f2, bg=SELECCION, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=6)
        card_alu.pack(fill="x", pady=(0, 8))
        tk.Label(card_alu, textvariable=self.var_alumno_info, font=fuente(9, "bold"),
                 bg=SELECCION, fg=NAVY, anchor="w").pack(fill="x")
        tk.Label(card_alu, textvariable=self.var_grupo_info, font=fuente(8, "bold"),
                 bg=SELECCION, fg=INK, anchor="w").pack(fill="x")

        ttk.Label(f2, text="Concepto de pago", font=fuente(9, "bold")).pack(anchor="w")
        self.combo_concepto = ttk.Combobox(f2, state="readonly")
        self.combo_concepto.pack(fill="x", pady=(2, 8))

        # Monto a cobrar (editable solo para I e M; fijo de catálogo para los demás)
        ttk.Label(f2, text="Monto a cobrar ($) (Depende del grupo)", font=fuente(9, "bold")).pack(anchor="w")
        self.entry_monto = ttk.Entry(f2, textvariable=self.var_monto_cobrar)
        self.entry_monto.pack(fill="x", pady=(2, 8))
        vincular_validacion(self.entry_monto, self.var_monto_cobrar, tipo="decimal", obligatorio=True)

        fila_ma = ttk.Frame(f2)
        fila_ma.pack(fill="x", pady=(0, 8))
        fila_ma.columnconfigure(0, weight=2)
        fila_ma.columnconfigure(1, weight=1)

        ttk.Label(fila_ma, text="Mes correspondiente", font=fuente(9, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 6))
        ttk.Label(fila_ma, text="Año", font=fuente(9, "bold")).grid(row=0, column=1, sticky="w")

        self.combo_mes = ttk.Combobox(fila_ma, state="readonly", values=MESES)
        self.combo_mes.current(date.today().month - 1)
        self.combo_mes.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(2, 0))

        self.spin_ano = ttk.Spinbox(fila_ma, from_=2020, to=2100, width=8)
        self.spin_ano.set(date.today().year)
        self.spin_ano.grid(row=1, column=1, sticky="ew", pady=(2, 0))

        ttk.Label(f2, text="Observaciones (opcional)", font=fuente(9, "bold")).pack(anchor="w")
        self.entry_obs = ttk.Entry(f2, textvariable=self.var_obs)
        self.entry_obs.pack(fill="x", pady=(2, 8))
        vincular_validacion(self.entry_obs, self.var_obs, tipo="texto", obligatorio=False, max_len=200)

        resumen = tk.Frame(f2, bg=SELECCION, highlightbackground=NAVY, highlightthickness=1, padx=12, pady=8)
        resumen.pack(fill="x", pady=(2, 6))

        for r, (txt, var) in enumerate((("Monto base:", self.var_base),
                                        ("Días de mora:", self.var_dias),
                                        ("Recargo:", self.var_recargo))):
            tk.Label(resumen, text=txt, font=fuente(9), bg=SELECCION, fg=MUTED).grid(
                row=r, column=0, sticky="w", pady=1)
            tk.Label(resumen, textvariable=var, font=fuente(10, "bold"), bg=SELECCION, fg=INK).grid(
                row=r, column=1, sticky="e", pady=1)

        resumen.columnconfigure(1, weight=1)
        tk.Frame(resumen, bg=BORDER, height=1).grid(row=3, column=0, columnspan=2, sticky="ew", pady=4)

        tk.Label(resumen, text="TOTAL A PAGAR:", font=fuente(10, "bold"), bg=SELECCION, fg=NAVY).grid(
            row=4, column=0, sticky="w")
        tk.Label(resumen, textvariable=self.var_total, font=fuente(14, "bold"), bg=SELECCION, fg=NAVY).grid(
            row=4, column=1, sticky="e")

        self.lbl_aviso = ttk.Label(f2, textvariable=self.var_aviso, wraplength=340, font=fuente(9, "bold"))
        self.lbl_aviso.pack(anchor="w", pady=(2, 8))

        self.btn_registrar = ttk.Button(f2, text="Registrar pago", style="Primary.TButton")
        self.btn_registrar.pack(fill="x", side="bottom", ipady=4)

    def vincular(self, ctrl):
        self.btn_buscar.configure(command=ctrl.buscar_alumnos)
        self.entry_busqueda.bind("<Return>", lambda e: ctrl.buscar_alumnos())
        self.tree_alumnos.bind("<<TreeviewSelect>>", lambda e: ctrl.seleccionar_alumno())
        self.combo_concepto.bind("<<ComboboxSelected>>", lambda e: ctrl.al_cambiar_concepto())
        self.entry_monto.bind("<KeyRelease>", lambda e: ctrl.actualizar_vista_previa())
        self.combo_mes.bind("<<ComboboxSelected>>", lambda e: ctrl.actualizar_vista_previa())
        self.spin_ano.configure(command=ctrl.actualizar_vista_previa)
        self.spin_ano.bind("<KeyRelease>", lambda e: ctrl.actualizar_vista_previa())
        self.btn_registrar.configure(command=ctrl.registrar_pago)
        self.btn_imprimir_ticket.configure(command=ctrl.imprimir_ticket_seleccionado)
        self.btn_cancelar.configure(command=ctrl.cancelar_pago)
        self.btn_config.configure(command=ctrl.abrir_configuracion)

    def set_permisos(self, es_admin: bool):
        if es_admin:
            self.btn_config.pack(side="right")
        else:
            self.btn_config.pack_forget()

    def set_fecha_servidor(self, fecha_srv: datetime):
        self.var_fecha_servidor.set(fecha_srv.strftime("%d/%m/%Y"))

    def texto_busqueda(self) -> str:
        return self.var_busqueda.get().strip()

    def alumno_seleccionado(self) -> int | None:
        sel = self.tree_alumnos.selection()
        return int(sel[0]) if sel else None

    def info_alumno_seleccionado(self) -> dict | None:
        aid = self.alumno_seleccionado()
        return self._alumnos_cache.get(aid) if aid else None

    def set_monto_cobrar(self, monto: Decimal):
        estado_previo = str(self.entry_monto.cget("state"))
        self.entry_monto.configure(state="normal")
        self.var_monto_cobrar.set(f"{Decimal(monto):.2f}")
        self.entry_monto.configure(state=estado_previo)

    def set_monto_editable(self, editable: bool):
        self.entry_monto.configure(state="normal" if editable else "readonly")

    def set_bloqueo_adeudo(self, bloquear_concepto: bool, bloquear_periodo: bool):
        """Deshabilita visualmente (en gris) el concepto y/o mes-año mientras existan adeudos obligatorios."""
        self.combo_concepto.configure(state="disabled" if bloquear_concepto else "readonly")
        self.combo_mes.configure(state="disabled" if bloquear_periodo else "readonly")
        self.spin_ano.configure(state="disabled" if bloquear_periodo else "normal")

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
        obs = self.var_obs.get().strip().upper() or None
        raw_monto = self.var_monto_cobrar.get().replace(",", "").replace("$", "").strip()
        try:
            monto = Decimal(raw_monto) if raw_monto else None
        except InvalidOperation:
            monto = Decimal("-1")
        return {
            "clave": concepto.split(" - ")[0] if concepto else None,
            "mes": mes,
            "ano": ano,
            "observaciones": obs,
            "monto": monto,
        }

    def cargar_alumnos(self, filas):
        self._alumnos_cache.clear()
        self.tree_alumnos.delete(*self.tree_alumnos.get_children())
        self.actualizar_banner_alumno(None)
        for idx, a in enumerate(filas):
            self._alumnos_cache[a["id_alumno"]] = a
            cebra = "par" if idx % 2 == 0 else "impar"
            nombre = f"{a['primer_apellido']} {a['segundo_apellido'] or ''} {a['nombre']}".replace("  ", " ").upper()
            self.tree_alumnos.insert("", "end", iid=str(a["id_alumno"]), tags=(cebra,),
                                     values=(
                                         (a["matricula"] or "").upper(),
                                         nombre,
                                         (a["grado_grupo"] or "").upper(),
                                         (a["turno"] or "").upper(),
                                     ))

    def actualizar_banner_alumno(self, alumno: dict | None):
        if not alumno:
            self.var_alumno_info.set("Ningún alumno seleccionado")
            self.var_grupo_info.set("Selecciona un alumno de la lista para ver su grupo")
            return
        nombre = f"{alumno['nombre']} {alumno['primer_apellido']} {alumno.get('segundo_apellido') or ''}".replace("  ", " ").upper()
        mat = (alumno.get("matricula") or "").upper()
        grupo = (alumno.get("grado_grupo") or "SIN GRUPO").upper()
        carrera = (alumno.get("clave_carrera") or "").upper()
        turno = (alumno.get("turno") or "").upper()
        self.var_alumno_info.set(f"{nombre}  ({mat})")
        detalle = f"Grupo: {grupo}" + (f" · {carrera}" if carrera else "") + (f" · {turno}" if turno else "")
        self.var_grupo_info.set(detalle)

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
            self.lbl_aviso.configure(foreground=ROJO)
            return
        self.var_base.set(dinero(calculo.monto_base))
        self.var_dias.set(str(calculo.dias_mora))
        self.var_recargo.set(dinero(calculo.monto_recargo))
        self.var_total.set(dinero(calculo.monto_total))
        if calculo.dias_mora > 0:
            self.var_aviso.set(f"Fuera de plazo ({calculo.dias_mora} día(s) de atraso): recargo de {dinero(calculo.monto_recargo)} aplicado.")
            self.lbl_aviso.configure(foreground=ROJO)
        else:
            self.var_aviso.set("Pago en tiempo (día 1 al 5): sin recargo.")
            self.lbl_aviso.configure(foreground=VERDE)

    def cargar_historial(self, filas):
        self.tree_pagos.delete(*self.tree_pagos.get_children())
        for idx, p in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            periodo = f"{p['mes_pagado']:02d}/{p['ano_pagado']}" if p["mes_pagado"] else "—"
            extra = ("cancelado",) if p["estatus_pago"] == "CANCELADO" else ()
            self.tree_pagos.insert("", "end", iid=str(p["id_pago"]), tags=(cebra, *extra), values=(
                p["folio"], (p["nombre_concepto"] or "").upper(), periodo, dinero(p["monto_base"]),
                dinero(p["monto_recargo"]), dinero(p["monto_total"]),
                p["fecha_pago"].strftime("%d/%m/%Y %H:%M"), (p["estatus_pago"] or "").upper()))

    def limpiar_observaciones(self):
        self.var_obs.set("")

    def pedir_texto(self, titulo: str, mensaje: str) -> str | None:
        return simpledialog.askstring(titulo, mensaje, parent=self)


class ConfigTarifasView(tk.Toplevel, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent)
        self.withdraw()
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
        aplicar_cebra(self.tree_conceptos)
        self.tree_conceptos.pack(fill="both", expand=True)
        self.btn_monto = ttk.Button(f1, text="Editar monto", style="Primary.TButton")
        self.btn_monto.pack(anchor="e", pady=(6, 0))

        f2 = ttk.LabelFrame(self, text="Parámetros de mora", padding=8)
        f2.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.tree_params = ttk.Treeview(f2, columns=("clave", "valor", "desc"), show="headings",
                                        height=4, selectmode="browse")
        for c, t, w in (("clave", "Parámetro", 190), ("valor", "Valor", 70), ("desc", "Descripción", 330)):
            self.tree_params.heading(c, text=t)
            self.tree_params.column(c, width=w)
        aplicar_cebra(self.tree_params)
        self.tree_params.pack(fill="both", expand=True)
        self.btn_param = ttk.Button(f2, text="Editar parámetro", style="Primary.TButton")
        self.btn_param.pack(anchor="e", pady=(6, 0))

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()

    def vincular(self, ctrl):
        self.btn_monto.configure(command=ctrl.editar_monto)
        self.btn_param.configure(command=ctrl.editar_parametro)

    def cargar_conceptos(self, filas):
        self.tree_conceptos.delete(*self.tree_conceptos.get_children())
        for idx, c in enumerate(filas):
            self.tree_conceptos.insert("", "end", iid=c["clave_concepto"],
                                       tags=("par" if idx % 2 == 0 else "impar",),
                                       values=(c["clave_concepto"], c["nombre_concepto"].upper(), dinero(c["monto_base"])))

    def cargar_parametros(self, filas):
        self.tree_params.delete(*self.tree_params.get_children())
        for idx, p in enumerate(filas):
            self.tree_params.insert("", "end", iid=p["clave"],
                                    tags=("par" if idx % 2 == 0 else "impar",),
                                    values=(p["clave"], p["valor"], p["descripcion"]))

    def concepto_seleccionado(self) -> str | None:
        sel = self.tree_conceptos.selection()
        return sel[0] if sel else None

    def parametro_seleccionado(self) -> tuple[str, str] | None:
        sel = self.tree_params.selection()
        return (sel[0], self.tree_params.item(sel[0], "values")[1]) if sel else None

    def pedir_valor(self, titulo: str, mensaje: str, inicial: str = "") -> str | None:
        return simpledialog.askstring(titulo, mensaje, initialvalue=inicial, parent=self)