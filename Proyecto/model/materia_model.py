import psycopg2
from controllers.conexion import Conexion


class MateriaModel:

    def __init__(self):
        self.conexion_db = Conexion()

    def obtener_materias(self):
        conexion = self.conexion_db.conectar()

        if conexion is None:
            return []

        cursor = None

        try:
            cursor = conexion.cursor()

            consulta = """
                SELECT id_materia, nombre_materia
                FROM ipr.materias
                ORDER BY nombre_materia ASC
            """

            cursor.execute(consulta)
            materias = cursor.fetchall()

            return materias

        except Exception as error:
            print("Error al consultar materias:", error)
            return []

        finally:
            if cursor is not None:
                cursor.close()
            if conexion is not None:
                conexion.close()

    def registrar_materia(self, nombre_materia):
        conexion = self.conexion_db.conectar()

        if conexion is None:
            return "error"

        cursor = None

        try:
            cursor = conexion.cursor()

            consulta = """
                INSERT INTO ipr.materias (nombre_materia)
                VALUES (%s)
            """

            cursor.execute(consulta, (nombre_materia,))
            conexion.commit()

            return "ok"

        except psycopg2.IntegrityError:
            return "duplicado"

        except Exception as error:
            print("Error al registrar materia:", error)
            return "error"

        finally:
            if cursor is not None:
                cursor.close()
            if conexion is not None:
                conexion.close()