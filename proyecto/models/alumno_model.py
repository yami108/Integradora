import re
from datetime import date, timedelta

from models.conexion import BaseModel

ESTATUS = ("ACTIVO", "BAJA", "EGRESADO")
GENEROS = ("MASCULINO", "FEMENINO", "OTRO")
_PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s.'-]+$")
_PATRON_MATRICULA = re.compile(r"^[A-Z0-9/-]+$")


class AlumnoModel(BaseModel):
    _COLS = ("id_grupo", "matricula", "nombre", "primer_apellido", "segundo_apellido", "genero",
             "curp", "fecha_nacimiento", "pais_nacimiento", "entidad_nacimiento",
             "pais_procedencia", "necesidad_educativa_especial", "presenta_antecedente_academico", "fecha_inscripcion")
    _DEFAULTS = {"pais_nacimiento": "MÉXICO", "pais_procedencia": "MÉXICO",
                 "necesidad_educativa_especial": False, "presenta_antecedente_academico": True}
    _MAYUS = ("matricula", "nombre", "primer_apellido", "segundo_apellido", "genero",
              "curp", "pais_nacimiento", "entidad_nacimiento", "pais_procedencia")
    _LIMITES = {"matricula": 30, "nombre": 150, "primer_apellido": 150, "segundo_apellido": 150,
                "pais_nacimiento": 100, "entidad_nacimiento": 100, "pais_procedencia": 100}

    # ---------- validación ----------
    def _normalizar(self, datos: dict, alta: bool = False) -> dict:
        d = {c: datos.get(c) for c in self._COLS}
        for c, v in d.items():
            if isinstance(v, str):
                d[c] = " ".join(v.split()) or None
        for c, valor in self._DEFAULTS.items():
            if d[c] is None:
                d[c] = valor
        for c in self._MAYUS:
            if d[c]:
                d[c] = d[c].upper()
        if not d["id_grupo"]:
            raise ValueError("Seleccione el grupo del alumno.")
        if not d["matricula"] or not d["nombre"] or not d["primer_apellido"]:
            raise ValueError("Matrícula, nombre y primer apellido son obligatorios.")
        if not _PATRON_MATRICULA.match(d["matricula"]):
            raise ValueError("La matrícula solo puede contener letras, números, diagonal (/) y guion (-).")
        for campo_nom, etiqueta in (("nombre", "El nombre"), ("primer_apellido", "El primer apellido"),
                                    ("segundo_apellido", "El segundo apellido")):
            if d[campo_nom] and not _PATRON_NOMBRE.match(d[campo_nom]):
                raise ValueError(f"{etiqueta} solo puede contener letras y espacios.")
        for c, maximo in self._LIMITES.items():
            if d[c] and len(d[c]) > maximo:
                raise ValueError(f"'{c}' no puede exceder {maximo} caracteres.")
        if d["genero"] and d["genero"] not in GENEROS:
            raise ValueError(f"Género inválido: {', '.join(GENEROS)}.")
        if d["curp"]:
            d["curp"] = d["curp"].upper()
            if len(d["curp"]) != 18 or not d["curp"].isalnum():
                raise ValueError("La CURP debe tener exactamente 18 caracteres alfanuméricos.")
        nac = d["fecha_nacimiento"]
        if nac is not None:
            if not isinstance(nac, date):
                raise ValueError("Fecha de nacimiento inválida.")
            if nac > date.today() or nac.year < 1900:
                raise ValueError("La fecha de nacimiento no es posible (futura o anterior a 1900).")
        ins = d["fecha_inscripcion"]
        if ins is None:
            if not alta:
                raise ValueError("La fecha de inscripción es obligatoria.")
            ins = d["fecha_inscripcion"] = date.today()
        if not isinstance(ins, date):
            raise ValueError("Fecha de inscripción inválida.")
        if ins < date(2000, 1, 1) or ins > date.today() + timedelta(days=366):
            raise ValueError("La fecha de inscripción no es posible (anterior a 2000 o a más de un año en el futuro).")
        if nac is not None and ins < nac:
            raise ValueError("La fecha de inscripción no puede ser anterior al nacimiento.")
        return d

    def _verificar_relaciones(self, d: dict, id_alumno: int | None) -> None:
        if not self._fetch_one("SELECT 1 FROM ipr.grupos WHERE id_grupo = %s", (d["id_grupo"],)):
            raise ValueError("El grupo seleccionado no existe.")
        if self._fetch_one("SELECT 1 FROM ipr.alumnos WHERE matricula = %s AND id_alumno IS DISTINCT FROM %s",
                           (d["matricula"], id_alumno)):
            raise ValueError("Ya existe un alumno con esa matrícula.")
        if d["curp"] and self._fetch_one(
                "SELECT 1 FROM ipr.alumnos WHERE curp = %s AND id_alumno IS DISTINCT FROM %s",
                (d["curp"], id_alumno)):
            raise ValueError("Ya existe un alumno registrado con esa CURP.")

    # ---------- operaciones ----------
    def crear(self, datos: dict, id_usuario: int) -> int:
        self._exigir_usuario_activo(id_usuario)
        d = self._normalizar(datos, alta=True)
        self._verificar_relaciones(d, None)
        cols = ", ".join(self._COLS)
        marcas = ", ".join(f"%({c})s" for c in self._COLS)
        return self._fetch_one(f"INSERT INTO ipr.alumnos ({cols}) VALUES ({marcas}) RETURNING id_alumno", d)["id_alumno"]

    def actualizar(self, id_alumno: int, datos: dict, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        d = self._normalizar(datos)
        self._verificar_relaciones(d, id_alumno)
        sets = ", ".join(f"{c} = %({c})s" for c in self._COLS)
        return self._execute(f"UPDATE ipr.alumnos SET {sets} WHERE id_alumno = %(id_alumno)s",
                             {**d, "id_alumno": id_alumno}) > 0

    def cambiar_estatus(self, id_alumno: int, estatus: str, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        if estatus not in ESTATUS:
            raise ValueError(f"Estatus inválido: {', '.join(ESTATUS)}.")
        return self._execute("UPDATE ipr.alumnos SET estatus = %s WHERE id_alumno = %s", (estatus, id_alumno)) > 0

    # ---------- consultas ----------
    def obtener(self, id_alumno: int):
        return self._fetch_one("SELECT * FROM ipr.alumnos WHERE id_alumno = %s", (id_alumno,))

    def listar(self, id_grupo: int | None = None, estatus: str | None = None, texto: str = ""):
        sql = ("SELECT a.*, g.grado_grupo, g.turno, g.ciclo_escolar, g.clave_carrera FROM ipr.alumnos a "
               "JOIN ipr.grupos g USING (id_grupo) WHERE TRUE")
        params: list = []
        if id_grupo:
            sql += " AND a.id_grupo = %s"
            params.append(id_grupo)
        if estatus:
            sql += " AND a.estatus = %s"
            params.append(estatus)
        if texto:
            sql += (" AND (a.matricula ILIKE %s OR a.curp ILIKE %s OR "
                    "a.nombre || ' ' || a.primer_apellido || ' ' || COALESCE(a.segundo_apellido,'') ILIKE %s)")
            params += [f"%{texto}%"] * 3
        return self._fetch_all(sql + " ORDER BY a.primer_apellido, a.nombre", params)