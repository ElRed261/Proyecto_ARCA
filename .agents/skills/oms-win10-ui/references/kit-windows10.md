# Kit Windows 10 de Justinmind — datos medidos

Extraídos de `WindowsX-widget-libraries.zip` → `LIGHT.jpl` (zip con
`widgets.xml`, `info.xml`, 50 imágenes y una fuente).

## Inventario (44 widgets UWP)

Grid View (+ item simple y múltiple) · Progress Bar · Dialog Partial / Full
Screen · **ListView single / double / triple line** · Context Menu Touch /
Mouse · Cascading Menu Touch / Mouse · **Command Bar** (+ compact, minimized,
desktop) · **Nav Pane** · Tabs · Hyperlink · **Pivot** · TextBox · Password Box
· Textbox multiline · Combo Box (+ touch) · Checkbox list · Check Box · Radio
Button.

## Medidas

| Dato | Valor | Nº de apariciones |
|---|---|---|
| Radio de borde | **0** | 133 |
| Radio circular (avatares, puntos) | 100 | 2 |
| Borde de control | `#cccccc`, `#c8c8c8`, `#999999` | 102 |
| Acento (foco y selección) | **`#1974d5`** | 16 |
| Tamaño base de texto | **11,25 pt ≈ 15 px** | 155 |
| Secundario | 9,75 pt ≈ 13 px | 38 |
| Título | 15 pt ≈ 20 px | 39 |
| Encabezado | 18 pt ≈ 24 px | 15 |
| Familia | Segoe UI (86) · Segoe MDL2 Assets (20) · Arial (7) | — |

**Conclusión que corrige la v1 de esta skill:** los controles de Windows 10 son
de **esquina recta**. El radio 4 era una importación mental de Windows 11.

## Iconos: la fuente es real

`fonts/FullMDL2Assets-Regular.ttf` es **Segoe MDL2 Assets**. Códigos verificados
renderizando la fuente:

| Icono | Código | Uso en OMS |
|---|---|---|
| Home | `E80F` | Panel |
| List | `EA37` | Sinóptico |
| Calendar | `E787` | Auditoría |
| Page | `E8A5` | Resumen / CLI |
| Sync | `E895` | Transformar |
| Settings | `E713` | Configuración |
| ChevronRight / Left | `E76C` / `E76B` | navegación de mes, filas |
| Folder | `E8B7` | rutas |
| Calculator | `E8EF` | Cálculos |
| History | `E81C` | reloj, horas |

La fuente queda en `~/.local/share/oms-design/SegoeMDL2Assets.ttf`
(**fuera del repositorio**: es propietaria de Microsoft y el proyecto es MIT).
`sandbox_ui/iconos_win10.py` la registra en runtime y, si no está, cae a los
iconos dibujados con `QPainter`.

## Uso

- Si hay que decidir una medida, manda esta tabla; si algo no está acá, se mide
  del kit antes de inventarlo.
- Nunca versionar la fuente ni las imágenes del kit.
