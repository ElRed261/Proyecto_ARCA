---
name: oms-linea-grafica
description: "Trigger: cambiar un color, espaciado, tipografía o borde en OMS, un widget que se ve mal, crear una pantalla, aplicar un mockup, revisar contraste, tocar la grilla del Sinóptico, elegir el color de un módulo. Única fuente de verdad visual del proyecto: Windows 10 medido, acentos por módulo, escalas fijas y gates de captura."
license: MIT
metadata:
  author: elred261
  version: "2.5"
---

# OMS · Línea gráfica

La base es **Windows 10**. No Fluent de Windows 11, no Adwaita, no web. Este
documento es el **único** contrato visual del proyecto: manda sobre cualquier
otra skill de diseño instalada (`better-*`, `build-design`, `interface-review`,
`refactoring-ui`, `visual-design-foundations`…). Aquellas aportan criterio y
vocabulario; los números salen de acá.

Si algo no está en este documento, **se mide antes de inventarlo**. No se
recuerda Windows de memoria.

## Crashing patterns de PySide (aprendidos a la mala)

- **`QGraphicsDropShadowEffect` sobre un widget que se destruye** → *segfault* al
  cerrar. Por eso mosaicos y tiles van **planos**: no se usa `elevar()`.
- **Conectar señales (`currentTextChanged`, etc.) con `lambda`** a un slot de la
  propia página → durante la destrucción Qt emite la señal, la lambda toca
  widgets muertos y el proceso aborta. Usar **método enlazado** (Qt lo
  desconecta solo) con una guarda.
- **`setParent(None)` + `deleteLater()`** sobre los hijos de un layout que se
  refresca → objetos a medio destruir («shared QObject was deleted directly»).
  Destruir **sincrónicamente** con `shiboken6.delete` después de `takeAt`.
- **`from PySide6 import sip` no existe**: el módulo es `shiboken6`.
- Un `background:`/`border:` **sin selector** en un `QWidget` se hereda a todos
  los hijos y les borra su estilo: siempre `QWidget#id { ... }`.

## Reglas duras del dueño

1. **Cero degradados.** Ni `qlineargradient`, ni `QLinearGradient`, ni
   fotografías de fondo tras las tablas. Fondo plano.
2. **Los grids no se reordenan.** El orden de filas, grupos y etiquetas de la
   clave OMM, los tramos (`Fecha` ocupa 4 columnas) y los renglones de los CLI
   quedan como están. El rediseño cambia **cómo se pinta**, no el orden.
3. **Cero mockups inventados.** Las imágenes de referencia se capturan de las
   páginas reales, para que la organización sea idéntica por construcción.
4. **Un color por módulo, no un arcoíris.** El acento identifica el área; todo
   lo demás es gris neutro. Si un control no está activo, no tiene color.

## Fuente única de tokens

| Ámbito | Archivo | Regla |
|---|---|---|
| Sandbox (`sandbox_ui/`) | `sandbox_ui/win10.py` | Cero hex en el resto de `sandbox_ui/` |
| App real (`oms_ui/`) | `oms_ui/theme.py` | Cero hex en el resto de `oms_ui/` |

El sandbox vive **fuera** de `oms_ui/` a propósito: monta las páginas reales
sobre una copia de la base en `/tmp` para juzgar el diseño sin riesgo.

## Acento por módulo

Salen de la paleta de personalización de **Windows 10** (48 swatches). Ésa es la
variante que se usa, no un color aproximado.

| Módulo | Swatch de Windows 10 | Base | Hover | Presionado |
|---|---|---|---|---|
| Panel | Navy Blue | `#0063b1` | `#1f76ba` | `#005191` |
| Sinóptico | Navy Blue oscuro | `#004578` | `#1f5a86` | `#003a64` |
| Auditoría | Rust | `#da3b01` | `#de531f` | `#b33001` |
| Resumen | Iris Pastel | `#8764b8` | `#9577c1` | `#6f5297` |
| Transformar | Sport Green | `#10893e` | `#2d9755` | `#0d7033` |
| Configuración | Seafoam Teal | `#038387` | `#219295` | `#026b6f` |

**Dónde se usa el acento del módulo** — sólo en cuatro lugares:

1. La **franja de 2 px** debajo de cada encabezado de sección o de panel. En los encabezados de grilla es **corta** (60 % de la celda, centrada).
2. La **franja corta** del ítem activo del panel de navegación (56 px, con margen).
3. La acción primaria de la cabecera de ese módulo, y los botones de segmento activos de ese módulo.
4. El glifo del mosaico del módulo en el Panel y los iconos de las vistas CLI.

**Dónde no.** El texto, los bordes, las filas, las tarjetas, los campos y los
botones secundarios son grises. Un acento en un control inactivo es un error.

