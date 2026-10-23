import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch

data = [
    ("A01 Levantar requisitos con el institut", "2026-09-27", "2026-10-02", "2026-09-27", "2026-10-02", False),
    ("A02 Priorizar requisitos (MoSCoW y valo", "2026-10-02", "2026-10-06", "2026-10-02", "2026-10-06", False),
    ("A03 Elaborar EDT y diccionario", "2026-10-05", "2026-10-09", "2026-10-06", "2026-10-09", False),
    ("H1 Corte de octubre", "2026-10-08", "2026-10-09", "2026-10-08", "2026-10-09", False),
    ("A04 Disenar modelo de base de datos", "2026-10-09", "2026-10-13", "2026-10-09", "2026-10-13", False),
    ("A05 Disenar mockups de la interfaz", "2026-10-09", "2026-10-13", "2026-10-09", "2026-10-13", False),
    ("Solicitud cambios: Docentes y Finanzas", "2026-10-12", "2026-10-15", "2026-10-12", "2026-10-15", True),
    ("A06 Crear la BD en PostgreSQL", "2026-10-13", "2026-10-17", "2026-10-14", "2026-10-18", False),
    ("A07 Modulo de login y roles", "2026-10-16", "2026-10-20", "2026-10-16", "2026-10-20", False),
    ("A08 Modulo de captura de calificaciones", "2026-10-20", "2026-11-03", None, None, False),
    ("A09 Importacion desde Excel", "2026-10-24", "2026-11-03", None, None, False),
    ("A10 Modulo de administrador", "2026-10-24", "2026-11-03", None, None, False),
    ("A11 Reportes de calificaciones", "2026-11-03", "2026-11-10", None, None, False),
    ("A12 Pruebas funcionales", "2026-11-03", "2026-11-12", None, None, False),
    ("H2 Corte de noviembre", "2026-11-12", "2026-11-13", None, None, False),
    ("A13 Correccion de errores", "2026-11-13", "2026-11-20", None, None, False),
    ("A14 Instalador y manual de usuario", "2026-11-15", "2026-11-25", None, None, False),
    ("A15 Pruebas con personal del instituto", "2026-11-25", "2026-11-28", None, None, False),
    ("A18 Ficha resumen y preguntas del quiz", "2026-11-28", "2026-12-02", None, None, False),
    ("A19 Paquete PDF y presentacion", "2026-11-28", "2026-12-05", None, None, False),
    ("A20 Ensayo cronometrado de la exposicio", "2026-12-05", "2026-12-10", None, None, False),
    ("H3 Expo de diciembre", "2026-12-11", "2026-12-12", None, None, False)
]

def parse_date(d_str):
    if d_str is None:
        return None
    return datetime.datetime.strptime(d_str, "%Y-%m-%d")

fig, ax = plt.subplots(figsize=(13, 12), facecolor='#0F172A')
ax.set_facecolor('#0F172A')

for row in data:
    task, ini_lb, fin_lb, ini_r, fin_r, es_cambio = row
    
    dt_ini_lb = parse_date(ini_lb)
    dt_fin_lb = parse_date(fin_lb)
    dur_lb = (dt_fin_lb - dt_ini_lb).days
    
    ax.barh(task, dur_lb, left=dt_ini_lb, color='#334155', edgecolor='#475569', height=0.5, align='center', linewidth=0.8)
    
    if ini_r is not None and fin_r is not None:
        dt_ini_r = parse_date(ini_r)
        dt_fin_r = parse_date(fin_r)
        dur_r = (dt_fin_r - dt_ini_r).days
        color_bar = '#FF9F0A' if es_cambio else '#A855F7'
        ax.barh(task, dur_r, left=dt_ini_r, color=color_bar, height=0.28, align='center', zorder=3)

ax.invert_yaxis()
ax.xaxis.set_major_formatter(mdates.DateFormatter('%d-%b'))
ax.xaxis.set_major_locator(mdates.DayLocator(interval=7))

for spine in ['top', 'right', 'left', 'bottom']:
    ax.spines[spine].set_visible(False)

plt.xticks(rotation=0, fontsize=10, color='#94A3B8', fontweight='bold')
plt.yticks(fontsize=9.5, color='#E2E8F0', fontweight='500')
plt.title('DIAGRAMA DE GANTT: LÍNEA BASE VS EJECUCIÓN REAL', fontsize=13, fontweight='bold', pad=20, color='#F8FAFC', loc='left')
plt.grid(axis='x', linestyle=':', alpha=0.2, color='#94A3B8')

legend_elements = [
    Patch(facecolor='#334155', edgecolor='#475569', label='Línea Base'),
    Patch(facecolor='#A855F7', label='Ejecución Real'),
    Patch(facecolor='#FF9F0A', label='Solicitud de Cambios')
]
ax.legend(handles=legend_elements, loc='upper right', facecolor='#1E293B', edgecolor='#334155', labelcolor='#F8FAFC', fontsize=9.5, framealpha=0.8)

plt.tight_layout()
plt.show()
