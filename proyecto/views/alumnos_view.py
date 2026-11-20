import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin

TODOS = "(Todos)"
ENTIDADES = ("AGUASCALIENTES", "BAJA CALIFORNIA", "BAJA CALIFORNIA SUR", "CAMPECHE", "CHIAPAS", "CHIHUAHUA",
             "CIUDAD DE MÉXICO", "COAHUILA", "COLIMA", "DURANGO", "GUANAJUATO", "GUERRERO", "HIDALGO", "JALISCO",
             "MÉXICO", "MICHOACÁN", "MORELOS", "NAYARIT", "NUEVO LEÓN", "OAXACA", "PUEBLA", "QUERÉTARO",
             "QUINTANA ROO", "SAN LUIS POTOSÍ", "SINALOA", "SONORA", "TABASCO", "TAMAULIPAS", "TLAXCALA",
             "VERACRUZ", "YUCATÁN", "ZACATECAS")


class AlumnosView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.var_busqueda = tk.StringVar()
        barra = ttk.Frame(self)
        barra.pack(fill="x")
        self.btn_volver = ttk.Button(barra, text="← Menú")
        self.btn_volver.pack(side="left")
        ttk.Label(barra, text="Alumnos", font=("Segoe UI", 15, "bold")).pack(side="left", padx=12)
        self.btn_grupo = ttk.Button(barra, text="Nuevo grupo (Admin)")
        self.btn_grupo.pack(side="right")

        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=8)
        self.entry_busqueda = ttk.Entry(filtros, textvariable=self.var_busqueda, width=34)
        self.entry_busqueda.pack(side="left")
        self.combo_grupo = ttk.Combobox(filtros, state="readonly", width=46, values=[TODOS])
        self.combo_grupo.current(0)
        self.combo_grupo.pack(side="left", padx=6)
        self.combo_estatus = ttk.Combobox(filtros, state="readonly", width=12,
                                          values=["ACTIVO", "BAJA", "EGRESADO", TODOS])
        self.combo_estatus.current(0)
        self.combo_estatus.pack(side="left")
        self.btn_buscar = ttk.Button(filtros, text="Buscar")
        self.btn_buscar.pack(side="left", padx=6)

        cols = ("matricula", "nombre", "grupo", "turno", "curp", "inscripcion", "estatus")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, ("Matrícula", "Alumno", "Grupo", "Turno", "CURP", "Inscripción", "Estatus"),
                           (115, 290, 70, 100, 160, 100, 90)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("baja", foreground="#888888")
        self.tree.tag_configure("egresado", foreground="#1565c0")
        self.tree.pack(fill="both", expand=True)
        self.lbl_total = ttk.Label(self, text="")
        self.lbl_total.pack(anchor="w", pady=(4, 0))

        acciones = ttk.Frame(self)
        acciones.pack(fill="x", pady=(6, 0))
        self.btn_nuevo = ttk.Button(acciones, text="Nuevo alumno")
        self.btn_editar = ttk.Button(acciones, text="Editar / cambiar de grupo")
        self.mb_estatus = ttk.Menubutton(acciones, text="Cambiar estatus ▾")
        self.menu_estatus = tk.Menu(self.mb_estatus, tearoff=0)
        self.mb_estatus.configure(menu=self.menu_estatus)
        for b in (self.btn_nuevo, self.btn_editar, self.mb_estatus):
            b.pack(side="left", padx=(0, 6))

    def vincular(self, ctrl):
        self.btn_volver.configure(command=ctrl.volver)
        self.btn_grupo.configure(command=ctrl.nuevo_grupo)
        self.btn_buscar.configure(command=ctrl.buscar)
        self.entry_busqueda.bind("<Return>", lambda e: ctrl.buscar())
        self.combo_grupo.bind("<<ComboboxSelected>>", lambda e: ctrl.buscar())
        self.combo_estatus.bind("<<ComboboxSelected>>", lambda e: ctrl.buscar())
        self.btn_nuevo.configure(command=ctrl.nuevo)
        self.btn_editar.configure(command=ctrl.editar)
        self.tree.bind("<Double-1>", lambda e: ctrl.editar())
        for estatus, texto in (("ACTIVO", "Reactivar (ACTIVO)"), ("BAJA", "Dar de baja (BAJA)"),
                               ("EGRESADO", "Marcar como egresado (EGRESADO)")):
            self.menu_estatus.add_command(label=texto, command=lambda e=estatus: ctrl.cambiar_estatus(e))

    def set_permisos(self, es_admin: bool):
        self.btn_grupo.configure(state="normal" if es_admin else "disabled")

    def filtros(self) -> dict:
        i = self.combo_grupo.current()
        est = self.combo_estatus.get()
        return {"texto": self.var_busqueda.get().strip(), "indice_grupo": i - 1 if i > 0 else None,
                "estatus": None if est == TODOS else est}

    def cargar_grupos_filtro(self, etiquetas: list[str]):
        previo = self.combo_grupo.current()
        self.combo_grupo.configure(values=[TODOS, *etiquetas])
        self.combo_grupo.current(previo if 0 <= previo <= len(etiquetas) else 0)

    def seleccionado(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def cargar(self, filas):
        self.tree.delete(*self.tree.get_children())
        for a in filas:
            nombre = f"{a['primer_apellido']} {a['segundo_apellido'] or ''} {a['nombre']}".replace("  ", " ")
            tags = {"BAJA": ("baja",), "EGRESADO": ("egresado",)}.get(a["estatus"], ())
            self.tree.insert("", "end", iid=str(a["id_alumno"]), tags=tags, values=(
                a["matricula"], nombre, a["grado_grupo"], a["turno"], a["curp"] or "—",
                a["fecha_inscripcion"].strftime("%d/%m/%Y"), a["estatus"]))
        self.lbl_total.configure(text=f"{len(filas)} alumno(s)")


class AlumnoFormView(tk.Toplevel, MensajesMixin):
    """Formulario modal de alta / edición de alumno."""

    def __init__(self, parent, titulo: str, etiquetas_grupo: list[str]):
        super().__init__(parent)
        self.title(titulo)
        self.resizable(False, False)
        self.transient(parent)
        marco = ttk.Frame(self, padding=14)
        marco.pack(fill="both", expand=True)
        self._v = {k: tk.StringVar() for k in ("matricula", "nombre", "primer_apellido", "segundo_apellido",
                                               "curp", "fecha_nacimiento", "fecha_inscripcion")}
        self.var_nee = tk.BooleanVar(value=False)
        self.var_antecedente = tk.BooleanVar(value=True)

        def etiqueta(fila, col, texto):
            ttk.Label(marco, text=texto).grid(row=fila, column=col, sticky="w", pady=3, padx=(0, 6))

        etiqueta(0, 0, "Grupo *")
        self.combo_grupo = ttk.Combobox(marco, state="readonly", values=etiquetas_grupo, width=70)
        self.combo_grupo.grid(row=0, column=1, columnspan=3, sticky="w", pady=3)
        etiqueta(1, 0, "Matrícula *")
        ttk.Entry(marco, textvariable=self._v["matricula"], width=28).grid(row=1, column=1, sticky="w")
        etiqueta(1, 2, "Género")
        self.combo_genero = ttk.Combobox(marco, state="readonly", values=["", "MASCULINO", "FEMENINO", "OTRO"], width=26)
        self.combo_genero.grid(row=1, column=3, sticky="w")
        etiqueta(2, 0, "Nombre(s) *")
        ttk.Entry(marco, textvariable=self._v["nombre"], width=28).grid(row=2, column=1, sticky="w")
        etiqueta(2, 2, "Primer apellido *")
        ttk.Entry(marco, textvariable=self._v["primer_apellido"], width=28).grid(row=2, column=3, sticky="w")
        etiqueta(3, 0, "Segundo apellido")
        ttk.Entry(marco, textvariable=self._v["segundo_apellido"], width=28).grid(row=3, column=1, sticky="w")
        etiqueta(3, 2, "CURP (18)")
        ttk.Entry(marco, textvariable=self._v["curp"], width=28).grid(row=3, column=3, sticky="w")
        etiqueta(4, 0, "Fecha nac. (dd/mm/aaaa)")
        ttk.Entry(marco, textvariable=self._v["fecha_nacimiento"], width=28).grid(row=4, column=1, sticky="w")
        etiqueta(4, 2, "País de nacimiento")
        self.combo_pais_nac = ttk.Combobox(marco, values=["MÉXICO"], width=26)
        self.combo_pais_nac.set("MÉXICO")
        self.combo_pais_nac.grid(row=4, column=3, sticky="w")
        etiqueta(5, 0, "Entidad de nacimiento")
        self.combo_entidad = ttk.Combobox(marco, values=list(ENTIDADES), width=26)
        self.combo_entidad.grid(row=5, column=1, sticky="w")
        etiqueta(5, 2, "País de procedencia")
        self.combo_pais_proc = ttk.Combobox(marco, values=["MÉXICO"], width=26)
        self.combo_pais_proc.set("MÉXICO")
        self.combo_pais_proc.grid(row=5, column=3, sticky="w")
        etiqueta(6, 0, "Fecha inscripción * (dd/mm/aaaa)")
        ttk.Entry(marco, textvariable=self._v["fecha_inscripcion"], width=28).grid(row=6, column=1, sticky="w")
        ttk.Checkbutton(marco, text="Necesidad educativa especial", variable=self.var_nee).grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(marco, text="Presenta antecedente académico", variable=self.var_antecedente).grid(
            row=7, column=2, columnspan=2, sticky="w", pady=(8, 0))
        pie = ttk.Frame(marco)
        pie.grid(row=8, column=0, columnspan=4, sticky="e", pady=(14, 0))
        self.btn_guardar = ttk.Button(pie, text="Guardar")
        self.btn_cancelar = ttk.Button(pie, text="Cancelar")
        self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")
        self.grab_set()

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        d = {k: v.get().strip() for k, v in self._v.items()}
        d.update(indice_grupo=self.combo_grupo.current(), genero=self.combo_genero.get(),
                 pais_nacimiento=self.combo_pais_nac.get().strip(), entidad_nacimiento=self.combo_entidad.get().strip(),
                 pais_procedencia=self.combo_pais_proc.get().strip(),
                 necesidad_educativa_especial=self.var_nee.get(), presenta_antecedente_academico=self.var_antecedente.get())
        return d

    def set_fecha_inscripcion(self, texto: str):
        self._v["fecha_inscripcion"].set(texto)

    def cargar(self, fila: dict, indice_grupo: int):
        for k, var in self._v.items():
            valor = fila.get(k)
            var.set(valor.strftime("%d/%m/%Y") if k in ("fecha_nacimiento", "fecha_inscripcion") and valor else (valor or ""))
        if indice_grupo >= 0:
            self.combo_grupo.current(indice_grupo)
        self.combo_genero.set(fila.get("genero") or "")
        self.combo_pais_nac.set(fila.get("pais_nacimiento") or "")
        self.combo_entidad.set(fila.get("entidad_nacimiento") or "")
        self.combo_pais_proc.set(fila.get("pais_procedencia") or "")
        self.var_nee.set(bool(fila.get("necesidad_educativa_especial")))
        self.var_antecedente.set(bool(fila.get("presenta_antecedente_academico")))


class GrupoFormView(tk.Toplevel, MensajesMixin):
    """Alta mínima de grupo (solo Administrador). El módulo completo de grupos llegará después."""

    def __init__(self, parent, modalidades, turnos):
        super().__init__(parent)
        self.title("Nuevo grupo")
        self.resizable(False, False)
        self.transient(parent)
        marco = ttk.Frame(self, padding=14)
        marco.pack(fill="both", expand=True)
        self._v = {k: tk.StringVar() for k in ("grado_grupo", "ciclo_escolar", "anio_escolar", "nivel_educativo",
                                               "clave_institucion", "clave_carrera", "cct",
                                               "numero_acuerdo_rvoe", "fecha_acuerdo_rvoe")}

        def etiqueta(fila, col, texto):
            ttk.Label(marco, text=texto).grid(row=fila, column=col, sticky="w", pady=3, padx=(0, 6))

        etiqueta(0, 0, "Modalidad *")
        self.combo_modalidad = ttk.Combobox(marco, state="readonly", values=list(modalidades), width=26)
        self.combo_modalidad.grid(row=0, column=1, sticky="w")
        etiqueta(0, 2, "Turno *")
        self.combo_turno = ttk.Combobox(marco, state="readonly", values=list(turnos), width=26)
        self.combo_turno.grid(row=0, column=3, sticky="w")
        campos = (("grado_grupo", "Grado/grupo * (ej. 1A)"), ("ciclo_escolar", "Ciclo escolar (ej. 2026-2027)"),
                  ("anio_escolar", "Año escolar"), ("nivel_educativo", "Nivel educativo"),
                  ("clave_institucion", "Clave institución"), ("clave_carrera", "Clave carrera"),
                  ("cct", "CCT"), ("numero_acuerdo_rvoe", "No. acuerdo RVOE"),
                  ("fecha_acuerdo_rvoe", "Fecha RVOE (dd/mm/aaaa)"))
        for i, (clave, texto) in enumerate(campos):
            fila, col = 1 + i // 2, (i % 2) * 2
            etiqueta(fila, col, texto)
            ttk.Entry(marco, textvariable=self._v[clave], width=28).grid(row=fila, column=col + 1, sticky="w")
        pie = ttk.Frame(marco)
        pie.grid(row=10, column=0, columnspan=4, sticky="e", pady=(14, 0))
        self.btn_guardar = ttk.Button(pie, text="Crear grupo")
        self.btn_cancelar = ttk.Button(pie, text="Cancelar")
        self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")
        self.grab_set()

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar_grupo)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario_grupo)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario_grupo)

    def datos(self) -> dict:
        d = {k: v.get().strip() for k, v in self._v.items()}
        d.update(modalidad_educativa=self.combo_modalidad.get(), turno=self.combo_turno.get())
        return d