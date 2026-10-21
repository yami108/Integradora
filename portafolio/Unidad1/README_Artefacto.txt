# Artefacto Computacional - Bloque B: Simulación y Control de Cronograma con Gantt

**Proyecto:** Sistema de Gestión Escolar e Integral  
**Cliente:** Instituto de Profesionales en Radiología de Durango S.C.  
**Materia:** Proyecto Integrador I (Unidad II - Actividad 03-B)  
**Equipo:** Equipo 2 (Bloque B)  
**Integrantes:** Yami (PM), Gribtel (DBA), Hassan (Backend), Jade (Frontend), Ana (Analista), Andrés (QA).

---

## 📌 Descripción del Artefacto

Este artefacto computacional desarrollado en **Python 3** resuelve la necesidad técnica de gestionar el tiempo planeado del proyecto. Permite:
1. Leer las 20 actividades del proyecto organizadas en 4 Sprints y 4 Hitos mensuales.
2. Calcular cuantitativamente la duración planeada de la **Línea Base** congelada vs. la **Ejecución Real**.
3. Visualizar gráficamente mediante un **Diagrama de Gantt Superpuesto** el comportamiento del proyecto.
4. Simular un **escenario de cambio de alcance en el Sprint 2** (incorporación del Módulo de Docentes y Carga Académica) y evaluar el impacto de la desviación (+4 días) resuelta mediante absorción por holgura.

---

## 🚀 Requisitos Previos e Instalación

### Opción A: Entorno Local (VS Code / Terminal)

1. Tener instalado **Python 3.8+**.
2. Instalar las dependencias requeridas ejecutando el siguiente comando en la terminal:

```bash
pip install pandas matplotlib