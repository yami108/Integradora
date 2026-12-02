import tkinter as tk
from decimal import Decimal, InvalidOperation
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import (INK, MUTED, NAVY, PAGE, ROJO, WHITE, aplicar_cebra,
                         fuente, tarjeta, vincular_validacion)


class TarifasAdminView(ttk.Frame, MensajesMixin):
    """CRUD completo del Administrador para gestionar el catálogo de conceptos de pago y tarifas."""

    def __init__(self, parent):
        super().__init__(parent, padding=6)
        self._conceptos: dict[str, dict] = {}
        self.var_clave_nueva = tk.StringVar()
        self.var_nombre_nuevo = tk.StringVar()
        self.var_monto_nuevo = tk.StringVar(value="0.00")

        self.var_clave_edit = tk.StringVar()
        self.var_nombre_edit = tk.StringVar()
        self.var_monto_edit = tk.StringVar()
        self._validadores: list[callable] = []

        cuerpo = tk.Frame(self, bg=PAGE)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(0, weight=3)
        cuerpo.columnconfigure(1, weight=2)
        cuerpo.rowconfigure(0, weight=1)

        card_izq = tarjeta(cuerpo, padx=14, pady=12)
        card_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(card_izq, text="Catálogo vigente de conceptos", font=fuente(10, "bold"),
                 bg=WHITE, fg=INK).pack(anchor="w", pady=(0, 8))

        cols = ("clave", "nombre", "monto")
        self.tree = ttk.Treeview(card_izq, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("clave", text="Clave")
        self.tree.heading("nombre", text="Concepto de pago")
        self.tree.heading("monto", text="Monto base (MXN)")
        self.tree.column("clave", width=90, anchor="center", stretch=False)
        self.tree.column("nombre", width=260, stretch=True)
        self.tree.column("monto", width=130, anchor="e", stretch=False)
        aplicar_cebra(self.tree)
        self.tree.pack(fill="both", expand=True)

        pie_izq = tk.Frame(card_izq, bg=WHITE)
        pie_izq.pack(fill="x", pady=(8, 0))
        self.btn_eliminar_concepto = ttk.Button(pie_izq, text="Eliminar concepto seleccionado", style="Danger.TButton")
        self.btn_eliminar_concepto.pack(side="left")

        col_der = tk.Frame(cuerpo, bg=PAGE)
        col_der.grid(row=0, column=1, sticky="nsew")

        card_edit = tarjeta(col_der, padx=14, pady=12)
        card_edit.pack(fill="x", pady=(0, 10))
        tk.Label(card_edit, text="Modificar tarifa seleccionada", font=fuente(10, "bold"),
                 bg=WHITE, fg=NAVY).pack(anchor="w", pady=(0, 4))
        tk.Label(card_edit, text="Selecciona un concepto de la tabla para actualizar su monto.",
                 font=fuente(8), bg=WHITE, fg=MUTED).pack(anchor="w", pady=(0, 6))

        tk.Label(card_edit, text="Concepto:", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ttk.Entry(card_edit, textvariable=self.var_nombre_edit, state="readonly").pack(fill="x", pady=(2, 6))

        tk.Label(card_edit, text="Nuevo monto base ($):", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ent_me = ttk.Entry(card_edit, textvariable=self.var_monto_edit)
        ent_me.pack(fill="x", pady=(2, 0))
        err_me = tk.Label(card_edit, text="", font=fuente(8), bg=WHITE, fg=ROJO)
        err_me.pack(anchor="w", pady=(0, 6))
        self._validadores.append(vincular_validacion(ent_me, self.var_monto_edit, err_me, tipo="decimal", obligatorio=True))

        self.btn_guardar_tarifa = ttk.Button(card_edit, text="Guardar nuevo monto", style="Primary.TButton")
        self.btn_guardar_tarifa.pack(fill="x")

        card_nuevo = tarjeta(col_der, padx=14, pady=12)
        card_nuevo.pack(fill="x")
        tk.Label(card_nuevo, text="Agregar nuevo concepto al catálogo", font=fuente(10, "bold"),
                 bg=WHITE, fg=NAVY).pack(anchor="w", pady=(0, 6))

        tk.Label(card_nuevo, text="Clave corta (ej. CERT, EX2):", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ent_cn = ttk.Entry(card_nuevo, textvariable=self.var_clave_nueva)
        ent_cn.pack(fill="x", pady=(2, 0))
        err_cn = tk.Label(card_nuevo, text="", font=fuente(8), bg=WHITE, fg=ROJO)
        err_cn.pack(anchor="w", pady=(0, 4))
        self._validadores.append(
            vincular_validacion(ent_cn, self.var_clave_nueva, err_cn, tipo="alfanum", obligatorio=True, max_len=10)
        )

        tk.Label(card_nuevo, text="Nombre del concepto:", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ent_nn = ttk.Entry(card_nuevo, textvariable=self.var_nombre_nuevo)
        ent_nn.pack(fill="x", pady=(2, 0))
        err_nn = tk.Label(card_nuevo, text="", font=fuente(8), bg=WHITE, fg=ROJO)
        err_nn.pack(anchor="w", pady=(0, 4))
        self._validadores.append(
            vincular_validacion(ent_nn, self.var_nombre_nuevo, err_nn, tipo="letras", obligatorio=True, max_len=100)
        )

        tk.Label(card_nuevo, text="Monto base ($):", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ent_mn = ttk.Entry(card_nuevo, textvariable=self.var_monto_nuevo)
        ent_mn.pack(fill="x", pady=(2, 0))
        err_mn = tk.Label(card_nuevo, text="", font=fuente(8), bg=WHITE, fg=ROJO)
        err_mn.pack(anchor="w", pady=(0, 6))
        self._validadores.append(
            vincular_validacion(ent_mn, self.var_monto_nuevo, err_mn, tipo="decimal", obligatorio=True)
        )

        self.btn_agregar_concepto = ttk.Button(card_nuevo, text="Agregar concepto", style="Primary.TButton")
        self.btn_agregar_concepto.pack(fill="x")

    def vincular(self, ctrl):
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._al_seleccionar())
        self.btn_guardar_tarifa.configure(command=ctrl.actualizar_tarifa)
        self.btn_agregar_concepto.configure(command=ctrl.agregar_concepto)
        self.btn_eliminar_concepto.configure(command=ctrl.eliminar_concepto)

    def cargar_conceptos(self, conceptos: list[dict]):
        self._conceptos = {c["clave_concepto"]: c for c in conceptos}
        self.tree.delete(*self.tree.get_children())
        for idx, c in enumerate(conceptos):
            self.tree.insert(
                "", "end", iid=c["clave_concepto"],
                tags=("par" if idx % 2 == 0 else "impar",),
                values=(
                    c["clave_concepto"].upper(),
                    c["nombre_concepto"].upper(),
                    f"${Decimal(c['monto_base']):,.2f}",
                ),
            )

    def _al_seleccionar(self):
        sel = self.tree.selection()
        if not sel:
            return
        c = self._conceptos.get(sel[0])
        if c:
            self.var_clave_edit.set(c["clave_concepto"])
            self.var_nombre_edit.set(f"{c['clave_concepto']} - {c['nombre_concepto']}".upper())
            self.var_monto_edit.set(f"{Decimal(c['monto_base']):.2f}")

    def clave_seleccionada(self) -> str:
        sel = self.tree.selection()
        if not sel:
            raise ValueError("Seleccione primero un concepto de la tabla.")
        return sel[0]

    def datos_edicion(self) -> tuple[str, Decimal]:
        clave = self.var_clave_edit.get().strip().upper()
        if not clave:
            raise ValueError("Seleccione primero un concepto de la tabla.")
        if not self._validadores[0]():
            raise ValueError("Corrige el monto marcado en rojo antes de guardar.")
        try:
            monto = Decimal(self.var_monto_edit.get().strip())
        except InvalidOperation:
            raise ValueError("Capture un monto numérico válido.") from None
        return clave, monto

    def datos_nuevo(self) -> tuple[str, str, Decimal]:
        if not all(fn() for fn in self._validadores[1:]):
            raise ValueError("Corrige los campos marcados en rojo antes de agregar.")
        try:
            monto = Decimal(self.var_monto_nuevo.get().strip())
        except InvalidOperation:
            raise ValueError("Capture un monto numérico válido para el nuevo concepto.") from None
        return (self.var_clave_nueva.get().strip().upper(),
                self.var_nombre_nuevo.get().strip().upper(),
                monto)

    def limpiar_nuevo(self):
        self.var_clave_nueva.set("")
        self.var_nombre_nuevo.set("")
        self.var_monto_nuevo.set("0.00")