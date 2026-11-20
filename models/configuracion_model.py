from decimal import Decimal, InvalidOperation

from models.conexion import Basemodel


class Configuracionmodel(Basemodel):
    """Parámetros del sistema en ipr.configuracion. La validación vive aquí (regla de negocio)."""

    RECARGO_DIARIO = "RECARGO_DIARIO"
    TOPE_PORCENTAJE = "RECARGO_TOPE_PORCENTAJE"
    DIA_LIMITE = "DIA_LIMITE_PAGO"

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
        if clave == self.RECARGO_DIARIO:
            return f"{self._decimal(valor):.2f}"
        if clave == self.TOPE_PORCENTAJE:
            return str(self._decimal(valor).normalize())
        if clave == self.DIA_LIMITE:
            d = self._decimal(valor, Decimal("1"))
            if d != d.to_integral_value() or d > 28:
                raise ValueError("El día límite debe ser un entero entre 1 y 28.")
            return str(int(d))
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
        return self._execute(
            "UPDATE ipr.configuracion SET valor = %s, fecha_modificacion = CURRENT_TIMESTAMP, "
            "id_usuario_modifica = %s WHERE clave = %s", (limpio, id_usuario, clave)) > 0

    def parametros_mora(self) -> dict:
        return {
            "recargo_diario": Decimal(self.obtener(self.RECARGO_DIARIO)),
            "tope_porcentaje": Decimal(self.obtener(self.TOPE_PORCENTAJE)),
            "dia_limite": int(self.obtener(self.DIA_LIMITE)),
        }