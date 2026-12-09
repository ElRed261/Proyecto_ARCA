# Bitácora del sandbox de UI/UX

Registro de lo que se hace en `sandbox_ui/`, en orden. Sirve para no repetir
intentos fallidos y para saber qué se aprobó y qué se descartó.

## Regla de trabajo

La regla vive en la skill: `.agents/skills/oms-linea-grafica/SKILL.md`
(«Procedimiento obligatorio»). Acá sólo queda el registro.

## Línea visual (historial, no contrato)

El contrato vigente es **sólo** `.agents/skills/oms-linea-grafica/SKILL.md`.
Esta tabla es memoria de lo que se probó y se descartó.

| Intento | Enfoque | Veredicto del dueño |
|---|---|---|
| v2 | Tarjetas sin borde, aire grande | ✗ «se sigue viendo web» |
| v3 | Densidad técnica, radios chicos, barra de menú | ✗ «tosco» |
| v4 | Adwaita: radios 12, filas altas, hairlines, header bar | ✓ aprobado en su momento |
| **v5** | **Kit Windows 10 medido: radio 0, Light 300, Nav Pane 330** | **vigente** |
| v6 | Acento por módulo de la paleta real de Windows 10, banda de encabezado en la grilla, botón de segmento | vigente |

## El espejo

`sandbox_ui/espejo.py` monta **las páginas reales** de `oms_ui` sobre una copia de
la base en `/tmp`. No son maquetas: el diseño no puede mentir.

- Riel colapsable con `☰` (196 → 56 px).
- Colores de módulo tomados de `_FAMILIA_PAGINA` y de la paleta, no inventados.
- Header bar con el título centrado; **sin botones de adorno** (se quitaron
  `Nuevo`, `Abrir`, `Buscar`, `Menú`).
- Barra de estado al pie.
- Selector de capa: `OMS_SANDBOX_VERSION=5|4|3|2|0`.
  - **5 (por defecto)** — kit Windows 10 medido: `theme_v5.py` sobre los tokens
    de `sandbox_ui/win10.py`. Es la dirección vigente desde `odd/tasks/sandbox-win10.md`.
  - 4 — Adwaita. Se conserva sólo para comparar; ya no representa la línea visual.

## Historial de decisiones

1. **Se descartaron** `panel_denso.py` y `resumen_denso.py`: eran invenciones del
   agente, no la visión del dueño, y competían con la app real.
2. **Causa del «cuadro dentro de otro cuadro»**: el `QScrollArea` que envuelve
   cada módulo dibujaba borde y fondo propios. Un `aplanar()` que sólo miraba
   `QFrame` no lo tocaba. Corregido con `background: transparent; border: none`.
3. **El conmutador de vistas** no debe parecer un botón presionado: son
   **pestañas** con color y línea inferior de 2 px.
4. **El Resumen** se reconstruyó como **gestor**: agrupado por nombre de
   estación, resúmenes en orden descendente, una caja por grupo, «Quitar» sólo al
   pasar el mouse, y datos reales de `summary_logs`.

## FigCraft (ArtCraft) — diseño en canvas

