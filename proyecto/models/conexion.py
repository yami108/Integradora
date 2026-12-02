"""Acceso centralizado a PostgreSQL (psycopg2) para IPR_durango."""
import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import SimpleConnectionPool


class ErrorBaseDatos(Exception):
    """Error de base de datos ya envuelto para que los controladores no dependan de psycopg2."""


class Conexion:
    """Singleton con pool de conexiones. Los modelos nunca abren conexiones por su cuenta."""

    _instancia = None

    def __init__(self):
        # El nombre de la BD fue creado con comillas: "IPR_durango" (sensible a mayúsculas).
        self._pool = SimpleConnectionPool(
            1, 5,
            dbname=os.getenv("IPR_DB_NAME", "IPR_durango"),
            user=os.getenv("IPR_DB_USER", "postgres"),
            password=os.getenv("IPR_DB_PASSWORD", "Yami123"),
            host=os.getenv("IPR_DB_HOST", "localhost"),
            port=os.getenv("IPR_DB_PORT", "5432"),
        )

    @classmethod
    def instancia(cls) -> "Conexion":
        if cls._instancia is None:
            cls._instancia = cls()
        return cls._instancia

    @contextmanager
    def transaccion(self):
        """Entrega un cursor (filas como dict). Commit al salir, rollback ante error."""
        conn = self._pool.getconn()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                yield cur
            conn.commit()
        except psycopg2.Error as exc:
            conn.rollback()
            raise ErrorBaseDatos(exc.pgerror or str(exc)) from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            self._pool.putconn(conn)

    def cerrar(self):
        self._pool.closeall()
        Conexion._instancia = None


class BaseModel:
    """Utilidades comunes para todos los modelos."""

    ESQUEMA = "ipr"

    def __init__(self, db: Conexion | None = None):
        self._db = db or Conexion.instancia()

    def _fetch_all(self, sql, params=None):
        with self._db.transaccion() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def _fetch_one(self, sql, params=None):
        with self._db.transaccion() as cur:
            cur.execute(sql, params)
            return cur.fetchone()

    def _execute(self, sql, params=None) -> int:
        with self._db.transaccion() as cur:
            cur.execute(sql, params)
            return cur.rowcount

    # ---------- permisos (defensa en profundidad: se validan contra la BD) ----------
    def _sin_usuarios(self) -> bool:
        """True solo antes de crear la primera cuenta (arranque del sistema)."""
        return self._fetch_one("SELECT count(*) AS n FROM ipr.usuarios")["n"] == 0

    def _es_admin_activo(self, id_usuario) -> bool:
        if id_usuario is None:
            return False
        return self._fetch_one("SELECT 1 FROM ipr.usuarios WHERE id_usuario = %s "
                               "AND rol = 'ADMINISTRADOR' AND estatus = true", (id_usuario,)) is not None

    def _exigir_admin(self, id_usuario, accion: str) -> None:
        if not self._es_admin_activo(id_usuario):
            raise PermissionError(f"Solo un ADMINISTRADOR puede {accion}.")

    def _es_ultimo_admin_activo(self, id_usuario: int) -> bool:
        """True si la cuenta es un ADMINISTRADOR operativo y no existe otro (evita quedarse sin admin)."""
        base = ("FROM ipr.usuarios u JOIN ipr.personal p USING (id_personal) "
                "WHERE u.rol = 'ADMINISTRADOR' AND u.estatus = true AND p.estatus = true")
        if not self._fetch_one(f"SELECT 1 {base} AND u.id_usuario = %s", (id_usuario,)):
            return False
        return self._fetch_one(f"SELECT count(*) AS n {base} AND u.id_usuario <> %s", (id_usuario,))["n"] == 0

    def _exigir_usuario_activo(self, id_usuario) -> None:
        """Operaciones permitidas a cualquier rol, pero siempre con cuenta y persona activas."""
        ok = id_usuario is not None and self._fetch_one(
            "SELECT 1 FROM ipr.usuarios u JOIN ipr.personal p USING (id_personal) "
            "WHERE u.id_usuario = %s AND u.estatus = true AND p.estatus = true", (id_usuario,))
        if not ok:
            raise PermissionError("Su sesión no es válida o su cuenta está inactiva.")