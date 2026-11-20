class PermisoDenegado(PermissionError):
    pass


class Sesion:
    """Estado de la sesión activa. Se inyecta a los controladores (sin variables globales)."""

    def __init__(self):
        self._usuario: dict | None = None

    def iniciar(self, usuario: dict) -> None:
        self._usuario = usuario

    def cerrar(self) -> None:
        self._usuario = None

    @property
    def activa(self) -> bool:
        return self._usuario is not None

    @property
    def id_usuario(self) -> int:
        return self._usuario["id_usuario"]

    @property
    def rol(self) -> str:
        return self._usuario["rol"]

    @property
    def nombre_completo(self) -> str:
        return f"{self._usuario['nombre']} {self._usuario['primer_apellido']}"

    @property
    def es_admin(self) -> bool:
        return self.activa and self.rol == "ADMINISTRADOR"

    def requiere_admin(self, accion: str = "esta acción") -> None:
        if not self.es_admin:
            raise PermisoDenegado(f"Solo el ADMINISTRADOR puede realizar {accion}.")

    @property
    def username(self) -> str:
        return self._usuario["username"]

    def requiere_sesion(self) -> None:
        """Operaciones abiertas a cualquier rol, pero siempre con sesión iniciada."""
        if not self.activa:
            raise PermisoDenegado("Su sesión no es válida. Inicie sesión de nuevo.")