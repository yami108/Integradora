import re
import tkinter as tk
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import (PAGE, ROJO, aplicar_cebra, centrar_ventana,
                         encabezado_modulo, fuente, tarjeta, vincular_validacion)

_TIENE_LETRA = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]")
_TIENE_NUMERO = re.compile(r"\d")


class RestablecerPasswordDialog(tk.Toplevel, MensajesMixin):
    """Ventana modal centrada que pide contraseña anterior y valida la nueva (8+ chars, letras y números)."""

    def __init__(self, parent, username: str):
        super().__init__(parent)
        self.withdraw()
        self.title(f"Cambiar contraseña — {username}")
        self.resizable(False, False)
        self.transient(parent)
        self.resultado: dict | None = None

        marco = ttk.Frame(self, padding=18)
        marco.pack(fill="both", expand=True)

        self.var_actual = tk.StringVar()
        self.var_nueva = tk.StringVar()
        self.var_conf = tk.StringVar()
        self.var_mostrar = tk.BooleanVar(value=False)

        ttk.Label(marco, text=f"Cuenta: {username}", font=fuente(10, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        ttk.Label(marco, text="Contraseña actual *").grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.ent_actual = ttk.Entry(marco, textvariable=self.var_actual, show="•", width=30)
        self.ent_actual.grid(row=1, column=1, sticky="w", pady=(4, 0))
        self.err_actual = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_actual.grid(row=2, column=1, sticky="w")

        ttk.Label(marco, text="Nueva contraseña *").grid(row=3, column=0, sticky="w", pady=(4, 0))
        self.ent_nueva = ttk.Entry(marco, textvariable=self.var_nueva, show="•", width=30)
        self.ent_nueva.grid(row=3, column=1, sticky="w", pady=(4, 0))
        self.err_nueva = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_nueva.grid(row=4, column=1, sticky="w")

        ttk.Label(marco, text="Confirmar nueva *").grid(row=5, column=0, sticky="w", pady=(4, 0))
        self.ent_conf = ttk.Entry(marco, textvariable=self.var_conf, show="•", width=30)
        self.ent_conf.grid(row=5, column=1, sticky="w", pady=(4, 0))
        self.err_conf = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_conf.grid(row=6, column=1, sticky="w")

        ttk.Label(marco, text="Mínimo 8 caracteres, con al menos una letra y un número.",
                  font=fuente(8), foreground="#64748B").grid(row=7, column=0, columnspan=2, sticky="w", pady=(2, 4))

        ttk.Checkbutton(marco, text="Mostrar contraseñas", variable=self.var_mostrar,
                        command=self._alternar).grid(row=8, column=1, sticky="w", pady=(0, 6))

        self.var_nueva.trace_add("write", lambda *_a: self._validar_campos())
        self.var_conf.trace_add("write", lambda *_a: self._validar_campos())

        pie = ttk.Frame(marco)
        pie.grid(row=9, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(pie, text="Guardar contraseña", style="Primary.TButton", command=self._guardar).pack(side="left", padx=(0, 6))
        ttk.Button(pie, text="Cancelar", command=self.destroy).pack(side="left")

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()
        self.ent_actual.focus_set()

    def _alternar(self):
        ch = "" if self.var_mostrar.get() else "•"
        for ent in (self.ent_actual, self.ent_nueva, self.ent_conf):
            ent.configure(show=ch)

    def _validar_campos(self) -> bool:
        ok = True
        nueva = self.var_nueva.get()
        conf = self.var_conf.get()

        if nueva:
            if len(nueva) < 8:
                self.err_nueva.configure(text="Mínimo 8 caracteres.")
                ok = False
            elif not _TIENE_LETRA.search(nueva) or not _TIENE_NUMERO.search(nueva):
                self.err_nueva.configure(text="Debe incluir letras y números.")
                ok = False
            else:
                self.err_nueva.configure(text="")
        else:
            self.err_nueva.configure(text="")

        if conf and conf != nueva:
            self.err_conf.configure(text="Las contraseñas no coinciden.")
            ok = False
        else:
            self.err_conf.configure(text="")
        return ok

    def _guardar(self):
        actual = self.var_actual.get()
        nueva = self.var_nueva.get()
        conf = self.var_conf.get()

        if not actual:
            self.err_actual.configure(text="Escribe la contraseña actual.")
            return
        self.err_actual.configure(text="")

        if not nueva:
            self.err_nueva.configure(text="Escribe la nueva contraseña.")
            return
        if not self._validar_campos():
            return
        if nueva != conf:
            self.err_conf.configure(text="Las contraseñas no coinciden.")
            return

        self.resultado = {"actual": actual, "nueva": nueva}
        self.destroy()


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
        aplicar_cebra(self.tree)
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
        for idx, u in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            extra = () if u["estatus"] else ("inactivo",)
            rol_vis = "ADMINISTRADOR" if u["rol"] == "ADMINISTRADOR" else "ADMINISTRATIVO"
            tipo_vis = "ADMINISTRATIVO" if u["tipo_personal"] == "SECRETARIA" else u["tipo_personal"]
            self.tree.insert("", "end", iid=str(u["id_usuario"]), tags=(cebra, *extra),
                             values=(
                                 u["username"],
                                 (u["persona"] or "").upper(),
                                 tipo_vis.upper(),
                                 rol_vis,
                                 "ACTIVA" if u["estatus"] else "INACTIVA",
                             ))

    def pedir_cambio_password(self, username: str) -> dict | None:
        dlg = RestablecerPasswordDialog(self.winfo_toplevel(), username)
        self.wait_window(dlg)
        return dlg.resultado


class UsuarioFormView(tk.Toplevel, MensajesMixin):
    def __init__(self, parent, etiquetas_personal: list[str], roles: tuple[str, ...]):
        super().__init__(parent)
        self.withdraw()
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

        ttk.Label(marco, text="Persona (sin cuenta) *").grid(row=0, column=0, sticky="w", pady=(4, 0))
        self.combo_personal = ttk.Combobox(marco, state="readonly", values=etiquetas_personal, width=48)
        self.combo_personal.grid(row=0, column=1, pady=(4, 0), sticky="w")
        self.err_persona = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_persona.grid(row=1, column=1, sticky="w")
        self.combo_personal.bind("<<ComboboxSelected>>", lambda _e: self._validar_persona())

        ttk.Label(marco, text="Usuario *").grid(row=2, column=0, sticky="w", pady=(6, 0))
        entry_usr = ttk.Entry(marco, textvariable=self.var_usuario, width=32)
        entry_usr.grid(row=2, column=1, sticky="w", pady=(6, 0))
        err_usr = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        err_usr.grid(row=3, column=1, sticky="w")
        self._validadores.append(
            vincular_validacion(entry_usr, self.var_usuario, err_usr, tipo="usuario", obligatorio=True, min_len=4, max_len=50)
        )

        ttk.Label(marco, text="Contraseña *").grid(row=4, column=0, sticky="w", pady=(6, 0))
        self.entry_pass = ttk.Entry(marco, textvariable=self.var_password, show="•", width=32)
        self.entry_pass.grid(row=4, column=1, sticky="w", pady=(6, 0))
        self.err_pass = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_pass.grid(row=5, column=1, sticky="w")
        self.var_password.trace_add("write", lambda *_a: self._validar_password_y_conf())

        ttk.Label(marco, text="Confirmar contraseña *").grid(row=6, column=0, sticky="w", pady=(6, 0))
        self.entry_conf = ttk.Entry(marco, textvariable=self.var_confirmacion, show="•", width=32)
        self.entry_conf.grid(row=6, column=1, sticky="w", pady=(6, 0))
        self.err_conf = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_conf.grid(row=7, column=1, sticky="w")
        self.var_confirmacion.trace_add("write", lambda *_a: self._validar_coincidencia())

        ttk.Label(marco, text="Mínimo 8 caracteres, con al menos una letra y un número.",
                  font=fuente(8), foreground="#64748B").grid(row=8, column=1, sticky="w", pady=(2, 2))

        ttk.Checkbutton(marco, text="Mostrar contraseñas", variable=self.var_mostrar,
                        command=self._alternar_visibilidad).grid(row=9, column=1, sticky="w", pady=(2, 4))

        ttk.Label(marco, text="Rol *").grid(row=10, column=0, sticky="w", pady=(4, 0))
        self.combo_rol = ttk.Combobox(marco, state="readonly", values=list(roles), width=28)
        self.combo_rol.current(len(roles) - 1)
        self.combo_rol.grid(row=10, column=1, sticky="w", pady=(4, 0))
        self.err_rol = tk.Label(marco, text="", font=fuente(8), bg=PAGE, fg=ROJO)
        self.err_rol.grid(row=11, column=1, sticky="w")
        self.combo_rol.bind("<<ComboboxSelected>>", lambda _e: self._validar_rol())

        pie = ttk.Frame(marco)
        pie.grid(row=12, column=0, columnspan=2, sticky="e", pady=(14, 0))
        self.btn_guardar = ttk.Button(pie, text="Crear cuenta", style="Primary.TButton")
        self.btn_cancelar = ttk.Button(pie, text="Cancelar")
        self.btn_guardar.pack(side="left", padx=(0, 6))
        self.btn_cancelar.pack(side="left")

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()

    def _validar_persona(self) -> bool:
        if self.combo_personal.current() < 0:
            self.err_persona.configure(text="Selecciona a la persona dueña de la cuenta.")
            return False
        self.err_persona.configure(text="")
        return True

    def _validar_rol(self) -> bool:
        if not self.combo_rol.get().strip():
            self.err_rol.configure(text="Selecciona un rol.")
            return False
        self.err_rol.configure(text="")
        return True

    def _validar_password(self, forzar_obligatorio: bool = False) -> bool:
        p = self.var_password.get()
        if not p:
            self.err_pass.configure(text="La contraseña es obligatoria." if forzar_obligatorio else "")
            return not forzar_obligatorio
        if len(p) < 8:
            self.err_pass.configure(text="Mínimo 8 caracteres.")
            return False
        if not _TIENE_LETRA.search(p) or not _TIENE_NUMERO.search(p):
            self.err_pass.configure(text="Debe incluir al menos una letra y un número.")
            return False
        self.err_pass.configure(text="")
        return True

    def _validar_coincidencia(self, forzar_obligatorio: bool = False) -> bool:
        c = self.var_confirmacion.get()
        if not c:
            self.err_conf.configure(text="Confirma la contraseña." if forzar_obligatorio else "")
            return not forzar_obligatorio
        if c != self.var_password.get():
            self.err_conf.configure(text="Las contraseñas no coinciden.")
            return False
        self.err_conf.configure(text="")
        return True

    def _validar_password_y_conf(self):
        self._validar_password(forzar_obligatorio=False)
        self._validar_coincidencia(forzar_obligatorio=False)

    def _alternar_visibilidad(self):
        caracter = "" if self.var_mostrar.get() else "•"
        self.entry_pass.configure(show=caracter)
        self.entry_conf.configure(show=caracter)

    def vincular(self, ctrl):
        self.btn_guardar.configure(command=ctrl.guardar)
        self.btn_cancelar.configure(command=ctrl.cerrar_formulario)
        self.protocol("WM_DELETE_WINDOW", ctrl.cerrar_formulario)

    def datos(self) -> dict:
        ok_per = self._validar_persona()
        ok_usr = all(fn() for fn in self._validadores)
        ok_pass = self._validar_password(forzar_obligatorio=True)
        ok_conf = self._validar_coincidencia(forzar_obligatorio=True)
        ok_rol = self._validar_rol()
        if not (ok_per and ok_usr and ok_pass and ok_conf and ok_rol):
            raise ValueError("Revisa los campos marcados en rojo antes de crear la cuenta.")
        return {
            "indice": self.combo_personal.current(),
            "username": self.var_usuario.get().strip(),
            "password": self.var_password.get(),
            "confirmacion": self.var_confirmacion.get(),
            "rol": self.combo_rol.get(),
        }