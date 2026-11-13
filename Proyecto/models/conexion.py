import psycopg2


class Conexion:

    def __init__(self):
        self.host = "localhost"
        self.database = "IPR_durango"
        self.user = "postgres"
        self.password = (
            "tu_contraseña"  # Reemplaza con tu contraseña de postgres
        )
        self.port = "5432"

    def conectar(self):
        try:
            conexion = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port=self.port,
            )
            return conexion
        except Exception as error:
            # Soluciona el problema de caracteres con tilde (0xf3) en la consola de Windows
            error_limpio = (
                str(error).encode("utf-8", errors="ignore").decode("utf-8")
            )
            print("Error al conectar a la base de datos:", error_limpio)
            return None