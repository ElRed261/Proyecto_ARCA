# Análisis: redefinición del formato de Auditoría

Propuesta de análisis (sólo lectura): el formato del módulo se redefinió por colores
y armazón, pero el **recorrido de trabajo** es el mismo de hace 40 rondas: navegar,
no revisar. Este documento mide ese recorrido contra los patrones probados de las
plataformas de revisión de datos (Label Studio, Flatfile, OneSchema, Talonic,
Review Center) y propone cinco alternativas, con ventaja y riesgo de cada una.

## 1. Recorrido actual, medido del código

**Qué hay que tocar para llegar al primer campo a revisar:**

| Paso | Pantalla | Dato que muestra |
|---|---|---|
| 1 | Estaciones | 12 tarjetas, sin pendientes |
| 2 | Años | 0 conteo |
| 3 | Meses | 0 conteo |
| 4 | Días | contadores de error/corrección/observador/horas |
| 5 | Observación | 1 hora de **8** |

- Camino a un campo marcado: **4 pantallas de navegación**, sin datos en tres de
  ellas y sin「volver a lo que faltaba ayer」.
- **65 campos auditables por hora · 520 por día** (`AUDITABLE_FIELDS` × 8 horas).
- **Marcar un campo: 4 pasos** (click campo → popover → combo tipo → nota →
  guardar). Corregir: 3 pasos (popover → valor → guardar).
- Enter/N/C del mockup: **todavía no existen**; «Siguiente pendiente» es el
  único salto que sí funciona.
- El historial del campo muestra la hora activa: las marcas de las **otras 7
  horas están ocultas**.
- El reporte vive en universo aparte: terminar el día y ver el efecto del
  trabajo son dos flujos que no se tocan.

## 2. Fricciones, en orden de coût

| # | Fricción | Coste medido |
|---|---|---|
| F1 | Navegación antes de datos | 3 pantallas sin conteo |
| F2 | Una hora por pantalla | las 8 horas = 8 pantallas por día |
| F3 | Marcar con popover | 4 pasos · ~80 clicks en 20 marcas |
| F4 | Sin teclado | el flujo del mockup lo promete y no existe |
| F5 | Historial parte | las marcas del día no alcanzan de una vista |
| F6 | Sin arco de trabajo | navegación no revisa, y el reporte queda aparte |

## 3. Patrón probado (búsqueda, fuentes)

- **Cola antes que árbol** — Label Studio Enterprise: el revisor entra directo a
  la tareas pendientes («Review» flow), NO con un árbol; la de navegación es una
  vista secundaria (docs.humansignal.com/guide/onboarding_reviewer). Ordenar la
  cola por acuerdo entre anotadores o confianza para que la atención caiga en lo
  inciertas (humansignal.com/platform/quality-assurance/).
- **Una sóla tabla con tinte de celda + progreso fijo** — migraciones de datos
  masivas: el anti-patrón del「dos paneles pendiente/confirmado」desorienta
  porque las filas SALTAN de contenedor (skills.rest/bulk-import-review-ux;
  Flatfile: filtrar «sólo filas con error» 样式). Regla observable: cuando algo
  salta de contenedor, pierde su posición; mejor tintar en su lugar.
- **Cola de revisión como pattern** (uxpatternsguide.com/patterns/review-queue):
  filtrar/ordenar por criterio, row context mínimo para decidir sin abrir,
  claim/skip/decide/bulk, entregar al ítem y pasar al siguiente.
- **Teclado primero** (kortix-ai Review Center j/k/Enter/undo;
  gist StijnZanders AI Triage UI: 1-3 decide, todo deshazable): cuál es el
  ritmo real de un revisor experto, un teclado, no un mouse.
- **Decisión en línea con el valor viejo→nuevo visible** (m3forge HITL,
  Kodexa Data Forms): original, editable validación inline, sin segundo panel.

## 4. Las cinco opciones

### Opción 1 — Cola primero (queue-first)
> Abrir el módulo en una **cola plana de pendientes**: estación · día · hora ·
> campo · tipo · observador, con filtros (sólo pendientes / por estación /
> por tipo / por observador) y el click salta directo al campo con su popover
> abierto. El drill-down pasa a una pestaña secundaria 「Explorar」 con las
> mismas pantallas de hoy.

- **Pros**: el menos arriesgado (consulta de lectura, no toca el esquema); el
  el revisor trabajaPurpose, no navega; el concepto del server del mockup
  (cola de pendientes) se transforma en URGENCIA global.
- **Contras**: no agiliza el marcar en sí (siguen 4 pasos por campo).
- **Esfuerzo**: ~1 sesión (nueva consulta agrega repositorio + 1 pantalla).
- **Riesgo**: bajo (sólo lectura; el día prevista siempre coincide porque la
  cola es de pendientes, no de vistas).

