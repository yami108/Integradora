import re
import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import (PAGE, ROJO, WHITE, agregar_placeholder, aplicar_cebra,
                         centrar_ventana, fuente, tarjeta, vincular_validacion)

TODOS = "(Todos)"
PAISES = ("MÉXICO", "ESTADOS UNIDOS", "CANADÁ", "OTRO")
ENTIDADES = ("AGUASCALIENTES", "BAJA CALIFORNIA", "BAJA CALIFORNIA SUR", "CAMPECHE", "CHIAPAS", "CHIHUAHUA",
             "CIUDAD DE MÉXICO", "COAHUILA", "COLIMA", "DURANGO", "GUANAJUATO", "GUERRERO", "HIDALGO", "JALISCO",
             "MÉXICO", "MICHOACÁN", "MORELOS", "NAYARIT", "NUEVO LEÓN", "OAXACA", "PUEBLA", "QUERÉTARO",
             "QUINTANA ROO", "SAN LUIS POTOSÍ", "SINALOA", "SONORA", "TABASCO", "TAMAULIPAS", "TLAXCALA",
             "VERACRUZ", "YUCATÁN", "ZACATECAS", "EXTRANJERO")

_CURP_RE = re.compile(r"^[A-Z]{4}\d{6}[HM][A-Z]{5}[0-9A-Z]\d$")
_VOCALES_RE = re.compile(r"[AEIOUÁÉÍÓÚÜ]", re.IGNORECASE)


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

        cols = (
            "matricula", "nombre", "primer_apellido", "segundo_apellido",
            "grupo", "turno", "genero", "curp",
            "nacimiento", "pais_nac", "entidad_nac", "pais_proc",
            "nee", "antecedente", "inscripcion", "estatus"
        )
        titulos = (
            "Matrícula", "Nombre(s)", "Primer apellido", "Segundo apellido",
            "Grupo", "Turno", "Género", "CURP",
            "Fecha nac.", "País nac.", "Entidad nac.", "País proc.",
            "NEE", "Antecedente", "Inscripción", "Estatus"
        )
        anchos = (115, 150, 140, 140, 70, 95, 95, 165, 95, 110, 145, 110, 55, 95, 95, 85)

        self.tree = ttk.Treeview(tabla_wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, titulos, anchos):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, minwidth=w, stretch=False, anchor="w")

        aplicar_cebra(self.tree)
        self.tree.tag_configure("baja", foreground="#888888")
        self.tree.tag_configure("egresado", foreground="#1E3A8A")

        scroll_y = ttk.Scrollbar(tabla_wrap, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(tabla_wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        tabla_wrap.rowconfigure(0, weight=1)
        tabla_wrap.columnconfigure(0, weight=1)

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
        for idx, a in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            extra = {"BAJA": ("baja",), "EGRESADO": ("egresado",)}.get(a["estatus"], ())
            nac = a["fecha_nacimiento"].strftime("%d/%m/%Y") if a.get("fecha_nacimiento") else "—"
            self.tree.insert("", "end", iid=str(a["id_alumno"]), tags=(cebra, *extra), values=(
                (a["matricula"] or "").upper(),
                (a["nombre"] or "").upper(),
                (a["primer_apellido"] or "").upper(),
                (a.get("segundo_apellido") or "—").upper(),
                (a["grado_grupo"] or "").upper(),
                (a["turno"] or "").upper(),
                (a.get("genero") or "—").upper(),
                (a["curp"] or "—").upper(),
                nac,
                (a.get("pais_nacimiento") or "—").upper(),
                (a.get("entidad_nacimiento") or "—").upper(),
                (a.get("pais_procedencia") or "—").upper(),
                "SÍ" if a.get("necesidad_educativa_especial") else "NO",
                "SÍ" if a.get("presenta_antecedente_academico") else "NO",
                a["fecha_inscripcion"].strftime("%d/%m/%Y"),
                (a["estatus"] or "").upper(),
            ))
        self.lbl_total.configure(text=f"{len(filas)} alumno(s)")


class AlumnoFormView(tk.Toplevel, MensajesMixin):
    def __init__(self, parent, titulo: str, etiquetas_grupo: list[str], solo_lectura: bool = False):
        super().__init__(parent)
        self.withdraw()
        self.title(titulo)
        self.resizable(False, False)
        self.transient(parent)
        self._solo_lectura = solo_lectura
        marco = ttk.Frame(self, padding=18)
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
            err = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO, wraplength=215, justify="left")
            err.grid(row=fila + 1, column=col, sticky="w")
            if not solo_lectura:
                self._validadores.append(
                    vincular_validacion(ent, self._v[clave], err, tipo=tipo, obligatorio=obligatorio,
                                        min_len=min_len, max_len=max_len, es_fecha=es_fecha)
                )
            return ent

        # Fila 0: Grupo
        etiqueta(0, 0, "Grupo *")
        self.combo_grupo = ttk.Combobox(marco, state="readonly", values=etiquetas_grupo, width=70)
        self.combo_grupo.grid(row=0, column=1, columnspan=3, sticky="w", pady=4)

        # Fila 1: Matrícula y Nombre(s)
        etiqueta(1, 0, "Matrícula *")
        campo_validado(1, 1, "matricula", "alfanum", obligatorio=True, min_len=4, max_len=30)
        etiqueta(1, 2, "Nombre(s) *")
        campo_validado(1, 3, "nombre", "letras", obligatorio=True, min_len=2, max_len=150)

        # Fila 3: Primer apellido y Segundo apellido (en orden natural después del nombre)
        etiqueta(3, 0, "Primer apellido *")
        campo_validado(3, 1, "primer_apellido", "letras", obligatorio=True, min_len=2, max_len=150)
        etiqueta(3, 2, "Segundo apellido")
        campo_validado(3, 3, "segundo_apellido", "letras", obligatorio=False, min_len=2, max_len=150)

        # Fila 5: CURP y Género (ambos obligatorios)
        etiqueta(5, 0, "CURP (18) *")
        campo_validado(5, 1, "curp", "alfanum", obligatorio=True, min_len=18, max_len=18)
        etiqueta(5, 2, "Género *")
        self.combo_genero = ttk.Combobox(marco, state="readonly", values=["", "MASCULINO", "FEMENINO", "OTRO"], width=26)
        self.combo_genero.grid(row=5, column=3, sticky="w", pady=(4, 0))
        self.err_genero = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_genero.grid(row=6, column=3, sticky="w")

        # Fila 7: Fecha nacimiento y País de nacimiento (obligatorios)
        etiqueta(7, 0, "Fecha nac. * (dd/mm/aaaa)")
        campo_validado(7, 1, "fecha_nacimiento", "fecha", obligatorio=True, es_fecha=True)
        etiqueta(7, 2, "País de nacimiento *")
        self.combo_pais_nac = ttk.Combobox(marco, state="readonly", values=list(PAISES), width=26)
        self.combo_pais_nac.set("MÉXICO")
        self.combo_pais_nac.grid(row=7, column=3, sticky="w", pady=(4, 0))

        # Fila 9: Entidad de nacimiento y País de procedencia (obligatorios)
        etiqueta(9, 0, "Entidad de nacimiento *")
        self.combo_entidad = ttk.Combobox(marco, state="readonly", values=["", *ENTIDADES], width=26)
        self.combo_entidad.grid(row=9, column=1, sticky="w", pady=(4, 0))
        self.err_entidad = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_entidad.grid(row=10, column=1, sticky="w")

        etiqueta(9, 2, "País de procedencia *")
        self.combo_pais_proc = ttk.Combobox(marco, state="readonly", values=list(PAISES), width=26)
        self.combo_pais_proc.set("MÉXICO")
        self.combo_pais_proc.grid(row=9, column=3, sticky="w", pady=(4, 0))

        # Fila 11: Fecha inscripción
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

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def _validar_combos_y_coherencia(self) -> bool:
        ok = True
        if not self.combo_genero.get().strip():
            self.err_genero.configure(text="Selecciona un género.")
            ok = False
        else:
            self.err_genero.configure(text="")

        pais_nac = self.combo_pais_nac.get().strip()
        entidad = self.combo_entidad.get().strip()
        if pais_nac == "MÉXICO" and not entidad:
            self.err_entidad.configure(text="Selecciona la entidad de nacimiento.")
            ok = False
        else:
            self.err_entidad.configure(text="")
        return ok

    def datos(self) -> dict:
        val_entries = all(fn() for fn in self._validadores)
        val_combos = self._validar_combos_y_coherencia()
        if not (val_entries and val_combos):
            raise ValueError("Completa todos los campos obligatorios (*) marcados en rojo.")

        d = {k: v.get().strip().upper() for k, v in self._v.items()}

        if self.combo_grupo.current() < 0:
            raise ValueError("Selecciona un grupo para el alumno.")

        # Validar que nombre y apellidos sean palabras reales (no consonantes sueltas tipo 'ds' o 'cdcd')
        for campo, etiqueta in (("nombre", "nombre(s)"), ("primer_apellido", "primer apellido")):
            if not _VOCALES_RE.search(d[campo]):
                raise ValueError(f"El {etiqueta} debe ser un nombre real válido.")
        if d["segundo_apellido"] and not _VOCALES_RE.search(d["segundo_apellido"]):
            raise ValueError("El segundo apellido debe ser válido o dejarse vacío si no tiene.")

        # Validar estructura oficial de CURP (18 caracteres)
        if not _CURP_RE.match(d["curp"]):
            raise ValueError("La CURP no tiene una estructura oficial válida (4 letras, 6 dígitos de fecha, H/M, 5 letras y 2 caracteres finales).")

        d.update(indice_grupo=self.combo_grupo.current(), genero=self.combo_genero.get().upper(),
                 pais_nacimiento=self.combo_pais_nac.get().strip().upper(),
                 entidad_nacimiento=(self.combo_entidad.get().strip() or "EXTRANJERO").upper(),
                 pais_procedencia=self.combo_pais_proc.get().strip().upper(),
                 necesidad_educativa_especial=self.var_nee.get(),
                 presenta_antecedente_academico=self.var_antecedente.get())
        return d

    def set_fecha_inscripcion(self, texto: str):
        self._v["fecha_inscripcion"].set(texto)

    def cargar(self, fila: dict, indice_grupo: int):
        for k, var in self._v.items():
            valor = fila.get(k)
            var.set(valor.strftime("%d/%m/%Y") if k in ("fecha_nacimiento", "fecha_inscripcion") and valor else (str(valor or "").upper()))
        if indice_grupo >= 0:
            self.combo_grupo.current(indice_grupo)
        self.combo_genero.set((fila.get("genero") or "").upper())
        self.combo_pais_nac.set((fila.get("pais_nacimiento") or "MÉXICO").upper())
        self.combo_entidad.set((fila.get("entidad_nacimiento") or "").upper())
        self.combo_pais_proc.set((fila.get("pais_procedencia") or "MÉXICO").upper())
        self.var_nee.set(bool(fila.get("necesidad_educativa_especial")))
        self.var_antecedente.set(bool(fila.get("presenta_antecedente_academico")))