<p align="center">
  <img src="docs/brand/oms-banner.svg" alt="OMS — Observations Management System" width="100%">
</p>

<p align="center">
  <a href="https://github.com/ElRed261/Proyecto_ARCA/actions/workflows/neoarca.yml"><img src="https://github.com/ElRed261/Proyecto_ARCA/actions/workflows/neoarca.yml/badge.svg?branch=neo-arca" alt="CI"/></a>
  <img src="https://img.shields.io/badge/python-3.13%2B-3776AB" alt="Python 3.13+"/>
  <img src="https://img.shields.io/badge/rust-PyO3-dea584" alt="Rust PyO3"/>
  <img src="https://img.shields.io/badge/Qt-PySide6-41cd52" alt="PySide6"/>
  <img src="https://img.shields.io/badge/SQLite-WAL-003B57" alt="SQLite WAL"/>
</p>

# OMS — Observations Management System

Sistema de gestión de observaciones meteorológicas de superficie para una red de
estaciones: captura de las ocho horas sinópticas, climatología horaria, resumen
mensual y auditoría con reporte por observador. Construido sobre el **Manual
N° 306 de la OMM (FM 12 SYNOP)**, **offline-first**: cada estación trabaja sin
red y sincroniza con la central cuando puede.

Reemplaza al sistema anterior (React + Tauri) conservando sus datos y su
comportamiento; ese sistema queda como oráculo de verificación.

---

## Capturas

Interfaz real, no maquetas: las imágenes salen de las páginas del programa
(`tools/capturar_pantallas.py`) sobre la base de datos.

<p align="center">
  <img src="docs/screenshots/synoptic.png" alt="Observación sinóptica" width="100%">
  <br/>
  <sub><b>Observación sinóptica</b> — la grilla FM 12 con sus 16 filas y el rótulo de cada grupo encima de sus campos, el observador del turno, el selector de hora y los módulos CLI a la derecha.</sub>
</p>

<p align="center">
  <img src="docs/screenshots/audit.png" alt="Auditoría de una observación" width="100%">
  <br/>
  <sub><b>Auditoría</b> — calendario del mes con el estado de cada día (con observación, con marcas, sin datos), estaciones del período y los hallazgos del día elegido.</sub>
</p>

<p align="center">
  <img src="docs/screenshots/summary.png" alt="Resumen mensual" width="100%">
  <br/>
  <sub><b>Resumen mensual</b> — historial agrupado por estación, con el período y los días analizados de cada reporte.</sub>
</p>

<p align="center">
  <img src="docs/screenshots/cli3074.png" alt="CLI 3074" width="100%">
  <br/>
  <sub><b>CLI 3074</b> — las 24 horas del día en una hoja, con las filas principales destacadas y los fenómenos marcables.</sub>
</p>

---

## Módulos

| Módulo | Qué resuelve |
|---|---|
| **Sinóptico** | Observación de las ocho horas sinópticas: 24 grupos 9Sp, cálculos psicrométricos y de presión, coherencia con las tablas de cifrado de la OMM |
| **Climatología (CLI)** | CLI 3074 (horario), 4074 (nubes y fenómenos) y 5074 (extremos, suelo, evaporación), embebidos en la misma ventana |
| **Resumen mensual** | Consolidación del mes, tabla de datos, gráficos y exportación a Excel |
| **Auditoría** | Marcado y corrección de errores por campo, marcado automático de datos obligatorios faltantes, cierre de la revisión y **reporte por observador** con tasas de error, exportable a PDF |
| **Configuración** | Rutas, mantenimiento del archivo, importación de Excel y respaldos |
| **Seguridad** | Roles (administrador, control de calidad, encargado, observador), sesiones de 8 h y administración de estaciones |

---

## Principios de diseño del dato

1. Se guarda **todo lo que el observador digita**; ningún valor calculado se almacena.
2. Cada dato tiene **un solo dueño**: el grupo sinóptico manda y lo demás deriva.
3. El día cierra a las **06Z del día siguiente** (02:00 local); después solo se corrige con justificación auditada.
4. Los documentos JSON del día son la unidad de archivo; la base SQLite es la unidad de trabajo.

