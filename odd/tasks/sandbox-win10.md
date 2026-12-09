# Sandbox UI · kit Windows 10 exacto

Fuente visual: `/home/stward/Descargas/Guias` (12 imágenes + `Guia.md`, kit
oficial de Justinmind). Fuente medida del proyecto:
`.agents/skills/oms-win10-ui/` (`SKILL.md` + `references/kit-windows10.md`).
Alcance: **sólo `sandbox_ui/`**.

## Specs

- **S1** — «Analiza el proyecto arca, en especial la UI del sandbox Ui que estoy rehaciendo con un estilo Windows».
- **S2** — «guiate de las imagenes y el md de /home/stward/Descargas/Guias, en esa ruta está todo lo que necesito».
- **S3** — «quiero que el programa se vea EXACTAMENTE COMO WINDOWS 10, y en las imagenes tienes las dimenciones, colores, formas y estructura correcta para eso».
- **S4** — «Aplica el plan propuesto».
- **S5** — «estamos trabajando en el sandbox la UI, no salgas de ahí a no ser que te pida algo que hagas».
- **S6** — «Procede con la creación del todo list y la ejecución del plan».

## Tasks

| ID | Spec | Tarea | Archivos |
|---|---|---|---|
| T1 | S4 | Cablear `theme_v5` como capa por defecto (hoy el default es v4/Adwaita) | `espejo.py` |
| T2 | S4 | Reparar los QSS rotos (`}}` literal en `_pintar_horas` y submenú) | `pages_win10.py` |
| T3 | S4 | `aplanar()` respeta `objectName` y QSS con selector `#id` | `espejo.py`, `pages_win10.py` |
| T4 | S3 | Tokenizar color: un acento, grises del kit, borde por control, foco azul completo | `theme_v5.py`, `pages_win10.py`, `resumen_win10.py` |
| T5 | S3 | Tipografía medida: escala 46/34/24/20/15/13/12 con sus pesos | `theme_v5.py`, `pages_win10.py` |
| T6 | S3 | Profundidad Depth 4/8/16/64 (Guía 11) donde el kit la usa | `elevacion.py` (nuevo) |
| T7 | S3 | Nav Pane del kit: 330×48, `#f2f2f2`, acento abajo, usuario / Storage / Settings | `espejo.py` |
| T8 | S3 | Componentes ausentes: check, radio, combo, progressbar, menú, diálogo, pivot, command bar, hipervínculo | `theme_v5.py`, `indicadores.py` (nuevo) |
| T9 | S3 | Captura de las 6 pantallas y corrección contra las Guías | `sandbox_ui/` |

## Log

- **L1** — «Hermano, tengo un trabajo muy importante para ti. Analiza el proyecto arca, en especial la UI del sandbox Ui que estoy rehaciendo con un estilo Windows. HERMANO, guiate de las imagenes y el md de /home/stward/Descargas/Guias, en esa ruta está todo lo que necesito, quiero que el programa se vea EXACTAMENTE COMO WINDOWS 10, y en las imagenes tienes las dimenciones, colores, formas y estructura correcta para eso. Por favor procede con el anallisis primero y dame un reporte de qué está mal.»
- **L2** — Análisis entregado: 3 bloqueantes (v5 muerto, 8 QSS rotos, `aplanar()` borra estilos), 7 desvíos P1, 10 componentes ausentes.
- **L3** — «Aplica el plan propuesto,pero ojo, estamos trabajando en el sandbox la UI, no salgas de ahí a no ser que te pida algo que hagas. Procede con la creación del todo list y la ejecución del plan.»
- **L4** — Correcciones al análisis tras leer el contrato medido del proyecto: el borde del TextBox es **1 px `#ababab`** (no 2 px: el docstring de `theme_v5.py` estaba mal, no el código); el Nav Pane activo del kit sí lleva **línea de acento abajo**, no barra a la izquierda; el ancho del Nav Pane es **330 px**, no 196; el fondo de selección `#f0f6fc` sí es del kit.
- **L5** — Plan ejecutado. `theme_v5` es la capa por defecto (`OMS_SANDBOX_VERSION=5`), nuevo módulo de tokens `win10.py`, `elevacion.py` (Depth 4/8/16/64) e `indicadores.py` (tilde, radio, chevron). 0 avisos de QSS (antes 16).
- **L6** — Causa raíz encontrada por repro mínimo: un `background:` desnudo en un `QWidget` **se hereda a todos sus hijos y pisa la hoja global**. Por eso los botones primarios quedaban con texto blanco sobre el gris de la página. Reproducido: con padre `setStyleSheet('background: #f3f3f3;')` el botón pintaba `#f3f3f3`; con `QWidget#id { ... }` pintaba `#1974d5`. Corregido con `_fondo_nombrado()` en todos los contenedores y `WA_StyledBackground` en los `QWidget` pelados.
- **L7** — Sin barra de aplicación «OMS» ni barra de estado: eran cromo Adwaita y no existen en Guías 1, 9 ni 10.
- **L8** — Pendiente conocido: las páginas siguen siendo claro-only (el modo oscuro de la hoja existe pero `pages_win10.py` usa tokens claros fijos); `resumen_win10.py` conserva sus chevrons `›`, que el kit no usa.
