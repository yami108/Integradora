from models.conexion import BaseModel


class MateriaModel(BaseModel):
    """Catálogo de materias. Consultar y modificar: ADMINISTRADOR y SECRETARIA."""

    @staticmethod
    def _limpiar(nombre: str | None) -> str:
        nombre = " ".join((nombre or "").split()).upper()
        if len(nombre) < 3:
            raise ValueError("El nombre de la materia debe tener al menos 3 caracteres.")
        if len(nombre) > 100:
            raise ValueError("El nombre de la materia no puede exceder 100 caracteres.")
        return nombre

    def _verificar_duplicado(self, nombre: str, id_materia: int | None) -> None:
        if self._fetch_one("SELECT 1 FROM ipr.materias WHERE upper(nombre_materia) = %s "
                           "AND id_materia IS DISTINCT FROM %s", (nombre, id_materia)):
            raise ValueError("Ya existe una materia con ese nombre.")

    def crear(self, nombre: str, id_usuario: int) -> int:
        self._exigir_usuario_activo(id_usuario)
        nombre = self._limpiar(nombre)
        self._verificar_duplicado(nombre, None)
        return self._fetch_one("INSERT INTO ipr.materias (nombre_materia) VALUES (%s) RETURNING id_materia",
                               (nombre,))["id_materia"]

    def renombrar(self, id_materia: int, nombre: str, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        nombre = self._limpiar(nombre)
        self._verificar_duplicado(nombre, id_materia)
        return self._execute("UPDATE ipr.materias SET nombre_materia = %s WHERE id_materia = %s",
                             (nombre, id_materia)) > 0

    def eliminar(self, id_materia: int, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        n = self._fetch_one("SELECT count(*) AS n FROM ipr.asignaciones_clase WHERE id_materia = %s",
                            (id_materia,))["n"]
        if n:
            raise ValueError(f"La materia está asignada en {n} grupo(s). Quite esas asignaciones primero.")
        return self._execute("DELETE FROM ipr.materias WHERE id_materia = %s", (id_materia,)) > 0

    def listar(self):
        return self._fetch_all("SELECT * FROM ipr.materias ORDER BY nombre_materia")

    def listar_con_uso(self):
        return self._fetch_all(
            "SELECT m.id_materia, m.nombre_materia, count(a.id_asignacion) AS asignaciones "
            "FROM ipr.materias m LEFT JOIN ipr.asignaciones_clase a USING (id_materia) "
            "GROUP BY m.id_materia ORDER BY m.nombre_materia")