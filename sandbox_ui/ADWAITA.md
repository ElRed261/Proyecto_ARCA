# OMS · Lenguaje visual Adwaita

Referencia elegida por el dueño: **GNOME · Adwaita**. Este documento es el
contrato; cualquier pantalla que no lo cumpla se considera sin terminar.

## Números

| Pieza | Valor | Origen |
|---|---|---|
| Radio de grupos | **12 px** | Adwaita: cajas redondeadas |
| Radio de controles | **8 px** | Adwaita: botones y campos |
| Radio de pastillas | **999 px** | píldoras de estado |
| Filas de lista | **38 px** | Adwaita: filas altas y cómodas |
| Alto de campo | **34 px** · botón **34 px** | área de pulsación mínima |
| Espaciado | **6 · 12 · 18 · 24 · 36** | escala de Adwaita |
| Separador | **1 px** `#dfe6ee` (hairline) | Adwaita: línea fina, nunca caja |
| Borde de campo | **0** en reposo · **1 px acento** al enfocar | convención Adwaita |
| Texto | **13 px** cuerpo · **15 px** título de vista · **11 px** rótulo | HIG de GNOME |

## Reglas duras

1. **Header bar** con el título **centrado**; acciones a los extremos, planas y
   sólo las que hacen algo. Nada de botones de adorno.
2. **Boxed list**: los grupos de filas van en una caja redondeada con hairlines
   entre filas. Prohibido usar una tarjeta por elemento.
3. **Ningún borde en reposo** sobre un campo: fondo `panel`, y el borde aparece
   sólo al enfocar. Un borde permanente simula una selección que no existe.
4. **Cero estilos en línea** en las páginas: todo por `objectName` o propiedad
   más regla en la hoja. Hoy hay **202 `setStyleSheet` inline** en `oms_ui/pages`
   que impiden cualquier tema: migrarlos es la primera tarea de cada pantalla.
5. **Contraste por peso y tamaño**, no por color: el color se reserva para el
   acento y el estado.
6. **El dato manda**: la tabla o el formulario es la vista principal; las
   gráficas se subordinan y no ocupan media pantalla.

## Procedimiento por pantalla

1. Inventariar sus `setStyleSheet` inline.
2. Convertir cada uno a `objectName` + regla en `sandbox_ui/theme_v4.py`.
3. Capturar antes y después en claro y oscuro.
4. Revisar a 100 % que no quede ningún borde accidental, texto cortado ni
   elemento que parezca preseleccionado.
5. Recién entonces se porta a `oms_ui/pages/`.

## Estado

| Pantalla | Inline | Estado |
|---|---|---|
| Panel | 0 | hereda la capa |
| Configuración | 0 | hereda la capa |
| Sinóptico | 42 | **pendiente** (primera tanda) |
| Resumen | 30 | pendiente |
| Auditoría | 20 | pendiente |
| CLI 3074 | 19 | pendiente |
| Transformar | 2 | pendiente |
