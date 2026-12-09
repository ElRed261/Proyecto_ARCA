"""Tokens medidos del kit Windows 10 — única fuente de verdad.

Todo color, tamaño y peso que aparece en `sandbox_ui/` sale de acá. Ninguna
hoja de estilo ni ningún `setStyleSheet` en línea inventa un valor: si algo no
está en este archivo, se mide del kit antes de escribirlo.

Fuente visual: `/home/stward/Descargas/Guias` (12 láminas + `Guia.md`).
Contrato: `.agents/skills/oms-linea-grafica/SKILL.md`.
"""

from __future__ import annotations

# --- tipografía -----------------------------------------------------------
# El kit usa Segoe UI; en Linux la pila cae a Noto Sans, que tiene Light real.
FAMILIA = '"Segoe UI", "Noto Sans", Cantarell, sans-serif'
MONO = '"Cascadia Mono", "Cascadia Code", "DejaVu Sans Mono", monospace'

LIGHT = 300       # cuerpo, títulos de cabecera, captions
NORMAL = 400      # "alt": texto base alterno y detalle de lista
SEMIBOLD = 600    # sólo Title y el título del ListView

# Escala medida (px). Nombre → (tamaño, peso).
TIPOS = {
    "header": (46, LIGHT),
    "subheader": (34, LIGHT),
    "title": (24, SEMIBOLD),
    "subtitulo": (20, LIGHT),
    "base": (15, LIGHT),
    "base_alt": (15, NORMAL),
    "caption": (12, LIGHT),
    "caption_alt": (13, NORMAL),
    "lista_titulo": (15, SEMIBOLD),
    "lista_detalle": (13, NORMAL),
    "pivot": (24, LIGHT),
}

# --- color ----------------------------------------------------------------
# Acento base: azul oscuro derivado del Navy Blue de Windows 10. El Default
# Blue (#0078d7) se veia chillon como superficie continua; el modulo entero
# (ramera, primarios, segmentos, CLI 3074) habla en este azul oscuro.
ACENTO = "#004578"
ACENTO_HOVER = "#1f5a86"
ACENTO_PRESIONADO = "#003a64"

# Acento por módulo: cada área tiene su color para que el usuario sepa dónde
# está. Todos salen de la paleta de Windows 10 y se usan **sólo** en la línea de
# navegación activa, la acción primaria y el glifo del mosaico.
MODULOS = {
    "Panel": {"swatch": "Navy Blue", "base": "#0063b1",
              "hover": "#1f76ba", "presionado": "#005191"},
    "Sinóptico": {"swatch": "Navy Blue oscuro", "base": "#004578",
                  "hover": "#1f5a86", "presionado": "#003a64"},
    "Auditoría": {"swatch": "Rust", "base": "#da3b01",
                  "hover": "#de531f", "presionado": "#b33001"},
    "Resumen": {"swatch": "Iris Pastel", "base": "#8764b8",
                "hover": "#9577c1", "presionado": "#6f5297"},
    "Transformar": {"swatch": "Sport Green", "base": "#10893e",
                    "hover": "#2d9755", "presionado": "#0d7033"},
    "Configuración": {"swatch": "Seafoam Teal", "base": "#038387",
                      "hover": "#219295", "presionado": "#026b6f"},
}


def acento_de(modulo: str) -> dict[str, str]:
    """Devuelve el acento del módulo; si no existe, el base."""
    return MODULOS.get(modulo, {"swatch": "Default Blue", "base": ACENTO,
                                "hover": ACENTO_HOVER,
                                "presionado": ACENTO_PRESIONADO})

