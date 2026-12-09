---
name: oms-win10-ui
description: Trigger: interfaz Windows 10, kit Justinmind, Fluent, estilo de escritorio, iconos de línea, escala tipográfica Win10. Contrato visual de OMS en el lenguaje de Windows 10, con la forma de cada pantalla tomada de la app real.
---

# OMS · interfaz Windows 10

Contrato para vestir OMS con el lenguaje de Windows 10. Nace de los kits que
analizamos con Chromium headless y del código real de la app.

**Regla que manda sobre todas:** la **forma** de cada pantalla sale de
`oms_ui/pages/*.py`. Windows 10 aporta **color, tipografía, medidas y estados**,
nunca la estructura. Una grilla de 16×7 sigue siendo de 16×7.

## De dónde sale cada cosa

| Fuente | Qué aporta |
|---|---|
| [Windows 10 light theme](https://cloud.justinmind.com/usernote/prototype/44cd36cc045b3d94c53d384d7f935f3ea4f5f4394040c5880c0707ec0a697be2/index.html#/screens/ac4231be-683d-46e7-8b65-ad31697e6f4a) | escala tipográfica declarada (46/34/24/20/15/13/12) |
| [Windows 10 icons](https://www.justinmind.com/usernote/tests/17386057/17386059/36106377/index.html#/screens/bb55beb3-c404-4797-95a3-998059616d10) | iconos de trazo fino, monocromos, rejilla de 24 |
| [Kit Windows 10](https://www.justinmind.com/es/ui-kits/windows-10) | superficies blancas sobre gris, tarjetas sin borde grueso, menús con sombra |
| [Charts](https://www.justinmind.com/usernote/tests/17386057/17386059/71963339/index.html#/screens/adacbbe2-11c7-4535-aa1f-bd393c24d4f6) | barras de extremos redondeados, progreso con el valor a la derecha |
| Fluent / Microsoft Fabric | **descartado**: el dueño detesta esa UX (command bar, compound buttons, breadcrumbs) |

Implementación viva: `sandbox_ui/theme_v5.py` (hoja), `sandbox_ui/pages_win10.py`
(pantallas). Antes de escribir una pantalla nueva, leerlas.

## Tipografía

Escala cerrada, sin valores intermedios:

| Rol | px | peso |
|---|---|---|
| Header | 46 | 300–400 |
| Subheader | 34 | 300–400 |
| Título de vista | 20 | 600 |
| Subtítulo de sección | 16 | 600 |
| Base | 15 | 400 |
| Base fuerte | 15 | 600 |
| Caption | 12 | 400 |
| Caption alt | 13 | 400 |

- Números en tablas y KPIs: **cifras tabulares** (`features {"tnum": true}` en
  FigCraft; `QFont.setFeature("tnum")` en Qt) o las columnas no alinean.
- Fuente: `Segoe UI` primero; en Linux cae a `Noto Sans` / `Cantarell`. No hay
  sustituto métrico instalado (Selawik). No inventar una familia nueva.
- Nunca dos tamaños que difieran en 1 px en la misma pantalla: eso aplana la
  jerarquía y es la causa número uno del efecto «todo se ve igual».

## Color

| Rol | Claro | Oscuro |
|---|---|---|
| Fondo de ventana | `#f3f3f3` | `#202020` |
| Superficie / tarjeta | `#ffffff` | `#2b2b2b` |
| Hairline | `#e1dfdd` | `#3d3d3d` |
| Texto primario | `#1f1f1f` | `#ffffff` |
| Texto secundario | `#605e5c` | `#c8c6c4` |
| Texto terciario / icono | `#8a8886` | `#a19f9d` |
| Acento | `#0078d4` | `#4cc2ff` |
| Acento hover / pressed | `#106ebe` / `#005a9e` | — |
| Éxito | `#107c10` sobre `#dff6dd` | ídem |
| Error | `#a4262c` sobre `#fde7e9` | ídem |

- El acento es **del módulo** (Panel y Sinóptico azul, Auditoría naranja
  `#d83b01`, Resumen violeta `#8764b8`, Transformar ámbar `#ca5010`,
  Configuración teal `#038387`). Windows 10 deja elegir el color de acento: acá
  lo elige el módulo.
- El acento se usa **sólo** en: acción primaria, ítem activo del riel, día
  seleccionado, borde de foco. No en texto de cuerpo.
- Éxito y error son **semánticos** (estado del dato), no decorativos.
- Sin degradados. Sin sombras en tarjetas (sólo en menús flotantes).

## Medidas

- Radios: **4** en controles, tarjetas y campos. Nunca 8, 12 ni pastillas.
- Cabecera de vista: **56** px de alto (48 en ventanas chicas).
- Riel: ítems de **40** px, barra de acento de **3** px a la izquierda del activo,
  fondo del activo `#f0f6fc`, texto 600. Sin pastilla redondeada.
- Campos: **32** px de alto, padding 4×8, borde `#e1dfdd`, foco en acento.
- Botones: **32** px de alto; primario relleno de acento, secundario blanco con
  hairline. Padding horizontal 16–18.
- Filas de lista: **56** px (dos líneas) o **40** (una línea), hairline abajo.
- Espaciado: 4 · 8 · 12 · 16 · 20 · 24. Márgenes de contenido: 24.
- Rejilla de formularios: columnas iguales con `columnStretch(1)`, sin anchos fijos
  salvo las etiquetas de grupo.

## Iconos

- Trazo de **1,5 px**, monocromo `#8a8886` (o el acento si el icono es la acción).
- Rejilla de **24**; tamaños 16, 20 o 24. Un solo estilo en toda la app.
- Prohibido mezclar glifos de fuente (`▭ ◉ ≋ ⇄`) con iconos dibujados: se ve
  desparejo y cambia según la fuente instalada.
- Si falta un icono, **dibujarlo** (`QPainter` o set SVG); no usar un carácter
  Unicode que puede no existir en la fuente — así salieron los cuadrados vacíos
  en los botones `‹ ›`.

## Estados

`hover` `#f7f7f7` · `pressed` `#ededed` · `selected` `#f0f6fc` con barra de
acento · `focus` borde de acento de 1 px · `disabled` texto `#a19f9d` sobre
`#f0f0f0`. Todo estado se declara por **propiedad + QSS**, nunca con
`setStyleSheet` suelto en un widget.

## Procedimiento por pantalla

1. Abrir la página real en `oms_ui/pages/` y **copiar su forma**: filas,
   columnas, orden de grupos y rótulos. No rediseñar la estructura.
2. Escribir la versión Win10 en `sandbox_ui/pages_win10.py` con los helpers del
   módulo (`cabecera`, `tarjeta`, `fila_item`, `boton`, `texto`).
3. Capturar con `QT_QPA_PLATFORM=offscreen` y **mirar la imagen**. Revisar
   glifos faltantes, textos cortados y jerarquía.
4. Corregir y volver a capturar antes de mostrarla.

## Errores ya cometidos (no repetir)

- Inventar la forma del Sinóptico con grupos como «Identificación / Presión /
  Temperatura»: la forma real son **16 filas × 7 columnas** con el rótulo del
  grupo encima de cada fila de campos.
- Usar `except Exception: return` en la consulta de datos: escondió una columna
  inexistente y la pantalla mintió («no hay resúmenes»). Si falla, imprimir.
- Pastillas de fondo en el riel: es lenguaje web, no Windows.
- `‹ ›` y otros glifos: salen como cuadrado vacío.