**Excepción pedida por el dueño:** el botón **Guardar** de Configuración va en
azul oscuro (`#004578`, el del Sinóptico), aunque el acento del módulo sea Seafoam Teal. El teal queda en
la franja del nav y en el glifo.

### Color característico de cada CLI

Cada vista CLI tiene el suyo, también de la paleta de Windows 10, y tiñe sus
filas principales, su pestaña activa, su franja de encabezado y su Guardar:

| CLI | Swatch | Base | Hover | Presionado |
|---|---|---|---|---|
| 3074 | Navy Blue oscuro | `#004578` | `#1f5a86` | `#003a64` |
| 4074 | Mint Light (verde claro) | `#00b294` | `#29bfa5` | `#00967c` |
| 5074 | Red | `#e81123` | `#ec3346` | `#c20e1e` |

## Sistema de tres capas

La página es **blanca**. Todo lo que agrupa es un panel gris. Todo lo que se
toca es blanco otra vez. Ese contraste de relleno —no de bordes— es lo que
ordena la pantalla.

| Capa | Color | Contiene |
|---|---|---|
| 1 · Página | `#ffffff` | cabecera integrada, títulos de sección |
| 2 · Panel / tile | `#f2f2f2` | KPI, contenedores de sección, listas, calendario |
| 3 · Control | `#ffffff` + borde `#ababab` | campos, botones de segmento, mosaicos CLI |

Consecuencias que no son negociables:

- **La cabecera no es un componente.** No lleva franja, ni fondo propio, ni alto
  fijo, ni borde inferior. Es el título sobre el mismo blanco de la página:
  así deja de leerse como un cuadro aparte.
- El panel de navegación va en `#f2f2f2`: contra el blanco de la página se
  distingue sin necesidad de un borde.
- **Una lista dentro de un panel gris** lleva filas blancas separadas por el
  hueco de 4 px: el hueco muestra gris y la fila se lee como tarjeta.
- Un `QWidget` pelado necesita `WA_StyledBackground` para pintar su fondo.
- Nunca `setStyleSheet("background: …")` sin selector: **se hereda a todos los
  hijos y pisa la hoja global**. Ver «Errores ya cometidos».

## Neutros

| Rol | Claro | Oscuro |
|---|---|---|
| Fondo de ventana | `#f3f3f3` | `#202020` |
| Superficie | `#ffffff` | `#000000` |
| Texto principal | `#000000` | `#ffffff` |
| Texto secundario | `#666666` | `#cfcfcf` |
| Texto terciario / placeholder | `#848484` · `#676767` | `#9d9d9d` |
| Borde de campo | `#ababab` | `#8a8a8a` |
| Borde de combo | `#999999` | `#8a8a8a` |
| Borde de botón | `#7a7a7a` | `#8a8a8a` |
| Separador / hairline | `#cccccc` | `#3d3d3d` |
| Panel de navegación | `#f2f2f2` | `#1f1f1f` |
| Selección | `#f0f6fc` | `#1f3a52` |
| Menú | `#f2f2f2` · borde `#cdcdcd` · hover `#93c2e5` | — |
| Deshabilitado (texto) | `#a3a3a3` | `#6d6d6d` |
| Semáforo | ok `#107c10` · mal `#a4262c` · aviso `#797673` | — |

El semáforo es para **estado**, nunca para decorar.

## Tipografía

Segoe UI; en Linux cae a Noto Sans, que tiene Light real.

| Rol | px | Peso | Uso |
|---|---|---|---|
| Header | 46 | Light 300 | Portada, cifra grande |
| Subheader | 34 | Light 300 | Título de vista |
| Title | 24 | Semibold 600 | Título de tarjeta |
| Subtitle | 20 | Light 300 | Título de sección |
| Base | 15 | Light 300 | Cuerpo |
| Base alt | 15 | Normal 400 | Cuerpo con énfasis |
| Caption alt | 13 | Normal 400 | Detalle de lista, subtítulo de cabecera |
| Caption | 12 | Light 300 | Rótulo, pie |
| Lista título | 15 | Semibold 600 | Título de fila |
| Lista detalle | 13 | Normal 400 | Segunda línea, en `#666666` |
| Encabezado de grilla | 13 | Semibold 600 | Ver «Grilla del Sinóptico» |

Windows 10 escribe **Light**. El peso 400 es la excepción «alt», y el 600 se
reserva para títulos. Poner 600 en todo es lo que hace que se vea web.

## Controles

