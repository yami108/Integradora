import tkinter as tk
from tkinter import ttk, simpledialog

from views.mensajes import MensajesMixin


class UsuariosView(ttk.Frame, MensajesMixin):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        barra = ttk.Frame(self)
        barra.pack(fill="x")
        self.btn_volver = ttk.Button(barra, text="← Menú")
        self.btn_volver.pack(side="left")
        ttk.Label(barra, text="Cuentas de usuario", font=("Segoe UI", 15, "bold")).pack(side="left", padx=12)

        cols = ("usuario", "persona", "tipo", "rol", "estatus")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for c, t, w in zip(cols, ("Usuario", "Persona", "Tipo de personal", "Rol", "Estatus"),
                           (150, 320, 140, 130, 80)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("inactivo", foreground="#888888")
        self.tree.pack(fill="both", expand=True, pady=8)

        acciones = ttk.Frame(self)
        acciones.pack(fill="x")
        self.btn_nueva = ttk.Button(acciones, text="Nueva cuenta")
        self.btn_rol = ttk.Button(acciones, text="Cambiar rol")
        self.btn_password = ttk.Button(acciones, text="Restablecer contraseña")
        self.btn_estatus = ttk.Button(acciones, text="Activar / Desactivar")
        for b in (self.btn_nueva, self.btn_rol, self.btn_password, self.btn_estatus):
            b.pack(side="left", padx=(0, 6))

    def vincular(self, ctrl):
        self.btn_volver.configure(command=ctrl.volver)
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
            self.tree.insert("", "end", iid=str(u["id_usuario"]), tags=() if u["estatus"] else ("inactivo",),
                             values=(u["username"], u["persona"], u["tipo_personal"], u["rol"],
                                     "ACTIVA" if u["estatus"] else "INACTIVA"))

    def pedir_password(self, titulo: str, mensaje: str) -> str | None:
        return simpledialog.askstring(titulo, mensaje, show="•", parent=self)


class UsuarioFormView(tk.Toplevel, MensajesMixin):
    """Formulario modal para crear una cuenta ligada a una persona del personal."""

    def __init__(self, parent, etiquetas_personal: list[str], roles: tuple[str, ...]):
        super().__init__(parent)
        self.title("Nueva cuenta de usuario")
        self.resizable(False, False)
        self.transient(parent)
        marco = ttk.Frame(self, padding=14)
        marco.pack(fill="both", expand=True)
        self.var_usuario = tk.StringVar()
        self.var_password = tk.StringVar()
        self.var_confirmacion = tk.StringVar()
        self.var_mostrar = tk.BooleanVar(value=False)

        ttk.Label(marco, text="Persona (sin cuenta) *").grid(row=0, column=0, sticky="w", pady=3)
        self.combo_personal = ttk.Combobox(marco, state="readonly", values=etiquetas_personal, width=48)
        self.combo_personal.grid(row=0, column=1, pady=3)
        ttk.Label(marco, text="Usuario *").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(marco, textvariable=self.var_usuario, width=30).grid(row=1, column=1, sticky="w", pady=3)
        ttk.Label(marco, text="Contraseña * (mín. 8)").grid(row=2, column=0, sticky="w", pady=3)
        self.entry_pass = ttk.Entry(marco, textvariable=self.var_password, show="•", width=30)
        self.entry_pass.grid(row=2, column=1, sticky="w", pady=3)
        ttk.Label(marco, text="Confirmar contraseña *").grid(row=3, column=0, sticky="w", pady=3)
        self.entry_conf = ttk.Entry(marco, textvariable=self.var_confirmacion, show="•", width=30)
        self.entry_conf.grid(row=3, column=1, sticky="w", pady=3)
        ttk.Checkbutton(marco, text="Mostrar contraseñas", variable=self.var_mostrar,
                        command=self._alternar_visibilidad).grid(row=4, column=1, sticky="w")
        ttk.Label(marco, text="Rol *").grid(row=5, column=0, sticky="w", pady=3)
        self.combo_rol = ttk.Combobox(marco, state="readonly", values=list(roles), width=28)
        self.combo_rol.current(len(roles) - 1)  # por defecto el rol de menor privilegio
        self.combo_rol.grid(row=5, column=1, sticky="w", pady=3)
        pie = ttk.Frame(marco)
        pie.grid(row=6, column=0, columnspan=2, sticky="e", pady=(12, 0))
        self.btn_guardar = ttk.Button(pie, text="Crear cuenta")
        self.btn_cancelar = ttk.Button(pie, text="Cancelar")
        self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")
        self.grab_set()

    def _alternar_visibilidad(self):
        caracter = "" if self.var_mostrar.get() else "•"
        self.entry_pass.configure(show=caracter)
        self.entry_conf.configure(show=caracter)

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        return {"indice": self.combo_personal.current(), "username": self.var_usuario.get().strip(),
                "password": self.var_password.get(), "confirmacion": self.var_confirmacion.get(),
                "rol": self.combo_rol.get()}