---
name: oms-indexar-codigo
description: "Trigger: antes de un push, antes de buscar en el código, o cuando haya que entender dónde está algo en OMS. Indexa el grafo con codebase-memory y consulta el grafo en lugar de grep y lecturas completas, para gastar menos tokens."
license: MIT
metadata:
  author: elred261
  version: "1.0"
disable-model-invocation: true
---

# OMS · Indexar antes de buscar y antes de pushear

Regla: **el grafo primero, el `grep` después**. Buscar en el grafo cuesta una consulta; leer archivos enteros cuesta contexto que no vuelve.

## 1. Antes de cada push — sin excepción

El repo ya tiene `core.hooksPath = scripts/hooks` y `scripts/hooks/pre-push` indexa solo. No lo borres: **si ese archivo falta, git no ejecuta ningún hook** y el grafo queda viejo en silencio.

Si el hook no existe (clon nuevo), recreá `scripts/hooks/pre-push` ejecutable con este contenido y verificalo:

```bash
git config --get core.hooksPath          # debe decir scripts/hooks
ls -l scripts/hooks/pre-push             # debe ser ejecutable
```

Manual, cuando no se puede pushear o se quiere el índice ya:

```bash
/home/stward/.local/bin/codebase-memory-mcp cli detect_changes '{"repo_path":"'$PWD'"}'
/home/stward/.local/bin/codebase-memory-mcp cli index_repository '{"repo_path":"'$PWD'","mode":"moderate"}'
```

`moderate` alcanza para trabajo normal; `full` (con similitud y semántica) es más lento y se usa cuando se reindexa de cero o cambió mucha estructura. El indexador es **incremental**: sin cambios termina en milisegundos con `incremental.noop`.

## 2. Antes de leer o buscar — consultá el grafo

| En vez de | Usá |
|---|---|
| `grep -rn "def foo"` | `search_code` (deduplica por función y ordena por importancia) |
| leer un archivo para ubicar algo | `get_code_snippet` |
| seguir llamadores a mano | `trace_path` modo `calls`, `data_flow` para argumentos |
| contar ocurrencias y adivinar el diseño | `query_graph` (Cypher: complejidad, hot paths, fan-in) |
| abrir carpetas para entender los módulos | `get_architecture` (clústeres reales por comunidades) |

El proyecto en el grafo se llama `home-stward-Proyectos-Proyecto_ARCA`.

## 3. Límites que hay que saber

El índice **excluye** `tools/`, `scripts/`, `docs/`, `tests/fixtures`, entornos virtuales y `__pycache__`. Para esos caminos el grafo no responde: usá `grep` o `read`, y no concluyas «no existe» porque el grafo calle.

El grafo guarda estructura, no intención: un `search_code` vacío no prueba que el código no exista. Confirmá con `grep` antes de afirmarlo.

## 4. Fallas

- Si el indexador falla, **el push sigue**: el hook falla abierto a propósito. Reportá el fallo, no lo escondas.
- Si `codebase-memory-mcp` no está en `~/.local/bin`, el hook lo avisa y no indexa; los tools del MCP tampoco aparecen — con exposición *deferred* hay que cargarlos con `tool_search` antes de usarlos.
- Un índice viejo es peor que ninguno: da respuestas seguras y equivocadas. Si tocaste archivos y no reindexaste, reindexá antes de confiar en una consulta.
