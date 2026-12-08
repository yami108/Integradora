import re
from dataclasses import dataclass, asdict
from datetime import date
from typing import Optional

from models.conexion import BaseModel

TIPOS_PERSONAL = ("DOCENTE", "ADMINISTRATIVO", "DIRECTIVO")
CAMPOS_URL = ("curriculum_url", "acta_nacimiento_url", "ine_url", "titulo_url",
              "cedula_profesional_url", "comprobante_domicilio_url")
_PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s.'-]+$")
_PATRON_CURP = re.compile(
    r"^[A-Z][AEIOUX][A-Z]{2}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])"
    r"[HM](AS|BC|BS|CC|CL|CM|CS|CH|DF|DG|GT|GR|HG|JC|MC|MN|MS|NT|NL|OC|PL|QT|QR|SP|SL|SR|TC|TS|TL|VZ|YN|ZS|NE)"
    r"[B-DF-HJ-NP-TV-Z]{3}[0-9A-Z]\d$"
)
_PATRON_RFC = re.compile(
    r"^[A-Z&Ñ]{3,4}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z0-9]{3}$"
)


def _validar_fecha_yy_mm_dd(yy: str, mm: str, dd: str) -> bool:
    try:
        date(2000 + int(yy), int(mm), int(dd))
        return True
    except ValueError:
        return False


@dataclass
class Personal:
    tipo_personal: str
    nombre: str
    primer_apellido: str
    curp: str
    rfc: str
    segundo_apellido: Optional[str] = None
    estatus: bool = True
    curriculum_url: Optional[str] = None
    acta_nacimiento_url: Optional[str] = None
    ine_url: Optional[str] = None
    titulo_url: Optional[str] = None
    cedula_profesional_url: Optional[str] = None
    comprobante_domicilio_url: Optional[str] = None
    id_personal: Optional[int] = None

    def validar(self) -> None:
        for campo in ("segundo_apellido", *CAMPOS_URL):
            setattr(self, campo, (getattr(self, campo) or "").strip() or None)
        self.nombre = " ".join(self.nombre.split()).upper()
        self.primer_apellido = " ".join(self.primer_apellido.split()).upper()
        if self.segundo_apellido:
            self.segundo_apellido = " ".join(self.segundo_apellido.split()).upper()
        self.curp = self.curp.strip().upper()
        self.rfc = self.rfc.strip().upper()
        self.tipo_personal = self.tipo_personal.strip().upper()
        if self.tipo_personal == "SECRETARIA":
            self.tipo_personal = "ADMINISTRATIVO"
        if self.tipo_personal not in TIPOS_PERSONAL:
            raise ValueError(f"Tipo de personal inválido. Opciones: {', '.join(TIPOS_PERSONAL)}")
        if not self.nombre or not self.primer_apellido:
            raise ValueError("Nombre y primer apellido son obligatorios.")
        for valor, etiqueta in ((self.nombre, "El nombre"), (self.primer_apellido, "El primer apellido"),
                                (self.segundo_apellido, "El segundo apellido")):
            if valor and not _PATRON_NOMBRE.match(valor):
                raise ValueError(f"{etiqueta} solo puede contener letras y espacios.")
        if max(len(self.nombre), len(self.primer_apellido), len(self.segundo_apellido or "")) > 150:
            raise ValueError("Los nombres y apellidos no pueden exceder 150 caracteres.")
        if not _PATRON_CURP.match(self.curp) or not _validar_fecha_yy_mm_dd(
            self.curp[4:6], self.curp[6:8], self.curp[8:10]
        ):
            raise ValueError("La CURP no tiene un formato válido (ej. ABCD900101HDGRRL01).")
        if not _PATRON_RFC.match(self.rfc) or not _validar_fecha_yy_mm_dd(
            self.rfc[-9:-7], self.rfc[-7:-5], self.rfc[-5:-3]
        ):
            raise ValueError("El RFC no tiene un formato válido (ej. ABCD900101XYZ).")
        for campo in CAMPOS_URL:
            if len(getattr(self, campo) or "") > 255:
                raise ValueError(f"La ruta del documento ({campo}) excede 255 caracteres.")


