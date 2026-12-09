---
name: oms-win10-ui
description: Trigger: interfaz Windows 10, kit Justinmind, diseño de escritorio, iconos MDL2, sandbox UI, "se ve web". Contrato exacto de Windows 10 para OMS, medido del kit oficial de Justinmind.
---

# OMS · interfaz Windows 10

Reglas **medidas del kit oficial** (`~/Descargas/wix rule/LIGHT.jpl` y
`DARK.jpl`, 44 widgets UWP cada uno). No son recuerdos de Windows: son los
valores del archivo. Si algo no está acá, se mide antes de inventarlo.

**Regla que manda:** la **forma** de cada pantalla sale de `oms_ui/pages/*.py`.
Windows 10 aporta color, tipografía, medidas y estados; nunca la estructura.

## Lo que hace que se vea Windows y no web

Cinco cosas, y las cinco fallaban antes:

1. **Semibold en títulos, Regular en el cuerpo** (Guía 12 y el texto de la guía:
   «usa Semibold para los encabezados y Regular para el texto normal»).
   Header y Subheader van en Light.
2. **El botón y el campo NO llevan el mismo borde.** Medido en las imágenes:
   botón = **2 px `#7a7a7a` oscuro**; TextBox = **1 px `#ababab`**. Poner el
   borde del botón en todos los campos es lo que los deja gruesos y pesados.
3. **Negro puro `#000000`** como texto principal, no `#1f1f1f`.
4. **Esquina recta (radio 0)** en todo, salvo el Toggle Switch (radio 100).
5. **Las listas son tarjetas blancas separadas por espacio**, sin línea entre
   filas (Guía 10). El hairline divisorio es lenguaje web.

## Tipografía (Segoe UI · peso real entre paréntesis)

| Rol | pt | px | Peso | Color claro |
|---|---|---|---|---|
| Header | 34,5 | 46 | Light (300) | `#000000` |
| Subheader | 25,5 | 34 | Light (300) | `#000000` |
| Title | 18 | 24 | **Semibold (600)** | `#000000` |
| Subtitle alt | 15 | 20 | Light (300) | `#000000` |
| Base | 11,25 | 15 | Light (300) | `#000000` |
| Base alt | 11,25 | 15 | Normal (400) | `#000000` |
| Caption | 9 | 12 | Light (300) | `#000000` |
| Caption alt | 9,75 | 13 | Normal (400) | `#000000` |
| **ListView título** | 11,25 | 15 | **Semibold (600)** | `#000000` |
| **ListView detalle** | 9,75 | 13 | Normal (400) | **`#666666`** |
| Pivot activo | 18 | 24 | Light (300) | `#000000` |
| Pivot inactivo | 18 | 24 | Light (300) | **`#848484`** |

- En Linux no hay Segoe UI: se usa **Noto Sans** (tiene Light). La pila declara
  Segoe UI primero para que en Windows salga exacta.
- Cifras de tabla y KPI: features `tnum`, o las columnas no alinean.

## Color

| Rol | Claro | Oscuro |
|---|---|---|
| Fondo de ventana | `#f3f3f3` | `#202020` |
| Superficie / lista | `#ffffff` | `#000000` |
| Texto principal | **`#000000`** | `#ffffff` |
| Texto secundario | **`#666666`** | `#cfcfcf` |
| Texto terciario / placeholder | `#848484` · `#676767` | `#9d9d9d` |
| Acento (foco, selección, primario) | **`#1974d5`** | `#1974d5` |
| Acento presionado | `#0a457f` | — |
| Deshabilitado | texto `#a3a3a3` | — |
| Barra de pestañas | `#e6e6e6` | `#1f1f1f` |
| Menú contextual | `#f2f2f2` / borde `#cdcdcd` | — |
| Menú contextual hover | **`#93c2e5`** | — |

- Acento **del módulo** en la acción primaria y el ítem activo del riel:
  Panel y Sinóptico `#1974d5`, Auditoría `#d83b01`, Resumen `#8764b8`,
  Transformar `#ca5010`, Configuración `#038387`.
- Sin degradados. Sin sombras en superficies; sólo en menús flotantes.

## Controles (medidas del kit)

