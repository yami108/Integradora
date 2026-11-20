import tkinter as tk
from tkinter import filedialog, ttk

from views.mensajes import MensajesMixin

DOCUMENTOS = (("curriculum_url", "Currículum"), ("acta_nacimiento_url", "Acta de nacimiento"),
              ("ine_url", "INE"), ("titulo_url", "Título"),
              ("cedula_profesional_url", "Cédula profesional"), ("comprobante_domicilio_url", "Comprob. de domicilio"))
TODOS = "(Todos)"


class PersonalView(ttk.Frame, MensajesMixin):
    def __init__(self, parent, tipos: tuple[str, ...]):
        super().__init__(parent, padding=10)
        self.var_busqueda = tk.StringVar()
        self.var_inactivos = tk.BooleanVar(value=False)
        barra = ttk.Frame(self)
        barra.pack(fill="x")
        self.btn_volver = ttk.Button(barra, text="← Menú")
        self.btn_volver.pack(side="left")
        ttk.Label(barra, text="Personal institucional", font=("Segoe UI", 15, "bold")).pack(side="left", padx=12)

        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=8)
        self.entry_busqueda = ttk.Entry(filtros, textvariable=self.var_busqueda, width=40)
        self.entry_busqueda.pack(side="left")
        self.combo_tipo = ttk.Combobox(filtros, state="readonly", width=18, values=[TODOS, *tipos])
        self.combo_tipo.current(0)
        self.combo_tipo.pack(side="left", padx=6)
        self.chk_inactivos = ttk.Checkbutton(filtros, text="Mostrar inactivos", variable=self.var_inactivos)
        self.chk_inactivos.pack(side="left", padx=6)
        self.btn_buscar = ttk.Button(filtros, text="Buscar")
        self.btn_buscar.pack(side="left")

        cols = ("nombre", "tipo", "curp", "rfc", "docs", "cuenta", "estatus")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, ("Nombre", "Tipo", "CURP", "RFC", "Docs", "Cuenta", "Estatus"),
                           (290, 120, 170, 120, 55, 150, 80)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("inactivo", foreground="#888888")
        self.tree.pack(fill="both", expand=True)

        acciones = ttk.Frame(self)
        acciones.pack(fill="x", pady=(8, 0))
        self.btn_nuevo = ttk.Button(acciones, text="Nuevo")
        self.btn_editar = ttk.Button(acciones, text="Editar")
        self.btn_estatus = ttk.Button(acciones, text="Activar / Desactivar")
        for b in (self.btn_nuevo, self.btn_editar, self.btn_estatus):
            b.pack(side="left", padx=(0, 6))

    def vincular(self, ctrl):
        self.btn_volver.configure(command=ctrl.volver)
        self.btn_buscar.configure(command=ctrl.buscar)
        self.entry_busqueda.bind("<Return>", lambda e: ctrl.buscar())
        self.combo_tipo.bind("<<ComboboxSelected>>", lambda e: ctrl.buscar())
        self.chk_inactivos.configure(command=ctrl.buscar)
        self.btn_nuevo.configure(command=ctrl.nuevo)
        self.btn_editar.configure(command=ctrl.editar)
        self.btn_estatus.configure(command=ctrl.alternar_estatus)
        self.tree.bind("<Double-1>", lambda e: ctrl.editar())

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
            cuenta = f"{p['username']} ({p['rol']})" if p.get("username") else "—"
            self.tree.insert("", "end", iid=str(p["id_personal"]),
                             tags=() if p["estatus"] else ("inactivo",),
                             values=(nombre, p["tipo_personal"], p["curp"], p["rfc"],
                                     f"{docs}/{len(DOCUMENTOS)}", cuenta, "ACTIVO" if p["estatus"] else "INACTIVO"))


class PersonalFormView(tk.Toplevel, MensajesMixin):
    """Formulario modal de alta/edición de personal."""

    def __init__(self, parent, titulo: str, tipos: tuple[str, ...]):
        super().__init__(parent)
        self.title(titulo)
        self.resizable(False, False)
        self.transient(parent)
        marco = ttk.Frame(self, padding=14)
        marco.pack(fill="both", expand=True)
        self._vars = {k: tk.StringVar() for k in
                      ("nombre", "primer_apellido", "segundo_apellido", "curp", "rfc",
                       *[c for c, _ in DOCUMENTOS])}
        ttk.Label(marco, text="Tipo de personal *").grid(row=0, column=0, sticky="w", pady=3)
        self.combo_tipo = ttk.Combobox(marco, state="readonly", values=list(tipos), width=30)
        self.combo_tipo.grid(row=0, column=1, sticky="w", pady=3)
        filas = (("nombre", "Nombre(s) *"), ("primer_apellido", "Primer apellido *"),
                 ("segundo_apellido", "Segundo apellido"), ("curp", "CURP * (18)"), ("rfc", "RFC * (12-13)"))
        for i, (clave, texto) in enumerate(filas, start=1):
            ttk.Label(marco, text=texto).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(marco, textvariable=self._vars[clave], width=33).grid(row=i, column=1, sticky="w", pady=3)
        ttk.Separator(marco).grid(row=6, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Label(marco, text="Documentos (ruta o URL, opcional)").grid(row=7, column=0, columnspan=3, sticky="w")
        for i, (clave, texto) in enumerate(DOCUMENTOS, start=8):
            ttk.Label(marco, text=texto).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(marco, textvariable=self._vars[clave], width=50).grid(row=i, column=1, sticky="w", pady=3)
            ttk.Button(marco, text="Examinar…", command=lambda c=clave: self._examinar(c)).grid(
                row=i, column=2, padx=(6, 0))
        pie = ttk.Frame(marco)
        pie.grid(row=20, column=0, columnspan=3, sticky="e", pady=(12, 0))
        self.btn_guardar = ttk.Button(pie, text="Guardar")
        self.btn_cancelar = ttk.Button(pie, text="Cancelar")
        self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")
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
        d = {k: v.get().strip() for k, v in self._vars.items()}
        d["tipo_personal"] = self.combo_tipo.get()
        return d

    def cargar(self, fila: dict):
        for clave, var in self._vars.items():
            var.set(fila.get(clave) or "")
        self.combo_tipo.set(fila["tipo_personal"])