import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk, simpledialog

from views.mensajes import MensajesMixin
from views.theme import (BORDER, INK, MUTED, NAVY, ROJO, VERDE, WHITE,
                         aplicar_cebra, centrar_ventana, encabezado_modulo,
                         fuente, tarjeta, vincular_validacion)


def _normalizar_hora(txt: str) -> str:
    limpio = txt.strip()
    if limpio.isdigit() and len(limpio) in (3, 4):
        dig = limpio.zfill(4)
        return f"{dig[:2]}:{dig[2:]}"
    return limpio


def _parsear_rango_horas(fecha_str: str, inicio_str: str, fin_str: str) -> tuple[datetime, datetime]:
    try:
        fecha_base = datetime.strptime(fecha_str.strip(), "%d/%m/%Y").date()
    except ValueError:
        raise ValueError("Use el formato dd/mm/aaaa para la fecha (ej. 29/11/2026).") from None

    def _hora(txt: str) -> tuple[int, int, bool]:
        limpio = _normalizar_hora(txt)
        if limpio == "24:00":
            return 0, 0, True
        try:
            t = datetime.strptime(limpio, "%H:%M")
            return t.hour, t.minute, False
        except ValueError:
            raise ValueError("Escriba la hora en formato HH:MM de 24 hrs (ej. 14:30 o 01:00).") from None

    h_ini, m_ini, _ = _hora(inicio_str)
    h_fin, m_fin, es_24 = _hora(fin_str)

    ini = datetime(fecha_base.year, fecha_base.month, fecha_base.day, h_ini, m_ini)
    fin = datetime(fecha_base.year, fecha_base.month, fecha_base.day, h_fin, m_fin)

    if es_24 or fin <= ini:
        fin += timedelta(days=1)

    return ini, fin


