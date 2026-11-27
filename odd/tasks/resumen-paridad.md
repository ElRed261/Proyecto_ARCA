# Resumen mensual · paridad del cálculo

Feature: llevar el Resumen mensual a paridad exacta con el oráculo de `OLD` en los
cuatro puntos que la herramienta de paridad marca como pendientes.

Herramienta: `tools/parity_summary.py` (compara 10/2025 de 78482, 78485 y 78486
contra `../OLD/Resumen_Mensual_Synop/resumen_*_102025.json`, día por día y columna
por columna).

## Specs

**S1.** Presión media, máxima y mínima: se promedian **los valores de la planilla,
tal como están, con un decimal**. Desviaciones de ±0,1 contra el oráculo son
desviaciones aceptadas del oráculo, no defectos nuestros.
Origen: decisión del dueño, textual: «Promedio de los 1 decimal de la planilla».

**S2.** Viento con velocidad pero sin dirección: se **replican las condiciones del
cálculo de OLD**, no se elige un criterio nuevo.
Origen: decisión del dueño, textual: «Depende, pero replica las condiciones de los
calculos en OLD».
Condición de OLD (`monthly_summary/calculations.rs`):
- se recorren las 8 horas sinópticas; se descartan `N/A` y `CALMA`;
- el primer rumbo cardinal que aparece **3 veces o más** es la dirección del día;
- si ninguno llega a 3, la dirección es `VRB`;
- sin velocidades válidas → `CALMA`; sin ninguna dirección → `N/A`.

**S3.** Un día sin documento en disco **no produce valores**: la fila queda vacía.
Hoy se observa lo contrario y viola una regla dura del dueño:
- 2025-10-30 (78486): el corpus no tiene ese día (20 archivos, faltan 28 y 30) y
  el Resumen devolvió `Mayor temperatura máxima = 32.0`; el oráculo devuelve `None`.
- 2025-10-28 (78486): mismo caso en `Nuvocidad noche` (6.7) y `Media de nuvocidad`
  (6.5) frente a 5.0 y 5.7 del oráculo.
Origen: regla del dueño ya registrada: «vacío se queda vacío, nunca se inventa».

**S4.** Las desviaciones firmadas se declaran en `DECLARED` de
`tools/parity_summary.py` con su causa, para que la herramienta salga `EXIT=0`
sólo por las razones aceptadas.

## Tasks

| ID | Spec | Qué se hace | Riesgo |
|----|------|-------------|--------|
| T1 | S3 | Reproducir en test el día inexistente que devuelve valor; corregir el origen (no sobrescribir la fila del día ausente). | item 1 |
| T2 | S2 | Portar la condición de OLD a la dirección del viento; test con los casos `N/A 7,6` y `VRB`. | item 3 |
| T3 | S1, S4 | Declarar la desviación de presión con su motivo; verificar que la paridad baja a sólo desviaciones declaradas. | ninguno |

## Log

**L1** (dueño, textual): «Ok, pasemos a trabajar con el desarrollo de Resumen
mensual por favor.»

**L2** (dueño, eligiendo el frente): «Paridad del cálculo contra OLD».

**L3** (dueño, sobre presión): «Promedio de los 1 decimal de la planilla».

**L4** (dueño, sobre viento): «Depende, pero replica las condiciones de los
calculos en OLD».

**L5** (medición, `tools/parity_summary.py`, EXIT=1): divergencias observadas en
10/2025 — media NMM 1012.2 vs 1012.3 (2025-10-11), media estación 1011.1 vs 1011.0
(2025-10-13), nubosidad 6.7 vs 5.0 (2025-10-28), Tmax 32.0 vs None (2025-10-30),
viento `N/A 7,6` vs `N 7,6` (2025-10-27), dirección `VRB` vs `N` (2025-10-19).