class PersonalModel(BaseModel):
    _EDITABLES = ("tipo_personal", "nombre", "primer_apellido", "segundo_apellido", "curp", "rfc", *CAMPOS_URL)

    def _verificar_duplicados(self, p: Personal) -> None:
        fila = self._fetch_one(
            "SELECT curp FROM ipr.personal WHERE (curp = %s OR rfc = %s) "
            "AND id_personal IS DISTINCT FROM %s", (p.curp, p.rfc, p.id_personal))
        if fila:
            raise ValueError(f"Ya existe personal registrado con esa {'CURP' if fila['curp'] == p.curp else 'RFC'}.")

    def _proteger_cuenta_admin(self, id_personal: int) -> None:
        cuenta = self._fetch_one("SELECT rol FROM ipr.usuarios WHERE id_personal = %s", (id_personal,))
        if cuenta and cuenta["rol"] == "ADMINISTRADOR":
            raise ValueError("No puede modificar, desactivar ni eliminar el expediente de un Administrador.")

    def crear(self, p: Personal, id_usuario: int | None = None) -> int:
        if not self._sin_usuarios():
            self._exigir_usuario_activo(id_usuario)
        p.validar()
        self._verificar_duplicados(p)
        cols = ", ".join(self._EDITABLES)
        marcas = ", ".join(f"%({c})s" for c in self._EDITABLES)
        return self._fetch_one(f"INSERT INTO ipr.personal ({cols}) VALUES ({marcas}) RETURNING id_personal",
                               asdict(p))["id_personal"]

    def actualizar(self, p: Personal, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        if p.id_personal is None:
            raise ValueError("Falta id_personal.")
        self._proteger_cuenta_admin(p.id_personal)
        p.validar()
        self._verificar_duplicados(p)
        sets = ", ".join(f"{c} = %({c})s" for c in self._EDITABLES)
        return self._execute(f"UPDATE ipr.personal SET {sets} WHERE id_personal = %(id_personal)s", asdict(p)) > 0

    def cambiar_estatus(self, id_personal: int, activo: bool, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        self._proteger_cuenta_admin(id_personal)
        if not activo:
            cuenta = self._fetch_one("SELECT id_usuario FROM ipr.usuarios WHERE id_personal = %s", (id_personal,))
            if cuenta:
                if cuenta["id_usuario"] == id_usuario:
                    raise ValueError("No puede desactivarse a sí mismo.")
                if self._es_ultimo_admin_activo(cuenta["id_usuario"]):
                    raise ValueError("Es el único ADMINISTRADOR activo: el sistema no puede quedarse sin uno.")
        return self._execute("UPDATE ipr.personal SET estatus = %s WHERE id_personal = %s",
                             (activo, id_personal)) > 0

    def eliminar(self, id_personal: int, id_usuario: int) -> bool:
        self._exigir_usuario_activo(id_usuario)
        self._proteger_cuenta_admin(id_personal)
        cuenta = self._fetch_one("SELECT username FROM ipr.usuarios WHERE id_personal = %s", (id_personal,))
        if cuenta:
            raise ValueError(
                f"No se puede eliminar porque tiene la cuenta de usuario '{cuenta['username']}' vinculada. "
                "Desactívelo en su lugar."
            )
        if self.contar_asignaciones(id_personal) > 0:
            raise ValueError("No se puede eliminar porque tiene materias asignadas. Quítelas o desactívelo.")
        try:
            return self._execute("DELETE FROM ipr.personal WHERE id_personal = %s", (id_personal,)) > 0
        except Exception:
            raise ValueError(
                "No se puede eliminar porque tiene registros asociados en el sistema. Desactívelo en su lugar."
            ) from None

    def obtener(self, id_personal: int):
        return self._fetch_one("SELECT * FROM ipr.personal WHERE id_personal = %s", (id_personal,))

    def listar(self, tipo: str | None = None, solo_activos: bool = True, texto: str = ""):
        sql = ("SELECT p.*, u.username, u.rol FROM ipr.personal p "
               "LEFT JOIN ipr.usuarios u USING (id_personal) WHERE TRUE")
        params: list = []
        if solo_activos:
            sql += " AND p.estatus = true"
        if tipo:
            if tipo == "ADMINISTRATIVO":
                sql += " AND p.tipo_personal IN ('ADMINISTRATIVO', 'SECRETARIA')"
            else:
                sql += " AND p.tipo_personal = %s"
                params.append(tipo)
        if texto:
            sql += (" AND (p.nombre || ' ' || p.primer_apellido || ' ' || COALESCE(p.segundo_apellido,'') ILIKE %s"
                    " OR p.curp ILIKE %s OR p.rfc ILIKE %s)")
            params += [f"%{texto}%"] * 3
        return self._fetch_all(sql + " ORDER BY p.primer_apellido, p.nombre", params)

    def contar_asignaciones(self, id_personal: int) -> int:
        return self._fetch_one("SELECT count(*) AS n FROM ipr.asignaciones_clase WHERE id_docente = %s",
                               (id_personal,))["n"]