| Control | Medida | Regla |
|---|---|---|
| Botón estándar | 121×32 | fondo `#cccccc`, borde **2 px `#7a7a7a`**, texto `#000000` |
| · hover / pressed | — | fondo `#999999` / fondo `#cccccc` + borde `#1f1f1f` |
| · deshabilitado | 120×32 | fondo `#cccccc`, **sin borde**, texto `#a3a3a3` |
| Botón primario | 121×32 | acento del módulo, **sin borde**, texto `#ffffff` |
| TextBox | 296×32 | fondo blanco, borde **1 px `#ababab`** |
| · foco | — | borde **2 px** del acento del módulo, rectángulo completo |
| Combo Box | 193×32 | borde **2 px `#999999`**, chevron a la derecha |
| · popup | ítem 44 | fondo blanco, selección `#e6e6e6` |
| Check Box | 20×20 | cuadrado; marcado = relleno del acento + tilde blanca |
| Radio Button | 20×20 | anillo del acento + punto del acento cuando está marcado |
| Toggle Switch | **42×21**, radio 100 | on: acento · off: blanco con borde negro de 2 px |
| Menú contextual | ítem 128×32 | texto `#000000`, hover `#93c2e5` |
| Mosaico CLI | **68×68** | fondo blanco sobre panel gris, icono 24 en el acento, número 11 px debajo, sin borde |
| Escala | **radio 0** en todo | salvo radios, toggle y puntos |

### Botón de segmento (las horas del Sinóptico)

Es un control propio, **no** el botón estándar. El borde de 2 px del botón
estándar en una caja de 30 px se ve grueso y pesado.

| Estado | Regla |
|---|---|
| Reposo | 30 px de alto, fondo `#ffffff`, borde **1 px `#ababab`**, texto `#000000` 13 px Light |
| Hover | fondo `#f0f6fc`, borde `#999999` |
| Activo | fondo del acento del módulo, **sin borde**, texto `#ffffff` 13 px Semibold |
| Con datos | igual, pero el rótulo lleva un punto medio `·` después de la hora |
| Botón Guardar (icono) | **46×46**, centrado sobre el riel derecho, fondo blanco sin borde, icono MDL2 de 26 px en el acento del módulo; hover `#f0f6fc`. Nunca un cuadrado chico pegado a una esquina |

Van en grilla de 2 columnas con 8 px de separación. El activo no lleva borde:
el color solo alcanza para leerlo como seleccionado.

### Barra de progreso

**Hoy no se usa en pantalla** (la barra de almacenamiento del panel de
navegación se retiró por no venir al caso). Queda especificada para cuando haga
falta: medidores de completitud del día, carga de planillas, avance de auditoría.

| Pieza | Regla |
|---|---|
| Alto | **4 px**, sin radio |
| Pista | `#e6e6e6` |
| Relleno | acento del módulo |
| Texto | apagado (`textVisible(False)`); el valor va en un `Caption` al lado |
| Ancho | el del contenedor; nunca más de 296 px en una tarjeta |

## Proporciones (medidas de Windows, no inventadas)

Windows no reparte los controles por todo el ancho: agrupa en una **grilla de
8 epx** (4 / 8 / 12 / 16 / 24 / 32 / 48) y **limita el contenido de lectura**.
Fuentes: *Content layout and spacing* (Microsoft Learn), *Layout* (Win32 UX
guide: «no estirar el contenido de un panel de control más allá de ~600 rel px»)
y la plantilla de `CalendarView` (celda de día **40×40**, margen 1, grilla 6×7).

| Pieza | Medida |
|---|---|
| Separación entre áreas | 12-16 epx (nunca 24+ dentro de una tarjeta) |
| Margen de página | `32, 24, 32, 16` en ventanas grandes |
| Columna flexible (calendario, listas, formularios) | ocupa el ancho disponible, con `stretch` — **así está en el sandbox** |
| Columna lateral (estaciones, horas, CLI) | ancho fijo (272 / 232) |
| Celda del calendario | número de **34×34**, radio 17, celda que estira |
| Separación entre tarjetas | 20 px |
| Alto de fila de lista | 48 simple, 56 dos líneas, 64 tres líneas |
| Alto de control | 32 (botón, combo, campo) |
| Icono | 16 en el riel, 20 en cabeceras, 32 en listas |

Reglas que se derivan:
- **Una sola tarjeta ancha por página como máximo**; si hay dos columnas, la
  derecha es fija y la izquierda se acota.
- Los bloques de contenido **sí** usan `stretch`: el sandbox ocupa el ancho de
  la página. Acotar a 760 lo que el sandbox dibuja ancho fue un error corregido.
- El **Panel no lista estaciones**: sus secciones son KPI, Módulos y Actividad
  reciente, y una línea de sincronización. Las estaciones se eligen en el combo
  del Sinóptico.
- Nada de elementos con `setFixedWidth` arbitrario: cada ancho sale de esta
  tabla o del ancho de su texto medido con `QFontMetrics`.

Errores cometidos: Resumen tenía una caja vacía de 1320×570 (debía ser una
caja compacta de ~550×210 pegada arriba), y **acotar a 760 el calendario, la
configuración y transformar**: el sandbox los dibuja a todo el ancho, así que
quedaban estrechos y pegados a la izquierda. La proporción se mide **contra la
captura del sandbox**, no contra una idea propia de Windows.

