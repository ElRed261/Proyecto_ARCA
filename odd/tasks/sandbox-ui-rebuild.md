# Reconstrucción de la UI del main desde el sandbox (funcional)

> Spec: `odd/tasks/sandbox-ui-rebuild.md`. La UI anterior está archivada en
> `archivo/ui-anterior/` (no se importa). Cada página se reconstruye con la
> estructura del sandbox (`sandbox_ui/pages_win10.py`, `cli_win10.py`,
> `auditoria_correccion.py`, `resumen_win10.py`) y la lógica real del main.

## Specs

S1. «Mover toda la UI a un sitio que no sirva y rehacer la UI con todo lo que está en el sandbox, haciendo todo funcional» — la UI vieja queda archivada fuera del paquete; cada página del main se reconstruye desde su contraparte del sandbox (disposición, textos y componentes), conectada a la lógica real (persistencia, estaciones, correcciones, navegación).
S2. Disposición sandbox por pantalla: Panel con cabecera integrada, KPIs en tiles y mosaicos de módulos; Sinóptico con grilla de encabezados sólidos, columna derecha y Cálculos debajo; Auditoría con calendario grande a la izquierda, estaciones a la derecha y hallazgos debajo; hoja de corrección como grilla SYNOP con encabezados rust sólidos; CLI con la estructura de `cli_win10.py`; Resumen, Transformar y Configuración con la estructura de sus contrapartes del sandbox.
S3. Funcionalidad completa: las APIs públicas que usan `main_window` y los tests se conservan (constructores, atributos y métodos); los datos salen de las mismas fuentes que antes (repositorios, árbol de archivos, documentos). Ningún dato de demostración del sandbox llega al main.
S4. Suite de tests del main en verde tras cada página; los tests que fijaban estructura de la UI vieja se actualizan a la nueva verificando las mismas invariantes (datos, navegación, estados), nunca debilitando aserciones de comportamiento.
S5. Verificación por página: construir → capturar → comparar contra la captura del sandbox → corregir. Cero avisos de parseo QSS nuevos.

## Tasks

T1 — Panel (dashboard) desde `PanelWin10`: cabecera, KPIs reales, mosaicos que navegan, acceso a estaciones real integrado con el estilo del sandbox. S1-S3.
T2 — Auditoría (audit) desde `AuditoriaWin10`: calendario grande estilo Windows 10 a la izquierda, columna de estaciones a la derecha, hallazgos debajo. S1-S3.
T3 — Hoja de corrección (audit_observation) desde `AuditCorreccionWin10`: pills de estación/fecha, horas con punto de estado, grilla SYNOP con encabezados rust sólidos y estados limpio/marcado/corregido, cola e historial a la derecha. S1-S3.
T4 — Sinóptico (synoptic) desde `SinopticoWin10`: misma estructura visual del sandbox con la lógica completa (grilla, cálculos, selector de hora, módulos CLI). S1-S3.
T5 — Resumen, Transformar y Configuración desde sus contrapartes del sandbox, conservando gráficas/exportación/rutas/backups reales. S1-S3.
T6 — CLI 3074/4074/5074 desde `CliWin10` (estructura del sandbox sobre la lógica del main; ya comparten disposición: se verifica pantalla a pantalla). S1-S3.
T7 — Capturas lado a lado de las 10 pantallas, suite completa, skill actualizada y cierre. S4-S5.

## Log

L1. Pedido del dueño (verbatim): «NO haz cambiado nada, todo sigue igual, lo que debes hacer es Mover toda la UI a un sitio que no sirva y rehacer la UI con todo lo que está en el sandbox, Eso si haciendo todo funcional».
L2. La UI anterior quedó archivada en `archivo/ui-anterior/` (commit `1f2230e`), fuera de `oms_ui`.

L3. Reconstrucción ejecutada: Panel `ccb2005`, Auditoría `6344a5f`, corrección `41d05b3`, franjas Sinóptico + título Transformar en el commit de T4/T5. CLI verificadas pantalla a pantalla (T6 sin cambios estructurales: ya compartían disposición con el sandbox). Desviaciones: la hoja de corrección conserva su agrupación por secciones del main (campos con rótulo) bajo la hoja blanca y las bandas rust del sandbox, porque la grilla SYNOP del sandbox no mapea 1:1 a las claves de campo de la lógica de corrección; el Panel conserva las tarjetas de estación reales bajo los KPIs/mosaicos del sandbox.

L4. Comparación pantalla a pantalla sandbox vs main (capturas en /tmp/arca_shots/cmp_*): Panel con mosaico Panel y Actividad reciente real (`f0ab9a1`), Sinóptico con título+subtítulo sandbox y Guardar icono 46px arriba, Auditoría con filas de estación de 52px por estado real y hallazgos como filas punto/campo/nota/valor, Resumen con pivots violeta y subtítulo dinámico, Transformar con dropzone/Analizar/Registro (`dda1ac9` incluye Auditoría+Resumen), Configuración con nav lateral y filas de ajuste (`5362e58`), corrección con grilla de bandas rust por campo. Deltas menores aceptados: recuadro de título de tarjeta en CLI 5074, iconos Lucide en vez de MDL2, textos funcionales donde el sandbox tenía datos de demostración.
