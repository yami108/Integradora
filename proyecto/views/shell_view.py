import tkinter as tk

from views.theme import (BORDER, INK, MUTED, NAVY, ORO, PAGE, RED, SIDEBAR_ACTIVO, SIDEBAR_BG,
                         SIDEBAR_HOVER, TOPBAR_BG, VERDE, WHITE, cargar_logo, fuente)

MODULOS = (
    ("pagos", "Pagos", "💳"),
    ("alumnos", "Alumnos", "🎓"),
    ("grupos", "Grupos", "🏫"),
    ("academico", "Materias", "📚"),
    ("personal", "Personal", "👔"),
    ("usuarios", "Usuarios", "🔐"),
    ("solicitudes", "Acceso extra", "⏱"),
    ("reportes", "Reportes", "📊"),
)
SOLO_ADMIN = frozenset({"usuarios"})


class ShellView(tk.Frame):
    ANCHO_LATERAL = 188

    def __init__(self, parent, nombre: str, rol: str, username: str, es_admin: bool, on_navegar, on_logout):
        super().__init__(parent, bg=PAGE)
        self._botones: dict[str, tk.Button] = {}
        self._indicadores: dict[str, tk.Frame] = {}
        self._activo: str | None = None
        self._logo = cargar_logo(34, 34)
        self._nombre = nombre
        self._username = username
        self._rol_mostrar = "ADMINISTRADOR" if es_admin else "ADMINISTRATIVO"
        self._on_logout = on_logout
        self._popup_perfil: tk.Toplevel | None = None
        self.var_titulo_actual = tk.StringVar(value="Panel principal")

        # --- BARRA SUPERIOR INSTITUCIONAL ---
        topbar = tk.Frame(self, bg=TOPBAR_BG, height=54)
        topbar.pack(side="top", fill="x")
        topbar.pack_propagate(False)

        marca = tk.Frame(topbar, bg=TOPBAR_BG, width=self.ANCHO_LATERAL)
        marca.pack(side="left", fill="y")
        marca.pack_propagate(False)

        marco_logo = tk.Frame(marca, bg=WHITE, padx=2, pady=2)
        marco_logo.pack(side="left", padx=(14, 8))
        if self._logo:
            tk.Label(marco_logo, image=self._logo, bg=WHITE).pack()
        else:
            tk.Label(marco_logo, text="IPR", font=fuente(9, "bold"), bg=NAVY, fg=WHITE, width=3).pack()

        tk.Label(marca, text="IPR DURANGO", font=fuente(10, "bold"), bg=TOPBAR_BG, fg=WHITE).pack(side="left")

        # Pastilla central del módulo activo
        centro = tk.Frame(topbar, bg="#213A80", padx=14, pady=5)
        centro.pack(side="left", padx=18)
        tk.Label(centro, textvariable=self.var_titulo_actual, font=fuente(10, "bold"),
                 bg="#213A80", fg=WHITE).pack()

        # Botón de usuario a la derecha (abre ficha desplegable estilo eCLINIC)
        btn_perfil = tk.Button(
            topbar,
            text=f"  {nombre}  ▾  ",
            command=self._alternar_perfil,
            font=fuente(9, "bold"),
            bg="#213A80",
            fg=WHITE,
            activebackground=SIDEBAR_ACTIVO,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
        )
        btn_perfil.pack(side="right", padx=16)
        self._btn_perfil = btn_perfil

        # --- CUERPO PRINCIPAL ---
        cuerpo = tk.Frame(self, bg=PAGE)
        cuerpo.pack(fill="both", expand=True)

        lateral = tk.Frame(cuerpo, bg=SIDEBAR_BG, width=self.ANCHO_LATERAL)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)

        tk.Frame(lateral, bg=ORO, height=3).pack(fill="x")
        tk.Frame(lateral, bg=SIDEBAR_BG, height=10).pack(fill="x")

        self._etiquetas_modulo: dict[str, str] = {"inicio": "Inicio"}
        self._agregar(lateral, "inicio", "🏠", "Inicio", on_navegar)
        for clave, titulo, icono in MODULOS:
            if clave in SOLO_ADMIN and not es_admin:
                continue
            etiqueta = "Tarifas" if (clave == "pagos" and es_admin) else titulo
            self._etiquetas_modulo[clave] = etiqueta
            self._agregar(lateral, clave, icono, etiqueta, on_navegar)

        self.contenido = tk.Frame(cuerpo, bg=PAGE)
        self.contenido.pack(side="left", fill="both", expand=True, padx=16, pady=12)

    def _alternar_perfil(self):
        if self._popup_perfil is not None and self._popup_perfil.winfo_exists():
            self._popup_perfil.destroy()
            self._popup_perfil = None
            return

        pop = tk.Toplevel(self)
        pop.overrideredirect(True)
        pop.configure(bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        self._popup_perfil = pop

        box = tk.Frame(pop, bg=WHITE, padx=16, pady=14)
        box.pack(fill="both", expand=True)

        avatar = tk.Label(box, text=self._nombre[:1].upper(), font=fuente(18, "bold"),
                          bg="#E2E8F0", fg=NAVY, width=4, height=2)
        avatar.pack(pady=(2, 8))

        tk.Label(box, text=self._nombre, font=fuente(10, "bold"), bg=WHITE, fg=INK).pack()
        tk.Label(box, text=f"Usuario: {self._username}", font=fuente(8), bg=WHITE, fg=MUTED).pack(pady=(2, 10))

        badge_color = VERDE if self._rol_mostrar == "ADMINISTRADOR" else NAVY
        tk.Label(box, text=self._rol_mostrar, font=fuente(8, "bold"), bg=badge_color, fg=WHITE,
                 pady=5).pack(fill="x", pady=(0, 6))

        tk.Button(
            box, text="CERRAR SESIÓN", command=self._cerrar_sesion_desde_popup,
            font=fuente(8, "bold"), bg=RED, fg=WHITE, activebackground="#9B1620",
            activeforeground=WHITE, relief="flat", bd=0, pady=6, cursor="hand2"
        ).pack(fill="x")

        pop.update_idletasks()
        bx = self._btn_perfil.winfo_rootx() + self._btn_perfil.winfo_width() - pop.winfo_reqwidth()
        by = self._btn_perfil.winfo_rooty() + self._btn_perfil.winfo_height() + 4
        pop.geometry(f"+{bx}+{by}")
        pop.bind("<FocusOut>", lambda _e: pop.destroy())
        pop.focus_set()

    def _cerrar_sesion_desde_popup(self):
        if self._popup_perfil and self._popup_perfil.winfo_exists():
            self._popup_perfil.destroy()
        self._on_logout()

    def _agregar(self, lateral, clave: str, icono: str, titulo: str, on_navegar):
        fila = tk.Frame(lateral, bg=SIDEBAR_BG)
        fila.pack(fill="x", padx=8, pady=2)

        ind = tk.Frame(fila, bg=SIDEBAR_BG, width=4)
        ind.pack(side="left", fill="y", pady=3)

        boton = tk.Button(
            fila, text=f" {icono}  {titulo}",
            command=lambda: on_navegar(clave), font=fuente(9), bg=SIDEBAR_BG, fg="#E2E8F0",
            activebackground=SIDEBAR_ACTIVO, activeforeground=WHITE,
            relief="flat", anchor="w", padx=8, pady=9, cursor="hand2", bd=0, highlightthickness=0
        )
        boton.pack(side="left", fill="x", expand=True)

        boton.bind("<Enter>", lambda _e, c=clave: self._hover(c, True))
        boton.bind("<Leave>", lambda _e, c=clave: self._hover(c, False))

        self._botones[clave] = boton
        self._indicadores[clave] = ind

    def _hover(self, clave: str, entrando: bool):
        if clave == self._activo:
            return
        self._botones[clave].configure(bg=SIDEBAR_HOVER if entrando else SIDEBAR_BG)

    def marcar_activo(self, clave: str):
        self._activo = clave
        self.var_titulo_actual.set(self._etiquetas_modulo.get(clave, "Control Escolar"))
        for nombre, boton in self._botones.items():
            activo = nombre == clave
            boton.configure(bg=SIDEBAR_ACTIVO if activo else SIDEBAR_BG,
                            fg=WHITE if activo else "#CBD5E1",
                            font=fuente(9, "bold" if activo else "normal"))
            self._indicadores[nombre].configure(bg=ORO if activo else SIDEBAR_BG)

    def limpiar(self):
        for hijo in self.contenido.winfo_children():
            hijo.destroy()