| Control | Medida | Regla |
|---|---|---|
| **Botón estándar** | 121×32 | fondo `#cccccc`, borde **`#7a7a7a` 2 px**, texto `#020202` |
| hover | — | fondo `#999999`, borde `#666666` 2 px |
| pressed | — | fondo `#cccccc`, borde `#1f1f1f` 2 px |
| deshabilitado | 120×32 | fondo `#cccccc`, **sin borde**, texto `#a3a3a3` Light |
| **Botón primario** | 121×32 | fondo `#1974d5`, **sin borde**, texto `#ffffff` |
| pressed / disabled | — | fondo `#0a457f` · fondo `#cccccc` texto `#a3a3a3` |
| **TextBox** | 296×32 | fondo `#ffffff`, borde **`#ababab` 1 px**, placeholder `#676767` |
| TextBox foco | — | borde **`#1974d5` 1 px** |
| **Combo Box** | 193×32 | borde `#999999` 2 px |
| **Check Box** | 20×20 + 106×32 | glifo MDL2, marca en `#1974d5` |
| **Toggle Switch** | **42×21**, radio **100** | on: fondo `#1974d5` · off: fondo `#ffffff` borde `#000000` 2 px |
| **Progress Bar** | 296×**4** | 4 px de alto, sin radio |
| **Menú contextual** | ítem 128×32 | texto `#000000`, hover `#93c2e5` |

## Listas (ListView)

| Variante | Alto | Contenido |
|---|---|---|
| Single line | **44** | título 15 px Semibold `#000000` |
| Double line | **63** | título + 1 línea de detalle 13 px `#666666` |
| Triple line | **81** | título + 2 líneas de detalle |

- Fondo `#ffffff`, **padding izquierdo 15**, **sin borde entre ítems**: cada
  fila es una tarjeta blanca y la separación la hace un hueco de **4 px**
  (Guía 10). El hairline divisorio es lenguaje web.
- Ítem seleccionado: fondo `#f0f6fc`.

## Navegación

| Elemento | Medida | Regla |
|---|---|---|
| **Nav Pane** | ítem **330×48**, icono **16×16** | texto 15 px `#000000`, icono MDL2 `#333333` |
| Nav Pane activo | — | **línea de acento de 2 px ABAJO** (Guía 10), texto 600, sin fondo |
| Tarjeta / panel | — | fondo `#ffffff`, **sin borde**; separa el espacio |
| **Pivot** | 92×32 | 24 px Light; activo `#000000`, inactivo `#848484`; sin subrayado |
| **Tabs** | 58×68 | fondo `#e6e6e6`, texto 12 px `#5d5d5d` |
| Command Bar | 68×60 / 68×48 / 48×24 | icono 20×20 |

## Iconos

`FullMDL2Assets-Regular.ttf` (**Segoe MDL2 Assets**) viene en el kit. Códigos
verificados: Home `E80F` · List `EA37` · Calendar `E787` · Page `E7C3` ·
Sync `E895` · Settings `E713` · Save `E74E` · Folder `E8B7` · Calculator `E8EF`
· History `E81C` · Cloud `E9CA` · Chevron `E76C`/`E76B`.

- La fuente es **propietaria de Microsoft**: vive fuera del repo, en
  `~/.local/share/oms-design/SegoeMDL2Assets.ttf`. Nunca se versiona.
- Si no está, `sandbox_ui/iconos_win10.py` cae a iconos dibujados con QPainter.
- Prohibido mezclar glifos Unicode con iconos dibujados.

## Procedimiento

1. Copiar la **forma** de `oms_ui/pages/<pantalla>.py`.
2. Vestirla con los valores de esta skill en `sandbox_ui/pages_win10.py`.
3. Capturar (`QT_QPA_PLATFORM=offscreen`) y **mirar la imagen**.
4. Corregir y volver a capturar antes de mostrarla.

## Errores ya cometidos

- Peso 600 en todo → aspecto web. Windows 10 es Light.
- Hairline de 1 px en controles → los controles de Windows llevan 2 px.
- `#1f1f1f` como texto → Windows usa `#000000`.
- Selector `QFrame {}` sin `objectName`: `QLabel` hereda de `QFrame` y recibe
  los bordes de la fila.
- `QFrame` sin `WA_StyledBackground`: el QSS no pinta su fondo.
- La hoja base de `oms_ui` pinta **todo** `QWidget` con `$fondo`: en el sandbox
  hay que devolver transparencia a `QLabel`.
- El padding global de `QPushButton` (5 px 14 px) deja el texto de un botón
  chico con ancho cero si el estilo en línea no pisa el padding.
- `QWidget.mousePressEvent = lambda` no despacha: el override va en la clase o
  se usa `Signal`.
- `QCheckBox::indicator` no pinta la bola del toggle: widget propio con QPainter.
- `aplanar()` borraba el fondo blanco de filas y tarjetas: debe respetar todo
  widget con `objectName`, y un `QFrame` necesita `WA_StyledBackground`.
- Poner el borde de 2 px del botón en los campos: el TextBox lleva 1 px `#ababab`.
- Ante una mancha de color: medir con `pixelColor()`, no razonar sobre el QSS.
