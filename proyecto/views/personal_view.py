import tkinter as tk
from tkinter import filedialog, ttk

from views.mensajes import MensajesMixin
from views.theme import PAGE, ROJO, WHITE, agregar_placeholder, fuente, tarjeta, vincular_validacion

DOCUMENTOS = (("curriculum_url", "Currículum"), ("acta_nacimiento_url", "Acta de nacimiento"),
              ("ine_url", "INE"), ("titulo_url", "Título"),
              ("cedula_profesional_url", "Cédula profesional"), ("comprobante_domicilio_url", "Comprob. de domicilio"))
TODOS = "(Todos)"


class PersonalView(ttk.Frame, MensajesMixin):
    def __init__(self, parent, tipos: tuple[str, ...]):
        super().__init__(parent, padding=6)
        self.var_busqueda = tk.StringVar()
        self.var_inactivos = tk.BooleanVar(value=False)

        card = tarjeta(self, padx=14, pady=12)
        card.pack(fill="both", expand=True)

        filtros = tk.Frame(card, bg=WHITE)
        filtros.pack(fill="x", pady=(0, 10))
        self.entry_busqueda = ttk.Entry(filtros, textvariable=self.var_busqueda, width=40)
        self.entry_busqueda.pack(side="left")
        agregar_placeholder(self.entry_busqueda, self.var_busqueda, "Buscar por nombre, CURP o RFC...")

        tipos_visibles = [t for t in tipos if t != "SECRETARIA"]
        self.combo_tipo = ttk.Combobox(filtros, state="readonly", width=18, values=[TODOS, *tipos_visibles])
        self.combo_tipo.current(0)
        self.combo_tipo.pack(side="left", padx=6)

        self.chk_inactivos = ttk.Checkbutton(filtros, text="Mostrar inactivos", variable=self.var_inactivos,
                                             style="Card.TCheckbutton")
        self.chk_inactivos.pack(side="left", padx=6)

        self.btn_buscar = ttk.Button(filtros, text="Buscar", style="Primary.TButton")
        self.btn_buscar.pack(side="left")

        tabla_wrap = tk.Frame(card, bg=WHITE)
        tabla_wrap.pack(fill="both", expand=True)

        cols = ("nombre", "tipo", "curp", "rfc", "docs", "cuenta", "estatus")
        self.tree = ttk.Treeview(tabla_wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, ("Nombre", "Tipo", "CURP", "RFC", "Docs", "Cuenta", "Estatus"),
                           (280, 130, 170, 120, 55, 165, 80)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("inactivo", foreground="#888888")

        scroll = ttk.Scrollbar(tabla_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        acciones = tk.Frame(card, bg=WHITE)
        acciones.pack(fill="x", pady=(10, 0))
        self.btn_nuevo = ttk.Button(acciones, text="Nuevo", style="Primary.TButton")
        self.btn_editar = ttk.Button(acciones, text="Editar")
        self.btn_estatus = ttk.Button(acciones, text="Activar / Desactivar")
        for b in (self.btn_nuevo, self.btn_editar, self.btn_estatus):
            b.pack(side="left", padx=(0, 6))
        self.lbl_lectura = ttk.Label(acciones, text="Modo consulta (solo lectura) — Doble clic para ver expediente",
                                     style="Card.TLabel")

    def vincular(self, ctrl):
        self.btn_buscar.configure(command=ctrl.buscar)
        self.entry_busqueda.bind("<Return>", lambda e: ctrl.buscar())
        self.combo_tipo.bind("<<ComboboxSelected>>", lambda e: ctrl.buscar())
        self.chk_inactivos.configure(command=ctrl.buscar)
        self.btn_nuevo.configure(command=ctrl.nuevo)
        self.btn_editar.configure(command=ctrl.editar)
        self.btn_estatus.configure(command=ctrl.alternar_estatus)
        self.tree.bind("<Double-1>", lambda e: ctrl.editar())

    def set_permisos(self, es_admin: bool):
        if es_admin:
            for b in (self.btn_nuevo, self.btn_editar, self.btn_estatus):
                b.pack_forget()
            self.lbl_lectura.pack(side="left")
        else:
            self.lbl_lectura.pack_forget()
            for b in (self.btn_nuevo, self.btn_editar, self.btn_estatus):
                b.pack(side="left", padx=(0, 6))

    def filtros(self) -> dict:
        tipo = self.combo_tipo.get()
        return {"texto": self.var_busqueda.get().strip(), "tipo": None if tipo == TODOS else tipo,
                "inactivos": self.var_inactivos.get()}

    def seleccionado(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def cargar(self, filas):
        self.tree.delete(*self.tree.get_children())
        for p in filas:
            nombre = f"{p['primer_apellido']} {p['segundo_apellido'] or ''} {p['nombre']}".replace("  ", " ")
            docs = sum(1 for campo, _ in DOCUMENTOS if p.get(campo))
            rol_vis = "ADMINISTRADOR" if p.get("rol") == "ADMINISTRADOR" else "ADMINISTRATIVO"
            cuenta = f"{p['username']} ({rol_vis})" if p.get("username") else "—"
            tipo_vis = "ADMINISTRATIVO" if p["tipo_personal"] == "SECRETARIA" else p["tipo_personal"]
            self.tree.insert("", "end", iid=str(p["id_personal"]),
                             tags=() if p["estatus"] else ("inactivo",),
                             values=(nombre, tipo_vis, p["curp"], p["rfc"],
                                     f"{docs}/{len(DOCUMENTOS)}", cuenta, "ACTIVO" if p["estatus"] else "INACTIVO"))


class PersonalFormView(tk.Toplevel, MensajesMixin):
    def __init__(self, parent, titulo: str, tipos: tuple[str, ...], solo_lectura: bool = False):
        super().__init__(parent)
        self.title(titulo)
        self.resizable(False, False)
        self.transient(parent)
        self._validadores: list[callable] = []
        marco = ttk.Frame(self, padding=16)
        marco.pack(fill="both", expand=True)
        self._vars = {k: tk.StringVar() for k in
                      ("nombre", "primer_apellido", "segundo_apellido", "curp", "rfc",
                       *[c for c, _ in DOCUMENTOS])}

        ttk.Label(marco, text="Tipo de personal *").grid(row=0, column=0, sticky="w", pady=4)
        tipos_visibles = [t for t in tipos if t != "SECRETARIA"]
        self.combo_tipo = ttk.Combobox(marco, state="readonly", values=tipos_visibles, width=30)
        self.combo_tipo.grid(row=0, column=1, sticky="w", pady=4)

        filas = (
            ("nombre", "Nombre(s) *", "letras", True, 1, 150),
            ("primer_apellido", "Primer apellido *", "letras", True, 1, 150),
            ("segundo_apellido", "Segundo apellido", "letras", False, 0, 150),
            ("curp", "CURP * (18)", "alfanum", True, 18, 18),
            ("rfc", "RFC * (12-13)", "alfanum", True, 12, 13),
        )
        for idx, (clave, texto, tipo_val, oblig, min_l, max_l) in enumerate(filas):
            r = 1 + idx * 2
            ttk.Label(marco, text=texto).grid(row=r, column=0, sticky="w", pady=(4, 0))
            ent = ttk.Entry(marco, textvariable=self._vars[clave], width=33)
            ent.grid(row=r, column=1, sticky="w", pady=(4, 0))
            err = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
            err.grid(row=r + 1, column=1, sticky="w")
            if not solo_lectura:
                self._validadores.append(
                    vincular_validacion(ent, self._vars[clave], err, tipo=tipo_val, obligatorio=oblig,
                                        min_len=min_l, max_len=max_l)
                )

        ttk.Separator(marco).grid(row=12, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Label(marco, text="Documentos (ruta o URL, opcional)").grid(row=13, column=0, columnspan=3, sticky="w")
        for i, (clave, texto) in enumerate(DOCUMENTOS, start=14):
            ttk.Label(marco, text=texto).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(marco, textvariable=self._vars[clave], width=50).grid(row=i, column=1, sticky="w", pady=3)
            if not solo_lectura:
                ttk.Button(marco, text="Examinar…", command=lambda c=clave: self._examinar(c)).grid(
                    row=i, column=2, padx=(6, 0))

        pie = ttk.Frame(marco)
        pie.grid(row=22, column=0, columnspan=3, sticky="e", pady=(12, 0))
        self.btn_guardar = ttk.Button(pie, text="Guardar", style="Primary.TButton")
        self.btn_cancelar = ttk.Button(pie, text="Cerrar" if solo_lectura else "Cancelar")
        if not solo_lectura:
            self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")

        if solo_lectura:
            for hijo in marco.winfo_children():
                if isinstance(hijo, (ttk.Entry, ttk.Combobox)):
                    hijo.configure(state="disabled")
        self.grab_set()

    def _examinar(self, clave: str):
        ruta = filedialog.askopenfilename(parent=self, title="Seleccionar documento")
        if ruta:
            self._vars[clave].set(ruta)

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        if not all(fn() for fn in self._validadores):
            raise ValueError("Revisa los campos marcados en rojo antes de guardar.")
        d = {k: v.get().strip() for k, v in self._vars.items()}
        d["tipo_personal"] = self.combo_tipo.get()
        return d

    def cargar(self, fila: dict):
        for clave, var in self._vars.items():
            var.set(fila.get(clave) or "")
        tipo = "ADMINISTRATIVO" if fila["tipo_personal"] == "SECRETARIA" else fila["tipo_personal"]
        self.combo_tipo.set(tipo)