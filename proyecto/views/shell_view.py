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


def _iniciales(nombre: str) -> str:
    partes = [p for p in (nombre or "").strip().split() if p]
    if len(partes) >= 2:
        return (partes[0][0] + partes[1][0]).upper()
    return (partes[0][:2] if partes else "US").upper()


class ShellView(tk.Frame):
    ANCHO_LATERAL = 188

    def __init__(self, parent, nombre: str, rol: str, username: str, es_admin: bool, on_navegar, on_logout):
        super().__init__(parent, bg=PAGE)
        self._botones: dict[str, tk.Button] = {}
        self._indicadores: dict[str, tk.Frame] = {}
        self._activo: str | None = None
        self._logo = cargar_logo(36, 36)
        self._nombre = nombre
        self._username = username
        self._es_admin = es_admin
        self._rol_mostrar = "ADMINISTRADOR" if es_admin else "ADMINISTRATIVO"
        self._on_logout = on_logout
        self._popup_perfil: tk.Toplevel | None = None
        self.var_titulo_actual = tk.StringVar(value="Panel principal")

        # --- BARRA SUPERIOR INSTITUCIONAL ---
        topbar = tk.Frame(self, bg=TOPBAR_BG, height=60)
        topbar.pack(side="top", fill="x")
        topbar.pack_propagate(False)

        # Bloque de identidad institucional alineado con el sidebar
        marca = tk.Frame(topbar, bg=TOPBAR_BG, width=self.ANCHO_LATERAL)
        marca.pack(side="left", fill="y")
        marca.pack_propagate(False)

        marco_logo = tk.Frame(marca, bg=ORO, padx=1, pady=1)
        marco_logo.pack(side="left", padx=(14, 9))
        inner_logo = tk.Frame(marco_logo, bg=WHITE, padx=1, pady=1)
        inner_logo.pack()
        if self._logo:
            tk.Label(inner_logo, image=self._logo, bg=WHITE).pack()
        else:
            tk.Label(inner_logo, text="IPR", font=fuente(9, "bold"), bg=NAVY, fg=WHITE, width=3).pack()

        textos_marca = tk.Frame(marca, bg=TOPBAR_BG)
        textos_marca.pack(side="left")
        tk.Label(textos_marca, text="IPR DURANGO", font=fuente(10, "bold"),
                 bg=TOPBAR_BG, fg=WHITE, anchor="w").pack(anchor="w")
        tk.Label(textos_marca, text="Control Escolar", font=fuente(7),
                 bg=TOPBAR_BG, fg="#94A3B8", anchor="w").pack(anchor="w")

        # Separador vertical sutil
        tk.Frame(topbar, bg="#25386B", width=1).pack(side="left", fill="y", pady=14)

        # Breadcrumb / ubicación actual limpia
        ruta = tk.Frame(topbar, bg=TOPBAR_BG)
        ruta.pack(side="left", padx=18)
        tk.Label(ruta, text="IPR Durango", font=fuente(9), bg=TOPBAR_BG, fg="#94A3B8").pack(side="left")
        tk.Label(ruta, text="  /  ", font=fuente(9), bg=TOPBAR_BG, fg="#64748B").pack(side="left")
        tk.Label(ruta, textvariable=self.var_titulo_actual, font=fuente(10, "bold"),
                 bg=TOPBAR_BG, fg=WHITE).pack(side="left")

        # Ficha compacta de usuario a la derecha
        perfil_wrap = tk.Frame(topbar, bg="#1D326B", highlightbackground="#2E4A94",
                               highlightthickness=1, cursor="hand2")
        perfil_wrap.pack(side="right", padx=16, pady=10)
        self._perfil_wrap = perfil_wrap

        av_top = tk.Label(perfil_wrap, text=_iniciales(nombre), font=fuente(8, "bold"),
                          bg=ORO, fg=TOPBAR_BG, width=3, pady=3, cursor="hand2")
        av_top.pack(side="left", padx=(8, 8), pady=5)

        info_top = tk.Frame(perfil_wrap, bg="#1D326B", cursor="hand2")
        info_top.pack(side="left", pady=4)
        lbl_nom = tk.Label(info_top, text=nombre, font=fuente(9, "bold"),
                           bg="#1D326B", fg=WHITE, anchor="w", cursor="hand2")
        lbl_nom.pack(anchor="w")
        lbl_rol = tk.Label(info_top, text=self._rol_mostrar.capitalize(), font=fuente(7),
                           bg="#1D326B", fg="#CBD5E1", anchor="w", cursor="hand2")
        lbl_rol.pack(anchor="w")

        lbl_flecha = tk.Label(perfil_wrap, text="▾", font=fuente(9),
                              bg="#1D326B", fg="#CBD5E1", padx=10, cursor="hand2")
        lbl_flecha.pack(side="left")

        partes_hover = (perfil_wrap, info_top, lbl_nom, lbl_rol, lbl_flecha)
        for w in (*partes_hover, av_top):
            w.bind("<Button-1>", lambda _e: self._alternar_perfil())
            w.bind("<Enter>", lambda _e: self._hover_perfil(True, partes_hover))
            w.bind("<Leave>", lambda _e: self._hover_perfil(False, partes_hover))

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

    @staticmethod
    def _hover_perfil(entrando: bool, widgets):
        color = "#263F82" if entrando else "#1D326B"
        for w in widgets:
            w.configure(bg=color)

    def _alternar_perfil(self):
        if self._popup_perfil is not None and self._popup_perfil.winfo_exists():
            self._popup_perfil.destroy()
            self._popup_perfil = None
            return

        pop = tk.Toplevel(self)
        pop.overrideredirect(True)
        pop.configure(bg=WHITE, highlightbackground="#CBD5E1", highlightthickness=1)
        self._popup_perfil = pop

        # Cabecera elegante de la tarjeta de usuario
        head = tk.Frame(pop, bg="#F8FAFC", padx=16, pady=12)
        head.pack(fill="x")

        fila_av = tk.Frame(head, bg="#F8FAFC")
        fila_av.pack(fill="x")

        av_pop = tk.Label(fila_av, text=_iniciales(self._nombre), font=fuente(11, "bold"),
                          bg=NAVY, fg=WHITE, width=4, pady=7)
        av_pop.pack(side="left", padx=(0, 10))

        datos = tk.Frame(fila_av, bg="#F8FAFC")
        datos.pack(side="left", fill="x", expand=True)
        tk.Label(datos, text=self._nombre, font=fuente(9, "bold"), bg="#F8FAFC", fg=INK, anchor="w").pack(anchor="w")
        tk.Label(datos, text=f"@{self._username}", font=fuente(8), bg="#F8FAFC", fg=MUTED, anchor="w").pack(anchor="w", pady=(1, 4))

        badge_bg = "#DCFCE7" if self._es_admin else "#E0E7FF"
        badge_fg = VERDE if self._es_admin else NAVY
        tk.Label(datos, text=f"  {self._rol_mostrar}  ", font=fuente(7, "bold"),
                 bg=badge_bg, fg=badge_fg, pady=2).pack(anchor="w")

        # Línea divisoria sutil
        tk.Frame(pop, bg=BORDER, height=1).pack(fill="x")

        # Pie con acción limpia de cierre de sesión
        acciones = tk.Frame(pop, bg=WHITE, padx=8, pady=8)
        acciones.pack(fill="x")

        btn_salir = tk.Button(
            acciones,
            text="  Cerrar sesión",
            command=self._cerrar_sesion_desde_popup,
            font=fuente(9, "bold"),
            bg=WHITE,
            fg=RED,
            activebackground="#FEE2E2",
            activeforeground=RED,
            relief="flat",
            bd=0,
            anchor="w",
            padx=10,
            pady=7,
            cursor="hand2",
        )
        btn_salir.pack(fill="x")
        btn_salir.bind("<Enter>", lambda _e: btn_salir.configure(bg="#FEF2F2"))
        btn_salir.bind("<Leave>", lambda _e: btn_salir.configure(bg=WHITE))

        pop.update_idletasks()
        bx = self._perfil_wrap.winfo_rootx() + self._perfil_wrap.winfo_width() - pop.winfo_reqwidth()
        by = self._perfil_wrap.winfo_rooty() + self._perfil_wrap.winfo_height() + 6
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