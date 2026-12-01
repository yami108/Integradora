import tkinter as tk
from decimal import Decimal, InvalidOperation
from tkinter import ttk

from views.mensajes import MensajesMixin
from views.theme import INK, MUTED, NAVY, WHITE, encabezado_modulo, fuente, tarjeta


class TarifasAdminView(ttk.Frame, MensajesMixin):
    """Pantalla exclusiva del Administrador para gestionar el catálogo de conceptos de pago y tarifas."""

    def __init__(self, parent):
        super().__init__(parent, padding=6)
        self._conceptos: dict[str, dict] = {}
        self.var_clave_nueva = tk.StringVar()
        self.var_nombre_nuevo = tk.StringVar()
        self.var_monto_nuevo = tk.StringVar(value="0.00")

        self.var_clave_edit = tk.StringVar()
        self.var_nombre_edit = tk.StringVar()
        self.var_monto_edit = tk.StringVar()

        encabezado_modulo(self, "Tarifas y conceptos de pago",
                          "Alta de nuevos conceptos y actualización de montos base en el catálogo institucional")

        cuerpo = tk.Frame(self, bg=self.cget("bg") if "bg" in self.keys() else "#F1F5F9")
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(0, weight=3)
        cuerpo.columnconfigure(1, weight=2)
        cuerpo.rowconfigure(0, weight=1)

        # Tabla de catálogo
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
        self.tree.pack(fill="both", expand=True)

        # Panel derecho: editar tarifa seleccionada + agregar concepto nuevo
        col_der = tk.Frame(cuerpo, bg="#F1F5F9")
        col_der.grid(row=0, column=1, sticky="nsew")

        card_edit = tarjeta(col_der, padx=14, pady=12)
        card_edit.pack(fill="x", pady=(0, 10))
        tk.Label(card_edit, text="Modificar tarifa seleccionada", font=fuente(10, "bold"),
                 bg=WHITE, fg=NAVY).pack(anchor="w", pady=(0, 6))
        tk.Label(card_edit, text="Selecciona un concepto de la tabla para actualizar su monto.",
                 font=fuente(8), bg=WHITE, fg=MUTED).pack(anchor="w", pady=(0, 8))

        tk.Label(card_edit, text="Concepto:", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ttk.Entry(card_edit, textvariable=self.var_nombre_edit, state="readonly").pack(fill="x", pady=(2, 8))

        tk.Label(card_edit, text="Nuevo monto base ($):", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ttk.Entry(card_edit, textvariable=self.var_monto_edit).pack(fill="x", pady=(2, 10))

        self.btn_guardar_tarifa = ttk.Button(card_edit, text="Guardar nuevo monto", style="Primary.TButton")
        self.btn_guardar_tarifa.pack(fill="x")

        # Alta de concepto nuevo
        card_nuevo = tarjeta(col_der, padx=14, pady=12)
        card_nuevo.pack(fill="x")
        tk.Label(card_nuevo, text="Agregar nuevo concepto al catálogo", font=fuente(10, "bold"),
                 bg=WHITE, fg=NAVY).pack(anchor="w", pady=(0, 8))

        tk.Label(card_nuevo, text="Clave corta (ej. CERT, EX2):", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ttk.Entry(card_nuevo, textvariable=self.var_clave_nueva).pack(fill="x", pady=(2, 8))

        tk.Label(card_nuevo, text="Nombre del concepto:", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ttk.Entry(card_nuevo, textvariable=self.var_nombre_nuevo).pack(fill="x", pady=(2, 8))

        tk.Label(card_nuevo, text="Monto base ($):", font=fuente(9, "bold"), bg=WHITE).pack(anchor="w")
        ttk.Entry(card_nuevo, textvariable=self.var_monto_nuevo).pack(fill="x", pady=(2, 10))

        self.btn_agregar_concepto = ttk.Button(card_nuevo, text="Agregar concepto", style="Primary.TButton")
        self.btn_agregar_concepto.pack(fill="x")

    def vincular(self, ctrl):
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._al_seleccionar())
        self.btn_guardar_tarifa.configure(command=ctrl.actualizar_tarifa)
        self.btn_agregar_concepto.configure(command=ctrl.agregar_concepto)

    def cargar_conceptos(self, conceptos: list[dict]):
        self._conceptos = {c["clave_concepto"]: c for c in conceptos}
        self.tree.delete(*self.tree.get_children())
        for c in conceptos:
            self.tree.insert(
                "", "end", iid=c["clave_concepto"],
                values=(c["clave_concepto"], c["nombre_concepto"], f"${Decimal(c['monto_base']):,.2f}"),
            )

    def _al_seleccionar(self):
        sel = self.tree.selection()
        if not sel:
            return
        c = self._conceptos.get(sel[0])
        if c:
            self.var_clave_edit.set(c["clave_concepto"])
            self.var_nombre_edit.set(f"{c['clave_concepto']} - {c['nombre_concepto']}")
            self.var_monto_edit.set(f"{Decimal(c['monto_base']):.2f}")

    def datos_edicion(self) -> tuple[str, Decimal]:
        clave = self.var_clave_edit.get().strip()
        if not clave:
            raise ValueError("Seleccione primero un concepto de la tabla.")
        try:
            monto = Decimal(self.var_monto_edit.get().strip())
        except InvalidOperation:
            raise ValueError("Capture un monto numérico válido.") from None
        return clave, monto

    def datos_nuevo(self) -> tuple[str, str, Decimal]:
        try:
            monto = Decimal(self.var_monto_nuevo.get().strip())
        except InvalidOperation:
            raise ValueError("Capture un monto numérico válido para el nuevo concepto.") from None
        return self.var_clave_nueva.get().strip(), self.var_nombre_nuevo.get().strip(), monto

    def limpiar_nuevo(self):
        self.var_clave_nueva.set("")
        self.var_nombre_nuevo.set("")
        self.var_monto_nuevo.set("0.00")