### Interlineado (valores fijos, no se inventan por pantalla)

| Entre | Aire |
|---|---|
| Indicador del mes y letras L M X J V S D | **20 px** (con 8 todavía se ve cerca) |
| Letras de la semana y primera fila de días | 0 (la celda ya trae su margen) |
| Filas de días del calendario | paso de **39-40 px** (número 34 + punto 5 + 2 de margen) |
| Rótulo de sección y su contenido | **8 px** |
| Tarjetas de una misma fila | 20 px |
| Filas de una lista | 0: se separan con el borde inferior de la fila |

Las **letras de la semana** van en `12 px`, peso **600** y color `$texto` — nunca
el gris tenue de los números: son cabecera, no dato. Los números de día usan el
color de texto con peso 400 y el gris tenue queda solo para los días sin datos.

**Trampas de layout que rompen la proporción** (todas ya vistas):
- `addWidget(w, 0, Qt.AlignLeft)` **centra en vertical**: hay que sumar
  `Qt.AlignTop`.
- Un `QVBoxLayout` **sin `addStretch` final** reparte el sobrante *alrededor*
  del contenido y lo deja flotando en el medio.
- `QStackedWidget` toma el **alto mínimo de la página más alta** (una tabla):
  si la tarjeta debe pegarse a su contenido, hay que fijar el alto del stack o
  alinear su contenido arriba.
- Una grilla de **7 columnas fijas** con un grupo de 6 campos deja un hueco
  muerto a la derecha: las columnas de la banda son **tantas como sus campos**.

## Botones de cabecera (estándar único)

Toda acción que vive arriba a la derecha de un módulo usa **el mismo botón**:
`oms_ui.widgets.boton_cabecera(texto, primario, rol)`. No se estila a mano en
cada página; si un botón se ve distinto, es un defecto.

| Pieza | Regla |
|---|---|
| Alto | **32 px fijos** (medida del kit), nunca `min-height` suelto |
| Relleno | `padding: 0 18px` |
| Tipografía | **Base 15 px, peso normal 400** (no Semibold: el botón no es un título) |
| Esquina | radio 0 |
| Primario | relleno del **acento del módulo** con texto blanco, + hover y presionado propios |
| Secundario | botón estándar del kit: fondo `#cccccc`, borde 2 px `#7a7a7a`, hover más claro |
| Icono | no se dibuja icono en las acciones de cabecera (el sandbox no lo pone) |
| Alineación | `AlignVCenter` con el bloque título+subtítulo, dentro del margen `(32, 24, 32, 12)` |

Acentos válidos del primario (`_ACENTOS_BOTON`): `acento` (Sinóptico), `teal`
(Configuración y Seguridad), `rust` (Auditoría y su hoja), `verde` (Transformar),
`violeta` (Resumen).

Errores que ya se cometieron: `padding: 10px 18px` con peso 600 y 13 px
(Resumen), `9px 16px` con peso 600 (Auditoría), altura 42 (Generar Manual) —
todos se veían como botones distintos aunque estuvieran en la misma fila.

## Listas (ListView)

| Variante | Alto | Contenido |
|---|---|---|
| Una línea | **44** | título 15 Semibold |
| Dos líneas | **63** | título + detalle 13 `#666666` |
| Tres líneas | **81** | título + dos líneas de detalle |

- Fila blanca, padding izquierdo **15**, **sin** línea entre filas.
- La lista vive dentro de un **panel `#f2f2f2`** y la separación la hace un
  **hueco de 4 px**: el hueco muestra gris, la fila se lee como tarjeta.
- El hairline divisorio es lenguaje web: no se usa.
- Hover y selección: `#f0f6fc`.
- Sin chevron `›` al final: el kit no lo tiene.
- **Las filas no van dentro de una tarjeta blanca ni directamente sobre la
  página blanca**: en los dos casos el hueco se ve del mismo color y la lista
  vuelve a leerse como una tabla.

## Navegación

| Elemento | Medida | Regla |
|---|---|---|
| Panel de navegación | ancho **200**, fondo `#f2f2f2` | cabecera con hamburguesa + usuario de la sesión |
| Ítem | **200×48**, icono **16×16** | texto 15 Light `#000000`, icono `#333333`; el botón ocupa 48 px y la franja va en los 2 px siguientes |
| Ítem activo | — | **franja corta de 2 px del acento, centrada sobre el texto del nombre del módulo** (no sobre el panel): el centro se mide con `QFontMetrics` desde donde arranca el texto (padding + icono + separación). Nunca de borde a borde. Contraído no hay texto: se centra sobre el icono (40 px). Texto 600, **sin** relleno de fondo |
| Pie del panel | — | separado del resto; aloja Configuración |
| Pivot | 92×32 | 24 Light; activo `#000000`, inactivo `#848484`; sin subrayado |
| Tabs | 58×68 | fondo `#e6e6e6`, texto 12 `#5d5d5d` |
| Command Bar | 68×60 · 68×48 · 48×24 | icono 20×20 |

