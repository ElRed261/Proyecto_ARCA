"""Sistema de diseño v2 — sandbox.

Tres decisiones, opuestas a las del sistema actual:

1. **Agrupar por espacio y fondo, no por borde.** Casi no hay líneas de 1px;
   el agrupamiento lo hace el aire y un fondo levemente distinto.
2. **Escala tipográfica con salto real**: 30 / 19 / 14 / 11. Antes 22/16/13/12/11
   no se distinguía entre sí.
3. **Un solo acento.** El azul institucional para todo lo interactivo; el color
   de módulo vive sólo en el icono del riel y en la regla de la cabecera.
"""

from __future__ import annotations

BASE: dict[str, str] = {
    "fondo": "#eef2f7",
    "superficie": "#ffffff",
    "superficie_alt": "#f6f9fc",
    "texto": "#0d1b2a",
    "texto_medio": "#4a5b70",
    "tenue": "#7b8a9d",
    "acento": "#034885",
    "acento_hover": "#022f57",
    "acento_suave": "#e6eef6",
    "acento_texto": "#02315c",
    "borde_fino": "#e3eaf2",
    "ok": "#0f7b57",
    "error": "#b42318",
    "alerta": "#b45309",
}

#: Color de módulo: sólo para el icono y la regla de la cabecera.
MODULOS: dict[str, str] = {
    "resumen": "#034885",
    "sinoptico": "#0369a1",
    "auditoria": "#b45309",
    "transformar": "#0f7b57",
}

TIPO = {"hero": 30, "seccion": 19, "cuerpo": 14, "rotulo": 11, "dato": 26}
ESPACIO = (4, 8, 14, 22, 34)
RADIO = {"campo": 4, "tarjeta": 14, "panel": 18}
