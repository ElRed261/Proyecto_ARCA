# CHANGELOG — Neo Arca (rama `neo-arca`)

Formato libre por fases; el detalle completo con commits está en
`docs/CRONOLOGIA.md`.

## [0.x-migración] — en desarrollo (no release)

### Grupo 1 · red de seguridad del backend (sin cambiar comportamiento)
- **Errores con raíz común**: `oms_core/errors.py` (`OmsError`); los ocho
  errores de dominio heredan de ahí conservando nombre, mensaje y su `except`
  actual (los que eran `ValueError` lo siguen siendo).
- **Escritura atómica** (`oms_core/services/atomic_io.py`): temporal + fsync +
  `os.replace`; usada en `excel_transform`, `export`, `auth` (el archivo de
  credenciales nace 0600), borrador y export de correcciones.
- **Guardia de conexión**: `ensure_row_factory` da un mensaje claro si a los
  repositorios les llega una conexión pelada (antes: `TypeError` lejano).
- **Ruff en verde** (0 hallazgos con las reglas del CI): se sacó una función
  muerta rota (`_combo_compacto` usaba `QComboBox` sin importarlo), se fusionó
  el `resizeEvent` duplicado de `MainWindow` (el segundo sombreaba al que
  reubicaba las franjas del riel) y se movieron imports mal ubicados.
- **Herramientas**: pytest-cov + pytest-xdist en `dev` y en el CI; la suite
  pasa de 3:01 a ~52 s con `-n auto`.
- **Cobertura medida**: 83 % de `oms_core`; el peor es `excel_transform.py`
  (28 %, 349 sentencias sin cubrir).

### Grupo `YYGGiw` completado solo
- El grupo se guardaba **vacío en el 93,8 %** de las horas del corpus y cada
  hora vacía generaba una marca automática en Auditoría (`meteo_2_1` era el
  campo más marcado: 12 de 71 marcas).
- Ahora se compone al guardar y se muestra en la grilla: **YY** (día) + **GG**
  (hora del turno) + **iw** (dígito configurable por estación, `synop/iw/<id>`
  en `app_config`, por defecto `1`). Nunca pisa un valor escrito.
- `synoptic.yyggiw_derivado`, `iw_de_estacion`, `definir_iw_de_estacion`.
- **Relleno del histórico** (`tools/rellenar_yyggiw.py`): 32.489 horas
  completadas en 5.090 días; las 19.287 que ya tenían valor quedaron intactas
  (verificado contra el respaldo: 0 pisadas). No hace falta cambiar el esquema:
  cada grupo del SYNOP ya vive en su propia clave dentro de `grupos`.
- En la grilla se ofrece como **placeholder** cuando la hora está vacía (mismo
  patrón que la sugerencia de `7wwW1W2`): el campo sigue vacío hasta que se
  guarda, y ahí el servicio lo completa. Un valor ya guardado manda.

### Auditoría: días que sólo estaban en disco
- `load_observation_with_audit` leía **sólo** `summary_logs`, mientras el
  calendario contaba disco **y** base: 3.846 días se listaban y abrían vacíos
  («Observacion no encontrada»). Ahora usa `document.load_day_document`, el
  mismo camino con respaldo de disco que ya usaba el Sinóptico.
- Importación del corpus: `oms_core/services/corpus_import.py` y
  `tools/importar_corpus.py`. Idempotente, no pisa lo que ya está en la base y
  rechaza con motivo lo que no valida. Se importaron **3.919 días** (2.554 →
  6.473) con respaldo previo de la base.
- El fallo de apertura ahora se muestra arriba, no en el pie de 11 px.

### Fases estructurales (strangler sobre el oráculo `OLD/`)
- **F0** Archivo total del legado en `OLD/` + scaffold PySide6/Rust/SQLite
  + CI + primera fórmula verbatim (`tendencia_a`).
- **F1** Núcleo de datos: migraciones M1–M5 verbatim del `db.rs` original,
  repos, cadena de rutas configurables, importador JSON→SQLite idempotente
  (SHA-256). Corpus real: 0 mismatches.
- **F2** `oms_calc` completo: 26 funciones PyO3 portadas verbatim
  (sinópticos + mensuales) + frontera JSON pura. Oráculo 512h: exacto.
- **F3** Auth (bcrypt/sesiones 8h/roles), estaciones, matriz 4×6, primer UI.
- **F4** Página sinóptica transaccional (SAVEPOINT), draft, atajos, guard.
- **F5** Resumen mensual + Excel export 21 headers verbatim + overlay.
- **F6** Auditoría: wizard 4 pasos, migración legacy rename-or-merge.
- **F7** Dashboard por rol, maintenance, sync con backoff + hilo worker.
- **F7.5** Shell visual: theme, Jakarta, login, rail colapsable, splash.

### Rondas de recreación 1:1 (feedback del dueño, 12 rondas)
- Rondas 1–3: grilla sinóptica agrupada, panel de cálculos (tablero),
  anchos equilibrados, clamp de maximizar→restaurar, sidebar compacta.
- Rondas 4–5: toasts flotantes, CLI 3074 real y CLIs embebidos en la misma
  ventana (back a última hora, pestañas, VER HORA SYNOP).
- Rondas 6–8: toasts 5s/clic, IIiii solo código, gradiente por hora en CLIs,
  banca FENÓMENOS corregida, 4074/5074 según sus imágenes, autosave sin
  botón Guardar.
- Rondas 9–12: transición de cielo real por hora local, identidades de
  color (3074 azul/4074 verde/5074 rojo), rail con logo (sin Inicio como
  opción), toggle estilo Gemini, tipografía de sección estándar.

### Infraestructura
- Dual-venv: núcleo free-threaded 3.14t (multihilo real) / UI GIL.
- **Suite 21min → 47s** (fix de fuga de event filter + timers inyectables
  + helper QEventLoop; `qtbot.waitSignal` roto con PySide6 6.12/py3.14t).
- RTK instalado para compresión de salidas del agente (infra local).
- CI `neoarca.yml`; dependabot mensual agrupado.
- **CI reparada**: el job corría `maturin develop` sin virtualenv en el
  runner (GitHub Actions no crea uno) y moría con exit 1 en cada push. Ahora
  construye la rueda (`maturin build --release`) y la instala con `pip`, y
  antes de pytest pasa por `cargo clippy` y `ruff` con
  `QT_QPA_PLATFORM=offscreen`. `bcrypt` (importado por
  `services/auth.py`) no estaba declarado en `pyproject.toml`: se agregó a
  las dependencias, junto con `pytest-qt` en el extra `dev`.

## Legado (proyecto ARCA clásico)
Ver **`../OLD`** (fuera del repositorio) — release final **v2.2.0**
(React + Tauri). El código completo es el oráculo.