**Base de diseño v2** (verificada en el código fuente de ArtCraft,
`crates/ui-egui/src/theme.rs` ui3-light): grises neutros puros (#E6E6E6 borde,
#F5F5F5 campo/hover sin borde), texto a 3 niveles (#1E1E1E/#6E6E6E/#848484),
semánticos propios (#087D4F ok, #F24822 mal), barra de estado y cabecera del
espejo. Acentos de módulo OMS intactos. Corrección por captura: el subtítulo
quedaba tapado por los KPI — desfases verticales reacomodados en las 6 pantallas.

- MCP registrado en Pi: `figcraft-cli mcp` (headless), raíces de lectura en el
  proyecto y de escritura en `design/`.
- `design/oms.figcraft`: las 6 pantallas (Panel, Sinóptico, Auditoría, Resumen,
  Transformar, Configuración) a 1440x900, con riel por módulo, colores de
  módulo, KPIs con `tnum`, calendario de auditoría y toggles de configuración.
- `design/build_oms_ui.py`: generador del guion (fuente de la verdad del
  diseño). Ciclo: `python3 build_oms_ui.py && figcraft-cli run /tmp/oms_full.json
  --out design/oms.figcraft && figcraft-cli export --out /tmp/oms_shots
  design/oms.figcraft`.
- Correcciones por captura: `clip` va dentro de `props`; hijos de tarjeta con
  `*LETRA`; botones primarios centrados con auto layout; glifo ▤ tras el cuadrado.
- El launcher de ArtCraft no dibuja ventana en la pantalla del dueño (2732×768):
  trabajo headless; el dueño abre `design/oms.figcraft` para mirar.

## Base de diseño v5 — Windows 10 (Justinmind K2–K5)

Elegida por el dueño tras analizar cinco kits con Chromium headless (Playwright
MCP falla: no hay Chrome en `/opt/google/chrome`; se usa el Chromium de
`~/.cache/ms-playwright/chrome-linux64/chrome`).

| Kit | Qué se toma |
| K2 Charts | barras de extremos redondeados; fila de progreso con el valor a la derecha |
| K3 Windows 10 theme | escala tipográfica 46/34/24/20/15/13/12 |
| K4 Windows 10 icons | trazo fino 1,5 px monocromo, rejilla 24 |
| K5 Kit Windows 10 | superficies blancas sobre gris, radio 4, pivot con subrayado, menús con sombra |
| K1 Fluent | **descartado por el dueño**: «detesto la UX de Microsoft» |

`sandbox_ui/theme_v5.py` (hoja QSS), `sandbox_ui/pages_win10.py` (Panel,
Sinóptico, Auditoría, Transformar y Configuración desde cero) y
`sandbox_ui/resumen_win10.py`. Las seis pantallas montadas en el espejo; el riel
usa barra de acento de 3 px. Defectos vistos en captura y corregidos: flechas
‹ › sin glifo en la fuente (pasadas a < >) y consulta a una columna inexistente
que un `except` ocultaba. Riel: barra de acento de 3 px, sin pastilla. Fuente: Segoe UI
con caída a Noto Sans/Cantarell (no hay sustituto métrico en Linux).

## Resumen navegable (vistas del kit)

Tres vistas que se mueven de verdad, con datos reales de `summary_logs`:
- **Historial**: ListView de triple línea (título, estación, días + generado).
  Clic en una fila la selecciona, la marca con barra de acento y la carga.
- **Tabla**: 31 filas × 8 columnas del documento del mes.
- **Gráficos**: barras de extremos redondeados, T máxima y T mínima lado a lado.

### Cuatro defectos encontrados midiendo píxeles, no leyendo código

1. **`QLabel` hereda de `QFrame`**: un selector `QFrame { border-bottom }` le
   dibujaba líneas a cada etiqueta. Se acota con `QFrame#filaResumen`.
2. **`WA_StyledBackground`**: sin ese atributo el QSS no pinta el fondo del
   QFrame y la fila quedaba manchada.
3. **La hoja base (`oms_ui/theme.qss`) pinta todo `QWidget`** con el gris del
   escritorio, así que cada etiqueta tapaba la fila. Se neutraliza en la capa v5.
4. **`aplanar()` del espejo** recorría `QFrame`s y les borraba el estilo a las
   etiquetas (que son QFrame). Ahora excluye QLabel/QPushButton/QLineEdit.

Lección: ante una mancha de color, medir el píxel con `pixelColor()` en vez de
razonar sobre la hoja de estilos.

## Manejable, no maqueta (ronda de detalles)

- **Auditoría reactiva**: flechas < > (el `<` quedaba invisible: el padding
  global de 14 px le dejaba ancho cero) y clic en celda cambian el día; el
  panel de hallazgos se reconstruye por día con su severidad.
- **Panel navegable**: las tarjetas de módulo emiten `navegar` y el espejo la
  conecta a su navegación. El bloque de conexión estaba dentro de
  `if nombre == "Resumen"` — un resto de cuando sólo el Resumen se aplana.
- **Toggle dibujado** (QPainter): pista azul/gris + bola blanca; el
  QCheckBox::indicator no pinta la bola.
- **Botones secundarios grises** #e1e1e1 con hover azul (kit), no blancos.

Lección: `QWidget.mousePressEvent = lambda` no despacha; el override va en la
clase, o se usa señal. Y medir los receptores (`receivers()`) ante una señal que
"no funciona".

## Medido en las imágenes de las Guías (fuente de verdad)

`~/Descargas/Guias/` tiene 12 imágenes y un MD. **Medí los píxeles** en vez de
suponer, y encontré que el botón y el campo NO llevan el mismo borde:

| Elemento | Medido en | Valor real |
| Botón estándar | Guia 7 | fondo `#cccccc`, borde **2 px `#7a7a7a`** (oscuro), 32 px |
| Botón primario | Guia 7 | `#1974d5`, **sin borde** |
| Botón deshabilitado | Guia 7 | `#cccccc`, **sin borde** |
| **TextBox** | Guia 9 | borde **1 px `#ababab`** (fino) |
| Listas | Guia 10 | tarjetas blancas separadas por **4 px**, sin línea |
| Nav Pane activo | Guia 10 | **línea azul de 2 px abajo**, no barra lateral |
| Tipografía | Guia 8 y 12 | Title 24 Semibold, Header 46 Light, Base 15 Regular |

El error que producía «bordes muy gruesos»: apliqué el borde de 2 px del botón
a todos los campos. El TextBox lleva 1 px. Corregido y verificado midiendo:
`campo: ['#ababab', '#ffffff', '#ffffff']`.

También: `aplanar()` borraba el fondo blanco de filas y tarjetas (hoja vacía);
ahora respeta todo widget con `objectName`.

## Migracion de la app real a la linea Win10 (desde el sandbox)

La UI del sandbox se llevo al programa real por roles, sin tocar la forma de
ninguna pantalla:

- **Paleta** (`oms_ui/theme.py`): neutros del kit (#f3f3f3 / #ffffff / #000000 /
  #666666 / #848484), borde de campo #ababab, borde de boton #7a7a7a (rol
  nuevo `borde_boton`), acento #1974d5, acentos de modulo de la paleta
  estandar (violeta #8764b8, naranja #d83b01, teal #038387, ambar #ca5010) y
  rol nuevo `encabezado` #004578. Oscuro segun DARK.jpl (#202020 / #ffffff).
- **Hoja global** (`theme.qss`): esquina recta en todo, boton estandar del kit
  (fondo $borde, borde 2px $borde_boton), primario sin borde, campos 1px con
  foco en el acento, base 15px Light.
- **Sinóptico**: campos 1px #ababab con foco de 2px, celdas derivadas en
  #f3f3f3, botones de hora de segmento (reposo blanco 13px Light, activo
  relleno del acento sin borde), Guardar primario sin borde, y los
  encabezados de grupo como franja azul oscuro #004578 del ancho exacto del
  texto, centrada (holder + QFontMetrics). El test de la grilla ahora
  desciende al rótulo dentro del contenedor.
- **Barrido general**: 130 radios a 0 y 104 pesos a 600 en `oms_ui/`.
- Verificado con las capturas reales (tools/capturar_pantallas.py): Sinóptico,
  Auditoría y Resumen se ven Win10. Suite: 881 passed, EXIT=0.

Queda pendiente la migracion *estructural* del Resumen (pivot + lista
agrupada del sandbox): la pagina real genera, exporta Excel/PDF y grafica;
hay que portar la estructura sin perder eso.

## Migracion estructural del Resumen + encabezados segun la skill

Guiada siempre por `.agents/skills/oms-linea-grafica/SKILL.md`:

- **Encabezados de la grilla del Sinóptico**: rectángulo sólido azul oscuro
  (`$encabezado`), letra blanca Semibold, de borde a borde de su celda. La
  franja del ancho del texto queda sólo en la tabla de Cálculos
  (`_calc_group_header`, restaurado tras un reemplazo que lo borró).
- **Resumen**: los botones Historial/Tabla/Gráficos pasan a **Pivot** (texto
  sin caja ni iconos; activo en negro, inactivo en gris) y el historial a
  **ListView triple línea de 81 px**: filas blancas sobre panel `#f2f2f2`
  separadas por 4 px, sin badge, sin chevron, agrupado por **nombre** de
  estación (periodo descendente). Generar, exportar y gráficas intactos.
- **Riel**: fondo de panel `#f2f2f2`; la franja corta centrada bajo el nombre
  ya existía (`_FranjaNav`). **Sin barra de estado**: oculta por la skill.

## Inventario de skills (recortado)

De 104 skills cargadas quedan **6 activas** para diseño: `oms-linea-grafica`
(manda: color, escalas y trazo), `pyside6-engineer`, `refactoring-ui`,
`better-typography`, `better-colors` y `better-layout`. Las 17 restantes del
proyecto quedaron con `disable-model-invocation` (usables por `/skill:name`) y
las **59 de hermes** —Apple Notes, iMessage, arxiv, xurl…— se movieron a
`~/.hermes/skills-deshabilitadas/`. El ruido diluía la señal: se diseñó por
intuición teniendo `refactoring-ui` sin abrir.

## Pendiente

- Filas del historial: entrar a la vista Tabla al hacer clic.
- Acordeón por estación cuando haya muchos resúmenes.
- Buscador de estaciones/resúmenes.
- Migrar los **202 estilos en línea** de `oms_ui/pages` a propiedades + QSS:
  sin eso, ninguna capa de tema alcanza a las pantallas.
- Tanda del Sinóptico (42 inline) y siguientes.
