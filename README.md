# Sistema de Gestión Escolar y Control de Caja — IPR Durango

Aplicación de escritorio hecha en Python (con Tkinter) y PostgreSQL para llevar el control escolar, académico, de personal y de caja del Instituto Politécnico Regional (IPR Durango). El proyecto está organizado bajo el patrón Modelo - Vista - Controlador (MVC).

## Qué incluye el sistema

- **Control de usuarios y horarios:** Manejo de roles para Administrador y personal Administrativo, además de validación de horario laboral (7:00 a 15:00 hrs.) con opción para solicitar acceso fuera de turno.
- **Gestión escolar y académica:** Registro y consulta de alumnos, grupos, materias, asignaciones de clases y personal, con validaciones en los formularios (CURP, RFC, fechas y campos obligatorios).
- **Caja y reportes en PDF:** Cobro de colegiaturas y trámites, cálculo de recargos, cancelaciones con motivo registrado y generación de cortes de caja en PDF listos para imprimir.
- **Base de datos en PostgreSQL:** Esquema relacional (`ipr`) con llaves foráneas, restricciones de integridad y folios automáticos.

## Estructura del repositorio

- `portafolio/`: Documentación, diagramas UML y entregables del proyecto.
- `proyecto/`: Código fuente de la aplicación:
  - `assets/`: Logotipos e ícono institucional.
  - `controllers/`: Controladores que conectan las vistas con los modelos y manejan la sesión.
  - `database/`: Scripts SQL para crear la base de datos y los registros iniciales.
  - `models/`: Conexión a PostgreSQL y consultas a las tablas.
  - `utils/`: Funciones auxiliares y generación de recibos/reportes en PDF.
  - `views/`: Pantallas del sistema en Tkinter.
  - `crear_admin_inicial.py`: Script para dar de alta el primer usuario administrador.
  - `main.py`: Archivo principal para arrancar el programa.
  - `requirements.txt`: Librerías necesarias para ejecutar el proyecto.
  - `terminos.txt`: Términos y condiciones de uso.

## Opción 1: Instalación rápida en Windows (Recomendada)

Si solo quieres usar el programa sin instalar Python ni librerías:

1. Descarga el archivo instalador `.exe` disponible en este repositorio (o en la sección de **Releases**).
2. Haz doble clic sobre el instalador para abrir el asistente.
3. Lee y acepta los términos y condiciones de uso.
4. Elige la carpeta de destino donde quieres que se instale el programa y donde se guardarán tus archivos y reportes en PDF.
5. Finaliza la instalación y abre **IPR Durango** desde el acceso directo o la carpeta elegida.

## Opción 2: Ejecutar desde el código fuente

Si vas a modificar el código o correrlo en un entorno de desarrollo (requiere Python 3.11+ y PostgreSQL 14+):

1. Clona este repositorio y entra a la carpeta del código (`cd proyecto`).
2. Crea y activa un entorno virtual:
   `python -m venv venv`
   `venv\Scripts\activate`
3. Instala las librerías necesarias:
   `pip install -r requirements.txt`
4. Configura la base de datos en PostgreSQL:
   - Crea una base de datos llamada `ipr_durango`.
   - Ejecuta los scripts que están dentro de `proyecto/database/` para generar las tablas.
   - Revisa que los datos de conexión (host, puerto, usuario y contraseña) coincidan en `proyecto/models/conexion.py`.
   - Si es la primera vez que lo instalas, crea el usuario administrador corriendo `python crear_admin_inicial.py`.
5. Inicia la aplicación con:
   `python main.py`

## Generar el ejecutable (.exe)

Si necesitas volver a empaquetar el sistema en un solo `.exe` para Windows, ejecuta desde la carpeta `proyecto/`:

`pyinstaller --noconsole --onefile --name "IPR_Durango" --icon="assets/logo-ipr.ico" --add-data "assets;assets" --add-data "terminos.txt;." main.py`

El archivo final quedará guardado dentro de `proyecto/dist/IPR_Durango.exe`.
