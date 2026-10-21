import datetime
import tkinter as tk

# Datos del proyecto
tasks = [
    ("A01 Levantar requisitos", "2026-10-19", "2026-10-25", "2026-10-19", "2026-10-25", False),
    ("A02 Priorizar requisitos", "2026-10-26", "2026-10-30", "2026-10-26", "2026-10-30", False),
    ("A03 Modelo E-R y UUIDs", "2026-10-28", "2026-11-03", "2026-10-28", "2026-11-03", False),
    ("A04 Clases UML / UI Mockups", "2026-11-02", "2026-11-07", "2026-11-02", "2026-11-07", False),
    ("H1 Corte 1: Línea Base", "2026-11-07", "2026-11-08", "2026-11-07", "2026-11-08", False),
    ("A05 Documentación A03-A", "2026-11-09", "2026-11-13", "2026-11-09", "2026-11-13", False),
    ("A06 Login y Roles", "2026-11-09", "2026-11-16", "2026-11-09", "2026-11-16", False),
    ("A07 UI Registro Alumnos", "2026-11-14", "2026-11-20", "2026-11-14", "2026-11-20", False),
    ("A08 CRUD Alumnos", "2026-11-16", "2026-11-22", "2026-11-16", "2026-11-22", False),
    ("A09 Video A03-B", "2026-11-18", "2026-11-23", "2026-11-18", "2026-11-23", False),
    ("H2 Corte 2: Presentación A03-B", "2026-11-23", "2026-11-24", "2026-11-23", "2026-11-24", False),
    ("A10 Cobros y Recargos", "2026-11-25", "2026-11-30", "2026-11-25", "2026-11-30", False),
    ("A11 (Cambio) BD Docentes", "2026-11-27", "2026-12-02", "2026-11-27", "2026-12-06", True),
    ("A12 (Cambio) UI Docentes", "2026-12-01", "2026-12-05", "2026-12-03", "2026-12-07", True),
    ("A13 Pruebas Integración QA", "2026-12-04", "2026-12-08", "2026-12-06", "2026-12-08", False),
    ("H3 Corte 3: Módulo Financiero", "2026-12-08", "2026-12-09", "2026-12-08", "2026-12-09", False),
    ("A14 Sincronizador Nube", "2026-12-10", "2026-12-14", "2026-12-10", "2026-12-14", False),
    ("A15 Pruebas Colisión UUIDs", "2026-12-12", "2026-12-16", "2026-12-12", "2026-12-16", False),
    ("A16 Simulación Gantt", "2026-12-14", "2026-12-17", "2026-12-14", "2026-12-17", False),
    ("A17 Pruebas UAT Cliente", "2026-12-16", "2026-12-19", "2026-12-16", "2026-12-19", False),
    ("A18 Reportes Financieros", "2026-12-17", "2026-12-20", "2026-12-17", "2026-12-20", False),
    ("A19 Empaquetado final (.exe)", "2026-12-19", "2026-12-21", "2026-12-19", "2026-12-21", False),
    ("H4 Corte 4: Expo Final", "2026-12-21", "2026-12-22", "2026-12-21", "2026-12-22", False)
]

def parse_date(d_str):
    return datetime.datetime.strptime(d_str, "%Y-%m-%d")

start_base = parse_date("2026-10-15")

root = tk.Tk()
root.title("Gantt: Línea Base vs Real (Instituto de Radiología)")

canvas = tk.Canvas(root, width=900, height=750, bg="white")
canvas.pack(fill=tk.BOTH, expand=True)

canvas.create_text(450, 20, text="Diagrama de Gantt: Línea Base vs Avanze Real", font=("Arial", 14, "bold"))

# Leyenda
canvas.create_rectangle(600, 35, 630, 45, fill="#D3D3D3", outline="")
canvas.create_text(670, 40, text="Línea Base", font=("Arial", 9))
canvas.create_rectangle(720, 35, 750, 45, fill="#1F77B4", outline="")
canvas.create_text(780, 40, text="Ejecución Real", font=("Arial", 9))
canvas.create_rectangle(820, 35, 850, 45, fill="#FF7F0E", outline="")
canvas.create_text(870, 40, text="Cambio", font=("Arial", 9))

y_start = 60
bar_height = 10

for name, lb_s, lb_e, r_s, r_e, is_change in tasks:
    lb_s_dt = parse_date(lb_s)
    lb_e_dt = parse_date(lb_e)
    r_s_dt = parse_date(r_s)
    r_e_dt = parse_date(r_e)
    
    x_lb_start = 220 + (lb_s_dt - start_base).days * 10
    x_lb_end = 220 + (lb_e_dt - start_base).days * 10
    
    x_r_start = 220 + (r_s_dt - start_base).days * 10
    x_r_end = 220 + (r_e_dt - start_base).days * 10
    
    # Nombre de la tarea
    canvas.create_text(210, y_start + 12, text=name, anchor="e", font=("Arial", 8))
    
    # Barra Línea Base (Gris)
    canvas.create_rectangle(x_lb_start, y_start, x_lb_end, y_start + bar_height, fill="#D3D3D3", outline="")
    
    # Barra Real (Azul o Naranja si es cambio)
    color_real = "#FF7F0E" if is_change else "#1F77B4"
    canvas.create_rectangle(x_r_start, y_start + 12, x_r_end, y_start + 12 + bar_height, fill=color_real, outline="")
    
    y_start += 28

root.mainloop()