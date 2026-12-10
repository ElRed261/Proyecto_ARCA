# API REST de los datos corregidos — estudio

Estado: **propuesta, no implementada**. Este documento fija el alcance y las
decisiones abiertas para que la implementación no las improvise.

## Qué se quiere

Exponer el dato **ya validado** —resúmenes mensuales, observaciones por hora,
correcciones y marcas de auditoría— por HTTP, con un contrato estable y
publicado, para que otros sistemas lo consuman sin leer la base SQLite ni
parsear los JSON a mano.

## Punto de partida (lo que ya existe)

- `oms_core/services/` concentra la lógica de dominio y **no depende de la
  interfaz**: la API puede montar los mismos servicios.
- `summary_logs` guarda documento completo + `sha256` por fila.
- `document_versions` guarda el historial con `sha256_antes` / `sha256_despues`.
- `corrections` y `error_marks` guardan valor original, corregido,
  justificación, autor y estado.
- `stations` trae id WMO, nombre, provincia, latitud, longitud y elevación.

Ese conjunto cubre lo que una API de datos meteorológicos tiene que saber
responder: qué, de cuándo, quién lo corrigió y si el documento cambió.

## Alcance propuesto

**Sólo lectura en la v1.** La escritura queda afuera: hoy el escritorio es la
vía con validación, versionado y auditoría, y abrir escritura obliga a
redefinir quién firma una observación.

| Endpoint | Devuelve |
|---|---|
| `GET /v1/stations` | catálogo de estaciones, con coordenadas y altura |
| `GET /v1/stations/{id}` | una estación |
| `GET /v1/stations/{id}/summaries` | resúmenes mensuales, paginados, con `sha256` |
| `GET /v1/stations/{id}/summaries/{year}/{month}` | documento mensual completo + `ETag` |
| `GET /v1/stations/{id}/days/{fecha}` | documento diario (SYNOP por hora) |
| `GET /v1/stations/{id}/days/{fecha}/marks` | marcas de error del día |
| `GET /v1/stations/{id}/days/{fecha}/corrections` | correcciones con justificación y estado |
| `GET /v1/stations/{id}/versions` | historial de versiones |
| `GET /v1/variables` | catálogo de series, rótulos y unidades |
| `GET /v1/health`, `GET /v1/version` | estado y versión del esquema |

## Decisiones técnicas

| Tema | Decisión propuesta | Motivo |
|---|---|---|
| Framework | **FastAPI + Pydantic** | OpenAPI y JSON Schema automáticos; validar la salida contra el esquema del documento es el requisito real de «estandarizado» |
| Versión | prefijo `/v1`, inmutable dentro de la mayor | un consumidor no debe romperse por un cambio interno |
| Caché | `ETag` desde el `sha256` que ya está en la base | no hay que inventar identificadores de versión |
| Paginación | por cursor (`created_at`, `id`), no por `offset` | el offset se degrada con la tabla creciendo |
| Autenticación | **API key** por usuario, reutilizando `users` y su rol | suficiente para la red de INDOMET; OAuth2 sólo si sale a internet |
| Base de datos | conexión **de sólo lectura** (`mode=ro`) y WAL ya activo | la API no puede escribir aunque quiera |
| Escritorio | sigue usando SQLite local | es offline-first; la API es una capa adicional, no el camino crítico |

## Riesgos y preguntas abiertas

1. **Privacidad.** `observations.observador`, `corrections.corregido_por` y
   `audit_days.auditado_por` tienen **nombres de personas**. Hay que decidir si
   se exponen, se agregan o se pseudonimizan antes de publicar la API.
2. **Alcance de red.** ¿Sólo LAN de INDOMET o público? Cambia TLS, límite de
   peticiones y registro de accesos.
3. **Documento legado.** Hay documentos fuera de esquema v2/v3; la API debe
   declararlos como tales en vez de fallar o inventar campos.
4. **Qué es «estandarizado» acá.** Se interpreta como REST + JSON con contrato
   publicado (OpenAPI + JSON Schema versionados junto al release), no como un
   estándar meteorológico externo. Si más adelante se necesita interoperar con
   un estándar de observación, ese es el terreno de BUFR (ver README).

## Fases

| Fase | Trabajo | Estimación |
|---|---|---|
| F1 | FastAPI de sólo lectura, 8 endpoints, API key, OpenAPI | 3–4 días |
| F2 | Paginación por cursor, `ETag`, tests de contrato contra el esquema | 2 días |
| F3 | Despliegue (uvicorn + systemd + TLS) y documentación de uso | 1–2 días |
| F4 (opcional) | Escritura con auditoría | 2–3 semanas |

Las estimaciones son de orden de magnitud, no compromisos.
