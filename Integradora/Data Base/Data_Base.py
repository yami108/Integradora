import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path


PASSWORD_ITERATIONS = 310_000
PASSWORD_SALT_BYTES = 16
PASSWORD_HASH_BYTES = 32


class ProfileDatabase:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or Path(__file__).with_name("perfiles.db")
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    birth_date TEXT NOT NULL DEFAULT '',
                    password_salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            profile_columns = {
                row[1] for row in connection.execute("PRAGMA table_info(profiles)")
            }
            if "birth_date" not in profile_columns:
                connection.execute(
                    "ALTER TABLE profiles ADD COLUMN birth_date TEXT NOT NULL DEFAULT ''"
                )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS students (
                    enrollment TEXT PRIMARY KEY COLLATE NOCASE,
                    full_name TEXT NOT NULL,
                    program TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'ACTIVO',
                    academic_record TEXT NOT NULL DEFAULT 'Pendiente',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS personnel (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    personnel_type TEXT NOT NULL,
                    curp_rfc TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    record_summary TEXT NOT NULL DEFAULT 'Expediente pendiente',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    folio TEXT NOT NULL,
                    enrollment TEXT NOT NULL,
                    concept TEXT NOT NULL,
                    period TEXT NOT NULL,
                    base_amount REAL NOT NULL,
                    late_fee REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'PROCESADO',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS permits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requester TEXT NOT NULL,
                    permit_type TEXT NOT NULL,
                    requested_date TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDIENTE',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    @staticmethod
    def _hash_password(password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
        )

    def create_profile(
        self, name: str, email: str, birth_date: str, password: str
    ) -> bool:
        salt = secrets.token_bytes(PASSWORD_SALT_BYTES)
        password_hash = self._hash_password(password, salt)
        with sqlite3.connect(self.path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO profiles (
                    name, email, birth_date, password_salt, password_hash
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(email) DO NOTHING
                """,
                (
                    name.strip(),
                    email.strip().casefold(),
                    birth_date,
                    salt,
                    password_hash,
                ),
            )
            return cursor.rowcount == 1

    def authenticate(self, email: str, password: str) -> str | None:
        with sqlite3.connect(self.path) as connection:
            profile = connection.execute(
                """
                SELECT name, password_salt, password_hash
                FROM profiles
                WHERE email = ?
                """,
                (email.strip().casefold(),),
            ).fetchone()

        if profile is None:
            return None

        name, salt, stored_hash = profile
        candidate_hash = self._hash_password(password, salt)
        if hmac.compare_digest(candidate_hash, stored_hash):
            return name
        return None

    def add_student(
        self,
        enrollment: str,
        full_name: str,
        program: str,
        academic_record: str,
    ) -> None:
        normalized_enrollment = enrollment.strip()
        if not normalized_enrollment.isascii() or not normalized_enrollment.isdigit():
            raise ValueError("La matrícula solo puede contener números.")
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """
                INSERT INTO students (enrollment, full_name, program, academic_record)
                VALUES (?, ?, ?, ?)
                """,
                (normalized_enrollment, full_name.strip(), program.strip(), academic_record.strip()),
            )

    def get_student(self, enrollment: str) -> dict[str, str] | None:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
                "SELECT * FROM students WHERE enrollment = ?",
                (enrollment.strip().upper(),),
            ).fetchone()
        return dict(row) if row is not None else None

    def list_students(self) -> list[dict[str, str]]:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT * FROM students ORDER BY full_name COLLATE NOCASE"
            ).fetchall()
        return [dict(row) for row in rows]

    def search_students(self, query: str = "") -> list[dict[str, str]]:
        search_term = query.strip()
        pattern = f"%{search_term}%"
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT * FROM students
                WHERE ? = '' OR enrollment LIKE ? OR full_name LIKE ?
                ORDER BY full_name COLLATE NOCASE
                """,
                (search_term, pattern, pattern),
            ).fetchall()
        return [dict(row) for row in rows]

    def set_student_status(self, enrollment: str, status: str) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "UPDATE students SET status = ? WHERE enrollment = ?",
                (status, enrollment.strip().upper()),
            )

    def add_personnel(
        self,
        full_name: str,
        personnel_type: str,
        curp_rfc: str,
        record_summary: str = "Expediente pendiente",
    ) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """
                INSERT INTO personnel (full_name, personnel_type, curp_rfc, record_summary)
                VALUES (?, ?, ?, ?)
                """,
                (full_name.strip(), personnel_type.strip(), curp_rfc.strip().upper(), record_summary.strip()),
            )

    def list_personnel(self) -> list[dict[str, str]]:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT * FROM personnel ORDER BY full_name COLLATE NOCASE"
            ).fetchall()
        return [dict(row) for row in rows]

    def record_ticket(
        self,
        enrollment: str,
        items: list[tuple[str, str, float, float]],
    ) -> str:
        folio = f"FOL-{datetime.now():%Y%m%d}-{secrets.token_hex(2).upper()}"
        with sqlite3.connect(self.path) as connection:
            student = connection.execute(
                "SELECT 1 FROM students WHERE enrollment = ? AND status = 'ACTIVO'",
                (enrollment.strip().upper(),),
            ).fetchone()
            if student is None:
                raise ValueError("El alumno no existe o está inactivo.")
            connection.executemany(
                """
                INSERT INTO payments (folio, enrollment, concept, period, base_amount, late_fee)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (folio, enrollment.strip().upper(), concept, period, base_amount, late_fee)
                    for concept, period, base_amount, late_fee in items
                ],
            )
        return folio

    def has_processed_payment(
        self, enrollment: str, concept: str, period: str
    ) -> bool:
        with sqlite3.connect(self.path) as connection:
            exists = connection.execute(
                """
                SELECT 1 FROM payments
                WHERE enrollment = ? AND concept = ? AND period = ?
                    AND status = 'PROCESADO'
                LIMIT 1
                """,
                (enrollment.strip(), concept, period),
            ).fetchone()
        return exists is not None

    def get_cash_history(self, granularity: str) -> list[dict[str, str | float | int]]:
        period_expressions = {
            "Diario": "date(created_at, 'localtime')",
            "Semanal": "strftime('%Y-W%W', created_at, 'localtime')",
            "Mensual": "strftime('%Y-%m', created_at, 'localtime')",
        }
        try:
            period_expression = period_expressions[granularity]
        except KeyError as error:
            raise ValueError("El período debe ser diario, semanal o mensual.") from error

        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                f"""
                SELECT
                    {period_expression} AS period,
                    COUNT(DISTINCT CASE WHEN status = 'PROCESADO' THEN folio END)
                        AS ticket_count,
                    COALESCE(SUM(CASE WHEN status = 'PROCESADO'
                        THEN base_amount + late_fee ELSE 0 END), 0) AS total,
                    COUNT(DISTINCT CASE WHEN status = 'CANCELADO' THEN folio END)
                        AS cancelled_count
                FROM payments
                GROUP BY period
                ORDER BY period DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_report_summary(self) -> dict[str, float | int]:
        with sqlite3.connect(self.path) as connection:
            row = connection.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN status = 'PROCESADO'
                        AND date(created_at, 'localtime') = date('now', 'localtime')
                        THEN base_amount + late_fee ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN status = 'PROCESADO'
                        AND concept LIKE '%Mensualidad%'
                        THEN base_amount + late_fee ELSE 0 END), 0),
                    COUNT(CASE WHEN status = 'CANCELADO' THEN 1 END)
                FROM payments
                """
            ).fetchone()
        return {
            "today_total": float(row[0]),
            "tuition_total": float(row[1]),
            "cancelled_count": int(row[2]),
        }

    def add_permit(
        self,
        requester: str,
        permit_type: str,
        requested_date: str,
        reason: str,
    ) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """
                INSERT INTO permits (requester, permit_type, requested_date, reason)
                VALUES (?, ?, ?, ?)
                """,
                (requester.strip(), permit_type.strip(), requested_date, reason.strip()),
            )

    def list_permits(self) -> list[dict[str, str]]:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT * FROM permits ORDER BY id DESC"
            ).fetchall()
        return [dict(row) for row in rows]