---

## Estado

| | |
|---|---|
| **Funcional y en uso interno** | Los seis módulos operan sobre la base real migrada (2.554 documentos JSON del archivo histórico) |
| **En curso** | Validación del módulo de auditoría por el usuario final y empaquetado multiplataforma |
| **Pendiente** | Firma de los instaladores, piloto de 30 días en la red de estaciones y corte definitivo del sistema anterior |

---

## Hoja de ruta

Trabajo identificado y **todavía no implementado**. Se anota acá para no perderlo.

### API REST de los datos corregidos

Se quiere exponer el dato ya validado —resúmenes mensuales, observaciones por
hora, correcciones y marcas de auditoría— mediante una **API REST**, para que
otros sistemas lo consuman de forma estandarizada en lugar de leer la base
SQLite o parsear los JSON a mano.

Lo que ya está a favor: la lógica vive en `oms_core/services/`, sin dependencia
de la interfaz, y la base guarda `sha256` por documento y un historial de
versiones (`document_versions`), que sirven de `ETag` y de trazabilidad.

Línea propuesta, **de sólo lectura en su primera versión**:

- FastAPI + Pydantic sobre los servicios existentes, con OpenAPI y JSON Schema
  publicados junto a cada versión (es lo que «estandarizado» significa acá).
- Endpoints versionados `/v1`: estaciones, resúmenes por estación y período,
  documento diario, correcciones, marcas y versiones.
- Autenticación por API key reutilizando usuarios y roles de la base.
- La escritura queda fuera: hoy el escritorio es la vía con validación,
  versionado y auditoría.

Estudio completo —alcance, endpoints, decisiones abiertas y fases— en
[`docs/API_REST.md`](docs/API_REST.md).

### BUFR (FM-94) de las observaciones

Se quiere poder emitir las observaciones del programa también como **BUFR**, el
formato binario de la OMM para transmisión. Verificado que es viable: el
documento v3 ya guarda los grupos SYNOP crudos (`YYGGiw`, `IrIXHVV`, `Nddff`…)
junto con las coordenadas y la altura de cada estación, que es exactamente lo
que la plantilla necesita. La plantilla de referencia es **`3 07 080`
(`synopLand`)**, y los mensajes se validan contra el validador de ECMWF.

---

## Requisitos

- Python **3.13 o superior** (el desarrollo y el piloto corren sobre 3.14, con la
  variante *free-threaded* `3.14t`)
- Rust estable (para el crate de cálculos)
- Linux, Windows o macOS

---

## Arranque rápido (desarrollo)

El proyecto usa **dos entornos virtuales**: el intérprete *free-threaded* para el
núcleo y los cálculos, y el intérprete con GIL para la interfaz (PySide6 exige
un intérprete con GIL).

```bash
# 1. núcleo y cálculos (venv free-threaded)
python3.14t -m venv .venv
.venv/bin/python -m pip install -e .
(cd oms_calc && ../.venv/bin/python -m maturin develop)

# 2. interfaz (venv con GIL)
python3.14 -m venv .venv-gil
.venv-gil/bin/python -m pip install -e ".[ui]"
(cd oms_calc && ../.venv-gil/bin/python -m maturin build --release -o /tmp/wheels)
.venv-gil/bin/python -m pip install --force-reinstall /tmp/wheels/*.whl

# 3. ejecutar
.venv-gil/bin/python run_dev.py
```

La extensión Rust se compila **una vez por intérprete**: si se reconstruye, hay
que reinstalarla en los dos entornos.

---

## Pruebas

```bash
QT_QPA_PLATFORM=offscreen .venv-gil/bin/python -m pytest -q -m "not slow"   # ciclo diario
QT_QPA_PLATFORM=offscreen .venv-gil/bin/python -m pytest -q                 # suite completa
(cd oms_calc && cargo test)                                                # cálculos en Rust
```

