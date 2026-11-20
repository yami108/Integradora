from models.conexion import Basemodel


class Asignacionmodel(Basemodel):
    """Asignación de materia + docente a un grupo. Consultar y modificar: ADMINISTRADOR y SECRETARIA."""

    _SELECT = (
        "SELECT a.id_asignacion, a.id_grupo, a.id_materia, a.id_docente, m.nombre_materia, "
        "       g.grado_grupo, g.turno, g.modalidad_educativa, g.ciclo_escolar, "
        "       p.primer_apellido || ' ' || COALESCE(p.segundo_apellido || ' ', '') || p.nombre AS docente, "
        "       p.estatus AS docente_activo "
        "FROM ipr.asignaciones_clase a "
        "JOIN ipr.materias m ON m.id_materia = a.id_materia "
        "JOIN ipr.grupos g ON g.id_grupo = a.id_grupo "
        "JOIN ipr.personal p ON p.id_personal = a.id_docente WHERE TRUE")

    # ---------- consultas ----------
    def listar(self, id_grupo: int | None = None, id_docente: int | None = None):
        sql, params = self._SELECT, []
        if id_grupo:
            sql += " AND a.id_grupo = %s"
            params.append(id_grupo)
        if id_docente:
            sql += " AND a.id_docente = %s"
            params.append(id_docente)
        return self._fetch_all(sql + " ORDER BY g.grado_grupo, g.turno, m.nombre_materia", params)

    def docentes(self, solo_activos: bool = True):
        sql = ("SELECT id_personal, nombre, primer_apellido, segundo_apellido, estatus "
               "FROM ipr.personal WHERE tipo_personal = 'DOCENTE'")
        if solo_activos:
            sql += " AND estatus = true"
        return self._fetch_all(sql + " ORDER BY primer_apellido, nombre")

    # ---------- validaciones ----------
    def _validar_docente(self, id_docente: int) -> None:
        d = self._fetch_one("SELECT tipo_personal, estatus FROM ipr.personal WHERE id_personal = %s", (id_docente,))
        if not d or d["tipo_personal"] != "DOCENTE" or not d["estatus"]:
            raise ValueError("El personal seleccionado no es un docente activo.")

    # ---------- escritura (solo ADMINISTRADOR) ----------
    def asignar(self, id_grupo: int, id_materia: int, id_docente: int, id_usuario: int) -> int:
        self._exigir_usuario_activo(id_usuario)
        if not self._fetch_one("SELECT 1 FROM ipr.grupos WHERE id_grupo = %s", (id_grupo,)):
            raise ValueError("El grupo seleccionado no existe.")
        if not self._fetch_one("SELECT 1 FROM ipr.materias WHERE id_materia = %s", (id_materia,)):
            raise ValueError("La materia seleccionada no existe.")
        self._validar_docente(id_docente)
        previa = self._fetch_one(
            "SELECT p.primer_apellido || ' ' || p.nombre AS docente FROM ipr.asignaciones_clase a "
            "JOIN ipr.personal p ON p.id_personal = a.id_docente "
            "WHERE a.id_grupo = %s AND a.id_materia = %s", (id_grupo, id_materia))
        if previa:
            raise ValueError(f"Esa materia ya está asignada a este grupo (docente: {previa['docente']}). "
                             "Use 'Cambiar docente'.")
        return self._fetch_one(
            "INSERT INTO ipr.asignaciones_clase (id_grupo, id_materia, id_docente) "
            "VALUES (%s, %s, %s) RETURNING id_asignacion", (id_grupo, id_materia, id_docente))["id_asignacion"]

    def cambiar_docente(self, id_asignacion: int, id_docente: int, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        self._validar_docente(id_docente)
        return self._execute("UPDATE ipr.asignaciones_clase SET id_docente = %s WHERE id_asignacion = %s",
                             (id_docente, id_asignacion)) > 0

    def eliminar(self, id_asignacion: int, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        return self._execute("DELETE FROM ipr.asignaciones_clase WHERE id_asignacion = %s", (id_asignacion,)) > 0