**No hay barra de aplicación centrada ni barra de estado al pie.** Windows 10 no
las usa: panel a la izquierda, contenido a la derecha.

## Grilla del Sinóptico

La grilla es lo que más se mira del programa. Regla: **el encabezado no puede
parecer una caja de texto**.

### Encabezado de grupo

El encabezado de cada grupo es un **rectángulo sólido del acento del módulo con
la letra blanca** — el mismo patrón del botón de hora activo (`12Z`): azul
`#004578` en el Sinóptico, rust `#da3b01` en la hoja de corrección. Sin franja
debajo, sin fondo gris, sin borde: el relleno de borde a borde de su celda es
lo que lo resalta. La separación de 8 px entre rectángulos vecinos es la que
impide que se lean como una sola tira.

| Pieza | Regla |
|---|---|
| Cuerpo | fondo azul **oscuro** del módulo (`#004578` en todo el Sinóptico: franja del nav, primarios, segmentos, Guardar, tabla de cálculos y CLI 3074 hablan en este tono; el Default Blue `#0078d7` resultaba chillón. Corrección sigue en rust `#da3b01`), **sin borde**, esquina recta |
| Rótulo | **12 px Semibold blanco**, centrado, padding 5 px 2 px, con **wrap**: los rótulos largos (`MiMiMjMj`, `YYGGIw`) envuelven dentro de su celda en vez de desbordar |
| Alineación | mismas 7 columnas de igual ancho y 8 px de separación que la grilla de campos |
| Tramos | el rótulo `Fecha` ocupa las 4 columnas que ocupa su campo, relleno continuo sobre ese tramo |

Una banda gris continua detrás de los rótulos hace que todos los grupos se lean
como una sola franja: está prohibida. Una franja fina debajo del rótulo también
quedó descartada: el relleno sólido es el patrón vigente.

### Celdas

| Tipo | Regla |
|---|---|
| Campo editable | fondo blanco, borde 1 px `#ababab`, 13 px; foco = 2 px del acento |
| Celda fija (`AAXX`, `333`, `555`) | fondo `#f3f3f3`, texto 13 Semibold `#666666`, mismo borde |
| Celda derivada | igual que la fija, en gris |

El rectángulo sólido es lo que hace que el ojo separe de un golpe el rótulo de
su campo. Sin él la grilla se lee como una sábana de rectángulos.

### Tabla de Cálculos de Estación

Disposición exacta del Sinóptico real (`oms_ui/pages/synoptic.py`), vestida con
este sistema. Tarjeta blanca con hairline.

| Fila | Contenido |
|---|---|
| 0 | Encabezados de grupo sin fondo, franja corta propia: `Cálculos de Estación` (2 col.), `Presión de la Estación`, `P 3 Horas`, `P 24 Horas`, `Máx. / Mín.`, `Máx. / Mín. 24 H` |
| 1–6 izq. | `Ts.` editable · `Pr.` derivado `°C` · `Th.` editable · `Tv.` derivado `hPa` · `Dif.` derivado `°C` · `Hr.` derivado `%` |
| Col. presión | `Let. Barom.` · `Correc. Temp.` · `Pres. Est.` · `Correc. Alt.` editables; `Pres. NMM` derivado `hPa` |
| P3 / P24 | campo editable; `Let.` y `Dif.` derivados en `hPa` |
| Máx/Mín | `T Máx.` / `T Mín.` / `LL` y su gemela `24 H`, editables |

Celdas derivadas: fondo `#f3f3f3`, texto centrado en `#666666`, unidad como
placeholder (`°C`, `hPa`, `%`). Rótulos de fila en 12 px `#666666`, **centrados
sobre su columna** (`AlignCenter` + wrap, como el `clabel` del main): `Dif`,
`Let.`, `LL` y demás rótulos viven arriba de su campo, nunca pegados a la
izquierda.

**Encabezados centrados:** cada rótulo va centrado sobre su columna o su tramo
(`Cálculos de Estación` sobre sus dos columnas), y su franja mide **exactamente
el ancho del texto** (`QFontMetrics.horizontalAdvance`), centrada con él.
Nada de franja al 60 % genérica en esta tabla: rótulo y franja comparten centro.

**Rótulos de fila rellenos:** `Dif`, `Let.`, `LL`, `Ts.`, `P 3`… van en
rectángulos del azul oscuro de encabezado (`#004578`) con letra blanca
Semibold, centrados sobre su columna — mismo patrón que los encabezados de la
grilla del Sinóptico.

## Calendario (Auditoría)

El calendario es el elemento principal del módulo. Sigue el `CalendarView` de
Windows 10: **la grilla no dibuja bordes ni celdas**, sólo los números.

