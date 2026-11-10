import sqlite3
import importlib.util
from datetime import date
from pathlib import Path
from collections.abc import Callable

try:
    import tkinter as tk
    from tkinter import ttk
except ModuleNotFoundError as error:
    if error.name != "tkinter":
        raise
    raise SystemExit(
        "Tkinter no está disponible en este Python. En Parrot/Debian instala "
        "python3-tk o selecciona en VS Code el intérprete donde funciona."
    ) from error

database_path = Path(__file__).resolve().parents[1] / "Data Base" / "Data_Base.py"
database_spec = importlib.util.spec_from_file_location("profile_database", database_path)
if database_spec is None or database_spec.loader is None:
    raise ImportError(f"No se pudo cargar la base de datos: {database_path}")
database_module = importlib.util.module_from_spec(database_spec)
database_spec.loader.exec_module(database_module)
ProfileDatabase = database_module.ProfileDatabase
BLUE = "#243E96"
WHITE = "#FFFFFF"
TEXT = "#202B3F"
MUTED = "#64748B"
FIELD = "#EEF2F7"
PAGE = "#F6F8FB"
BORDER = "#DCE4EF"


def draw_rounded_rectangle(
    canvas: tk.Canvas,
    x: int,
    y: int,
    width: int,
    height: int,
    radius: int,
    color: str,
) -> None:
    right = x + width
    bottom = y + height
    canvas.create_rectangle(
        x + radius, y, right - radius, bottom, fill=color, outline=""
    )
    canvas.create_rectangle(
        x, y + radius, right, bottom - radius, fill=color, outline=""
    )
    canvas.create_oval(x, y, x + radius * 2, y + radius * 2, fill=color, outline="")
    canvas.create_oval(
        right - radius * 2, y, right, y + radius * 2, fill=color, outline=""
    )
    canvas.create_oval(
        x, bottom - radius * 2, x + radius * 2, bottom, fill=color, outline=""
    )
    canvas.create_oval(
        right - radius * 2,
        bottom - radius * 2,
        right,
        bottom,
        fill=color,
        outline="",
    )


class LoginApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Control escolar | Acceso")
        self.root.geometry("520x700")
        self.root.resizable(False, False)
        self.root.configure(bg=PAGE)
        self.database = ProfileDatabase()

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Login.TEntry",
            padding=(8, 6),

            fieldbackground=WHITE,
            foreground=TEXT,
            bordercolor=BORDER,
            darkcolor=BORDER,
            lightcolor=BORDER,
            borderwidth=1,
            relief="solid",
        )

        self.card = tk.Canvas(
            root,
            width=430,
            height=620,
            bg=PAGE,
            highlightthickness=0,
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        draw_rounded_rectangle(self.card, 0, 0, 430, 620, 8, WHITE)

        self.mode = "login"
        self.controls: list[tk.Widget] = []
        self.entries: dict[str, ttk.Entry] = {}
        self.show_password = tk.BooleanVar(value=False)
        self.dashboard_frame: tk.Frame | None = None
        self.render_form()

    def add_rounded_button(
        self,
        text: str,
        x: int,
        y: int,
        width: int,
        command: Callable[[], None],
        active: bool,
        height: int = 44,
    ) -> None:
        background = BLUE if active else "#EEF2F7"
        foreground = WHITE if active else BLUE
        button = tk.Canvas(
            self.card,
            width=width,
            height=height,
            bg=WHITE,
            highlightthickness=0,
            cursor="hand2",
        )
        draw_rounded_rectangle(button, 0, 0, width, height, 8, background)
        button.create_text(
            width // 2,
            height // 2,
            text=text,
            fill=foreground,
            font=("Segoe UI", 10, "bold"),
        )
        button.bind("<Button-1>", lambda _event: command())
        button.place(x=x, y=y)
        self.controls.append(button)

    def add_label(self, text: str, x: int, y: int, anchor: str = "nw") -> int:
        return self.card.create_text(
            x,
            y,
            text=text,
            anchor=anchor,
            fill=TEXT,
            font=("Segoe UI", 10, "bold"),
        )

    def add_entry(self, key: str, label: str, y: int, show: str = "") -> None:
        self.add_label(label, 34, y)
        draw_rounded_rectangle(self.card, 30, y + 23, 370, 44, 11, FIELD)
        entry = ttk.Entry(
            self.card,
            style="Login.TEntry",
            font=("Segoe UI", 11),
            show=show,
        )
        entry.place(x=42, y=y + 28, width=346, height=34)
        self.entries[key] = entry
        self.controls.append(entry)

    def render_form(self) -> None:
        for control in self.controls:
            control.destroy()
        self.controls.clear()
        self.entries.clear()
        self.card.delete("all")
        draw_rounded_rectangle(self.card, 0, 0, 430, 620, 8, WHITE)

        self.card.create_text(
            215,
            20,
            text="IPR DURANGO  |  CONTROL ESCOLAR",
            fill=BLUE,
            font=("Segoe UI", 8, "bold"),
        )

        is_login = self.mode == "login"
        self.card.create_text(
            215,
            43,
            text="Bienvenido" if is_login else "Crear cuenta",
            fill=TEXT,
            font=("Segoe UI", 25, "bold"),
        )
        self.card.create_text(
            215,
            79,
            text="Inicia sesión para continuar"
            if is_login
            else "Regístrate para acceder al sistema",
            fill=MUTED,
            font=("Segoe UI", 10),
        )

        self.add_rounded_button(
            "Iniciar sesión", 26, 105, 184, lambda: self.change_mode("login"), is_login
        )
        self.add_rounded_button(
            "Crear cuenta", 220, 105, 184, lambda: self.change_mode("signup"), not is_login
        )

        if is_login:
            self.add_entry("email", "Correo electrónico", 174)
            self.add_entry("password", "Contraseña", 267, show="•")
            show_check = tk.Checkbutton(
                self.card,
                text="Mostrar contraseña",
                variable=self.show_password,
                command=self.toggle_password,
                font=("Segoe UI", 9),
                bg=WHITE,
                fg=MUTED,
                activebackground=WHITE,
                selectcolor=WHITE,
                cursor="hand2",
            )
            show_check.place(x=31, y=340)
            self.controls.append(show_check)
            message_y = 388
            button_y = 433
        else:
            self.add_entry("name", "Nombre completo", 140)
            self.add_entry("birth_date", "Fecha de nacimiento (AAAA-MM-DD)", 207)
            self.add_entry("email", "Correo electrónico", 274)
            self.add_entry("password", "Contraseña", 341, show="•")
            self.card.create_text(
                215,
                411,
                text="Mínimo 6 caracteres, una mayúscula y un carácter especial.",
                fill=MUTED,
                font=("Segoe UI", 8),
            )
            self.add_entry("confirm", "Confirmar contraseña", 430, show="•")
            message_y = 500
            button_y = 541

        self.message_item = self.card.create_text(
            32,
            message_y,
            text="",
            anchor="nw",
            width=366,
            fill="#C62828",
            font=("Segoe UI", 9),
        )
        self.add_rounded_button(
            "Iniciar sesión" if is_login else "Crear cuenta",
            30,
            button_y,
            370,
            self.submit,
            active=True,
            height=48,
        )
        self.card.create_text(
            215,
            570 if is_login else 604,
            text="Tus perfiles se guardan localmente en SQLite",
            fill="#8493A1",
            font=("Segoe UI", 8),
        )

        if is_login:
            self.entries["email"].focus_set()
        else:
            self.entries["name"].focus_set()

    def change_mode(self, mode: str) -> None:
        if self.mode != mode:
            self.mode = mode
            self.show_password.set(False)
            self.render_form()

    def toggle_password(self) -> None:
        self.entries["password"].configure(
            show="" if self.show_password.get() else "•"
        )

    @staticmethod
    def valid_email(email: str) -> bool:
        return "@" in email and "." in email.rsplit("@", 1)[-1]

    def set_message(self, message: str, color: str = "#C62828") -> None:
        self.card.itemconfigure(self.message_item, text=message, fill=color)

    def show_home(self, profile_name: str) -> None:
        self.card.place_forget()
        self.root.geometry("1180x820")
        self.root.minsize(980, 700)
        if __package__:
            from Escuela.OOP.Integradora.Frontend.Dashboard import SchoolDashboard
        else:
            from Dashboard import SchoolDashboard

        dashboard = SchoolDashboard(self.root, profile_name, self.logout)
        self.dashboard_frame = dashboard.dashboard_frame

    def show_section(self, section: str) -> None:
        for child in self.content.winfo_children():
            child.destroy()

        for name, button in self.section_buttons.items():
            button.configure(
                bg="#E8EFF5" if name == section else WHITE,
                fg=BLUE if name == section else TEXT,
                font=("Segoe UI", 10, "bold" if name == section else "normal"),
            )

        if section == "Inicio":
            tk.Label(
                self.content,
                text=f"¡Hola, {self.profile_name}!",
                font=("Segoe UI", 26, "bold"),
                bg="#F3F6F9",
                fg=TEXT,
                anchor="w",
                justify="left",
                wraplength=680,
            ).pack(anchor="w", pady=(14, 8))
            tk.Label(
                self.content,
                text="Has iniciado sesión correctamente. Selecciona una opción "
                "del menú para continuar.",
                font=("Segoe UI", 11),
                bg="#F3F6F9",
                fg=MUTED,
                anchor="w",
                justify="left",
                wraplength=680,
            ).pack(anchor="w", pady=(0, 28))
            tk.Label(
                self.content,
                text="Bienvenido al sistema de control escolar",
                font=("Segoe UI", 17, "bold"),
                bg=WHITE,
                fg=BLUE,
                padx=24,
                pady=26,
                anchor="w",
            ).pack(fill="x", pady=8)
            return

        tk.Label(
            self.content,
            text=section,
            font=("Segoe UI", 25, "bold"),
            bg="#F3F6F9",
            fg=TEXT,
            anchor="w",
        ).pack(anchor="w", pady=(14, 8))
        tk.Label(
            self.content,
            text=f"Sección de {section.lower()}.",
            font=("Segoe UI", 11),
            bg="#F3F6F9",
            fg=MUTED,
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            self.content,
            text="Esta opción ya está disponible en el menú. "
            "Las funciones de esta sección se pueden agregar después.",
            font=("Segoe UI", 10),
            bg=WHITE,
            fg=TEXT,
            justify="left",
            wraplength=650,
            padx=24,
            pady=24,
        ).pack(fill="x", anchor="w", pady=26)

    def logout(self) -> None:
        if self.dashboard_frame is not None:
            self.dashboard_frame.destroy()
            self.dashboard_frame = None
        self.root.geometry("520x700")
        self.root.minsize(520, 700)
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        self.mode = "login"
        self.show_password.set(False)
        self.render_form()

    def submit(self) -> None:
        email = self.entries["email"].get().strip()
        password = self.entries["password"].get()

        if self.mode == "signup":
            name = self.entries["name"].get().strip()
            birth_date = self.entries["birth_date"].get().strip()
            confirmation = self.entries["confirm"].get()
            if not name:
                self.set_message("Escribe tu nombre completo.")
                return
            if not birth_date or not email or not password or not confirmation:
                self.set_message("Completa todos los campos.")
                return
            try:
                parsed_birth_date = date.fromisoformat(birth_date)
            except ValueError:
                self.set_message("La fecha debe tener el formato AAAA-MM-DD.")
                return
            if parsed_birth_date.isoformat() != birth_date:
                self.set_message("La fecha debe tener el formato AAAA-MM-DD.")
                return
            if parsed_birth_date > date.today():
                self.set_message("La fecha de nacimiento no puede ser futura.")
                return
            if not self.valid_email(email):
                self.set_message("Escribe un correo electrónico válido.")
                return
            if password != confirmation:
                self.set_message("Las contraseñas no coinciden.")
                return
            has_uppercase = any(character.isupper() for character in password)
            has_special = any(
                not character.isalnum() and not character.isspace()
                for character in password
            )
            if len(password) < 6 or not has_uppercase or not has_special:
                self.set_message(
                    "La contraseña requiere mínimo 6 caracteres, una mayúscula "
                    "y un carácter especial."
                )
                return
            try:
                created = self.database.create_profile(
                    name, email, birth_date, password
                )
            except sqlite3.Error:
                self.set_message("No se pudo guardar el perfil en la base de datos.")
                return
            if not created:
                self.set_message("Ya existe una cuenta con ese correo.")
                return
            self.mode = "login"
            self.show_password.set(False)
            self.render_form()
            self.entries["email"].insert(0, email)
            self.set_message(
                "Cuenta creada. Inicia sesión para continuar.", color="#00875A"
            )
            return

        if not email or not password:
            self.set_message("Escribe tu correo y contraseña.")
            return
        if not self.valid_email(email):
            self.set_message("Escribe un correo electrónico válido.")
            return
        try:
            profile_name = self.database.authenticate(email, password)
        except sqlite3.Error:
            self.set_message("No se pudo consultar la base de datos.")
            return
        if profile_name is None:
            self.set_message(
                "Correo o contraseña incorrectos. Si aún no tienes cuenta, "
                "selecciona «Crear cuenta»."
            )
            return
        self.show_home(profile_name)


def main() -> None:
    window = tk.Tk()
    app = LoginApp(window)
    window.bind("<Return>", lambda _event: app.submit())
    window.mainloop()


if __name__ == "__main__":
    main()