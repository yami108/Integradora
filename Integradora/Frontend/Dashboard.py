import csv
import importlib.util
import sqlite3
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


database_path = Path(__file__).resolve().parents[1] / "Data Base" / "Data_Base.py"
database_spec = importlib.util.spec_from_file_location("school_database", database_path)
if database_spec is None or database_spec.loader is None:
    raise ImportError(f"No se pudo cargar la base de datos: {database_path}")
database_module = importlib.util.module_from_spec(database_spec)
database_spec.loader.exec_module(database_module)
SchoolDatabase = database_module.ProfileDatabase


NAVY = "#243E96"
INK = "#202B3F"
MUTED = "#64748B"
PAGE = "#F6F8FB"
SIDEBAR = "#EEF2F7"
WHITE = "#FFFFFF"
GREEN = "#00875A"
RED = "#B42318"
BORDER = "#DCE4EF"


class SchoolDashboard:
    def __init__(
        self,
        root: tk.Tk,
        profile_name: str = "Administración",
        on_logout: Callable[[], None] | None = None,
    ) -> None:
        self.root = root
        self.profile_name = profile_name
        self.on_logout = on_logout
        self.database = SchoolDatabase()
        self.root.title("IPR Durango | Control Escolar")
        self.root.geometry("1180x820")
        self.root.minsize(980, 700)
        self.root.configure(bg=PAGE)

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=WHITE,
            fieldbackground=WHITE,
            foreground=INK,
            rowheight=34,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=NAVY,
            foreground=WHITE,
            font=("Segoe UI", 9, "bold"),
            padding=(8, 10),
        )
        style.map("Treeview", background=[("selected", "#E6EDFF")])
        style.configure("Panel.TEntry", padding=(8, 7), fieldbackground=WHITE)
        style.configure("Panel.TCombobox", padding=(7, 6))
        style.configure("Panel.TSpinbox", padding=(7, 6))
        style.configure(
            "Primary.TButton",
            background=NAVY,
            foreground=WHITE,
            padding=(12, 8),
            borderwidth=0,
            font=("Segoe UI", 9, "bold"),
        )
        style.map("Primary.TButton", background=[("active", "#1D337C")])
        style.configure(
            "Dark.TButton",
            background=INK,
            foreground=WHITE,
            padding=(12, 8),
            borderwidth=0,
            font=("Segoe UI", 9, "bold"),
        )
        style.map("Dark.TButton", background=[("active", "#111827")])

        self.ticket_items: list[tuple[str, str, float, float]] = []
        self.current_student: dict[str, str] | None = None
        self.section_buttons: dict[str, tk.Button] = {}
        self.build_shell()
        self.show_section("Cobros y Ventanilla")

    def build_shell(self) -> None:
        self.dashboard_frame = tk.Frame(self.root, bg=PAGE)
        self.dashboard_frame.pack(fill="both", expand=True)
        body = tk.Frame(self.dashboard_frame, bg=PAGE)
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg=SIDEBAR, width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=WHITE, height=84)
        brand.pack(fill="x")
        brand.pack_propagate(False)
        tk.Label(
            brand,
            text="IPR",
            font=("Segoe UI", 12, "bold"),
            bg=NAVY,
            fg=WHITE,
            width=4,
            height=2,
        ).pack(side="left", padx=(16, 12), pady=16)
        brand_text = tk.Frame(brand, bg=WHITE)
        brand_text.pack(side="left", fill="y", pady=18)
        tk.Label(
            brand_text,
            text="IPR DURANGO",
            font=("Segoe UI", 10, "bold"),
            bg=WHITE,
            fg=INK,
        ).pack(anchor="w")
        tk.Label(
            brand_text,
            text="Control Escolar",
            font=("Segoe UI", 9),
            bg=WHITE,
            fg=MUTED,
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            sidebar,
            text="MÓDULOS",
            font=("Segoe UI", 8, "bold"),
            bg=SIDEBAR,
            fg="#718096",
            anchor="w",
        ).pack(fill="x", padx=20, pady=(20, 10))
        sections = (
            "Cobros y Ventanilla",
            "Control de Alumnos",
            "Personal & Docentes",
            "Reportes de Caja",
            "Solicitar Permiso",
        )
        for section in sections:
            button = tk.Button(
                sidebar,
                text=section,
                command=lambda selected=section: self.show_section(selected),
                font=("Segoe UI", 9),
                bg=SIDEBAR,
                fg="#475569",
                activebackground="#E5EBF3",
                activeforeground=NAVY,
                relief="flat",
                anchor="w",
                padx=14,
                pady=11,
                cursor="hand2",
                bd=0,
                highlightthickness=0,
            )
            button.pack(fill="x", padx=10, pady=2)
            self.section_buttons[section] = button

        footer = tk.Frame(sidebar, bg=SIDEBAR)
        footer.pack(side="bottom", fill="x", padx=14, pady=14)
        tk.Frame(footer, bg=BORDER, height=1).pack(fill="x", pady=(0, 12))
        tk.Label(
            footer,
            text=f"{self.profile_name}\nControl Escolar",
            font=("Segoe UI", 9, "bold"),
            bg=SIDEBAR,
            fg=INK,
            anchor="w",
            justify="left",
        ).pack(fill="x")
        if self.on_logout is not None:
            tk.Button(
                footer,
                text="Cerrar sesión",
                command=self.on_logout,
                font=("Segoe UI", 9),
                bg=SIDEBAR,
                fg=RED,
                activebackground="#FFF1F0",
                relief="flat",
                anchor="w",
                cursor="hand2",
                bd=0,
                highlightthickness=0,
            ).pack(fill="x", pady=(6, 0))

        self.content = tk.Frame(body, bg=PAGE)
        self.content.pack(side="left", fill="both", expand=True, padx=26, pady=22)

    @staticmethod
    def card(parent: tk.Widget, **kwargs: object) -> tk.Frame:
        return tk.Frame(
            parent,
            bg=WHITE,
            highlightbackground=BORDER,
            highlightthickness=1,
            **kwargs,
        )

    def clear_content(self) -> None:
        for child in self.content.winfo_children():
            child.destroy()

    def show_section(self, section: str) -> None:
        self.clear_content()
        for name, button in self.section_buttons.items():
            active = name == section
            button.configure(
                bg=WHITE if active else SIDEBAR,
                fg=NAVY if active else "#475569",
                font=("Segoe UI", 9, "bold" if active else "normal"),
            )

        pages = {
            "Cobros y Ventanilla": self.show_payments,
            "Control de Alumnos": self.show_students,
            "Personal & Docentes": self.show_personnel,
            "Reportes de Caja": self.show_reports,
            "Solicitar Permiso": self.show_permits,
        }
        pages[section]()

    def make_module_header(
        self,
        title: str,
        subtitle: str,
        action: tuple[str, callable] | None = None,
    ) -> tk.Frame:
        header = self.card(self.content, padx=16, pady=13)
        header.pack(fill="x", pady=(0, 16))
        text = tk.Frame(header, bg=WHITE)
        text.pack(side="left", fill="x", expand=True)
        tk.Label(
            text,
            text=title,
            font=("Segoe UI", 12, "bold"),
            bg=WHITE,
            fg=NAVY,
        ).pack(anchor="w")
        tk.Label(
            text,
            text=subtitle,
            font=("Segoe UI", 9),
            bg=WHITE,
            fg=MUTED,
        ).pack(anchor="w", pady=(3, 0))
        if action is not None:
            ttk.Button(
                header,
                text=action[0],
                command=action[1],
                style="Primary.TButton",
            ).pack(side="right", padx=(12, 0))
        return header

    def show_payments(self) -> None:
        self.make_module_header(
            "Cobros y Ventanilla",
            "Módulo de cobro de colegiaturas, inscripciones y conceptos",
        )
        status = self.card(self.content, padx=16, pady=13)
        status.pack(fill="x", pady=(0, 12))
        tk.Label(
            status,
            text="Caja abierta",
            font=("Segoe UI", 9, "bold"),
            bg="#E9FFF5",
            fg=GREEN,
            padx=10,
            pady=6,
        ).pack(side="right")

        search = self.card(self.content, padx=16, pady=13)
        search.pack(fill="x", pady=(0, 12))
        tk.Label(
            search,
            text="BUSCAR ESTUDIANTE POR MATRÍCULA, NOMBRE O APELLIDO",
            font=("Segoe UI", 8, "bold"),
            bg=WHITE,
            fg="#34445D",
        ).pack(anchor="w", pady=(0, 8))
        search_row = tk.Frame(search, bg=WHITE)
        search_row.pack(fill="x")
        self.payment_enrollment = tk.StringVar()
        payment_search = ttk.Entry(
            search_row,
            textvariable=self.payment_enrollment,
            style="Panel.TEntry",
        )
        payment_search.pack(side="left", fill="x", expand=True, padx=(0, 8))
        payment_search.bind("<Return>", lambda _event: self.find_payment_student())
        ttk.Button(
            search_row,
            text="Buscar Alumno",
            command=self.find_payment_student,
            style="Primary.TButton",
        ).pack(side="left")
        self.payment_student_label = tk.Label(
            self.content,
            text="Busca una matrícula para comenzar un cobro.",
            font=("Segoe UI", 9),
            bg=PAGE,
            fg=MUTED,
            anchor="w",
            wraplength=850,
            justify="left",
        )
        self.payment_student_label.pack(fill="x", pady=(0, 12))

        form = self.card(self.content, padx=16, pady=14)
        form.pack(fill="x", pady=(0, 12))
        tk.Label(
            form,
            text="1. Selección de Concepto",
            font=("Segoe UI", 10, "bold"),
            bg=WHITE,
            fg=INK,
        ).pack(anchor="w")
        tk.Frame(form, bg="#E7EDF5", height=1).pack(fill="x", pady=(8, 12))
        tk.Label(
            form,
            text="CONCEPTO A COBRAR",
            font=("Segoe UI", 8, "bold"),
            bg=WHITE,
            fg=MUTED,
        ).pack(anchor="w", pady=(0, 5))
        self.concept = tk.StringVar(value="Mensualidad de Colegiatura")
        ttk.Combobox(
            form,
            textvariable=self.concept,
            values=("Mensualidad de Colegiatura", "Inscripción", "Otro concepto"),
            style="Panel.TCombobox",
        ).pack(fill="x", pady=(0, 10))

        period = tk.Frame(form, bg="#F7F9FC", padx=10, pady=8)
        period.pack(fill="x", pady=(0, 10))
        period.grid_columnconfigure(0, weight=1)
        period.grid_columnconfigure(1, weight=1)
        tk.Label(period, text="MES CORRESPONDIENTE", font=("Segoe UI", 8, "bold"), bg="#F7F9FC", fg=MUTED).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=(0, 4))
        tk.Label(period, text="AÑO", font=("Segoe UI", 8, "bold"), bg="#F7F9FC", fg=MUTED).grid(row=0, column=1, sticky="w", padx=(4, 0), pady=(0, 4))
        self.month = tk.StringVar(value=date.today().strftime("%B"))
        months = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")
        self.month.set(months[date.today().month - 1])
        self.year = tk.StringVar(value=str(date.today().year))
        ttk.Combobox(period, textvariable=self.month, values=months, state="readonly", style="Panel.TCombobox").grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Combobox(period, textvariable=self.year, values=tuple(str(year) for year in range(2022, date.today().year + 3)), state="readonly", style="Panel.TCombobox").grid(row=1, column=1, sticky="ew", padx=(4, 0))

        amounts = tk.Frame(form, bg=WHITE)
        amounts.pack(fill="x", pady=(0, 10))
        amounts.grid_columnconfigure(0, weight=1)
        amounts.grid_columnconfigure(1, weight=1)
        tk.Label(amounts, text="MONTO BASE ($)", font=("Segoe UI", 8, "bold"), bg=WHITE, fg=MUTED).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=(0, 5))
        tk.Label(amounts, text="RECARGO POR MORA ($)", font=("Segoe UI", 8, "bold"), bg=WHITE, fg="#E11D25").grid(row=0, column=1, sticky="w", padx=(4, 0), pady=(0, 5))
        self.base_amount = tk.StringVar(value="2000.00")
        self.late_fee = tk.StringVar(value="0.00")
        ttk.Spinbox(amounts, from_=0, to=100000, increment=50, textvariable=self.base_amount, style="Panel.TSpinbox").grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Spinbox(amounts, from_=0, to=100000, increment=50, textvariable=self.late_fee, style="Panel.TSpinbox").grid(row=1, column=1, sticky="ew", padx=(4, 0))
        ttk.Button(form, text="+  Agregar ítem al Ticket", command=self.add_ticket_item, style="Dark.TButton").pack(fill="x")

        ticket = self.card(self.content, padx=16, pady=13)
        ticket.pack(fill="x")
        tk.Label(ticket, text="2. Resumen del Ticket", font=("Segoe UI", 10, "bold"), bg=WHITE, fg=INK).pack(anchor="w")
        self.ticket_items = []
        self.ticket_items_frame = tk.Frame(ticket, bg=WHITE)
        self.ticket_items_frame.pack(fill="x", pady=(10, 4))
        self.ticket_total = tk.Label(ticket, text="Total: $0.00", font=("Segoe UI", 10, "bold"), bg=WHITE, fg=INK, anchor="e")
        self.ticket_total.pack(fill="x")
        ttk.Button(ticket, text="Procesar cobro", command=self.process_ticket, style="Primary.TButton").pack(anchor="e", pady=(8, 0))

    def find_payment_student(self) -> None:
        query = self.payment_enrollment.get().strip()
        if not query:
            self.payment_student_label.configure(
                text="Escribe una matrícula, nombre o apellido para buscar.", fg=RED
            )
            return
        matches = self.database.search_students(query)
        if not matches:
            self.current_student = None
            self.clear_ticket_items()
            self.payment_student_label.configure(
                text="No se encontró ningún alumno con ese dato.", fg=RED
            )
            return
        if len(matches) == 1:
            self.set_payment_student(matches[0])
            return

        dialog = self.make_dialog("Selecciona un alumno")
        dialog.geometry("620x440")
        table = ttk.Treeview(
            dialog,
            columns=("enrollment", "name", "program", "status"),
            show="headings",
            height=11,
        )
        for column, title, width in (
            ("enrollment", "Matrícula", 115),
            ("name", "Nombre completo", 230),
            ("program", "Programa", 150),
            ("status", "Estatus", 90),
        ):
            table.heading(column, text=title)
            table.column(column, width=width, anchor="w")
        for student in matches:
            table.insert(
                "",
                "end",
                iid=student["enrollment"],
                values=(
                    student["enrollment"],
                    student["full_name"],
                    student["program"],
                    student["status"],
                ),
            )
        table.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        def select_match(_event: object = None) -> None:
            selection = table.selection()
            if not selection:
                messagebox.showwarning(
                    "Cobros", "Selecciona un alumno de la lista.", parent=dialog
                )
                return
            student = self.database.get_student(selection[0])
            if student is not None:
                self.set_payment_student(student)
            dialog.destroy()

        ttk.Button(
            dialog,
            text="Usar alumno seleccionado",
            command=select_match,
            style="Primary.TButton",
        ).pack(anchor="e", padx=18, pady=(0, 16))
        table.bind("<Double-1>", select_match)

    def set_payment_student(self, student: dict[str, str]) -> None:
        previous_enrollment = (
            self.current_student["enrollment"]
            if self.current_student is not None
            else None
        )
        if previous_enrollment != student["enrollment"]:
            self.clear_ticket_items()
        if student["status"] != "ACTIVO":
            self.current_student = None
            self.clear_ticket_items()
            self.payment_student_label.configure(
                text=f"{student['full_name']} no está activo y no puede recibir cobros.",
                fg=RED,
            )
            return
        self.current_student = student
        self.payment_student_label.configure(
            text=f"{student['full_name']}  |  Matrícula: {student['enrollment']}  |  "
            f"Programa: {student['program']}  |  Antecedente: {student['academic_record']}",
            fg=INK,
        )

    def clear_ticket_items(self) -> None:
        self.ticket_items.clear()
        self.render_ticket_items()

    def add_ticket_item(self) -> None:
        if self.current_student is None:
            messagebox.showwarning("Cobros", "Busca primero un alumno activo.")
            return
        try:
            base = float(self.base_amount.get())
            late = float(self.late_fee.get())
        except ValueError:
            messagebox.showwarning("Cobros", "Escribe montos numéricos válidos.")
            return
        if base < 0 or late < 0:
            messagebox.showwarning("Cobros", "Los montos no pueden ser negativos.")
            return
        period = f"{self.month.get()} {self.year.get()}"
        concept = self.concept.get()
        already_paid = self.database.has_processed_payment(
            self.current_student["enrollment"], concept, period
        )
        already_in_ticket = any(
            item_concept == concept and item_period == period
            for item_concept, item_period, _, _ in self.ticket_items
        )
        if already_paid or already_in_ticket:
            if not messagebox.askyesno(
                "Verificar fecha",
                f"Ya hay un pago de {concept} para {period} "
                f"de {self.current_student['full_name']}. ¿Deseas agregarlo de todas formas?",
                parent=self.root,
            ):
                return
        self.ticket_items.append((self.concept.get(), period, base, late))
        self.render_ticket_items()

    def render_ticket_items(self) -> None:
        for child in self.ticket_items_frame.winfo_children():
            child.destroy()
        if not self.ticket_items:
            tk.Label(
                self.ticket_items_frame,
                text="No hay conceptos agregados.",
                font=("Segoe UI", 9),
                bg=WHITE,
                fg=MUTED,
                anchor="w",
            ).pack(fill="x")
        for index, (concept, period, amount, fee) in enumerate(self.ticket_items):
            row = tk.Frame(self.ticket_items_frame, bg=PAGE, padx=8, pady=4)
            row.pack(fill="x", pady=2)
            tk.Label(
                row,
                text=f"{concept} · {period}    ${amount + fee:,.2f}",
                font=("Segoe UI", 9),
                bg=PAGE,
                fg=INK,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)
            ttk.Button(
                row,
                text="Quitar",
                command=lambda item_index=index: self.remove_ticket_item(item_index),
            ).pack(side="right")
        total = sum(amount + fee for _, _, amount, fee in self.ticket_items)
        self.ticket_total.configure(text=f"Total: ${total:,.2f}")

    def remove_ticket_item(self, index: int) -> None:
        if 0 <= index < len(self.ticket_items):
            self.ticket_items.pop(index)
            self.render_ticket_items()

    def process_ticket(self) -> None:
        if self.current_student is None or not self.ticket_items:
            messagebox.showwarning("Cobros", "Busca un alumno y agrega conceptos al ticket.")
            return
        try:
            folio = self.database.record_ticket(
                self.current_student["enrollment"], self.ticket_items
            )
        except (sqlite3.Error, ValueError) as error:
            messagebox.showerror("Cobros", str(error))
            return
        messagebox.showinfo("Cobro registrado", f"Ticket guardado con folio {folio}.")
        self.show_section("Cobros y Ventanilla")

    def show_students(self) -> None:
        self.make_module_header(
            "Directorio y Control de Alumnos",
            "Inscripción, actualización de datos y estatus académico",
            ("+  Registrar Alumno", self.open_student_form),
        )
        search_card = self.card(self.content, padx=14, pady=10)
        search_card.pack(fill="x", pady=(0, 12))
        tk.Label(
            search_card,
            text="BUSCAR POR MATRÍCULA, NOMBRE O APELLIDO",
            font=("Segoe UI", 8, "bold"),
            bg=WHITE,
            fg=MUTED,
        ).pack(anchor="w", pady=(0, 5))
        self.student_search = tk.StringVar()
        search_entry = ttk.Entry(
            search_card,
            textvariable=self.student_search,
            style="Panel.TEntry",
        )
        search_entry.pack(fill="x")
        search_entry.bind("<KeyRelease>", self.filter_student_table)

        table_card = self.card(self.content, padx=0, pady=0)
        table_card.pack(fill="both", expand=True)
        columns = ("enrollment", "name", "program", "status", "academic", "actions")
        table = ttk.Treeview(
            table_card, columns=columns, show="headings", height=12
        )
        self.student_table = table
        headings = {
            "enrollment": "Matrícula",
            "name": "Nombre Completo",
            "program": "Grupo / Programa",
            "status": "Estatus",
            "academic": "Antecedente Académico",
            "actions": "Acciones",
        }
        widths = {
            "enrollment": 125,
            "name": 180,
            "program": 190,
            "status": 90,
            "academic": 165,
            "actions": 90,
        }
        for column in columns:
            table.heading(column, text=headings[column])
            table.column(column, width=widths[column], anchor="w", stretch=False)
        for column, key in (
            ("name", "full_name"),
            ("program", "program"),
            ("academic", "academic_record"),
        ):
            width_font = tkfont.Font(font=("Segoe UI", 9))
            max_width = max(
                width_font.measure(headings[column]) + 24,
                *(width_font.measure(student[key]) + 24
                  for student in self.database.list_students()),
            )
            table.column(column, width=min(max_width, 420), stretch=True)
        for student in self.database.search_students():
            table.insert(
                "",
                "end",
                iid=student["enrollment"],
                values=(student["enrollment"], student["full_name"], student["program"], student["status"], student["academic_record"], "Editar estatus"),
            )
        table.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(table_card, orient="horizontal", command=table.xview)
        scrollbar.pack(fill="x")
        table.configure(xscrollcommand=scrollbar.set)
        controls = tk.Frame(table_card, bg=WHITE, padx=12, pady=10)
        controls.pack(fill="x")
        ttk.Button(
            controls,
            text="Activar / desactivar seleccionado",
            command=lambda: self.toggle_student_status(table),
        ).pack(side="right")
        if not table.get_children():
            tk.Label(
                table_card,
                text="Aún no hay alumnos registrados.",
                font=("Segoe UI", 9),
                bg=WHITE,
                fg=MUTED,
                pady=14,
            ).pack()

    def filter_student_table(self, _event: object = None) -> None:
        students = self.database.search_students(self.student_search.get())
        self.student_table.delete(*self.student_table.get_children())
        for student in students:
            self.student_table.insert(
                "",
                "end",
                iid=student["enrollment"],
                values=(
                    student["enrollment"],
                    student["full_name"],
                    student["program"],
                    student["status"],
                    student["academic_record"],
                    "Editar estatus",
                ),
            )
        for column, key, heading in (
            ("name", "full_name", "Nombre Completo"),
            ("program", "program", "Grupo / Programa"),
            ("academic", "academic_record", "Antecedente Académico"),
        ):
            width_font = tkfont.Font(font=("Segoe UI", 9))
            max_width = max(
                [width_font.measure(heading) + 24]
                + [width_font.measure(student[key]) + 24 for student in students]
            )
            self.student_table.column(column, width=min(max_width, 420))

    def open_student_form(self) -> None:
        dialog = self.make_dialog("Registrar Alumno")
        entries = self.form_fields(
            dialog,
            (
                ("Matrícula", "enrollment"),
                ("Nombre completo", "full_name"),
                ("Grupo / Programa", "program"),
                ("Antecedente académico", "academic_record"),
            ),
        )
        validate_enrollment = dialog.register(
            lambda value: not value or (value.isascii() and value.isdigit())
        )
        entries["enrollment"].configure(
            validate="key", validatecommand=(validate_enrollment, "%P")
        )

        def save() -> None:
            values = {key: entry.get().strip() for key, entry in entries.items()}
            if not all(values.values()):
                messagebox.showwarning("Registrar Alumno", "Completa todos los campos.", parent=dialog)
                return
            if not values["enrollment"].isascii() or not values["enrollment"].isdigit():
                messagebox.showwarning(
                    "Registrar Alumno",
                    "La matrícula solo puede contener números.",
                    parent=dialog,
                )
                return
            try:
                self.database.add_student(**values)
            except sqlite3.IntegrityError:
                messagebox.showerror("Registrar Alumno", "Esa matrícula ya está registrada.", parent=dialog)
                return
            except ValueError as error:
                messagebox.showerror("Registrar Alumno", str(error), parent=dialog)
                return
            dialog.destroy()
            self.show_section("Control de Alumnos")

        ttk.Button(dialog, text="Guardar alumno", command=save, style="Primary.TButton").pack(anchor="e", padx=18, pady=(0, 16))

    def toggle_student_status(self, table: ttk.Treeview) -> None:
        selected = table.selection()
        if not selected:
            messagebox.showwarning("Alumnos", "Selecciona un alumno de la tabla.")
            return
        student = self.database.get_student(selected[0])
        if student is None:
            return
        status = "INACTIVO" if student["status"] == "ACTIVO" else "ACTIVO"
        self.database.set_student_status(student["enrollment"], status)
        self.show_section("Control de Alumnos")

    def show_personnel(self) -> None:
        self.make_module_header(
            "Personal Institucional y Docentes",
            "Expedientes laborales y datos de identificación",
            ("+  Registrar Personal", self.open_personnel_form),
        )
        table_card = self.card(self.content, padx=0, pady=0)
        table_card.pack(fill="both", expand=True)
        columns = ("name", "type", "identifier", "record")
        table = ttk.Treeview(table_card, columns=columns, show="headings", height=12)
        headings = {"name": "Nombre Completo", "type": "Tipo de Personal", "identifier": "CURP / RFC", "record": "Expediente Digital"}
        widths = {"name": 220, "type": 145, "identifier": 190, "record": 220}
        for column in columns:
            table.heading(column, text=headings[column])
            table.column(column, width=widths[column], anchor="w")
        for person in self.database.list_personnel():
            table.insert(
                "",
                "end",
                iid=str(person["id"]),
                values=(person["full_name"], person["personnel_type"], person["curp_rfc"], person["record_summary"]),
            )
        table.pack(fill="both", expand=True)
        if not table.get_children():
            tk.Label(
                table_card,
                text="Aún no hay personal registrado.",
                font=("Segoe UI", 9),
                bg=WHITE,
                fg=MUTED,
                pady=14,
            ).pack()

    def open_personnel_form(self) -> None:
        dialog = self.make_dialog("Registrar Personal")
        entries = self.form_fields(
            dialog,
            (("Nombre completo", "full_name"), ("CURP / RFC", "curp_rfc")),
        )
        type_var = tk.StringVar(value="DOCENTE")
        self.add_form_label(dialog, "Tipo de personal")
        ttk.Combobox(
            dialog,
            textvariable=type_var,
            values=("DOCENTE", "SECRETARÍA", "ADMINISTRATIVO"),
            state="readonly",
            style="Panel.TCombobox",
        ).pack(fill="x", padx=18, pady=(0, 10))
        record_var = tk.StringVar(value="Expediente pendiente")
        self.add_form_label(dialog, "Estado del expediente")
        ttk.Combobox(
            dialog,
            textvariable=record_var,
            values=("Expediente pendiente", "Expediente completo"),
            state="readonly",
            style="Panel.TCombobox",
        ).pack(fill="x", padx=18, pady=(0, 10))

        def save() -> None:
            name = entries["full_name"].get().strip()
            identifier = entries["curp_rfc"].get().strip()
            if not name or not identifier:
                messagebox.showwarning("Registrar Personal", "Completa nombre y CURP / RFC.", parent=dialog)
                return
            try:
                self.database.add_personnel(name, type_var.get(), identifier, record_var.get())
            except sqlite3.IntegrityError:
                messagebox.showerror("Registrar Personal", "Ese CURP / RFC ya está registrado.", parent=dialog)
                return
            dialog.destroy()
            self.show_section("Personal & Docentes")

        ttk.Button(dialog, text="Guardar personal", command=save, style="Primary.TButton").pack(anchor="e", padx=18, pady=(4, 16))

    def show_reports(self) -> None:
        self.make_module_header(
            "Reportes de Cierre de Caja",
            "Resumen de los cobros registrados en el sistema",
            ("Exportar resumen CSV", self.export_report),
        )
        report = self.database.get_report_summary()
        cards = tk.Frame(self.content, bg=PAGE)
        cards.pack(fill="x")
        values = (
            ("TOTAL RECAUDADO HOY", f"${report['today_total']:,.2f}", GREEN),
            ("COLEGIATURAS Y MENSUALIDADES", f"${report['tuition_total']:,.2f}", NAVY),
            ("RECIBOS CANCELADOS", str(report["cancelled_count"]), RED),
        )
        for index, (title, value, color) in enumerate(values):
            cards.grid_columnconfigure(index, weight=1)
            card = self.card(cards, padx=14, pady=14)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 8, 8 if index < 2 else 0))
            tk.Label(card, text=title, font=("Segoe UI", 8, "bold"), bg=WHITE, fg="#8A9AB0", wraplength=170, justify="left").pack(anchor="w")
            tk.Label(card, text=value, font=("Segoe UI", 18, "bold"), bg=WHITE, fg=color).pack(anchor="w", pady=(8, 4))
            tk.Label(card, text="Transacciones procesadas", font=("Segoe UI", 8), bg=WHITE, fg=MUTED).pack(anchor="w")

        history_header = tk.Frame(self.content, bg=PAGE)
        history_header.pack(fill="x", pady=(18, 8))
        tk.Label(
            history_header,
            text="Historial de caja",
            font=("Segoe UI", 12, "bold"),
            bg=PAGE,
            fg=INK,
        ).pack(side="left")
        self.report_granularity = tk.StringVar(value="Diario")
        period_picker = ttk.Combobox(
            history_header,
            textvariable=self.report_granularity,
            values=("Diario", "Semanal", "Mensual"),
            state="readonly",
            width=14,
            style="Panel.TCombobox",
        )
        period_picker.pack(side="right")
        period_picker.bind("<<ComboboxSelected>>", self.refresh_cash_history)
        history_card = self.card(self.content, padx=0, pady=0)
        history_card.pack(fill="both", expand=True)
        history_columns = ("period", "tickets", "total", "cancelled")
        self.cash_history_table = ttk.Treeview(
            history_card,
            columns=history_columns,
            show="headings",
            height=8,
        )
        for column, title, width, anchor in (
            ("period", "Período", 220, "w"),
            ("tickets", "Tickets procesados", 180, "center"),
            ("total", "Total recaudado", 200, "e"),
            ("cancelled", "Tickets cancelados", 180, "center"),
        ):
            self.cash_history_table.heading(column, text=title)
            self.cash_history_table.column(
                column, width=width, anchor=anchor, stretch=True
            )
        self.cash_history_table.pack(fill="both", expand=True)
        self.refresh_cash_history()

    def refresh_cash_history(self, _event: object = None) -> None:
        rows = self.database.get_cash_history(self.report_granularity.get())
        self.cash_history_table.delete(*self.cash_history_table.get_children())
        for row in rows:
            self.cash_history_table.insert(
                "",
                "end",
                values=(
                    row["period"],
                    row["ticket_count"],
                    f"${row['total']:,.2f}",
                    row["cancelled_count"],
                ),
            )
        if not rows:
            self.cash_history_table.insert(
                "", "end", values=("Sin movimientos registrados", "0", "$0.00", "0")
            )

    def export_report(self) -> None:
        granularity = self.report_granularity.get()
        history = self.database.get_cash_history(granularity)
        path = filedialog.asksaveasfilename(
            title="Exportar historial de caja",
            defaultextension=".csv",
            filetypes=(("Archivo CSV", "*.csv"),),
            initialfile=f"historial_caja_{granularity.lower()}.csv",
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as report_file:
            writer = csv.writer(report_file)
            writer.writerow(("Período", "Tickets procesados", "Total recaudado", "Tickets cancelados"))
            for row in history:
                writer.writerow(
                    (
                        row["period"],
                        row["ticket_count"],
                        f"{row['total']:.2f}",
                        row["cancelled_count"],
                    )
                )
        messagebox.showinfo("Reporte", "El historial de caja se exportó correctamente.")

    def show_permits(self) -> None:
        self.make_module_header(
            "Solicitar Permiso",
            "Registra y consulta solicitudes de permiso",
        )
        form = self.card(self.content, padx=16, pady=14)
        form.pack(fill="x", pady=(0, 14))
        entries = self.form_fields(
            form,
            (("Solicitante", "requester"), ("Fecha (AAAA-MM-DD)", "requested_date"), ("Motivo", "reason")),
        )
        permit_var = tk.StringVar(value="Permiso personal")
        self.add_form_label(form, "Tipo de permiso")
        ttk.Combobox(
            form,
            textvariable=permit_var,
            values=("Permiso personal", "Permiso médico", "Comisión"),
            state="readonly",
            style="Panel.TCombobox",
        ).pack(fill="x", padx=18, pady=(0, 10))

        def save() -> None:
            values = {key: entry.get().strip() for key, entry in entries.items()}
            if not all(values.values()):
                messagebox.showwarning("Permiso", "Completa todos los campos.")
                return
            try:
                date.fromisoformat(values["requested_date"])
            except ValueError:
                messagebox.showwarning("Permiso", "Usa una fecha válida con formato AAAA-MM-DD.")
                return
            self.database.add_permit(
                values["requester"], permit_var.get(), values["requested_date"], values["reason"]
            )
            self.show_section("Solicitar Permiso")

        ttk.Button(form, text="Guardar solicitud", command=save, style="Primary.TButton").pack(anchor="e", padx=18, pady=(0, 4))
        rows = self.database.list_permits()
        if rows:
            tk.Label(
                self.content,
                text="Solicitudes recientes: "
                + "  |  ".join(f"{row['requester']} · {row['status']}" for row in rows[:5]),
                font=("Segoe UI", 9),
                bg=PAGE,
                fg=MUTED,
                anchor="w",
            ).pack(fill="x")

    def make_dialog(self, title: str) -> tk.Toplevel:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("440x420")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        tk.Label(
            dialog,
            text=title,
            font=("Segoe UI", 15, "bold"),
            bg=WHITE,
            fg=INK,
            anchor="w",
        ).pack(fill="x", padx=18, pady=(18, 12))
        dialog.configure(bg=WHITE)
        return dialog

    @staticmethod
    def add_form_label(parent: tk.Widget, text: str) -> None:
        tk.Label(
            parent,
            text=text,
            font=("Segoe UI", 9, "bold"),
            bg=WHITE,
            fg="#536681",
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 4))

    def form_fields(
        self,
        parent: tk.Widget,
        fields: tuple[tuple[str, str], ...],
    ) -> dict[str, ttk.Entry]:
        entries: dict[str, ttk.Entry] = {}
        for label, key in fields:
            self.add_form_label(parent, label)
            entry = ttk.Entry(parent, style="Panel.TEntry")
            entry.pack(fill="x", padx=18, pady=(0, 10))
            entries[key] = entry
        return entries


def main() -> None:
    if __package__:
        from Escuela.OOP.Integradora.Frontend.Inicio import main as login_main
    else:
        from Inicio import main as login_main
    login_main()


if __name__ == "__main__":
    main()