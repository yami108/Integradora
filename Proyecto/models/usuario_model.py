import psycopg2
from model.conexion import Conexion

class UsuarioModel:

    def __init__(self):
        self.conexion_db = Conexion()

    def validar_usuario(self, username, passw):
        conexion = self.conexion_db.conectar()
        if conexion is None:
            return None

        cursor = None
        try:
            cursor = conexion.cursor()
            consulta = """
                SELECT id_usuario, username, rol, id_personal
                FROM ipr.usuarios
                WHERE username = %s AND password_hash = %s AND estatus = true
            """
            cursor.execute(consulta, (username, passw))
            usuario = cursor.fetchone()
            return usuario
        except Exception as error:
            print("Error al validar usuario en la base de datos:", error)
            return None
        finally:
            if cursor is not None:
                cursor.close()
            if conexion is not None:
                conexion.close()