| Pieza | Regla |
|---|---|
| Título del mes | Subheader 34 Light + chevrons ‹ › de 32×32 transparentes |
| Fila de días | `L M X J V S D`, 12 px, `#767676`, centrada |
| Grilla | 7 columnas sin separación ni bordes |
| Número | 34×34, 15 px Light, centrado; el círculo es del número, no de la celda |
| Día de hoy | **anillo** de 2 px del acento, texto `#000000` Semibold |
| Día elegido | **relleno** del acento, texto `#ffffff` Semibold |
| Hoy y elegido a la vez | relleno del acento con **anillo blanco de 2 px adentro** |
| Fuera de mes | `#767676` |
| Hover | círculo `#e6e6e6` |
| Punto de estado | 5 px debajo del número: verde `#107c10`, rojo `#a4262c`, gris `#848484` |
| Leyenda | al pie del panel, centrada, con los tres puntos y su rótulo en Caption |

Los puntos de estado y su leyenda son parte del módulo: no se quitan.

## Vistas CLI (3074 / 4074 / 5074)

Las CLI **no son módulos** del panel lateral: son vistas del Sinóptico. El riel
sigue marcando Sinóptico mientras se ven. La forma sale de
`oms_ui/pages/cli3074.py`, `cli4074.py` y `cli5074.py`: no se reordena ningún
grupo, columna ni renglón.

| Pieza | Regla |
|---|---|
| Cabecera | ‹ volver (32×32 transparente) + título literal en **18 px Light** (a 34 no entra en una fila con tabs y horas; el main lo lleva chico). **Sin botón Guardar**: en el main las CLI guardan solas (autosave con debounce, «owner round 8» en `cli3074.py`); las guías no lo muestran |
| Pestañas CLI | botones de segmento `3074 · 4074 · 5074`; el activo relleno del acento del Sinóptico |
| Selector de hora | rótulo `VER HORA SYNOP:` + 8 botones de segmento `06Z…03Z`; sin estado guardado en el original |
| Metadatos | panel gris, **en una sola fila**: rótulo a la izquierda de su valor (`ESTACIÓN:` + combo bloqueado; `LATITUD:` / `LONGITUD:` / `ALTURA:` / `FECHA:` + campo blanco de sólo lectura). Valores con punto decimal (`18.4331`, `-69.6796`, `2.0`), como en las guías. Nada de rótulo arriba del campo |
| Filas | **24 horas**, numeradas 1–24; las principales (2, 5, 8, … cada 3) con fondo `#f0f6fc` y número en `#3a3a3a`; el resto en `#848484` |
| Celdas editables | blancas, borde 1 px `#ababab`, 28 px; foco = 1 px del acento |
| Celdas derivadas / RO | fondo `#f3f3f3`, mismo borde; en 3074 son `Pto R`, `T Vap` y `HR %` |
| Grupo | rótulo 10 px Semibold `#848484` centrado sobre sus columnas |
| Rótulo Observador | rectángulo relleno del azul oscuro con letra blanca (mismo patrón de encabezado), pegado a su campo |
| Columna | rótulo 11 px Semibold `#3a3a3a` + **franja corta** de 2 px centrada (60 % de la columna) |
| Encabezados fusionados | las columnas de un solo rótulo (`N`, `TOTAL`, `LLUVIA 6H (mm)`, `EST. SUELO`, `OBS.` en 4074; `VISIBILIDAD (km)`, `T. PRES.`, `OBS.` en 3074) cruzan **las dos filas** de encabezado, con el rótulo contenido en su columna (`setFixedWidth` + wrap, 10 px): un `QLabel` sin contener ensancha la columna y deja un hueco vacío |
| Fenómenos (3074) | **casillas** de 20×20 **pintadas con QPainter** (`CasillaFenomeno` en `cli_win10.py`), no campos de texto ni `QCheckBox` con PNG: la imagen del indicador marcado se veía más grande y se desplazaba. El widget mide siempre 20×20; al marcar sólo cambian relleno (acento) y tilde blanca, dentro del mismo rectángulo. Orden literal de la guía: `GR SQ FG TS LT RD DS HZ FG FC` (la FG se repite; no hay EC) |
| Filas principales (4074) | muestran el relleno **`0`** centrado y gris en todas las celdas menos `OBS.`, como en el main |
| Panel de la hoja | blanco con hairline `1px #cccccc`, como la tarjeta del main; las filas principales se tiñen con el tinte del acento de la CLI (base mezclada 88 % hacia blanco) |

**Ancho de columna = caracteres que la casilla contiene** (mecanismo del main,
sin `setFixedWidth` en las celdas: mínimo de columna + stretch 1):

