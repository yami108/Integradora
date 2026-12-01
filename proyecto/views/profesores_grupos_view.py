import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import INK, NAVY, WHITE, encabezado_modulo, fuente, tarjeta


class ProfesoresGruposView(ttk.Frame, MensajesMixin):
    """Apartado visual de consulta: relación de Profesores, Materias, Grupos y Alumnos."""

    def __init__(self, parent, grupo_model, asignacion_model, alumno_model):
        super().__init__(parent, padding=6)
        self.grupo_model = grupo_model
        self.asignacion_model = asignacion_model
        self.alumno_model = alumno_model

        self._grupos: list[dict] = []
        self._docentes: list[dict] = []

        enc = encabezado_modulo(
            self,
            "Profesores y grupos",
            "Consulta rápida de grupos activos, docentes asignados, materias y matrícula",
        )
        ttk.Button(enc.acciones, text="Actualizar", command=self.cargar_todo).pack(side="right")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, pady=(4, 0))

        # --- Pestaña 1: Por Grupo ---
        tab_grupos = ttk.Frame(nb, padding=10)
        nb.add(tab_grupos, text="Por Grupo (Materias, Profesores y Alumnos)")

        top_g = tk.Frame(tab_grupos, bg=WHITE, padx=10, pady=8)
        top_g.pack(fill="x", pady=(0, 8))
        tk.Label(top_g, text="Seleccionar grupo:", font=fuente(9, "bold"), bg=WHITE, fg=INK).pack(side="left")
        self.combo_grupo = ttk.Combobox(top_g, state="readonly", width=55)
        self.combo_grupo.pack(side="left", padx=8)
        self.combo_grupo.bind("<<ComboboxSelected>>", lambda _e: self._al_cambiar_grupo())
        self.lbl_resumen_grupo = tk.Label(top_g, text="", font=fuente(9, "bold"), bg=WHITE, fg=NAVY)
        self.lbl_resumen_grupo.pack(side="right")

        split = tk.Frame(tab_grupos, bg="#F1F5F9")
        split.pack(fill="both", expand=True)
        split.columnconfigure(0, weight=1)
        split.columnconfigure(1, weight=1)
        split.rowconfigure(0, weight=1)

        card_mat = tarjeta(split, padx=12, pady=10)
        card_mat.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(card_mat, text="Materias y profesores del grupo", font=fuente(10, "bold"),
                 bg=WHITE, fg=INK).pack(anchor="w", pady=(0, 6))
        self.tree_gm = ttk.Treeview(card_mat, columns=("materia", "docente"), show="headings", selectmode="browse")
        self.tree_gm.heading("materia", text="Materia")
        self.tree_gm.heading("docente", text="Profesor asignado")
        self.tree_gm.column("materia", width=220)
        self.tree_gm.column("docente", width=230)
        self.tree_gm.pack(fill="both", expand=True)

        card_alu = tarjeta(split, padx=12, pady=10)
        card_alu.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        tk.Label(card_alu, text="Alumnos inscritos en el grupo", font=fuente(10, "bold"),
                 bg=WHITE, fg=INK).pack(anchor="w", pady=(0, 6))
        self.tree_ga = ttk.Treeview(card_alu, columns=("matricula", "alumno", "estatus"), show="headings", selectmode="browse")
        self.tree_ga.heading("matricula", text="Matrícula")
        self.tree_ga.heading("alumno", text="Nombre completo")
        self.tree_ga.heading("estatus", text="Estatus")
        self.tree_ga.column("matricula", width=110)
        self.tree_ga.column("alumno", width=240)
        self.tree_ga.column("estatus", width=85, anchor="center")
        self.tree_ga.pack(fill="both", expand=True)

        # --- Pestaña 2: Por Profesor ---
        tab_doc = ttk.Frame(nb, padding=10)
        nb.add(tab_doc, text="Por Profesor (Carga académica)")

        top_d = tk.Frame(tab_doc, bg=WHITE, padx=10, pady=8)
        top_d.pack(fill="x", pady=(0, 8))
        tk.Label(top_d, text="Seleccionar profesor:", font=fuente(9, "bold"), bg=WHITE, fg=INK).pack(side="left")
        self.combo_docente = ttk.Combobox(top_d, state="readonly", width=48)
        self.combo_docente.pack(side="left", padx=8)
        self.combo_docente.bind("<<ComboboxSelected>>", lambda _e: self._al_cambiar_docente())
        self.lbl_resumen_doc = tk.Label(top_d, text="", font=fuente(9, "bold"), bg=WHITE, fg=NAVY)
        self.lbl_resumen_doc.pack(side="right")

        card_doc = tarjeta(tab_doc, padx=12, pady=10)
        card_doc.pack(fill="both", expand=True)
        cols_d = ("materia", "grupo", "turno", "modalidad", "ciclo")
        self.tree_doc = ttk.Treeview(card_doc, columns=cols_d, show="headings", selectmode="browse")
        for c, t, w in zip(cols_d, ("Materia", "Grupo", "Turno", "Modalidad", "Ciclo escolar"),
                           (280, 100, 120, 140, 150)):
            self.tree_doc.heading(c, text=t)
            self.tree_doc.column(c, width=w)
        self.tree_doc.pack(fill="both", expand=True)

        self.cargar_todo()

    def cargar_todo(self):
        try:
            self._grupos = self.grupo_model.listar()
            etiquetas_g = [
                f"{g['grado_grupo']} · {g['turno']} · {g['modalidad_educativa']} · {g.get('ciclo_escolar') or 'Sin ciclo'}"
                for g in self._grupos
            ]
            self.combo_grupo.configure(values=etiquetas_g)
            if etiquetas_g:
                self.combo_grupo.current(0)
                self._al_cambiar_grupo()
            else:
                self.lbl_resumen_grupo.configure(text="Sin grupos registrados")

            self._docentes = self.asignacion_model.docentes(solo_activos=False)
            etiquetas_d = [
                f"{d['primer_apellido']} {d.get('segundo_apellido') or ''} {d['nombre']}".replace("  ", " ").strip()
                + ("" if d["estatus"] else " (INACTIVO)")
                for d in self._docentes
            ]
            self.combo_docente.configure(values=etiquetas_d)
            if etiquetas_d:
                self.combo_docente.current(0)
                self._al_cambiar_docente()
            else:
                self.lbl_resumen_doc.configure(text="Sin docentes registrados")
        except Exception as e:
            self.mostrar_error("Error al consultar", str(e))

    def _al_cambiar_grupo(self):
        idx = self.combo_grupo.current()
        if idx < 0 or idx >= len(self._grupos):
            return
        g = self._grupos[idx]
        asigs = self.asignacion_model.listar(id_grupo=g["id_grupo"])
        alumnos = self.alumno_model.listar(id_grupo=g["id_grupo"])

        self.tree_gm.delete(*self.tree_gm.get_children())
        for a in asigs:
            self.tree_gm.insert("", "end", values=(a["nombre_materia"], a["docente"]))

        self.tree_ga.delete(*self.tree_ga.get_children())
        for al in alumnos:
            nom = f"{al['primer_apellido']} {al.get('segundo_apellido') or ''} {al['nombre']}".replace("  ", " ").strip()
            self.tree_ga.insert("", "end", values=(al["matricula"], nom, al["estatus"]))

        self.lbl_resumen_grupo.configure(text=f"{len(asigs)} materia(s)  ·  {len(alumnos)} alumno(s)")

    def _al_cambiar_docente(self):
        idx = self.combo_docente.current()
        if idx < 0 or idx >= len(self._docentes):
            return
        d = self._docentes[idx]
        asigs = self.asignacion_model.listar(id_docente=d["id_personal"])
        self.tree_doc.delete(*self.tree_doc.get_children())
        for a in asigs:
            self.tree_doc.insert("", "end", values=(
                a["nombre_materia"], a["grado_grupo"], a["turno"],
                a["modalidad_educativa"], a.get("ciclo_escolar") or "—",
            ))
        self.lbl_resumen_doc.configure(text=f"{len(asigs)} clase(s) asignada(s)")