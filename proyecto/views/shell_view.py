"""Estructura de la aplicación: barra lateral fija + área de contenido dinámica."""
import tkinter as tk

from views.theme import BORDER, INK, MUTED, NAVY, PAGE, RED, SIDEBAR, WHITE, fuente

# (clave, título en la barra lateral, descripción para las tarjetas de Inicio)
MODULOS = (
    ("pagos", "Pagos", "Cobro de mensualidades y demás conceptos, con recargo por mora automático."),
    ("alumnos", "Alumnos", "Alta de estudiantes, fecha de inscripción y enlace con su grupo."),
    ("academico", "Materias y asignaciones", "Catálogo de materias y asignación de docentes a grupos."),
    ("personal", "Personal", "Registro, edición y baja lógica de docentes y personal administrativo."),
    ("usuarios", "Cuentas de usuario", "Alta y administración de cuentas de acceso al sistema."),
    ("reportes", "Reportes", "Adeudos de mensualidades y corte de caja, con exportación a PDF."),
)
SOLO_ADMIN = frozenset({"usuarios"})  # módulos exclusivos del ADMINISTRADOR


class ShellView(tk.Frame):
    ANCHO_LATERAL = 250

    def __init__(self, parent, nombre: str, rol: str, username: str, es_admin: bool, on_navegar, on_logout):
        super().__init__(parent, bg=PAGE)
        self._botones: dict[str, tk.Button] = {}
        lateral = tk.Frame(self, bg=SIDEBAR, width=self.ANCHO_LATERAL)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)

        marca = tk.Frame(lateral, bg=WHITE, height=84)
        marca.pack(fill="x")
        marca.pack_propagate(False)
        tk.Label(marca, text="IPR", font=fuente(12, "bold"), bg=NAVY, fg=WHITE, width=4, height=2).pack(
            side="left", padx=(16, 12), pady=16)
        texto = tk.Frame(marca, bg=WHITE)
        texto.pack(side="left", fill="y", pady=18)
        tk.Label(texto, text="IPR DURANGO", font=fuente(10, "bold"), bg=WHITE, fg=INK).pack(anchor="w")
        tk.Label(texto, text="Control Escolar", font=fuente(9), bg=WHITE, fg=MUTED).pack(anchor="w", pady=(2, 0))

        tk.Label(lateral, text="MÓDULOS", font=fuente(8, "bold"), bg=SIDEBAR, fg="#718096", anchor="w").pack(
            fill="x", padx=20, pady=(20, 10))
        self._agregar(lateral, "inicio", "Inicio", False, on_navegar)
        for clave, titulo, _ in MODULOS:
            self._agregar(lateral, clave, titulo, clave in SOLO_ADMIN and not es_admin, on_navegar)

        pie = tk.Frame(lateral, bg=SIDEBAR)
        pie.pack(side="bottom", fill="x", padx=14, pady=14)
        tk.Frame(pie, bg=BORDER, height=1).pack(fill="x", pady=(0, 12))
        tk.Label(pie, text=nombre, font=fuente(9, "bold"), bg=SIDEBAR, fg=INK, anchor="w", justify="left",
                 wraplength=210).pack(fill="x")
        tk.Label(pie, text=f"{rol}  ·  {username}", font=fuente(8), bg=SIDEBAR, fg=MUTED, anchor="w").pack(fill="x")
        tk.Button(pie, text="Cerrar sesión", command=on_logout, font=fuente(9), bg=SIDEBAR, fg=RED,
                  activebackground="#FFF1F0", activeforeground=RED, relief="flat", anchor="w", cursor="hand2",
                  bd=0, highlightthickness=0).pack(fill="x", pady=(8, 0))

        self.contenido = tk.Frame(self, bg=PAGE)
        self.contenido.pack(side="left", fill="both", expand=True, padx=16, pady=14)

    def _agregar(self, lateral, clave: str, titulo: str, restringido: bool, on_navegar):
        boton = tk.Button(lateral, text=titulo + ("   (solo Admin)" if restringido else ""),
                          command=lambda: on_navegar(clave), font=fuente(9), bg=SIDEBAR, fg="#475569",
                          activebackground="#E5EBF3", activeforeground=NAVY, disabledforeground="#A0AEC0",
                          relief="flat", anchor="w", padx=14, pady=11, cursor="arrow" if restringido else "hand2",
                          bd=0, highlightthickness=0, state="disabled" if restringido else "normal")
        boton.pack(fill="x", padx=10, pady=2)
        self._botones[clave] = boton

    def marcar_activo(self, clave: str):
        for nombre, boton in self._botones.items():
            activo = nombre == clave
            boton.configure(bg=WHITE if activo else SIDEBAR, fg=NAVY if activo else "#475569",
                            font=fuente(9, "bold" if activo else "normal"))

    def limpiar(self):
        for hijo in self.contenido.winfo_children():
            hijo.destroy()