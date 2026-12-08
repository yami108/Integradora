import re
from datetime import date
from decimal import Decimal, InvalidOperation

from models.conexion import BaseModel


class ConfiguracionModel(BaseModel):
    """Parámetros del sistema en ipr.configuracion. La validación vive aquí (regla de negocio)."""

    RECARGO_DIARIO = "RECARGO_DIARIO"
    RECARGO_INSCRIPCION = "RECARGO_INSCRIPCION"
    TOPE_PORCENTAJE = "RECARGO_TOPE_PORCENTAJE"
    DIA_LIMITE = "DIA_LIMITE_PAGO"
    COBRO_INICIO = "COBRO_INICIO"
    COBRO_FIN = "COBRO_FIN"

    @staticmethod
    def _decimal(valor: str, minimo: Decimal = Decimal("0")) -> Decimal:
        try:
            d = Decimal(str(valor).replace(",", "").strip())
        except InvalidOperation:
            raise ValueError("Capture un número válido.") from None
        if d < minimo:
            raise ValueError(f"El valor no puede ser menor a {minimo}.")
        return d

    def _validar(self, clave: str, valor: str) -> str:
        if clave in (self.RECARGO_DIARIO, self.RECARGO_INSCRIPCION):
            return f"{self._decimal(valor):.2f}"
        if clave == self.TOPE_PORCENTAJE:
            return str(self._decimal(valor).normalize())
        if clave == self.DIA_LIMITE:
            d = self._decimal(valor, Decimal("1"))
            if d != d.to_integral_value() or d > 28:
                raise ValueError("El día límite debe ser un entero entre 1 y 28.")
            return str(int(d))
        if clave in (self.COBRO_INICIO, self.COBRO_FIN):
            m = re.fullmatch(r"(\d{4})-(\d{1,2})", str(valor).strip())
            if not m or not (2020 <= int(m[1]) <= 2100 and 1 <= int(m[2]) <= 12):
                raise ValueError("Use el formato AAAA-MM (ej. 2026-09).")
            return f"{int(m[1])}-{int(m[2]):02d}"
        raise ValueError(f"Parámetro desconocido: {clave}")

    def listar(self):
        return self._fetch_all("SELECT clave, valor, descripcion FROM ipr.configuracion ORDER BY clave")

    def obtener(self, clave: str) -> str:
        fila = self._fetch_one("SELECT valor FROM ipr.configuracion WHERE clave = %s", (clave,))
        if not fila:
            raise ValueError(f"Falta el parámetro '{clave}' en ipr.configuracion (ejecute la migración).")
        return fila["valor"]

    def actualizar(self, clave: str, valor: str, id_usuario: int | None = None) -> bool:
        limpio = self._validar(clave, valor)
        if clave in (self.COBRO_INICIO, self.COBRO_FIN):
            otra = self.COBRO_FIN if clave == self.COBRO_INICIO else self.COBRO_INICIO
            fila = self._fetch_one("SELECT valor FROM ipr.configuracion WHERE clave = %s", (otra,))
            if fila:
                ini, fin = (limpio, fila["valor"]) if clave == self.COBRO_INICIO else (fila["valor"], limpio)
                if ini > fin:  # 'AAAA-MM' ordena igual que las fechas
                    raise ValueError("El inicio del ciclo no puede ser posterior al fin. "
                                     "Actualice primero el otro extremo.")
        return self._execute(
            "UPDATE ipr.configuracion SET valor = %s, fecha_modificacion = CURRENT_TIMESTAMP, "
            "id_usuario_modifica = %s WHERE clave = %s", (limpio, id_usuario, clave)) > 0

    def parametros_mora(self) -> dict:
        try:
            rec_insc = Decimal(self.obtener(self.RECARGO_INSCRIPCION))
        except ValueError:
            rec_insc = Decimal("500.00")
        return {
            "recargo_diario": Decimal(self.obtener(self.RECARGO_DIARIO)),
            "recargo_inscripcion": rec_insc,
            "tope_porcentaje": Decimal(self.obtener(self.TOPE_PORCENTAJE)),
            "dia_limite": int(self.obtener(self.DIA_LIMITE)),
        }

    def periodo_cobro(self) -> tuple[date, date]:
        """(primer mes, último mes) del ciclo de cobro, como fechas día 1."""
        def a_fecha(valor: str) -> date:
            anio, mes = valor.split("-")
            return date(int(anio), int(mes), 1)
        return a_fecha(self.obtener(self.COBRO_INICIO)), a_fecha(self.obtener(self.COBRO_FIN))