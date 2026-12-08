import tkinter as tk
from tkinter import ttk, simpledialog

from models.grupo_model import formatear_ciclo
from views.mensajes import MensajesMixin
from views.theme import aplicar_cebra, centrar_ventana, encabezado_modulo

TODOS = "(Todos)"


def _crear_tabla_scroll(parent, columnas, configuraciones):
    """Crea un contenedor con Treeview y barras de desplazamiento vertical y horizontal."""
    cont = ttk.Frame(parent)
    cont.rowconfigure(0, weight=1)
    cont.columnconfigure(0, weight=1)

    tree = ttk.Treeview(cont, columns=columnas, show="headings", selectmode="browse")
    sy = ttk.Scrollbar(cont, orient="vertical", command=tree.yview)
    sx = ttk.Scrollbar(cont, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)

    for c, titulo, ancho, anchor in configuraciones:
        tree.heading(c, text=titulo)
        tree.column(c, width=ancho, minwidth=ancho, anchor=anchor)

    aplicar_cebra(tree)
    tree.grid(row=0, column=0, sticky="nsew")
    sy.grid(row=0, column=1, sticky="ns")
    sx.grid(row=1, column=0, sticky="ew")
    return cont, tree


class AsignacionesView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=6)
        encabezado_modulo(self, "Materias y asignaciones de clase",
                          "Catálogo de materias y asignación de docentes a grupos")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, pady=(4, 0))
        self._construir_asignaciones()
        self._construir_materias()

    def _construir_asignaciones(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Asignaciones de clase")
        filtros = ttk.Frame(tab)
        filtros.pack(fill="x", pady=(0, 8))
        ttk.Label(filtros, text="Grupo").pack(side="left")
        self.combo_grupo = ttk.Combobox(filtros, state="readonly", width=52, values=[TODOS])
        self.combo_grupo.current(0)
        self.combo_grupo.pack(side="left", padx=(4, 12))
        ttk.Label(filtros, text="Docente").pack(side="left")
        self.combo_docente = ttk.Combobox(filtros, state="readonly", width=34, values=[TODOS])
        self.combo_docente.current(0)
        self.combo_docente.pack(side="left", padx=4)

        cols = ("materia", "grupo", "turno", "ciclo", "docente")
        cfg = [
            ("materia", "Materia", 250, "w"),
            ("grupo", "Grupo", 70, "w"),
            ("turno", "Turno", 95, "w"),
            ("ciclo", "Ciclo escolar", 235, "w"),
            ("docente", "Docente", 260, "w"),
        ]
        cont_asig, self.tree_asig = _crear_tabla_scroll(tab, cols, cfg)
        self.tree_asig.tag_configure("inactivo", foreground="#DC2626")
        cont_asig.pack(fill="both", expand=True)

        pie = ttk.Frame(tab)
        pie.pack(fill="x", pady=(8, 0))
        self.btn_nueva = ttk.Button(pie, text="Nueva asignación", style="Primary.TButton")
        self.btn_cambiar = ttk.Button(pie, text="Cambiar docente")
        self.btn_quitar = ttk.Button(pie, text="Quitar asignación", style="Danger.TButton")
        for b in (self.btn_nueva, self.btn_cambiar, self.btn_quitar):
            b.pack(side="left", padx=(0, 6))
        self.lbl_total = ttk.Label(pie, text="")
        self.lbl_total.pack(side="right")

    def _construir_materias(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Catálogo de materias")
        cols = ("materia", "grupos")
        cfg = [
            ("materia", "Materia", 520, "w"),
            ("grupos", "Grupos donde se imparte", 170, "center"),
        ]
        cont_mat, self.tree_mat = _crear_tabla_scroll(tab, cols, cfg)
        cont_mat.pack(fill="both", expand=True)

        acciones = ttk.Frame(tab)
        acciones.pack(fill="x", pady=(8, 0))
        self.btn_mat_nueva = ttk.Button(acciones, text="Nueva materia", style="Primary.TButton")
        self.btn_mat_renombrar = ttk.Button(acciones, text="Renombrar")
        self.btn_mat_eliminar = ttk.Button(acciones, text="Eliminar", style="Danger.TButton")
        for b in (self.btn_mat_nueva, self.btn_mat_renombrar, self.btn_mat_eliminar):
            b.pack(side="left", padx=(0, 6))

    def vincular(self, ctrl):
        self.combo_grupo.bind("<<ComboboxSelected>>", lambda e: ctrl.buscar())
        self.combo_docente.bind("<<ComboboxSelected>>", lambda e: ctrl.buscar())
        self.btn_nueva.configure(command=ctrl.nueva_asignacion)
        self.btn_cambiar.configure(command=ctrl.cambiar_docente)
        self.btn_quitar.configure(command=ctrl.quitar_asignacion)
        self.btn_mat_nueva.configure(command=ctrl.nueva_materia)
        self.btn_mat_renombrar.configure(command=ctrl.renombrar_materia)
        self.btn_mat_eliminar.configure(command=ctrl.eliminar_materia)

    def filtros(self) -> dict:
        ig, idoc = self.combo_grupo.current(), self.combo_docente.current()
        return {"indice_grupo": ig - 1 if ig > 0 else None, "indice_docente": idoc - 1 if idoc > 0 else None}

    def asignacion_seleccionada(self) -> int | None:
        sel = self.tree_asig.selection()
        return int(sel[0]) if sel else None

    def materia_seleccionada(self) -> int | None:
        sel = self.tree_mat.selection()
        return int(sel[0]) if sel else None

    def pedir_texto(self, titulo: str, mensaje: str, inicial: str = "") -> str | None:
        return simpledialog.askstring(titulo, mensaje, initialvalue=inicial, parent=self)

    def cargar_filtros(self, grupos: list[str], docentes: list[str]):
        ig, idoc = self.combo_grupo.current(), self.combo_docente.current()
        self.combo_grupo.configure(values=[TODOS, *grupos])
        self.combo_docente.configure(values=[TODOS, *docentes])
        self.combo_grupo.current(ig if 0 <= ig <= len(grupos) else 0)
        self.combo_docente.current(idoc if 0 <= idoc <= len(docentes) else 0)

    def cargar_asignaciones(self, filas):
        self.tree_asig.delete(*self.tree_asig.get_children())
        for idx, a in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            activo = a["docente_activo"]
            extra = () if activo else ("inactivo",)
            ciclo_txt = formatear_ciclo(a.get("ciclo_escolar"), a.get("modalidad_educativa"))
            docente_txt = (a["docente"] or "").upper() + ("" if activo else " (INACTIVO)")
            self.tree_asig.insert("", "end", iid=str(a["id_asignacion"]), tags=(cebra, *extra),
                                  values=(
                                      (a["nombre_materia"] or "").upper(),
                                      (a["grado_grupo"] or "").upper(),
                                      (a["turno"] or "").upper(),
                                      ciclo_txt,
                                      docente_txt,
                                  ))
        self.lbl_total.configure(text=f"{len(filas)} asignación(es)")

    def cargar_materias(self, filas):
        self.tree_mat.delete(*self.tree_mat.get_children())
        for idx, m in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            self.tree_mat.insert("", "end", iid=str(m["id_materia"]), tags=(cebra,),
                                 values=((m["nombre_materia"] or "").upper(), m["asignaciones"]))


class AsignacionFormView(tk.Toplevel, MensajesMixin):
    def __init__(self, parent, titulo: str, grupos: list[str], materias: list[str], docentes: list[str],
                 resumen: str | None = None):
        super().__init__(parent)
        self.withdraw()
        self.title(titulo)
        self.resizable(False, False)
        self.transient(parent)
        self.edicion = resumen is not None
        marco = ttk.Frame(self, padding=18)
        marco.pack(fill="both", expand=True)
        fila = 0
        if self.edicion:
            ttk.Label(marco, text=resumen, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=2,
                                                                              sticky="w", pady=(0, 8))
            fila = 1
        else:
            ttk.Label(marco, text="Grupo *").grid(row=0, column=0, sticky="w", pady=4)
            self.combo_grupo = ttk.Combobox(marco, state="readonly", values=grupos, width=60)
            self.combo_grupo.grid(row=0, column=1, pady=4)
            ttk.Label(marco, text="Materia *").grid(row=1, column=0, sticky="w", pady=4)
            self.combo_materia = ttk.Combobox(marco, state="readonly", values=materias, width=60)
            self.combo_materia.grid(row=1, column=1, pady=4)
            fila = 2
        ttk.Label(marco, text="Docente *").grid(row=fila, column=0, sticky="w", pady=4)
        self.combo_docente = ttk.Combobox(marco, state="readonly", values=docentes, width=60)
        self.combo_docente.grid(row=fila, column=1, pady=4)
        pie = ttk.Frame(marco)
        pie.grid(row=fila + 1, column=0, columnspan=2, sticky="e", pady=(12, 0))
        self.btn_guardar = ttk.Button(pie, text="Guardar" if self.edicion else "Guardar y cerrar", style="Primary.TButton")
        self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_otra = None
        if not self.edicion:
            self.btn_otra = ttk.Button(pie, text="Guardar y agregar otra", style="Dark.TButton")
            self.btn_otra.pack(side="left", padx=(0, 6))
        self.btn_cancelar = ttk.Button(pie, text="Cancelar")
        self.btn_cancelar.pack(side="left")

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()

    def vincular(self, ctrl):
        if self.edicion:
            self.btn_guardar.configure(command=ctrl.guardar_cambio_docente)
        else:
            self.btn_guardar.configure(command=ctrl.guardar_asignacion)
            self.btn_otra.configure(command=ctrl.guardar_y_otra)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        return {"indice_grupo": self.combo_grupo.current() if not self.edicion else -1,
                "indice_materia": self.combo_materia.current() if not self.edicion else -1,
                "indice_docente": self.combo_docente.current()}

    def preparar_siguiente(self):
        self.combo_materia.set("")
        self.combo_docente.set("")
        self.combo_materia.focus_set()