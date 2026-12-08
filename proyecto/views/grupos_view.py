import tkinter as tk
from tkinter import ttk

from models.grupo_model import MODALIDADES, TURNOS, formatear_ciclo
from views.mensajes import MensajesMixin
from views.theme import PAGE, ROJO, WHITE, aplicar_cebra, fuente, tarjeta, vincular_validacion


class GruposView(ttk.Frame, MensajesMixin):
    """Módulo independiente para el CRUD de grupos escolares."""

    def __init__(self, parent, grupo_model, sesion):
        super().__init__(parent, padding=6)
        self.grupo_model = grupo_model
        self.sesion = sesion
        self._grupos: dict[int, dict] = {}
        self._editando_id: int | None = None
        self._validadores: list[callable] = []

        cuerpo = tk.Frame(self, bg=PAGE)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(0, weight=58, uniform="grupos_cols")
        cuerpo.columnconfigure(1, weight=42, uniform="grupos_cols")
        cuerpo.rowconfigure(0, weight=1)

        # Tabla izquierda
        card_izq = tarjeta(cuerpo, padx=10, pady=12)
        card_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tabla_wrap = tk.Frame(card_izq, bg=WHITE)
        tabla_wrap.pack(fill="both", expand=True)

        cols = ("grado", "turno", "modalidad", "ciclo", "carrera", "alumnos")
        self.tree = ttk.Treeview(tabla_wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(
            cols,
            ("Grupo", "Turno", "Modalidad", "Ciclo", "Carrera", "Activos"),
            (58, 78, 92, 165, 78, 56),
        ):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, minwidth=35, stretch=True,
                             anchor="center" if c == "alumnos" else "w")
        aplicar_cebra(self.tree)

        scroll_y = ttk.Scrollbar(tabla_wrap, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(tabla_wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        tabla_wrap.rowconfigure(0, weight=1)
        tabla_wrap.columnconfigure(0, weight=1)

        pie_izq = tk.Frame(card_izq, bg=WHITE)
        pie_izq.pack(fill="x", pady=(10, 0))
        self.btn_nuevo = ttk.Button(pie_izq, text="Limpiar")
        self.btn_eliminar = ttk.Button(pie_izq, text="Eliminar grupo", style="Danger.TButton")
        if not self.sesion.es_admin:
            self.btn_nuevo.pack(side="left", padx=(0, 6))
            self.btn_eliminar.pack(side="left")

        # Formulario derecha
        card_der = tarjeta(cuerpo, padx=10, pady=12)
        card_der.grid(row=0, column=1, sticky="nsew")

        self.lbl_modo = tk.Label(card_der, text="Nuevo grupo" if not self.sesion.es_admin else "Detalle del grupo",
                                 font=fuente(11, "bold"), bg=WHITE)
        self.lbl_modo.pack(anchor="w", pady=(0, 8))

        form = tk.Frame(card_der, bg=WHITE)
        form.pack(fill="both", expand=True)
        form.columnconfigure(0, weight=1, uniform="form_cols")
        form.columnconfigure(1, weight=1, uniform="form_cols")

        tk.Label(form, text="Modalidad *", font=fuente(8, "bold"), bg=WHITE).grid(row=0, column=0, sticky="w")
        tk.Label(form, text="Turno *", font=fuente(8, "bold"), bg=WHITE).grid(row=0, column=1, sticky="w", padx=(6, 0))

        self.combo_modalidad = ttk.Combobox(form, state="readonly", values=list(MODALIDADES), width=10)
        self.combo_modalidad.grid(row=1, column=0, sticky="ew", pady=(2, 8))
        self.combo_turno = ttk.Combobox(form, state="readonly", values=list(TURNOS), width=10)
        self.combo_turno.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(2, 8))

        self._v = {k: tk.StringVar() for k in ("grado_grupo", "ciclo_escolar", "anio_escolar", "nivel_educativo",
                                               "clave_institucion", "clave_carrera", "cct",
                                               "numero_acuerdo_rvoe", "fecha_acuerdo_rvoe")}

        campos = (
            ("grado_grupo", "Grado / Grupo * (ej. 1A)", "alfanum", True, 20, False),
            ("ciclo_escolar", "Ciclo escolar (ej. 2026-2)", "clave", False, 30, False),
            ("anio_escolar", "Año escolar", "entero", False, 10, False),
            ("nivel_educativo", "Nivel educativo", "letras", False, 50, False),
            ("clave_institucion", "Clave institución", "clave", False, 50, False),
            ("clave_carrera", "Clave carrera", "clave", False, 50, False),
            ("cct", "CCT", "alfanum", False, 20, False),
            ("numero_acuerdo_rvoe", "No. acuerdo RVOE", "clave", False, 100, False),
            ("fecha_acuerdo_rvoe", "Fecha RVOE (dd/mm/aaaa)", "fecha", False, 10, True),
        )
        for i, (clave, texto, tipo, oblig, maxl, es_f) in enumerate(campos):
            r = 2 + (i // 2) * 3
            c = i % 2
            pad = (6, 0) if c == 1 else (0, 0)
            tk.Label(form, text=texto, font=fuente(8, "bold"), bg=WHITE).grid(row=r, column=c, sticky="w", padx=pad)
            ent = ttk.Entry(form, textvariable=self._v[clave], width=10)
            ent.grid(row=r + 1, column=c, sticky="ew", padx=pad, pady=(2, 0))
            err = tk.Label(form, text="", font=fuente(7), bg=WHITE, fg=ROJO)
            err.grid(row=r + 2, column=c, sticky="w", padx=pad)
            if not self.sesion.es_admin:
                self._validadores.append(
                    vincular_validacion(ent, self._v[clave], err, tipo=tipo, obligatorio=oblig, max_len=maxl, es_fecha=es_f)
                )
            else:
                ent.configure(state="disabled")

        if self.sesion.es_admin:
            self.combo_modalidad.configure(state="disabled")
            self.combo_turno.configure(state="disabled")
        else:
            self.btn_guardar = ttk.Button(card_der, text="Guardar grupo", style="Primary.TButton", command=self.guardar)
            self.btn_guardar.pack(fill="x", pady=(10, 0))

        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._al_seleccionar())
        self.btn_nuevo.configure(command=self.limpiar)
        self.btn_eliminar.configure(command=self.eliminar)
        self.cargar()

    def cargar(self):
        filas = self.grupo_model.listar_con_conteo()
        self._grupos = {g["id_grupo"]: g for g in filas}
        self.tree.delete(*self.tree.get_children())
        for idx, g in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            ciclo_vis = formatear_ciclo(g.get("ciclo_escolar"), g.get("modalidad_educativa"))
            self.tree.insert("", "end", iid=str(g["id_grupo"]), tags=(cebra,), values=(
                (g["grado_grupo"] or "").upper(),
                (g["turno"] or "").upper(),
                (g["modalidad_educativa"] or "").upper(),
                ciclo_vis,
                (g.get("clave_carrera") or "—").upper(),
                g.get("alumnos_activos", 0),
            ))

    def _al_seleccionar(self):
        sel = self.tree.selection()
        if not sel:
            return
        g = self._grupos.get(int(sel[0]))
        if not g:
            return
        self._editando_id = g["id_grupo"]
        if not self.sesion.es_admin:
            self.lbl_modo.configure(text=f"Editando: {g['grado_grupo']} ({g['turno']})")
        self.combo_modalidad.set(g["modalidad_educativa"])
        self.combo_turno.set(g["turno"])
        for k, var in self._v.items():
            val = g.get(k)
            var.set(val.strftime("%d/%m/%Y") if k == "fecha_acuerdo_rvoe" and val else str(val or "").upper())

    def limpiar(self):
        self._editando_id = None
        self.tree.selection_remove(*self.tree.selection())
        self.lbl_modo.configure(text="Nuevo grupo")
        self.combo_modalidad.set("")
        self.combo_turno.set("")
        for var in self._v.values():
            var.set("")

    def guardar(self):
        try:
            if not all(fn() for fn in self._validadores):
                raise ValueError("Corrige los campos marcados en rojo antes de guardar.")
            if not self.combo_modalidad.get() or not self.combo_turno.get():
                raise ValueError("Selecciona modalidad y turno.")
            d = {k: v.get().strip().upper() for k, v in self._v.items()}
            d.update(modalidad_educativa=self.combo_modalidad.get().upper(), turno=self.combo_turno.get().upper())
            if d["fecha_acuerdo_rvoe"]:
                from controllers.base_controller import parsear_fecha
                d["fecha_acuerdo_rvoe"] = parsear_fecha(d["fecha_acuerdo_rvoe"], "La fecha del RVOE")
            else:
                d["fecha_acuerdo_rvoe"] = None

            if self._editando_id is None:
                self.grupo_model.crear(d, self.sesion.id_usuario)
                self.mostrar_info("Grupos", "Grupo creado correctamente.")
            else:
                self.grupo_model.actualizar(self._editando_id, d, self.sesion.id_usuario)
                self.mostrar_info("Grupos", "Grupo actualizado.")
            self.limpiar()
            self.cargar()
        except Exception as e:
            self.mostrar_advertencia("Revisa los datos", str(e))

    def eliminar(self):
        sel = self.tree.selection()
        if not sel:
            self.mostrar_advertencia("Grupos", "Selecciona un grupo de la tabla.")
            return
        if not self.confirmar("Eliminar grupo", "¿Eliminar el grupo seleccionado?"):
            return
        try:
            self.grupo_model.eliminar(int(sel[0]), self.sesion.id_usuario)
            self.limpiar()
            self.cargar()
            self.mostrar_info("Grupos", "Grupo eliminado.")
        except Exception as e:
            self.mostrar_error("No se pudo eliminar", str(e))