**765 pruebas de Python** (763 en el ciclo rápido; las marcadas `slow` levantan
hilos reales) y **54 de Rust**. Las fórmulas se verifican contra el oráculo del
sistema anterior y contra el Excel de la estación; cada desviación está firmada
en [`docs/CONTRATO_ORACULO.md`](docs/CONTRATO_ORACULO.md).

La integración continua (`.github/workflows/neoarca.yml`) compila la extensión,
corre `cargo clippy -D warnings`, `ruff` y la suite completa con Qt sin pantalla.

---

## Estructura

```
oms_core/        núcleo: base, servicios de dominio, rutas, registro
oms_calc/        crate de Rust (PyO3): fórmulas y tablas de la OMM
oms_ui/          interfaz PySide6: pantallas, tema, iconos
docs/            documentación técnica, marca y capturas
odd/tasks/       especificaciones de cada feature trabajada
tests/           suite de pruebas
packaging/       empaquetado multiplataforma
```

---

## Documentación

| Documento | Contenido |
|---|---|
| [`docs/ARQUITECTURA_DATOS.md`](docs/ARQUITECTURA_DATOS.md) | Modelo del dato, reglas, cierre del día y rutas por sistema operativo |
| [`docs/CONTRATO_ORACULO.md`](docs/CONTRATO_ORACULO.md) | Reglas verificadas contra el sistema anterior y desviaciones firmadas |
| [`docs/CRONOLOGIA.md`](docs/CRONOLOGIA.md) | Historia completa del proyecto, fase por fase |
| [`docs/CHANGELOG.md`](docs/CHANGELOG.md) | Cambios por versión |
| [`Migración/PLAN_MIGRACION_NEoARCA.md`](Migración/PLAN_MIGRACION_NEoARCA.md) | Plan maestro (PRD) |

---

## Licencia

El código de OMS se distribuye bajo **MIT**: ver [`LICENSE`](LICENSE). Podés usarlo,
modificarlo, publicarlo y venderlo, conservando el aviso de copyright.

**El MIT cubre el software, no todo lo que hay en el repositorio:**

| Qué | Condición |
|---|---|
| Código (`oms_core/`, `oms_ui/`, `oms_calc/`, `tests/`, `tools/`) | MIT |
| Datos meteorológicos del archivo (`~/Documentos/OMS/`) | Fuera del repositorio y fuera de esta licencia: son del ONAMET |
| Manual de claves OMM N°306 (`docs/`) | Material de la OMM, con sus propios términos; no se relicencia |
| Marca y banner (`docs/brand/`) | MIT junto con el código |

**Dependencias**: PySide6 6.12 es `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0` y se usa
por la vía LGPL; bcrypt es Apache-2.0; openpyxl, python-calamine, platformdirs y keyring
son MIT. El plan de cumplimiento de la LGPL está en
[`packaging/README.md`](packaging/README.md#cumplimiento-de-la-lgpl-de-pyside6).

## Sandbox de UI/UX

La interfaz se rediseña en `sandbox_ui/`, **fuera** de `oms_ui/`: un banco de
pruebas que monta las páginas reales sobre una copia de la base, para juzgar el
diseño sin riesgo para la aplicación ni para los datos.

```bash
# espejo con las páginas reales y la capa Adwaita
.venv-gil/bin/python sandbox_ui/app.py

# comparar lenguajes: 4 = Adwaita, 3 = densa, 2 = tarjetas, 0 = app actual
OMS_SANDBOX_VERSION=3 .venv-gil/bin/python sandbox_ui/app.py

# tema oscuro, otra estación y fecha
OMS_SANDBOX_TEMA=oscuro OMS_SANDBOX_ESTACION=78482 \
OMS_SANDBOX_FECHA=2025-08-15 .venv-gil/bin/python sandbox_ui/app.py
```

- `.agents/skills/oms-linea-grafica/SKILL.md` — **la** línea gráfica del proyecto:
  paleta por módulo, escalas, medidas y procedimiento de verificación.
- `sandbox_ui/BITACORA.md` — qué se intentó, qué se aprobó y qué se descartó.
- La base se copia a `/tmp/oms_espejo.db`: nada de lo que se haga allí toca los
  datos del usuario.

