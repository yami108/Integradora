import functools

from models.conexion import ErrorBaseDatos


def manejar_errores(metodo):
    """Traduce excepciones de modelo/permisos en mensajes. Si el controlador tiene una ventana
    modal abierta (propiedad `ventana_mensajes`), el mensaje sale sobre ella."""
    @functools.wraps(metodo)
    def envoltura(self, *args, **kwargs):
        destino = getattr(self, "ventana_mensajes", None) or self.view
        try:
            return metodo(self, *args, **kwargs)
        except PermissionError as e:
            destino.mostrar_advertencia("Permiso denegado", str(e))
        except ValueError as e:
            destino.mostrar_advertencia("Dato no válido", str(e))
        except ErrorBaseDatos as e:
            destino.mostrar_error("Error de base de datos", str(e))
        except OSError as e:
            destino.mostrar_error("Archivo", f"No se pudo guardar el archivo:\n{e}")
    return envoltura


class BaseController:
    def __init__(self, view, sesion):
        self.view = view
        self.sesion = sesion


def parsear_fecha(texto: str | None, nombre: str = "La fecha"):
    """Acepta dd/mm/aaaa o aaaa-mm-dd; vacío -> None."""
    from datetime import datetime
    texto = (texto or "").strip()
    if not texto:
        return None
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    raise ValueError(f"{nombre} no es válida. Use el formato dd/mm/aaaa.")