| CLI | Mínimo por columna | Por qué |
|---|---|---|
| 3074 numéricas/visibilidad/T.PRES. | **62 px** | un valor como `1010.3` necesita ~50 px con padding; por debajo se recorta a `10.3` (`cli3074.py:486`) |
| 3074 carriles de fenómeno | **32 px** | casilla de 20 px centrada |
| 3074 OBS. | **62 px** | igual que las numéricas |
| 4074 todas | **46 px** | valores cortos («una temperatura, un dígito») |
| 5074 | sin mínimo: puro stretch | así lo hace el main |

Si la hoja no entra, **scrollea de costado**, como en el main. Alto de celda:
26 px en las tres CLI.

**CLI 5074 no es una grilla única ni una pila de tarjetas.** Disposición exacta
del main (`cli5074.py:230-245`):

1. `HORARIO` a la izquierda (campos en filas, horas `2·8·14·20` en columnas).
2. A la derecha, en columna: `TEMPERATURA SUBSUELO` arriba, y debajo
   `EVAP. 0.00 A 0.00 HL` e `INICIALES OBS.` **lado a lado en tarjetas separadas**.
3. `FENÓMENOS` a todo ancho, abajo: texto libre a la izquierda (1 parte) y la
   tabla a la derecha (3 partes), 8 grupos × **12 filas**.

Los chips de unidad van rojos y sólidos: `(°C)` en subsuelo y `(mm)` bajo cada
columna de EVAP. (el `(mm)` no es una cuarta columna).
`HORARIO` (campos en filas, horas `2 · 8 · 14 · 20` en columnas; el aire sobrante
va a la derecha, nunca entre rótulo y campo), `TEMPERATURA SUBSUELO`
(profundidades `5 · 10 · 15 · 20 · 25 · 50 · 100`), `EVAP. 0.00 A 0.00 HL` +
`INICIALES OBS.`, y `FENÓMENOS` con el texto libre a la izquierda y la tabla
`HORA LOCAL / RÁFAGAS DE VIENTO / INTENSIDAD / FENÓMENOS METEOROLÓGICOS /
INICIO / FINAL / DURACIÓN / INICIALES OBSERV.` a la derecha.

## Hoja de corrección de Auditoría

Al elegir «Corregir observaciones» se abre la hoja para corregir un día. La forma
sale de `oms_ui/pages/audit_observation.py`; no es un módulo del riel (sigue
marcado Auditoría).

| Pieza | Regla |
|---|---|
| Cabecera | volver ‹ + pills `ESTACIÓN 78485` (rosada) y fecha·hora (gris) + título `Auditoría · Sinóptico` + conteo de pendientes; a la derecha `Siguiente pendiente · N` y `Guardar correcciones` primarios en rust, `Terminar auditoría` secundario |
| Pills | `QLabel` con padding: **dar ancho mínimo explícito** (`fontMetrics().horizontalAdvance(texto) + 26`). El `sizeHint` no cuenta el padding del QSS y el texto se recorta |
| Fila de horas | botones de segmento + **punto de 6 px** debajo de cada hora; leyenda `marcado / corregido / limpio` a la derecha |
| Encabezados de grupo | rectángulo sólido **rust `#da3b01`** con letra blanca (mismo patrón que el Sinóptico, en azul) |
| Campo limpio | fondo blanco, borde 1 px `#ababab` |
| Campo marcado | fondo `#fde7e9`, **borde 2 px `#a4262c`**, texto rojo 700 |
| Campo corregido | fondo `#dff6dd`, **borde 2 px `#107c10`**, texto verde 600 |
| Panel derecho | `COLA DE PENDIENTES` con contadores en pills (rosada `#a4262c`, verde `#107c10`, gris) + atajos; `HISTORIAL DEL CAMPO` con selector de campo, resumen y bloques blancos `campo / viejo → nuevo / autor · hora` |

## Profundidad

QSS no tiene `box-shadow`: se usa `QGraphicsDropShadowEffect`.

| Nivel | Blur | Offset Y | Alfa | Dónde |
|---|---|---|---|---|
| 4 | 4 | 1 | 22 | Mosaicos del Panel |
| 8 | 8 | 2 | 26 | Fila señalada, command bar flotante |
| 16 | 16 | 4 | 30 | Menú contextual, desplegable |
| 64 | 32 | 8 | 34 | Diálogo modal |

Las superficies planas **no** llevan sombra: la jerarquía la hace el espacio.

## Iconos

Segoe MDL2 Assets. La fuente es propietaria: vive en
`~/.local/share/oms-design/SegoeMDL2Assets.ttf`, **nunca** se versiona.

Códigos verificados: Home `E80F` · List `EA37` · Calendar `E787` · Page `E7C3` ·
Sync `E895` · Settings `E713` · Save `E74E` · Folder `E8B7` · Calculator `E8EF` ·
History `E81C` · Cloud `E9CA` · Chevron `E76C`/`E76B`.

Si la fuente no está, `sandbox_ui/iconos_win10.py` cae a iconos dibujados con
`QPainter`. Prohibido mezclar glifos Unicode con iconos dibujados.

