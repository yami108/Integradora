from datetime import date

from models.conexion import BaseModel

MODALIDADES = ("SEMESTRAL", "CUATRIMESTRAL")
TURNOS = ("MATUTINO", "VESPERTINO", "SABATINO")

_DESC_CUATRIMESTRE = {
    "1": "CUATRIMESTRE 1 (ENE - ABR)",
    "2": "CUATRIMESTRE 2 (MAY - AGO)",
    "3": "CUATRIMESTRE 3 (SEP - DIC)",
}
_DESC_SEMESTRE = {
    "1": "SEMESTRE 1 (ENE - JUN)",
    "2": "SEMESTRE 2 (AGO - DIC)",
}


def formatear_ciclo(ciclo: str | None, modalidad: str | None = None) -> str:
    """Convierte códigos como '2026-2' en '2026-2 · CUATRIMESTRE 2 (MAY - AGO)'."""
    raw = (ciclo or "").strip().upper()
    if not raw:
        return "SIN CICLO"
    if "-" in raw:
        anio, periodo = raw.split("-", 1)
        mod = (modalidad or "").upper()
        if mod == "SEMESTRAL" and periodo in _DESC_SEMESTRE:
            return f"{raw} · {_DESC_SEMESTRE[periodo]}"
        if periodo in _DESC_CUATRIMESTRE:
            return f"{raw} · {_DESC_CUATRIMESTRE[periodo]}"
    return raw


class GrupoModel(BaseModel):
    _COLS = ("clave_institucion", "clave_carrera", "cct", "nivel_educativo", "numero_acuerdo_rvoe",
             "fecha_acuerdo_rvoe", "modalidad_educativa", "grado_grupo", "turno",
             "anio_escolar", "ciclo_escolar")
    _LIMITES = {"clave_institucion": 50, "clave_carrera": 50, "cct": 20, "nivel_educativo": 50,
                "numero_acuerdo_rvoe": 100, "grado_grupo": 20, "anio_escolar": 20, "ciclo_escolar": 30}

    def _normalizar(self, datos: dict) -> dict:
        d = {c: datos.get(c) for c in self._COLS}
        for c, v in d.items():
            if isinstance(v, str):
                d[c] = v.strip().upper() or None
        if d["modalidad_educativa"] not in MODALIDADES:
            raise ValueError(f"Modalidad inválida: {', '.join(MODALIDADES)}.")
        if d["turno"] not in TURNOS:
            raise ValueError(f"Turno inválido: {', '.join(TURNOS)}.")
        if not d["grado_grupo"]:
            raise ValueError("El grado/grupo es obligatorio (ej. 1A, 3B).")
        for c, maximo in self._LIMITES.items():
            if d[c] and len(d[c]) > maximo:
                raise ValueError(f"'{c}' no puede exceder {maximo} caracteres.")
        if d["fecha_acuerdo_rvoe"] is not None and not isinstance(d["fecha_acuerdo_rvoe"], date):
            raise ValueError("Fecha de acuerdo RVOE inválida.")
        return d

    def _verificar_duplicado(self, d: dict, id_grupo: int | None) -> None:
        if self._fetch_one(
                "SELECT 1 FROM ipr.grupos WHERE grado_grupo = %s AND turno = %s "
                "AND ciclo_escolar IS NOT DISTINCT FROM %s AND clave_carrera IS NOT DISTINCT FROM %s "
                "AND id_grupo IS DISTINCT FROM %s",
                (d["grado_grupo"], d["turno"], d["ciclo_escolar"], d["clave_carrera"], id_grupo)):
            raise ValueError("Ya existe un grupo con el mismo grado, turno, carrera y ciclo escolar.")

    def crear(self, datos: dict, id_usuario: int) -> int:
        self._exigir_usuario_activo(id_usuario)
        d = self._normalizar(datos)
        self._verificar_duplicado(d, None)
        cols = ", ".join(self._COLS)
        marcas = ", ".join(f"%({c})s" for c in self._COLS)
        return self._fetch_one(f"INSERT INTO ipr.grupos ({cols}) VALUES ({marcas}) RETURNING id_grupo", d)["id_grupo"]

    def actualizar(self, id_grupo: int, datos: dict, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        d = self._normalizar(datos)
        self._verificar_duplicado(d, id_grupo)
        sets = ", ".join(f"{c} = %({c})s" for c in self._COLS)
        return self._execute(f"UPDATE ipr.grupos SET {sets} WHERE id_grupo = %(id_grupo)s",
                             {**d, "id_grupo": id_grupo}) > 0

    def eliminar(self, id_grupo: int, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        alu = self._fetch_one("SELECT count(*) AS n FROM ipr.alumnos WHERE id_grupo = %s", (id_grupo,))["n"]
        if alu:
            raise ValueError(f"No se puede eliminar el grupo porque tiene {alu} alumno(s) asignado(s).")
        asig = self._fetch_one("SELECT count(*) AS n FROM ipr.asignaciones_clase WHERE id_grupo = %s", (id_grupo,))["n"]
        if asig:
            raise ValueError(f"No se puede eliminar el grupo porque tiene {asig} materia(s) asignada(s).")
        return self._execute("DELETE FROM ipr.grupos WHERE id_grupo = %s", (id_grupo,)) > 0

    def obtener(self, id_grupo: int):
        return self._fetch_one("SELECT * FROM ipr.grupos WHERE id_grupo = %s", (id_grupo,))

    def listar(self):
        return self._fetch_all("SELECT * FROM ipr.grupos ORDER BY ciclo_escolar DESC NULLS LAST, grado_grupo")

    def listar_con_conteo(self):
        return self._fetch_all(
            "SELECT g.*, count(a.id_alumno) FILTER (WHERE a.estatus = 'ACTIVO') AS alumnos_activos "
            "FROM ipr.grupos g LEFT JOIN ipr.alumnos a USING (id_grupo) "
            "GROUP BY g.id_grupo ORDER BY g.ciclo_escolar DESC NULLS LAST, g.grado_grupo, g.turno")