import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import (PAGE, ROJO, WHITE, agregar_placeholder,
                         fuente, tarjeta, vincular_validacion)

TODOS = "(Todos)"
ENTIDADES = ("AGUASCALIENTES", "BAJA CALIFORNIA", "BAJA CALIFORNIA SUR", "CAMPECHE", "CHIAPAS", "CHIHUAHUA",
             "CIUDAD DE MÉXICO", "COAHUILA", "COLIMA", "DURANGO", "GUANAJUATO", "GUERRERO", "HIDALGO", "JALISCO",
             "MÉXICO", "MICHOACÁN", "MORELOS", "NAYARIT", "NUEVO LEÓN", "OAXACA", "PUEBLA", "QUERÉTARO",
             "QUINTANA ROO", "SAN LUIS POTOSÍ", "SINALOA", "SONORA", "TABASCO", "TAMAULIPAS", "TLAXCALA",
             "VERACRUZ", "YUCATÁN", "ZACATECAS")


class AlumnosView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=6)
        self.var_busqueda = tk.StringVar()
        self._solo_lectura = False

        card = tarjeta(self, padx=14, pady=12)
        card.pack(fill="both", expand=True)

        filtros = tk.Frame(card, bg=WHITE)
        filtros.pack(fill="x", pady=(0, 10))
        self.entry_busqueda = ttk.Entry(filtros, textvariable=self.var_busqueda, width=34)
        self.entry_busqueda.pack(side="left")
        agregar_placeholder(self.entry_busqueda, self.var_busqueda, "Buscar por matrícula, nombre o CURP...")

        self.combo_grupo = ttk.Combobox(filtros, state="readonly", width=44, values=[TODOS])
        self.combo_grupo.current(0)
        self.combo_grupo.pack(side="left", padx=6)

        self.combo_estatus = ttk.Combobox(filtros, state="readonly", width=12,
                                          values=["ACTIVO", "BAJA", "EGRESADO", TODOS])
        self.combo_estatus.current(0)
        self.combo_estatus.pack(side="left")

        self.btn_buscar = ttk.Button(filtros, text="Buscar", style="Primary.TButton")
        self.btn_buscar.pack(side="left", padx=6)

        tabla_wrap = tk.Frame(card, bg=WHITE)
        tabla_wrap.pack(fill="both", expand=True)

        cols = ("matricula", "nombre", "grupo", "turno", "curp", "inscripcion", "estatus")
        self.tree = ttk.Treeview(tabla_wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, ("Matrícula", "Alumno", "Grupo", "Turno", "CURP", "Inscripción", "Estatus"),
                           (115, 280, 70, 100, 160, 100, 90)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("baja", foreground="#888888")
        self.tree.tag_configure("egresado", foreground="#182D6B")

        scroll = ttk.Scrollbar(tabla_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        pie = tk.Frame(card, bg=WHITE)
        pie.pack(fill="x", pady=(10, 0))

        self.btn_nuevo = ttk.Button(pie, text="Nuevo alumno", style="Primary.TButton")
        self.btn_editar = ttk.Button(pie, text="Editar / cambiar de grupo")
        self.mb_estatus = ttk.Menubutton(pie, text="Cambiar estatus ▾")
        self.menu_estatus = tk.Menu(self.mb_estatus, tearoff=0)
        self.mb_estatus.configure(menu=self.menu_estatus)
        for b in (self.btn_nuevo, self.btn_editar, self.mb_estatus):
            b.pack(side="left", padx=(0, 6))

        self.lbl_lectura = ttk.Label(pie, text="Modo consulta (solo lectura) — Doble clic para ver ficha",
                                     style="Card.TLabel")
        self.lbl_total = ttk.Label(pie, text="", style="Card.TLabel")
        self.lbl_total.pack(side="right")

    def vincular(self, ctrl):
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
        self._solo_lectura = es_admin
        if es_admin:
            for b in (self.btn_nuevo, self.btn_editar, self.mb_estatus):
                b.pack_forget()
            self.lbl_lectura.pack(side="left")
        else:
            self.lbl_lectura.pack_forget()
            for b in (self.btn_nuevo, self.btn_editar, self.mb_estatus):
                b.pack(side="left", padx=(0, 6))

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
    def __init__(self, parent, titulo: str, etiquetas_grupo: list[str], solo_lectura: bool = False):
        super().__init__(parent)
        self.title(titulo)
        self.resizable(False, False)
        self.transient(parent)
        self._solo_lectura = solo_lectura
        marco = ttk.Frame(self, padding=16)
        marco.pack(fill="both", expand=True)
        self._v = {k: tk.StringVar() for k in ("matricula", "nombre", "primer_apellido", "segundo_apellido",
                                               "curp", "fecha_nacimiento", "fecha_inscripcion")}
        self.var_nee = tk.BooleanVar(value=False)
        self.var_antecedente = tk.BooleanVar(value=True)
        self._validadores: list[callable] = []

        def etiqueta(fila, col, texto):
            ttk.Label(marco, text=texto).grid(row=fila, column=col, sticky="w", pady=(4, 0), padx=(0, 8))

        def campo_validado(fila, col, clave, tipo, obligatorio=False, min_len=0, max_len=0, es_fecha=False):
            ent = ttk.Entry(marco, textvariable=self._v[clave], width=28)
            ent.grid(row=fila, column=col, sticky="w", pady=(4, 0))
            err = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO, wraplength=210, justify="left")
            err.grid(row=fila + 1, column=col, sticky="w")
            if not solo_lectura:
                self._validadores.append(
                    vincular_validacion(ent, self._v[clave], err, tipo=tipo, obligatorio=obligatorio,
                                        min_len=min_len, max_len=max_len, es_fecha=es_fecha)
                )
            return ent

        etiqueta(0, 0, "Grupo *")
        self.combo_grupo = ttk.Combobox(marco, state="readonly", values=etiquetas_grupo, width=70)
        self.combo_grupo.grid(row=0, column=1, columnspan=3, sticky="w", pady=4)

        etiqueta(1, 0, "Matrícula *")
        campo_validado(1, 1, "matricula", "alfanum", obligatorio=True, min_len=3, max_len=30)
        etiqueta(1, 2, "Género")
        self.combo_genero = ttk.Combobox(marco, state="readonly", values=["", "MASCULINO", "FEMENINO", "OTRO"], width=26)
        self.combo_genero.grid(row=1, column=3, sticky="w", pady=(4, 0))

        etiqueta(3, 0, "Nombre(s) *")
        campo_validado(3, 1, "nombre", "letras", obligatorio=True, max_len=150)
        etiqueta(3, 2, "Primer apellido *")
        campo_validado(3, 3, "primer_apellido", "letras", obligatorio=True, max_len=150)

        etiqueta(5, 0, "Segundo apellido")
        campo_validado(5, 1, "segundo_apellido", "letras", obligatorio=False, max_len=150)
        etiqueta(5, 2, "CURP (18)")
        campo_validado(5, 3, "curp", "alfanum", obligatorio=False, min_len=18, max_len=18)

        etiqueta(7, 0, "Fecha nac. (dd/mm/aaaa)")
        campo_validado(7, 1, "fecha_nacimiento", "fecha", obligatorio=False, es_fecha=True)
        etiqueta(7, 2, "País de nacimiento")
        self.combo_pais_nac = ttk.Combobox(marco, values=["MÉXICO"], width=26)
        self.combo_pais_nac.set("MÉXICO")
        self.combo_pais_nac.grid(row=7, column=3, sticky="w", pady=(4, 0))

        etiqueta(9, 0, "Entidad de nacimiento")
        self.combo_entidad = ttk.Combobox(marco, values=list(ENTIDADES), width=26)
        self.combo_entidad.grid(row=9, column=1, sticky="w", pady=(4, 0))
        etiqueta(9, 2, "País de procedencia")
        self.combo_pais_proc = ttk.Combobox(marco, values=["MÉXICO"], width=26)
        self.combo_pais_proc.set("MÉXICO")
        self.combo_pais_proc.grid(row=9, column=3, sticky="w", pady=(4, 0))

        etiqueta(11, 0, "Fecha inscripción * (dd/mm/aaaa)")
        campo_validado(11, 1, "fecha_inscripcion", "fecha", obligatorio=True, es_fecha=True)

        ttk.Checkbutton(marco, text="Necesidad educativa especial", variable=self.var_nee).grid(
            row=13, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(marco, text="Presenta antecedente académico", variable=self.var_antecedente).grid(
            row=13, column=2, columnspan=2, sticky="w", pady=(8, 0))

        pie = ttk.Frame(marco)
        pie.grid(row=14, column=0, columnspan=4, sticky="e", pady=(14, 0))
        self.btn_guardar = ttk.Button(pie, text="Guardar", style="Primary.TButton")
        self.btn_cancelar = ttk.Button(pie, text="Cerrar" if solo_lectura else "Cancelar")
        if not solo_lectura:
            self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")

        if solo_lectura:
            for hijo in marco.winfo_children():
                if isinstance(hijo, (ttk.Entry, ttk.Combobox, ttk.Checkbutton)):
                    hijo.configure(state="disabled")
        self.grab_set()

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        if not all(fn() for fn in self._validadores):
            raise ValueError("Revisa los campos marcados en rojo antes de guardar.")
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