## Procedimiento obligatorio

1. Copiar la **forma** de la página real; no rediseñar la estructura.
2. Vestirla con los valores de este documento, tomados de `win10.py` o
   `oms_ui/theme.py`. Nunca escribir un hex suelto.
3. Capturar:
   ```bash
   QT_QPA_PLATFORM=offscreen OMS_SANDBOX_CAPTURE=/tmp/x.png \
     .venv-gil/bin/python sandbox_ui/app.py
   ```
4. **Mirar la imagen.** Declarar «listo» sin ver la captura está prohibido.
5. Corregir y volver a capturar.
6. Contar avisos de QSS: `qInstallMessageHandler` filtrando `Could not parse`.
   Debe dar **0**.

## Errores ya cometidos

- **`background:` desnudo en un contenedor.** Se hereda a todos los hijos y pisa
  la hoja global: un botón primario terminó con texto blanco sobre el gris de la
  página. Usar siempre `QWidget#id { background: … }` + `WA_StyledBackground`.
- **`QWidget` pelado no pinta su fondo** si no lleva `WA_StyledBackground`.
- **Estado activo en estilo en línea**: hay que repintar en el método que cambia
  de pestaña; `:checked` solo no alcanza.
- **Peso 600 en todo** → aspecto web. Windows 10 es Light.
- **Borde de 2 px del botón aplicado a los campos** → los deja gruesos. El
  TextBox lleva 1 px `#ababab`.
- **Filas de lista dentro de una tarjeta blanca** → el hueco de 4 px se ve
  blanco y se pierde la separación.
- **Llaves dobles sin escapar** en un QSS armado con f-strings: Qt descarta la
  hoja **entera** del widget y el control cae al estilo crudo.
- **`QCheckBox::indicator` no pinta la bola del toggle**: widget propio con
  `QPainter`.
- **Padding global de `QPushButton`** puede dejar el texto de un botón chico en
  ancho cero si el estilo en línea no pisa el padding.
- **Ante una mancha de color: medir con `pixelColor()`**, no razonar sobre el QSS.
- **Banda gris continua detrás de los encabezados de la grilla** → los grupos se
  leen como una sola franja. La franja de acento alcanza.
- **Olvidar el acento del módulo en un botón primario**: `boton("Elegir
  carpeta", True)` sin pasar el acento cae al azul del Sinóptico. Todo primario
  recibe el acento de su módulo.
- **Cabecera como franja con borde** → parece un cuadro aparte. Integrada, sin
  fondo ni borde.
- **Lista de filas blancas sobre página blanca** → desaparece la separación.
- **Franja de borde a borde bajo cada rótulo** → las reglas vecinas se tocan y
  los encabezados se leen como una sola tira. Franja corta y centrada (60 %).
- **Ancho del nav del kit (330) usado como ancho de panel** → sobredimensionado.
  El 330 del `.jpl` es el ítem, no el panel; acá el panel mide 200.
- **Valor por defecto en la firma que referencia una constante definida más
  abajo** (`def f(w, color=FONDO)` antes de `FONDO = …`) → `NameError` al
  importar. Resolver el default **adentro** de la función.
- **Inicializar diccionarios de estado antes de construir los ítems**: un helper
  anidado que guarda en `self._franjas` revienta si el atributo se crea después.
- **Título de vista largo en una fila con muchos controles** (cabecera CLI:
  título + 3 tabs + 8 horas + Guardar) → el `QLabel` se recorta en silencio.
  Bajar el título a 18 px y compactar los segmentos (11 px, padding 7–8 px);
  nunca dejar que se corte un título literal.
- **Buscar con f-string una cadena que contiene llaves dobles de QSS**: en el
  f-string del script de búsqueda, `{{` colapsa a `{` y el patrón no encuentra
  nada. Buscar con cadenas planas concatenadas.
- **`QCheckBox` con PNG para casillas chicas** → el indicador marcado se ve
  más grande y «salta» de posición. Casillas de 20 px se pintan con QPainter
  en un widget de tamaño fijo.
- **Franja del nav centrada en el panel y no sobre el texto** → se ve corrida
  (en `Panel` el texto mide ~38 px y su centro no coincide con el del panel).
  El centro se mide: inicio del texto (contenido + icono + separación) +
  `horizontalAdvance(nombre)/2`.
- **Rótulo de encabezado más ancho que su columna** (`LLUVIA 6H (mm)`, `EST.
  SUELO`) → ensancha la columna y deja un hueco vacío junto a las celdas.
  Contenerlo: `setFixedWidth(ancho)` + `setWordWrap(True)`.
- **`QLabel` con `padding` en QSS sin ancho mínimo** → el texto se recorta
  (`ESTACIÓN 78485` quedaba `ESTACIÓN 7848`). Siempre `setMinimumWidth(métricas + padding)`.
