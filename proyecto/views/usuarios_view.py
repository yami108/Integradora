import tkinter as tk
from tkinter import ttk, simpledialog

from views.mensajes import MensajesMixin
from views.theme import PAGE, ROJO, encabezado_modulo, fuente, tarjeta, vincular_validacion


class UsuariosView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=6)
        encabezado_modulo(self, "Cuentas de usuario", "Cuentas de acceso al sistema (exclusivo del Administrador)")

        card = tarjeta(self, padx=14, pady=12)
        card.pack(fill="both", expand=True)

        tabla_wrap = tk.Frame(card, bg="#FFFFFF")
        tabla_wrap.pack(fill="both", expand=True)

        cols = ("usuario", "persona", "tipo", "rol", "estatus")
        self.tree = ttk.Treeview(tabla_wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, ("Usuario", "Persona", "Tipo de personal", "Rol", "Estatus"),
                           (150, 320, 140, 140, 80)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("inactivo", foreground="#888888")

        scroll = ttk.Scrollbar(tabla_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        acciones = tk.Frame(card, bg="#FFFFFF")
        acciones.pack(fill="x", pady=(10, 0))
        self.btn_nueva = ttk.Button(acciones, text="Nueva cuenta", style="Primary.TButton")
        self.btn_rol = ttk.Button(acciones, text="Cambiar rol")
        self.btn_password = ttk.Button(acciones, text="Restablecer contraseña")
        self.btn_estatus = ttk.Button(acciones, text="Activar / Desactivar")
        for b in (self.btn_nueva, self.btn_rol, self.btn_password, self.btn_estatus):
            b.pack(side="left", padx=(0, 6))

    def vincular(self, ctrl):
        self.btn_nueva.configure(command=ctrl.nueva_cuenta)
        self.btn_rol.configure(command=ctrl.cambiar_rol)
        self.btn_password.configure(command=ctrl.restablecer_password)
        self.btn_estatus.configure(command=ctrl.alternar_estatus)

    def seleccionado(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def cargar(self, filas):
        self.tree.delete(*self.tree.get_children())
        for u in filas:
            rol_vis = "ADMINISTRADOR" if u["rol"] == "ADMINISTRADOR" else "ADMINISTRATIVO"
            self.tree.insert("", "end", iid=str(u["id_usuario"]), tags=() if u["estatus"] else ("inactivo",),
                             values=(u["username"], u["persona"], u["tipo_personal"], rol_vis,
                                     "ACTIVA" if u["estatus"] else "INACTIVA"))

    def pedir_password(self, titulo: str, mensaje: str) -> str | None:
        return simpledialog.askstring(titulo, mensaje, show="•", parent=self)


class UsuarioFormView(tk.Toplevel, MensajesMixin):
    def __init__(self, parent, etiquetas_personal: list[str], roles: tuple[str, ...]):
        super().__init__(parent)
        self.title("Nueva cuenta de usuario")
        self.resizable(False, False)
        self.transient(parent)
        marco = ttk.Frame(self, padding=18)
        marco.pack(fill="both", expand=True)
        self.var_usuario = tk.StringVar()
        self.var_password = tk.StringVar()
        self.var_confirmacion = tk.StringVar()
        self.var_mostrar = tk.BooleanVar(value=False)
        self._validadores: list[callable] = []

        ttk.Label(marco, text="Persona (sin cuenta) *").grid(row=0, column=0, sticky="w", pady=4)
        self.combo_personal = ttk.Combobox(marco, state="readonly", values=etiquetas_personal, width=48)
        self.combo_personal.grid(row=0, column=1, pady=4, sticky="w")

        ttk.Label(marco, text="Usuario *").grid(row=1, column=0, sticky="w", pady=(6, 0))
        entry_usr = ttk.Entry(marco, textvariable=self.var_usuario, width=32)
        entry_usr.grid(row=1, column=1, sticky="w", pady=(6, 0))
        err_usr = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        err_usr.grid(row=2, column=1, sticky="w")
        self._validadores.append(
            vincular_validacion(entry_usr, self.var_usuario, err_usr, tipo="usuario", obligatorio=True, min_len=4, max_len=50)
        )

        ttk.Label(marco, text="Contraseña * (mín. 4)").grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.entry_pass = ttk.Entry(marco, textvariable=self.var_password, show="•", width=32)
        self.entry_pass.grid(row=3, column=1, sticky="w", pady=(6, 0))
        err_pass = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        err_pass.grid(row=4, column=1, sticky="w")
        self._validadores.append(
            vincular_validacion(self.entry_pass, self.var_password, err_pass, tipo="texto", obligatorio=True, min_len=4)
        )

        ttk.Label(marco, text="Confirmar contraseña *").grid(row=5, column=0, sticky="w", pady=(6, 0))
        self.entry_conf = ttk.Entry(marco, textvariable=self.var_confirmacion, show="•", width=32)
        self.entry_conf.grid(row=5, column=1, sticky="w", pady=(6, 0))
        self.err_conf = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_conf.grid(row=6, column=1, sticky="w")
        self.var_confirmacion.trace_add("write", lambda *_a: self._validar_coincidencia())

        ttk.Checkbutton(marco, text="Mostrar contraseñas", variable=self.var_mostrar,
                        command=self._alternar_visibilidad).grid(row=7, column=1, sticky="w", pady=(2, 4))

        ttk.Label(marco, text="Rol *").grid(row=8, column=0, sticky="w", pady=4)
        self.combo_rol = ttk.Combobox(marco, state="readonly", values=list(roles), width=28)
        self.combo_rol.current(len(roles) - 1)
        self.combo_rol.grid(row=8, column=1, sticky="w", pady=4)

        pie = ttk.Frame(marco)
        pie.grid(row=9, column=0, columnspan=2, sticky="e", pady=(14, 0))
        self.btn_guardar = ttk.Button(pie, text="Crear cuenta", style="Primary.TButton")
        self.btn_cancelar = ttk.Button(pie, text="Cancelar")
        self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")
        self.grab_set()

    def _validar_coincidencia(self) -> bool:
        c = self.var_confirmacion.get()
        if c and c != self.var_password.get():
            self.err_conf.configure(text="Las contraseñas no coinciden.")
            return False
        self.err_conf.configure(text="")
        return True

    def _alternar_visibilidad(self):
        caracter = "" if self.var_mostrar.get() else "•"
        self.entry_pass.configure(show=caracter)
        self.entry_conf.configure(show=caracter)

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        for fn in self._validadores:
            fn()
        self._validar_coincidencia()
        return {"indice": self.combo_personal.current(), "username": self.var_usuario.get().strip(),
                "password": self.var_password.get(), "confirmacion": self.var_confirmacion.get(),
                "rol": self.combo_rol.get()}