class SolicitudExtraDialog(tk.Toplevel, MensajesMixin):
    """Ventana modal cuando Administrativo intenta acceder fuera del horario de 07:00 a 15:00."""

    def __init__(self, parent, nombre_usuario: str, ahora_servidor: datetime, aviso_previo: str = ""):
        super().__init__(parent)
        self.withdraw()
        self.title("Fuera de horario — Solicitar acceso extra")
        self.resizable(False, False)
        self.transient(parent)
        self.resultado: dict | None = None

        marco = tk.Frame(self, bg=WHITE, padx=20, pady=18)
        marco.pack(fill="both", expand=True)

        tk.Frame(marco, bg=ROJO, height=4).pack(fill="x", pady=(0, 12))
        tk.Label(marco, text="Acceso fuera de horario habitual", font=fuente(13, "bold"),
                 bg=WHITE, fg=INK).pack(anchor="w")
        tk.Label(
            marco,
            text=(
                f"Hola, {nombre_usuario}.\n"
                f"El horario habitual de operación es de 07:00 a 15:00 hrs.\n"
                f"Hora actual: {ahora_servidor.strftime('%d/%m/%Y %H:%M')} hrs.{aviso_previo}"
            ),
            font=fuente(9), bg=WHITE, fg=MUTED, justify="left", wraplength=420,
        ).pack(anchor="w", pady=(6, 14))

        grid = tk.Frame(marco, bg=WHITE)
        grid.pack(fill="x", pady=(0, 10))
        grid.columnconfigure((0, 1, 2), weight=1)

        tk.Label(grid, text="Fecha (dd/mm/aaaa)", font=fuente(8, "bold"), bg=WHITE, fg=INK).grid(row=0, column=0, sticky="w")
        tk.Label(grid, text="Hora inicio (HH:MM)", font=fuente(8, "bold"), bg=WHITE, fg=INK).grid(row=0, column=1, sticky="w", padx=6)
        tk.Label(grid, text="Hora fin (HH:MM)", font=fuente(8, "bold"), bg=WHITE, fg=INK).grid(row=0, column=2, sticky="w")

        fin_sugerido = ahora_servidor + timedelta(hours=2)
        self.var_fecha = tk.StringVar(value=ahora_servidor.strftime("%d/%m/%Y"))
        self.var_inicio = tk.StringVar(value=ahora_servidor.strftime("%H:%M"))
        self.var_fin = tk.StringVar(value=fin_sugerido.strftime("%H:%M"))

        ent_f = ttk.Entry(grid, textvariable=self.var_fecha, width=14)
        ent_f.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        vincular_validacion(ent_f, self.var_fecha, tipo="fecha", obligatorio=True, max_len=10, es_fecha=True)

        ent_ini = ttk.Entry(grid, textvariable=self.var_inicio, width=12)
        ent_ini.grid(row=1, column=1, sticky="ew", padx=6, pady=(3, 0))
        vincular_validacion(ent_ini, self.var_inicio, tipo="hora", obligatorio=True, max_len=5, es_hora=True)

        ent_fin = ttk.Entry(grid, textvariable=self.var_fin, width=12)
        ent_fin.grid(row=1, column=2, sticky="ew", pady=(3, 0))
        vincular_validacion(ent_fin, self.var_fin, tipo="hora", obligatorio=True, max_len=5, es_hora=True)

        tk.Label(marco, text="Motivo de la solicitud *", font=fuente(9, "bold"), bg=WHITE, fg=INK).pack(anchor="w", pady=(6, 3))
        self.txt_motivo = tk.Text(marco, height=3, width=48, font=fuente(9), relief="solid", bd=1)
        self.txt_motivo.pack(fill="x")

        pie = tk.Frame(marco, bg=WHITE)
        pie.pack(fill="x", pady=(14, 0))
        ttk.Button(pie, text="Cancelar", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(pie, text="Enviar solicitud al Administrador", style="Primary.TButton",
                   command=self._enviar).pack(side="right")

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()
        self.txt_motivo.focus_set()

    def _enviar(self):
        try:
            ini, fin = _parsear_rango_horas(self.var_fecha.get(), self.var_inicio.get(), self.var_fin.get())
            motivo = self.txt_motivo.get("1.0", "end").strip().upper()
            if len(motivo) < 4:
                raise ValueError("Escriba un motivo claro (mínimo 4 caracteres).")
            self.resultado = {"inicio": ini, "fin": fin, "motivo": motivo}
            self.destroy()
        except ValueError as e:
            self.mostrar_advertencia("Revisa los datos", str(e))


class AprobarSolicitudDialog(tk.Toplevel, MensajesMixin):
    """Permite al Administrador aprobar respetando el horario pedido o estableciendo uno nuevo."""

    def __init__(self, parent, solicitud: dict):
        super().__init__(parent)
        self.withdraw()
        self.title(f"Aprobar solicitud #{solicitud['id_solicitud']}")
        self.resizable(False, False)
        self.transient(parent)
        self.resultado: dict | None = None

        ini_prop = solicitud.get("fecha_inicio_autorizada") or datetime.now()
        fin_prop = solicitud.get("fecha_fin_autorizada") or (ini_prop + timedelta(hours=2))

        marco = tk.Frame(self, bg=WHITE, padx=20, pady=16)
        marco.pack(fill="both", expand=True)

        tk.Label(marco, text=f"Solicitante: {solicitud.get('solicitante', '')} ({solicitud.get('username', '')})",
                 font=fuente(10, "bold"), bg=WHITE, fg=INK).pack(anchor="w")
        tk.Label(marco, text=f"Motivo: {solicitud.get('motivo', '')}",
                 font=fuente(9), bg=WHITE, fg=MUTED, wraplength=410, justify="left").pack(anchor="w", pady=(4, 12))

        tk.Label(marco, text="Horario a autorizar (puede conservar el solicitado o escribir uno nuevo):",
                 font=fuente(9, "bold"), bg=WHITE, fg=NAVY).pack(anchor="w", pady=(0, 8))

        grid = tk.Frame(marco, bg=WHITE)
        grid.pack(fill="x")
        grid.columnconfigure((0, 1, 2), weight=1)

        tk.Label(grid, text="Fecha (dd/mm/aaaa)", font=fuente(8, "bold"), bg=WHITE).grid(row=0, column=0, sticky="w")
        tk.Label(grid, text="Hora inicio", font=fuente(8, "bold"), bg=WHITE).grid(row=0, column=1, sticky="w", padx=6)
        tk.Label(grid, text="Hora fin", font=fuente(8, "bold"), bg=WHITE).grid(row=0, column=2, sticky="w")

        self.var_fecha = tk.StringVar(value=ini_prop.strftime("%d/%m/%Y"))
        self.var_inicio = tk.StringVar(value=ini_prop.strftime("%H:%M"))
        self.var_fin = tk.StringVar(value=fin_prop.strftime("%H:%M"))

        ent_f = ttk.Entry(grid, textvariable=self.var_fecha, width=14)
        ent_f.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        vincular_validacion(ent_f, self.var_fecha, tipo="fecha", obligatorio=True, max_len=10, es_fecha=True)

        ent_ini = ttk.Entry(grid, textvariable=self.var_inicio, width=12)
        ent_ini.grid(row=1, column=1, sticky="ew", padx=6, pady=(3, 0))
        vincular_validacion(ent_ini, self.var_inicio, tipo="hora", obligatorio=True, max_len=5, es_hora=True)

        ent_fin = ttk.Entry(grid, textvariable=self.var_fin, width=12)
        ent_fin.grid(row=1, column=2, sticky="ew", pady=(3, 0))
        vincular_validacion(ent_fin, self.var_fin, tipo="hora", obligatorio=True, max_len=5, es_hora=True)

        pie = tk.Frame(marco, bg=WHITE)
        pie.pack(fill="x", pady=(16, 0))
        ttk.Button(pie, text="Cancelar", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(pie, text="Autorizar acceso", style="Primary.TButton", command=self._confirmar).pack(side="right")

        centrar_ventana(self, parent)
        self.deiconify()
        self.grab_set()

    def _confirmar(self):
        try:
            ini, fin = _parsear_rango_horas(self.var_fecha.get(), self.var_inicio.get(), self.var_fin.get())
            self.resultado = {"inicio": ini, "fin": fin}
            self.destroy()
        except ValueError as e:
            self.mostrar_advertencia("Horario inválido", str(e))


class SolicitudesView(ttk.Frame, MensajesMixin):
    """Vista dual: Formulario + historial para Administrativo | Bandeja de autorización para Administrador."""

    def __init__(self, parent):
        super().__init__(parent, padding=6)
        self._es_admin = False
        self._filas: dict[int, dict] = {}
        self.var_reloj = tk.StringVar(value="—")
        self.var_filtro = tk.StringVar(value="PENDIENTE")
        self.var_fecha = tk.StringVar()
        self.var_inicio = tk.StringVar(value="14:00")
        self.var_fin = tk.StringVar(value="17:00")
        self.var_motivo = tk.StringVar()

        enc = encabezado_modulo(self, "Solicitudes de acceso extra",
                                "Gestión de permisos fuera del horario habitual (08:00 a 14:00 hrs.)")
        lbl_srv = tk.Label(enc.acciones, textvariable=self.var_reloj, font=fuente(9, "bold"),
                           bg="#F8FAFC", fg=NAVY, padx=10, pady=5, highlightbackground=BORDER, highlightthickness=1)
        lbl_srv.pack(side="right")

        self.card_form = tarjeta(self, padx=14, pady=12)
        tk.Label(self.card_form, text="Solicitar horario extraordinario", font=fuente(10, "bold"),
                 bg=WHITE, fg=INK).pack(anchor="w", pady=(0, 8))

        fila = tk.Frame(self.card_form, bg=WHITE)
        fila.pack(fill="x")
        tk.Label(fila, text="Fecha:", font=fuente(9, "bold"), bg=WHITE).pack(side="left")
        ent_f = ttk.Entry(fila, textvariable=self.var_fecha, width=12)
        ent_f.pack(side="left", padx=(4, 12))
        vincular_validacion(ent_f, self.var_fecha, tipo="fecha", obligatorio=True, max_len=10, es_fecha=True)

        tk.Label(fila, text="Desde (HH:MM):", font=fuente(9, "bold"), bg=WHITE).pack(side="left")
        ent_ini = ttk.Entry(fila, textvariable=self.var_inicio, width=8)
        ent_ini.pack(side="left", padx=(4, 12))
        vincular_validacion(ent_ini, self.var_inicio, tipo="hora", obligatorio=True, max_len=5, es_hora=True)

        tk.Label(fila, text="Hasta (HH:MM):", font=fuente(9, "bold"), bg=WHITE).pack(side="left")
        ent_fin = ttk.Entry(fila, textvariable=self.var_fin, width=8)
        ent_fin.pack(side="left", padx=(4, 12))
        vincular_validacion(ent_fin, self.var_fin, tipo="hora", obligatorio=True, max_len=5, es_hora=True)

        tk.Label(fila, text="Motivo:", font=fuente(9, "bold"), bg=WHITE).pack(side="left")
        self.entry_motivo = ttk.Entry(fila, textvariable=self.var_motivo)
        self.entry_motivo.pack(side="left", fill="x", expand=True, padx=(4, 10))
        vincular_validacion(self.entry_motivo, self.var_motivo, tipo="texto", obligatorio=True, min_len=4, max_len=200)

        self.btn_enviar = ttk.Button(fila, text="Enviar solicitud", style="Primary.TButton")
        self.btn_enviar.pack(side="right")

        self.card_tabla = tarjeta(self, padx=14, pady=12)
        self.card_tabla.pack(fill="both", expand=True, pady=(8, 0))

        barra = tk.Frame(self.card_tabla, bg=WHITE)
        barra.pack(fill="x", pady=(0, 8))
        self.lbl_titulo_tabla = tk.Label(barra, text="Historial de solicitudes", font=fuente(10, "bold"), bg=WHITE, fg=INK)
        self.lbl_titulo_tabla.pack(side="left")

        self.pnl_filtro = tk.Frame(barra, bg=WHITE)
        tk.Label(self.pnl_filtro, text="Estatus:", font=fuente(9), bg=WHITE).pack(side="left", padx=(0, 4))
        self.combo_estatus = ttk.Combobox(self.pnl_filtro, state="readonly", width=14,
                                          textvariable=self.var_filtro,
                                          values=["PENDIENTE", "APROBADA", "RECHAZADA", "(Todas)"])
        self.combo_estatus.pack(side="left", padx=(0, 8))
        self.btn_refrescar = ttk.Button(barra, text="Actualizar")
        self.btn_refrescar.pack(side="right")

        cont_tree = tk.Frame(self.card_tabla, bg=WHITE)
        cont_tree.pack(fill="both", expand=True)
        cont_tree.rowconfigure(0, weight=1)
        cont_tree.columnconfigure(0, weight=1)

        cols = ("id", "solicitante", "fecha_sol", "horario", "motivo", "estatus", "autorizo")
        self.tree = ttk.Treeview(cont_tree, columns=cols, show="headings", selectmode="browse")
        scroll_y = ttk.Scrollbar(cont_tree, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(cont_tree, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        for c, t, w, st in zip(
            cols,
            ("Folio", "Solicitante", "Enviada", "Horario solicitado / autorizado", "Motivo", "Estatus", "Resolvió"),
            (55, 175, 118, 195, 250, 95, 100),
            (False, False, False, False, True, False, False),
        ):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, minwidth=w, stretch=st)

        aplicar_cebra(self.tree)
        self.tree.tag_configure("PENDIENTE", foreground="#B45309")
        self.tree.tag_configure("APROBADA", foreground=VERDE)
        self.tree.tag_configure("RECHAZADA", foreground=ROJO)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        self.pie_admin = tk.Frame(self.card_tabla, bg=WHITE)
        self.btn_aprobar = ttk.Button(self.pie_admin, text="Aprobar / Asignar horario", style="Primary.TButton")
        self.btn_rechazar = ttk.Button(self.pie_admin, text="Rechazar solicitud", style="Danger.TButton")
        self.btn_aprobar.pack(side="left", padx=(0, 8))
        self.btn_rechazar.pack(side="left")

    def vincular(self, ctrl):
        self.btn_enviar.configure(command=ctrl.enviar_solicitud)
        self.btn_refrescar.configure(command=ctrl.refrescar)
        self.combo_estatus.bind("<<ComboboxSelected>>", lambda _e: ctrl.refrescar())
        self.btn_aprobar.configure(command=ctrl.aprobar_solicitud)
        self.btn_rechazar.configure(command=ctrl.rechazar_solicitud)

    def configurar_rol(self, es_admin: bool, ahora_servidor: datetime):
        self._es_admin = es_admin
        self.actualizar_reloj(ahora_servidor)
        self.var_fecha.set(ahora_servidor.strftime("%d/%m/%Y"))
        if es_admin:
            self.card_form.pack_forget()
            self.lbl_titulo_tabla.configure(text="Solicitudes de acceso recibidas")
            self.pnl_filtro.pack(side="right", padx=(0, 8))
            self.pie_admin.pack(fill="x", pady=(10, 0))
        else:
            self.card_form.pack(fill="x", before=self.card_tabla)
            self.lbl_titulo_tabla.configure(text="Mis solicitudes enviadas")
            self.pnl_filtro.pack_forget()
            self.pie_admin.pack_forget()

    def actualizar_reloj(self, ahora: datetime):
        self.var_reloj.set(f"Hora actual: {ahora.strftime('%d/%m/%Y %H:%M')} hrs.")

    def filtro_estatus(self) -> str | None:
        v = self.var_filtro.get()
        return None if v == "(Todas)" else v

    def datos_nueva_solicitud(self) -> dict:
        ini, fin = _parsear_rango_horas(self.var_fecha.get(), self.var_inicio.get(), self.var_fin.get())
        return {"inicio": ini, "fin": fin, "motivo": self.var_motivo.get().strip().upper()}

    def limpiar_formulario(self):
        self.var_motivo.set("")

    def cargar_solicitudes(self, filas: list[dict]):
        self._filas = {f["id_solicitud"]: f for f in filas}
        self.tree.delete(*self.tree.get_children())
        for idx, f in enumerate(filas):
            cebra = "par" if idx % 2 == 0 else "impar"
            ini = f.get("fecha_inicio_autorizada")
            fin = f.get("fecha_fin_autorizada")
            horario = f"{ini.strftime('%d/%m %H:%M')} → {fin.strftime('%d/%m %H:%M')}" if ini and fin else "—"
            solicitante = (f.get("solicitante") or "MI CUENTA").upper()
            self.tree.insert(
                "", "end", iid=str(f["id_solicitud"]), tags=(cebra, f["estatus"]),
                values=(
                    f"#{f['id_solicitud']}",
                    solicitante,
                    f["fecha_solicitud"].strftime("%d/%m/%Y %H:%M"),
                    horario,
                    (f["motivo"] or "").upper(),
                    f["estatus"],
                    f.get("admin_autoriza") or "—",
                ),
            )

    def solicitud_seleccionada(self) -> dict | None:
        sel = self.tree.selection()
        return self._filas.get(int(sel[0])) if sel else None

    def pedir_horario_aprobacion(self, solicitud: dict) -> dict | None:
        dlg = AprobarSolicitudDialog(self.winfo_toplevel(), solicitud)
        self.wait_window(dlg)
        return dlg.resultado

    def pedir_motivo_rechazo(self) -> str | None:
        return simpledialog.askstring("Rechazar solicitud", "Motivo del rechazo (opcional):", parent=self)