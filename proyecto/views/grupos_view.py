import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import PAGE, ROJO, WHITE, aplicar_cebra, fuente, tarjeta, vincular_validacion


class GruposView(ttk.Frame, MensajesMixin):
    """Vista pura para el CRUD de grupos escolares (sin acceso directo al modelo)."""

    def __init__(self, parent, sesion):
        super().__init__(parent, padding=6)
        self.sesion = sesion
        self._grupos: dict[int, dict] = {}
        self._editando_id: int | None = None
        self._validadores: list[callable] = []
        self._on_seleccionar = None
        self._en_mayusculas = False

        cuerpo = tk.Frame(self, bg=PAGE)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(0, weight=58, uniform="grupos_cols")
        cuerpo.columnconfigure(1, weight=42, uniform="grupos_cols")
        cuerpo.rowconfigure(0, weight=1)

        # Tabla izquierda (con todas las columnas y scroll horizontal)
        card_izq = tarjeta(cuerpo, padx=10, pady=12)
        card_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tabla_wrap = tk.Frame(card_izq, bg=WHITE)
        tabla_wrap.pack(fill="both", expand=True)

        cols = (
            "grado",
            "turno",
            "modalidad",
            "ciclo",
            "anio",
            "nivel",
            "institucion",
            "carrera",
            "cct",
            "rvoe",
            "fecha_rvoe",
            "alumnos",
        )
        encabezados = (
            "Grupo",
            "Turno",
            "Modalidad",
            "Ciclo escolar",
            "Año",
            "Nivel educativo",
            "Clave institución",
            "Clave carrera",
            "CCT",
            "No. acuerdo RVOE",
            "Fecha RVOE",
            "Activos",
        )
        anchos = (65, 95, 110, 195, 60, 120, 125, 110, 105, 135, 95, 60)

        self.tree = ttk.Treeview(tabla_wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, encabezados, anchos):
            self.tree.heading(c, text=t)
            self.tree.column(
                c,
                width=w,
                minwidth=w,
                stretch=False,
                anchor="center" if c in ("alumnos", "anio", "fecha_rvoe") else "w",
            )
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

        self.lbl_modo = tk.Label(
            card_der,
            text="Nuevo grupo" if not self.sesion.es_admin else "Detalle del grupo",
            font=fuente(11, "bold"),
            bg=WHITE,
        )
        self.lbl_modo.pack(anchor="w", pady=(0, 8))

        form = tk.Frame(card_der, bg=WHITE)
        form.pack(fill="both", expand=True)
        form.columnconfigure(0, weight=1, uniform="form_cols")
        form.columnconfigure(1, weight=1, uniform="form_cols")

        tk.Label(form, text="Modalidad *", font=fuente(8, "bold"), bg=WHITE).grid(row=0, column=0, sticky="w")
        tk.Label(form, text="Turno *", font=fuente(8, "bold"), bg=WHITE).grid(row=0, column=1, sticky="w", padx=(6, 0))

        self.combo_modalidad = ttk.Combobox(form, state="readonly", values=[], width=10)
        self.combo_modalidad.grid(row=1, column=0, sticky="ew", pady=(2, 8))
        self.combo_turno = ttk.Combobox(form, state="readonly", values=[], width=10)
        self.combo_turno.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(2, 8))

        self._v = {
            k: tk.StringVar()
            for k in (
                "grado_grupo",
                "ciclo_escolar",
                "anio_escolar",
                "nivel_educativo",
                "clave_institucion",
                "clave_carrera",
                "cct",
                "numero_acuerdo_rvoe",
                "fecha_acuerdo_rvoe",
            )
        }

        # Forzar mayúsculas en tiempo real en todos los campos de texto libre
        for var in self._v.values():
            var.trace_add("write", lambda *_args, v=var: self._forzar_mayusculas(v))

        campos = (
            ("grado_grupo", "Grado / Grupo * (ej. 1A)", "alfanum", True, 20, False),
            ("ciclo_escolar", "Ciclo escolar (ej. 2026-2)", "clave", False, 30, False),
            ("anio_escolar", "Año escolar", "entero", False, 10, False),
            ("nivel_educativo", "Nivel educativo (ej. TSU, LIC)", "letras", False, 50, False),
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
            self.btn_guardar = ttk.Button(card_der, text="Guardar grupo", style="Primary.TButton")
            self.btn_guardar.pack(fill="x", pady=(10, 0))

        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._emitir_seleccion())

    def _forzar_mayusculas(self, var: tk.StringVar):
        if self._en_mayusculas:
            return
        actual = var.get()
        mayus = actual.upper()
        if actual != mayus:
            self._en_mayusculas = True
            var.set(mayus)
            self._en_mayusculas = False

    def configurar_catalogos(self, modalidades, turnos):
        self.combo_modalidad.configure(values=list(modalidades))
        self.combo_turno.configure(values=list(turnos))

    def vincular_eventos(self, on_guardar, on_eliminar, on_limpiar, on_seleccionar):
        self._on_seleccionar = on_seleccionar
        self.btn_nuevo.configure(command=on_limpiar)
        self.btn_eliminar.configure(command=on_eliminar)
        if not self.sesion.es_admin:
            self.btn_guardar.configure(command=on_guardar)

    def renderizar_tabla(self, filas: list[dict]):
        self._grupos = {g["id_grupo"]: g for g in filas}
        self.tree.delete(*self.tree.get_children())
        for idx, g in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            fecha_rvoe = g.get("fecha_acuerdo_rvoe")
            fecha_txt = fecha_rvoe.strftime("%d/%m/%Y") if fecha_rvoe else "—"
            self.tree.insert(
                "",
                "end",
                iid=str(g["id_grupo"]),
                tags=(cebra,),
                values=(
                    (g.get("grado_grupo") or "").upper(),
                    (g.get("turno") or "").upper(),
                    (g.get("modalidad_educativa") or "").upper(),
                    (g.get("ciclo_visual") or "").upper(),
                    str(g.get("anio_escolar") or "—").upper(),
                    (g.get("nivel_educativo") or "—").upper(),
                    (g.get("clave_institucion") or "—").upper(),
                    (g.get("clave_carrera") or "—").upper(),
                    (g.get("cct") or "—").upper(),
                    (g.get("numero_acuerdo_rvoe") or "—").upper(),
                    fecha_txt,
                    g.get("alumnos_activos", 0),
                ),
            )

    def _emitir_seleccion(self):
        id_sel = self.obtener_id_seleccionado()
        if id_sel is not None and self._on_seleccionar:
            self._on_seleccionar(id_sel)

    def obtener_id_seleccionado(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def obtener_grupo_cache(self, id_grupo: int) -> dict | None:
        return self._grupos.get(id_grupo)

    def cargar_formulario(self, g: dict):
        self._editando_id = g["id_grupo"]
        if not self.sesion.es_admin:
            self.lbl_modo.configure(text=f"Editando: {g['grado_grupo']} ({g['turno']})")
        self.combo_modalidad.set((g.get("modalidad_educativa") or "").upper())
        self.combo_turno.set((g.get("turno") or "").upper())
        for k, var in self._v.items():
            val = g.get(k)
            var.set(val.strftime("%d/%m/%Y") if k == "fecha_acuerdo_rvoe" and val else str(val or "").upper())

    def limpiar_formulario(self):
        self._editando_id = None
        self.tree.selection_remove(*self.tree.selection())
        self.lbl_modo.configure(text="Nuevo grupo" if not self.sesion.es_admin else "Detalle del grupo")
        self.combo_modalidad.set("")
        self.combo_turno.set("")
        for var in self._v.values():
            var.set("")

    def leer_formulario(self) -> tuple[dict, int | None]:
        if not all(fn() for fn in self._validadores):
            raise ValueError("Corrige los campos marcados en rojo antes de guardar.")
        if not self.combo_modalidad.get() or not self.combo_turno.get():
            raise ValueError("Selecciona modalidad y turno.")
        d = {k: v.get().strip().upper() for k, v in self._v.items()}
        d.update(modalidad_educativa=self.combo_modalidad.get().upper(), turno=self.combo_turno.get().upper())
        return d, self._editando_id