CLARO = {
    # Tres capas: página blanca, panel/tile gris, control blanco adentro.
    "fondo": "#ffffff",
    "escritorio": "#f3f3f3",
    "tile": "#f2f2f2",
    "tile_hover": "#e6e6e6",
    "superficie": "#ffffff",
    "texto": "#000000",
    "medio": "#666666",
    "tenue": "#848484",
    "placeholder": "#676767",
    "borde": "#cccccc",
    "borde_campo": "#ababab",
    "borde_combo": "#999999",
    "borde_boton": "#7a7a7a",
    "borde_boton_hover": "#666666",
    "borde_boton_presionado": "#1f1f1f",
    "boton": "#cccccc",
    "boton_hover": "#999999",
    "deshabilitado": "#a3a3a3",
    "seleccion": "#f0f6fc",
    "nav": "#f2f2f2",
    "pestana": "#e6e6e6",
    "pestana_texto": "#5d5d5d",
    "menu": "#f2f2f2",
    "menu_borde": "#cdcdcd",
    "menu_hover": "#93c2e5",
    "barra": "#f9f9f9",
    "pulgar": "#cdcdcd",
    "pulgar_hover": "#a6a6a6",
}

OSCURO = {
    "fondo": "#000000",
    "escritorio": "#202020",
    "tile": "#1f1f1f",
    "tile_hover": "#2b2b2b",
    "superficie": "#000000",
    "texto": "#ffffff",
    "medio": "#cfcfcf",
    "tenue": "#9d9d9d",
    "placeholder": "#9d9d9d",
    "borde": "#3d3d3d",
    "borde_campo": "#8a8a8a",
    "borde_combo": "#8a8a8a",
    "borde_boton": "#8a8a8a",
    "borde_boton_hover": "#a6a6a6",
    "borde_boton_presionado": "#ffffff",
    "boton": "#4d4d4d",
    "boton_hover": "#5c5c5c",
    "deshabilitado": "#6d6d6d",
    "seleccion": "#1f3a52",
    "nav": "#1f1f1f",
    "pestana": "#1f1f1f",
    "pestana_texto": "#c5c5c5",
    "menu": "#1f1f1f",
    "menu_borde": "#3d3d3d",
    "menu_hover": "#2d5f8a",
    "barra": "#1f1f1f",
    "pulgar": "#5c5c5c",
    "pulgar_hover": "#7a7a7a",
}

# Semáforo: sólo para estados, nunca para decorar.
OK = "#107c10"
MAL = "#a4262c"
AVISO = "#797673"
# Fondos de estado (marcado / corregido). Se usan en la hoja de auditoría.
OK_SUAVE = "#dff6dd"
MAL_SUAVE = "#fde7e9"

# --- medidas del kit ------------------------------------------------------
MEDIDAS = {
    "boton_alto": 32,
    "campo_alto": 32,
    "combo_alto": 32,
    "combo_ancho": 193,
    "checkbox": 20,
    "toggle_ancho": 42,
    "toggle_alto": 21,
    "progreso_alto": 4,
    "nav_ancho": 200,
    "nav_item": 48,
    "lista_una_linea": 44,
    "lista_dos_lineas": 63,
    "lista_tres_lineas": 81,
    "pivot_alto": 32,
    "menu_item_alto": 32,
    "cabecera_alto": 72,
    "segmento_alto": 30,
    "banda_encabezado_alto": 26,
    "tile_cli": 68,
}

# Profundidad (Guía 11): blur, desplazamiento vertical, alfa de la sombra.
PROFUNDIDAD = {
    4: (4, 1, 22),
    8: (8, 2, 26),
    16: (16, 4, 30),
    64: (32, 8, 34),
}


def paleta(oscuro: bool = False) -> dict[str, str]:
    """Colores del kit resueltos, con `acento` y `ok`/`mal`/`aviso` incluidos."""
    base = dict(OSCURO if oscuro else CLARO)
    base.update({
        "acento": ACENTO,
        "acento_hover": ACENTO_HOVER,
        "acento_presionado": ACENTO_PRESIONADO,
        "ok": OK,
        "mal": MAL,
        "aviso": AVISO,
        "familia": FAMILIA,
        "mono": MONO,
    })
    return base


def es_oscuro(tema: str | None) -> bool:
    """Decide el modo a partir del nombre del tema de `oms_ui`."""
    return (tema or "claro").strip().lower() in {"oscuro", "dark", "noche"}
