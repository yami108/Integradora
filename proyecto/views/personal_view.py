import os
import tkinter as tk
import webbrowser
from tkinter import filedialog, ttk

from views.mensajes import MensajesMixin
from views.theme import (PAGE, ROJO, WHITE, agregar_placeholder, aplicar_cebra,
                         centrar_ventana, fuente, tarjeta, vincular_validacion)

DOCUMENTOS = (("curriculum_url", "Currículum"), ("acta_nacimiento_url", "Acta de nacimiento"),
              ("ine_url", "INE"), ("titulo_url", "Título"),
              ("cedula_profesional_url", "Cédula profesional"), ("comprobante_domicilio_url", "Comprob. de domicilio"))
TODOS = "(Todos)"


def _abrir_recurso(ruta_o_url: str) -> None:
    destino = (ruta_o_url or "").strip()
    if not destino:
        return
    if destino.lower().startswith(("http://", "https://")):
        webbrowser.open(destino)
    elif os.path.exists(destino):
        os.startfile(destino)
    else:
        webbrowser.open(destino)


class PersonalView(ttk.Frame, MensajesMixin):
    def __init__(self, parent, tipos: tuple[str, ...]):
        super().__init__(parent, padding=6)
        self.var_busqueda = tk.StringVar()
        self.var_inactivos = tk.BooleanVar(value=False)
        self._registros: dict[int, dict] = {}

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

        cols = (
            "nombre", "primer_apellido", "segundo_apellido", "tipo", "curp", "rfc",
            "curriculum_url", "acta_nacimiento_url", "ine_url",
            "titulo_url", "cedula_profesional_url", "comprobante_domicilio_url",
            "cuenta", "estatus"
        )
        titulos = (
            "Nombre(s)", "Primer apellido", "Segundo apellido", "Tipo", "CURP", "RFC",
            "Currículum", "Acta nac.", "INE",
            "Título", "Cédula prof.", "Comprob. dom.",
            "Cuenta", "Estatus"
        )
        anchos = (150, 140, 140, 125, 165, 120, 140, 140, 140, 140, 140, 140, 175, 85)

        self.tree = ttk.Treeview(tabla_wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, titulos, anchos):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, minwidth=w, stretch=False, anchor="w")

        aplicar_cebra(self.tree)
        self.tree.tag_configure("inactivo", foreground="#888888")

        scroll_y = ttk.Scrollbar(tabla_wrap, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(tabla_wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        tabla_wrap.rowconfigure(0, weight=1)
        tabla_wrap.columnconfigure(0, weight=1)

        acciones = tk.Frame(card, bg=WHITE)
        acciones.pack(fill="x", pady=(10, 0))
        self.btn_nuevo = ttk.Button(acciones, text="Nuevo", style="Primary.TButton")
        self.btn_editar = ttk.Button(acciones, text="Editar")
        self.btn_estatus = ttk.Button(acciones, text="Activar / Desactivar")
        for b in (self.btn_nuevo, self.btn_editar, self.btn_estatus):
            b.pack(side="left", padx=(0, 6))

        self.mb_docs = ttk.Menubutton(acciones, text="Abrir documento ▾")
        self.menu_docs = tk.Menu(self.mb_docs, tearoff=0)
        self.mb_docs.configure(menu=self.menu_docs)
        for campo, etiqueta in DOCUMENTOS:
            self.menu_docs.add_command(
                label=etiqueta,
                command=lambda c=campo, et=etiqueta: self._abrir_doc_seleccionado(c, et),
            )
        self.mb_docs.pack(side="left", padx=(0, 6))

        self.btn_eliminar = ttk.Button(acciones, text="Eliminar", style="Danger.TButton")
        self.btn_eliminar.pack(side="left", padx=(0, 6))

    def _abrir_doc_seleccionado(self, campo: str, etiqueta: str):
        id_per = self.seleccionado()
        if id_per is None:
            self.mostrar_error("Documentos", "Seleccione a una persona de la lista primero.")
            return
        fila = self._registros.get(id_per, {})
        url = (fila.get(campo) or "").strip()
        if not url:
            self.mostrar_info("Documentos", f"Esta persona no tiene '{etiqueta}' cargado.")
            return
        try:
            _abrir_recurso(url)
        except Exception as e:
            self.mostrar_error("Documentos", f"No se pudo abrir el documento:\n{e}")

    def vincular(self, ctrl):
        self.btn_buscar.configure(command=ctrl.buscar)
        self.entry_busqueda.bind("<Return>", lambda e: ctrl.buscar())
        self.combo_tipo.bind("<<ComboboxSelected>>", lambda e: ctrl.buscar())
        self.chk_inactivos.configure(command=ctrl.buscar)
        self.btn_nuevo.configure(command=ctrl.nuevo)
        self.btn_editar.configure(command=ctrl.editar)
        self.btn_estatus.configure(command=ctrl.alternar_estatus)
        self.btn_eliminar.configure(command=ctrl.eliminar)
        self.tree.bind("<Double-1>", lambda e: ctrl.editar())

    def set_permisos(self, es_admin: bool):
        for b in (self.btn_nuevo, self.btn_editar, self.btn_estatus, self.mb_docs, self.btn_eliminar):
            b.pack_forget()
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
        self._registros = {p["id_personal"]: p for p in filas}
        for idx, p in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            extra = () if p["estatus"] else ("inactivo",)
            rol_vis = "ADMINISTRADOR" if p.get("rol") == "ADMINISTRADOR" else "ADMINISTRATIVO"
            cuenta = f"{p['username']} ({rol_vis})" if p.get("username") else "—"
            tipo_vis = "ADMINISTRATIVO" if p["tipo_personal"] == "SECRETARIA" else p["tipo_personal"]
            docs_vals = [p.get(campo) or "—" for campo, _ in DOCUMENTOS]
            self.tree.insert("", "end", iid=str(p["id_personal"]),
                             tags=(cebra, *extra),
                             values=(
                                 (p["nombre"] or "").upper(),
                                 (p["primer_apellido"] or "").upper(),
                                 (p.get("segundo_apellido") or "—").upper(),
                                 tipo_vis.upper(),
                                 (p["curp"] or "").upper(),
                                 (p["rfc"] or "").upper(),
                                 *docs_vals,
                                 cuenta,
                                 "ACTIVO" if p["estatus"] else "INACTIVO",
                             ))


class PersonalFormView(tk.Toplevel, MensajesMixin):
    def __init__(self, parent, titulo: str, tipos: tuple[str, ...], solo_lectura: bool = False):
        super().__init__(parent)
        self.withdraw()
        self.title(titulo)
        self.resizable(False, False)
        self.transient(parent)
        self._validadores: list[callable] = []
        marco = ttk.Frame(self, padding=18)
        marco.pack(fill="both", expand=True)
        self._vars = {k: tk.StringVar() for k in
                      ("nombre", "primer_apellido", "segundo_apellido", "curp", "rfc",
                       *[c for c, _ in DOCUMENTOS])}

        ttk.Label(marco, text="Tipo de personal *").grid(row=0, column=0, sticky="w", pady=(4, 0))
        tipos_visibles = [t for t in tipos if t != "SECRETARIA"]
        self.combo_tipo = ttk.Combobox(marco, state="readonly", values=tipos_visibles, width=30)
        self.combo_tipo.grid(row=0, column=1, sticky="w", pady=(4, 0))
        self.err_tipo = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_tipo.grid(row=1, column=1, sticky="w")
        self.combo_tipo.bind("<<ComboboxSelected>>", lambda _e: self._validar_tipo())

        filas = (
            ("nombre", "Nombre(s) *", "letras", True, 1, 150),
            ("primer_apellido", "Primer apellido *", "letras", True, 1, 150),
            ("segundo_apellido", "Segundo apellido", "letras", False, 0, 150),
            ("curp", "CURP * (18)", "alfanum", True, 18, 18),
            ("rfc", "RFC * (12-13)", "alfanum", True, 12, 13),
        )
        for idx, (clave, texto, tipo_val, oblig, min_l, max_l) in enumerate(filas):
            r = 2 + idx * 2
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

        ttk.Separator(marco).grid(row=13, column=0, columnspan=5, sticky="ew", pady=8)
        ttk.Label(marco, text="Documentos (ruta o URL de la nube, opcional)").grid(
            row=14, column=0, columnspan=5, sticky="w")
        for i, (clave, texto) in enumerate(DOCUMENTOS, start=15):
            ttk.Label(marco, text=texto).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Entry(marco, textvariable=self._vars[clave], width=46).grid(row=i, column=1, sticky="w", pady=3)
            if not solo_lectura:
                ttk.Button(marco, text="Examinar…", command=lambda c=clave: self._examinar(c)).grid(
                    row=i, column=2, padx=(6, 0))
            ttk.Button(marco, text="Abrir", command=lambda c=clave: _abrir_recurso(self._vars[c].get())).grid(
                row=i, column=3, padx=(4, 0))
            if not solo_lectura:
                ttk.Button(marco, text="Quitar", style="Danger.TButton",
                           command=lambda c=clave: self._quitar_doc(c)).grid(
                    row=i, column=4, padx=(4, 0))

        pie = ttk.Frame(marco)
        pie.grid(row=23, column=0, columnspan=5, sticky="e", pady=(12, 0))
        self.btn_guardar = ttk.Button(pie, text="Guardar", style="Primary.TButton")
        self.btn_cancelar = ttk.Button(pie, text="Cerrar" if solo_lectura else "Cancelar")
        if not solo_lectura:
            self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")

        if solo_lectura:
            for hijo in marco.winfo_children():
                if isinstance(hijo, (ttk.Entry, ttk.Combobox)):
                    hijo.configure(state="disabled")

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()

    def _validar_tipo(self) -> bool:
        if not self.combo_tipo.get().strip():
            self.err_tipo.configure(text="Selecciona un tipo de personal.")
            return False
        self.err_tipo.configure(text="")
        return True

    def _examinar(self, clave: str):
        ruta = filedialog.askopenfilename(parent=self, title="Seleccionar documento")
        if ruta:
            self._vars[clave].set(ruta)

    def _quitar_doc(self, clave: str):
        self._vars[clave].set("")

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        ok_tipo = self._validar_tipo()
        ok_campos = all(fn() for fn in self._validadores)
        if not (ok_tipo and ok_campos):
            raise ValueError("Revisa los campos marcados en rojo antes de guardar.")
        d = {}
        for k, v in self._vars.items():
            val = v.get().strip()
            d[k] = val if k.endswith("_url") else val.upper()
        d["tipo_personal"] = self.combo_tipo.get().upper()
        return d

    def cargar(self, fila: dict):
        for clave, var in self._vars.items():
            val = fila.get(clave) or ""
            var.set(val if clave.endswith("_url") else str(val).upper())
        tipo = "ADMINISTRATIVO" if fila["tipo_personal"] == "SECRETARIA" else fila["tipo_personal"]
        self.combo_tipo.set(tipo)
        self.err_tipo.configure(text="")