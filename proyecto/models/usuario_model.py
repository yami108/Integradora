import hashlib
import hmac
import re
import secrets

from models.conexion import BaseModel

ROLES = ("ADMINISTRADOR", "ADMINISTRATIVO")
_PATRON_USERNAME = re.compile(r"^[A-Za-z0-9._-]{4,50}$")
_TIENE_LETRA = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]")
_TIENE_NUMERO = re.compile(r"\d")


class Seguridad:
    """Hashea y verifica contraseñas usando PBKDF2-SHA256 nativo de Python."""

    _PREFIJO = "pbkdf2_sha256"
    _ITERACIONES = 260_000

    @classmethod
    def hashear(cls, password: str) -> str:
        salt = secrets.token_hex(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), cls._ITERACIONES)
        return f"{cls._PREFIJO}${cls._ITERACIONES}${salt}${dk.hex()}"

    @classmethod
    def verificar(cls, password: str, almacenado: str) -> bool:
        if not almacenado:
            return False
        if not almacenado.startswith(f"{cls._PREFIJO}$"):
            return hmac.compare_digest(password, almacenado)
        try:
            _, iter_str, salt, hash_hex = almacenado.split("$", 3)
            dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iter_str))
            return hmac.compare_digest(dk.hex(), hash_hex)
        except (ValueError, TypeError):
            return False


class UsuarioModel(BaseModel):

    @staticmethod
    def _validar_password(password: str) -> None:
        if len(password) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres.")
        if not _TIENE_LETRA.search(password) or not _TIENE_NUMERO.search(password):
            raise ValueError("La contraseña debe incluir al menos una letra y un número.")

    def es_admin(self, id_usuario: int | None) -> bool:
        return self._es_admin_activo(id_usuario)

    # ---------- alta ----------
    def personal_disponible(self):
        """Personal activo que aún no tiene cuenta."""
        return self._fetch_all(
            "SELECT p.id_personal, p.nombre, p.primer_apellido, p.segundo_apellido, p.tipo_personal, p.curp "
            "FROM ipr.personal p LEFT JOIN ipr.usuarios u USING (id_personal) "
            "WHERE p.estatus = true AND u.id_usuario IS NULL ORDER BY p.primer_apellido, p.nombre")

    def crear(self, id_personal: int, username: str, password: str, rol: str,
              id_usuario_admin: int | None = None) -> int:
        rol = rol.upper()
        if self._sin_usuarios():
            rol = "ADMINISTRADOR"
        else:
            self._exigir_admin(id_usuario_admin, "crear cuentas de usuario")
        if rol not in ROLES:
            raise ValueError(f"Rol inválido. Opciones: {', '.join(ROLES)}")
        username = username.strip()
        if not _PATRON_USERNAME.match(username):
            raise ValueError("El usuario debe tener 4-50 caracteres: letras, números, punto, guion o guion bajo.")
        self._validar_password(password)
        persona = self._fetch_one("SELECT estatus FROM ipr.personal WHERE id_personal = %s", (id_personal,))
        if not persona or not persona["estatus"]:
            raise ValueError("El personal no existe o está inactivo.")
        if self._fetch_one("SELECT 1 FROM ipr.usuarios WHERE id_personal = %s", (id_personal,)):
            raise ValueError("Esa persona ya tiene una cuenta de usuario.")
        if self._fetch_one("SELECT 1 FROM ipr.usuarios WHERE lower(username) = lower(%s)", (username,)):
            raise ValueError("Ese nombre de usuario ya está en uso.")
        return self._fetch_one(
            "INSERT INTO ipr.usuarios (id_personal, username, password_hash, rol) "
            "VALUES (%s, %s, %s, %s) RETURNING id_usuario",
            (id_personal, username, Seguridad.hashear(password), rol))["id_usuario"]

    # ---------- autenticación ----------
    def autenticar(self, username: str, password: str):
        fila = self._fetch_one(
            "SELECT u.id_usuario, u.id_personal, u.username, u.password_hash, u.rol, "
            "       u.estatus AS u_estatus, p.estatus AS p_estatus, p.nombre, p.primer_apellido "
            "FROM ipr.usuarios u JOIN ipr.personal p USING (id_personal) "
            "WHERE lower(u.username) = lower(%s)", (username.strip(),))
        if not fila:
            raise ValueError(f"El usuario '{username.strip()}' no existe.")
        if not fila.pop("u_estatus") or not fila.pop("p_estatus"):
            raise ValueError("Esta cuenta o el personal asociado se encuentra inactivo.")
        if not Seguridad.verificar(password, fila.pop("password_hash")):
            return None
        return fila

    # ---------- administración de cuentas (solo ADMINISTRADOR) ----------
    def listar(self):
        return self._fetch_all(
            "SELECT u.id_usuario, u.id_personal, u.username, u.rol, u.estatus, p.tipo_personal, "
            "       p.primer_apellido || ' ' || COALESCE(p.segundo_apellido || ' ', '') || p.nombre AS persona "
            "FROM ipr.usuarios u JOIN ipr.personal p USING (id_personal) ORDER BY u.username")

    def cambiar_rol(self, id_usuario: int, rol: str, id_usuario_admin: int) -> bool:
        self._exigir_admin(id_usuario_admin, "cambiar el rol de una cuenta")
        rol = rol.upper()
        if rol not in ROLES:
            raise ValueError(f"Rol inválido. Opciones: {', '.join(ROLES)}")
        if rol != "ADMINISTRADOR" and self._es_ultimo_admin_activo(id_usuario):
            raise ValueError("Es el único ADMINISTRADOR activo: el sistema no puede quedarse sin uno.")
        return self._execute("UPDATE ipr.usuarios SET rol = %s WHERE id_usuario = %s", (rol, id_usuario)) > 0

    def restablecer_password(self, id_usuario: int, actual: str, nueva: str, id_usuario_admin: int) -> bool:
        self._exigir_admin(id_usuario_admin, "restablecer contraseñas")
        fila = self._fetch_one("SELECT password_hash FROM ipr.usuarios WHERE id_usuario = %s", (id_usuario,))
        if not fila:
            raise ValueError("La cuenta seleccionada no existe.")
        if not Seguridad.verificar(actual, fila["password_hash"]):
            raise ValueError("La contraseña actual es incorrecta.")
        if actual == nueva:
            raise ValueError("La nueva contraseña debe ser diferente a la actual.")
        self._validar_password(nueva)
        return self._execute("UPDATE ipr.usuarios SET password_hash = %s WHERE id_usuario = %s",
                             (Seguridad.hashear(nueva), id_usuario)) > 0

    def cambiar_estatus(self, id_usuario: int, activo: bool, id_usuario_admin: int) -> bool:
        self._exigir_admin(id_usuario_admin, "activar o desactivar cuentas")
        if not activo:
            if id_usuario == id_usuario_admin:
                raise ValueError("No puede desactivar su propia cuenta.")
            if self._es_ultimo_admin_activo(id_usuario):
                raise ValueError("Es el único ADMINISTRADOR activo: el sistema no puede quedarse sin uno.")
        return self._execute("UPDATE ipr.usuarios SET estatus = %s WHERE id_usuario = %s",
                             (activo, id_usuario)) > 0