### Opción 2 — Día-mes completo (calendar-style)
> Eliminar las pantallas de Día y las pestañas de Hora por un **mes completo**
> en una sola tabla: filas = días, columnas = 8 horas, cada celda coloreada
> (rojo = marcas pendientes, verde = corregido, gris = limpio) con su conteo.
> Click en la celda → si hay pendiente, salta a él; si no, abre la hora.

- **Pros**: el mes en una sola vista, como un mes meteorológico se revisa
  (la misma pregunta que hace el dueño al mirar las gráficas: todo el mês,
  dónde está el agujero). El día de Días desaparece y las horas dejan de ser
  pestañas.
- **Contras**: no acorta el marcar; la pantalla a 1366 caben 8 columnas.
- **Esfuerzo**: ~1 sesión (grid nuevo de 31×8 + navegación).
- **Riesgo**: bajo (mismo concepto de navegación, sólo agrupa).

### Opción 3 — Modo revisión en la grilla (drill + teclado)
> Las sue pantallas de hoy, pero la observación gana un **modo revisión**:
> filtro 「sólo pendientes」 que tenue los campos limpios, acciones en píldora
> en el propio campo (marcar/corregir sin popover), N/C/Enter reales, e
> historial del día **en vez del de la hora**.

- **Pros**: vuelve el marcar de 4 pasos a 2 (click + decide en píldora); el
  teclado de la cola del mockup por fin existe; nada se navega de menos.
- **Contras**: el popover de marca sigue para el caso con nota y para
  correcciones (la edición en línea convive con el dialog para el caso
  pesado).
- **Esfuerzo**: ~1 sesión (overlay de filtro + hotkeys + rail agregado).
- **Riesgo**: bajo (no toca datos).

### Opción 4 — Pila de tareas (item-per-item)
> Label Studio puro: día seleccionado → una **pila de tarjetas**, un campo por
> pantalla, j/k para avanzar, 1/2/3 decide tipo, Enter confirme, C corrige con
> valor, todo deshacible, barra de progreso.

- **Pros**: el ritmo más rápido teórico para revisión masiva (20 marcas sin
  tocar el mouse); el patrón del Review Center funciona cuando el dato es
  atómico.
- **Contras**: pierde el contexto meteorológico (el revisor no ve el azulejo
  de la grilla); contradice el mockup (es una grilla, no una pila).
- **Esfuerzo**: ~2 sesiones (motor de flujo nuevo).
- **Riesgo**: alto (rechazo del usuario: él trabaja con sistemas de datos
  enfrente del dato, no con tarjetas sueltas).

### Opción 5 — Recorrido redefinido (síntesis)
> La referencia del dueño, hecha wisprourd: _
> **1)** Home del módulo = **pendientes por estación/mes** (una lista con
> contadores por día, red/verde; directo del _mes, sin pantalla de año).
> **2)** Día = mockup + las cosas: cola PODS global (todas las horas), N/C/Enter
> reales, marcar en píldora dentro del campo, único modo 「sólo pendientes」.
> **3)** Término del día con botón de **reporte del mes**, no en otra pantalla.
> _Somos las mejores partes, sin perder nada._

- **Pros**: resuelve F1 (1 pantalla de navegación), F3 (marcar en 2 pasos),
  F4 (teclado), F5 (historial global), F6 (reporte integrado). Ninguna de las
  otras llega a los cinco.
- **Contras**: es el más conocimiento almacenado... es el más trabajo, y
  toca el home del módulo (la primera pantalla que el dueño ve).
- **Esfuerzo**: ~3 sesiones (cola de pendientes + teclado + píldora y reporte).
- **Riesgo**: bajo por pieza (cada una independiente y desplegable por
  separado en el orden 3 → 1 → 2).

## 5. Recomendación

**Opción 5, desplegada por piezas en el orden 3 → 1 → 2.**

Por qué ese orden: 1) el modo revisión de la grilla hace barato el trabajo real
y es el que el mockup ya promete; 2) la cola de pendientes le.Quita las 3
pantallas de navegación; 3) el mes completo es la vista del dueño, la que usará
para «qué dinero queda pendiene», metáfora visual única. Las tres piezas son
independientes: cada una suma y no rompe la otras.

Y con cada una, el arreglo de fondo que ninguna de las 5 esquiva: la pl
**fórmula del revisor** — los pattern de la web (Label Studio / UX Patterns
Guide / Flatfile) apuntan todos al mismo lugar: la revisión es una cola de
trabajo con teclado y contexto, no un árbol de navegación con popover.
