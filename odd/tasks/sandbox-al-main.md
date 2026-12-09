# Sandbox → Main: portar la UI Windows 10 del sandbox al programa real

> Spec: `odd/tasks/sandbox-al-main.md`. Este documento es la fuente de verdad
> del port. Los trabajadores leen hasta `## Log` y reportan qué `S#` cubrieron.

## Specs

S1. «literalmente copiar la UI que tenemos en sandbox y pegarla en el main y bueno hacer que funcione» — el main se ve exactamente como el sandbox y funciona con datos reales. Las páginas del main conservan su lógica (persistencia, validación, autosave, señales); lo que se trasplanta es el sistema visual del sandbox, no sus widgets estáticos de demostración.
S2. La hoja y los tokens del main (`oms_ui/theme.py` + `theme.qss`) quedan alineados con `sandbox_ui/theme_v5.py` + `sandbox_ui/win10.py`: mismo sistema de tres capas, tipografía medida, indicadores pintados, acentos por módulo de la paleta de Windows 10. Cero hex fuera de los archivos de tokens de cada ámbito.
S3. El shell/nav del main replica el `Espejo` del sandbox: panel 200 px (56 contraído), ítems 48 px con icono 16 px, franja del activo **centrada sobre el texto del nombre del módulo**, hamburguesa y usuario arriba, Configuración al pie. La ventana no crece al desplegar el riel.
S4. Sinóptico y Cálculos: encabezados de grupo en rectángulos sólidos del azul oscuro `#004578` con letra blanca y wrap; rótulo OBSERVADOR relleno azul oscuro con letra blanca; rótulos de fila de Cálculos (`Dif`, `Let.`, `LL`…) rellenos azul oscuro, centrados, y encabezados de grupo centrados con franja del ancho exacto del texto; todo el azul del módulo en `#004578`.
S5. CLI 3074/4074/5074 con el diseño del sandbox y la disposición/textos del main: sin botón Guardar (autosave), metadatos en una sola fila, casillas de fenómenos del 3074 pintadas de 20×20 sin desplazamiento al marcar, anchos por caracteres (3074 mínimo 62 px/carriles 32 px; 4074 mínimo 46 px), acento oscuro en la 3074. La 5074 conserva la disposición del main (HORARIO | SUBSUELO+EVAP/INICIALES | FENÓMENOS).
S6. Auditoría y su hoja de corrección con el diseño del sandbox: encabezados sólidos rust `#da3b01` con letra blanca, calendario estilo Windows 10 si la página lo usa, estados de celda limpio/marcado/corregido como en el sandbox.
S7. Panel, Resumen, Transformar y Configuración con cabecera integrada, tiles del sistema de tres capas y acento de su módulo en los cuatro lugares permitidos (franja, nav activo, acción primaria, glifo).
S8. Verificación obligatoria por página: construir → capturar → mirar la imagen → corregir. Cero avisos de parseo QSS nuevos. Suite de tests del main en verde; tests actualizados solo donde el diseño nuevo cambia un valor esperado, nunca debilitando aserciones.

## Tasks

T1 — Tokens y hoja base del main alineados al sandbox (tema). S2.
T2 — Shell/nav del sandbox en `main_window` (200 px, franja sobre el texto, colapso sin crecer). S3.
T3 — Sinóptico + Cálculos + Observador al diseño sandbox. S4.
T4 — CLI 3074/4074/5074 al diseño sandbox (casilla pintada, anchos). S5.
T5 — Auditoría + hoja de corrección al diseño sandbox. S6.
T6 — Panel, Resumen, Transformar, Configuración al diseño sandbox. S7.
T7 — Capturas lado a lado sandbox vs main de las 10 pantallas; correcciones. S8.
T8 — Suite completa, skill/línea gráfica actualizada si cambia una regla, cierre. S8.

## Log

L1. Pedido del dueño (verbatim): «Man lo que debes hacer es literalmente copiar la UI que tenemos en sandbox y pegarla en el main y bueno hacer que funcione».
L2. Alcance acordado por la arquitectura: el sandbox son reimplementaciones estáticas simplificadas de las páginas del main; copiar sus widgets perdería persistencia/validación/autosave. Se trasplanta el sistema visual (tokens, hoja, nav, patrones) sobre las páginas reales. Las pantallas auxiliares del main sin equivalente en el sandbox (login, reportes, picker, diálogos) heredan el tema nuevo sin restyle dedicado.

L3. Port ejecutado en commits `c9c9263` (tema), `e966e17` (riel), `4811ccd` (Sinóptico), `c2991a9` (CLI) y `b8142c4` (Auditoría/Panel/Resumen/Config). Desviaciones aceptadas: el calendario de Auditoría conserva número+marca centrados sin el círculo de selección del sandbox (la celda del main abre el día al clic y no tiene estado seleccionado), y el Panel conserva sus tarjetas de estación (el sandbox tenía KPIs/mosaicos de demostración).
