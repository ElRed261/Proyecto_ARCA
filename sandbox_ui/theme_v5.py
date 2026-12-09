"""Capa v5 — Windows 10: la base de diseño elegida por el dueño.

Fuentes (capturadas de los kits de Justinmind con Chromium headless):
- K3 «Windows 10 light theme»: escala tipográfica declarada —
  Header 46, Subheader 34, Title 24, Subtitle Alt 20, Base 15,
  Caption Alt 13, Caption 12.
- K4 «Windows 10 icons»: iconos de línea de 1,5 px, monocromos, rejilla de 24.
- K2 «Charts»: barras de extremos redondeados y filas de progreso con el valor
  alineado a la derecha.
- K5 «Kit Windows 10»: superficies blancas sobre gris, tarjetas sin borde
  grueso, menús con sombra, pestañas pivot con subrayado.
- K1 (Fluent) DESCARTADO por el dueño: «detesto la UX de Microsoft».

La fuente de Windows (Segoe UI) no existe en Linux y no hay sustituto métrico
instalado (Selawik): se usa una pila con Segoe primero, para que en Windows salga
exacta, y después las disponibles.
"""

from __future__ import annotations

from string import Template

from oms_ui import theme

# Tokens de Windows 10 (light)
WIN10 = {
    "claro": {
        "fondo": "#f3f3f3",          # fondo de ventana
        "superficie": "#ffffff",     # tarjetas y paneles
        "panel": "#ffffff",
        "borde": "#e1dfdd",          # hairline de Windows
        "texto": "#1f1f1f",          # casi negro
        "medio": "#605e5c",          # secundario
        "tenue": "#8a8886",          # terciario / iconos
        "acento_symbol": "#1974d5",  # azul del kit (bordes de foco y seleccion)
    },
    "oscuro": {
        "fondo": "#202020",
        "superficie": "#2b2b2b",
        "panel": "#2b2b2b",
        "borde": "#3d3d3d",
        "texto": "#ffffff",
        "medio": "#c8c6c4",
        "tenue": "#a19f9d",
        "acento_symbol": "#4cc2ff",
    },
}

ESCALA = {"header": 30, "subheader": 22, "title": 20, "subtitle": 16,
          "base": 15, "caption": 12}

PLANTILLA = """
* {
    font-family: "Segoe UI", "Selawik", "Noto Sans", "Cantarell", sans-serif;
    font-size: ${base}px;
    color: $texto;
}

/* Sólo las superficies de ventana llevan fondo: si se pinta todo QWidget,
   cada QLabel hereda el gris del escritorio y tapa la fila que lo contiene. */
QMainWindow, QDialog, QScrollArea, QStackedWidget { background-color: $fondo; }

/* La hoja base de oms_ui pinta TODO QWidget con el gris del escritorio; eso
   hace que cada QLabel tape el fondo de la fila que lo contiene. Acá se
   devuelve la transparencia a las etiquetas (las pastillas la pisan inline). */
QLabel { background: transparent; border: none; }

/* --- cabecera de la vista: título 20 semibold, acciones a la derecha --- */
QWidget#headerBar {
    background-color: $superficie;
    border: none;
    border-bottom: 1px solid $borde;
    min-height: 48px;
    max-height: 48px;
}
QWidget#headerBar QLabel#titulo {
    font-size: ${title}px;
    font-weight: 600;
    color: $texto;
    padding-left: 14px;
}
QWidget#headerBar QPushButton {
    border: none;
    background: transparent;
    padding: 4px 10px;
    border-radius: 0;
    font-size: 13px;
    color: $medio;
}
QWidget#headerBar QPushButton:hover { background-color: #f0f0f0; color: $texto; }

/* --- acción primaria: acento plano, radio 4, 32 px de alto --- */
QPushButton#primario {
    background-color: ${acento_symbol};
    color: #ffffff;
    border: none;
    border-radius: 0;
    padding: 6px 18px;
    font-size: 13px;
    font-weight: 600;
    min-height: 20px;
}
QPushButton#primario:hover { background-color: #106ebe; }
QPushButton#primario:pressed { background-color: #005a9e; }
QPushButton#primario:disabled { background-color: #f0f0f0; color: #a19f9d; }

/* --- acción secundaria: superficie clara, hairline, radio 4 --- */
QPushButton {
    background-color: $superficie;
    border: 1px solid $borde;
    border-radius: 0;
    padding: 5px 14px;
    font-size: 13px;
    color: $texto;
}
QPushButton:hover { background-color: #f7f7f7; }
QPushButton:pressed { background-color: #ededed; }

/* --- riel de navegación: barra de acento de 3 px, sin pastilla --- */
QWidget#riel { background-color: $superficie; border-right: 1px solid $borde; }
QWidget#riel QPushButton {
    border: none;
    background: transparent;
    border-radius: 0;
    padding: 11px 12px 11px 18px;
    font-size: 14px;
    text-align: left;
    color: $texto;
}
QWidget#riel QPushButton:hover { background-color: #f3f3f3; }
QWidget#riel QPushButton[active="true"] {
    background-color: #f0f6fc;
    border-left: 3px solid ${acento_symbol};
    padding-left: 15px;
    font-weight: 600;
}

/* --- pestañas pivot: subrayado de acento, no botón --- */
QPushButton#pivot {
    border: none;
    background: transparent;
    border-radius: 0;
    padding: 10px 2px 8px 2px;
    font-size: 15px;
    color: $medio;
}
QPushButton#pivot:hover { color: $texto; }
QPushButton#pivot[active="true"] {
    color: $texto;
    font-weight: 600;
    border-bottom: 2px solid ${acento_symbol};
}

/* --- tarjetas: blanco, hairline de 1 px, radio 4 --- */
QFrame#card {
    background-color: $superficie;
    border: 1px solid $borde;
    border-radius: 0;
}
QFrame#fila {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid $borde;
}
QFrame#fila:hover { background-color: #f7f7f7; }

/* --- tablas: compactas, encabezado 12 gris, filas de 32 --- */
QTableView, QTreeView, QListView {
    background-color: $superficie;
    border: 1px solid $borde;
    border-radius: 0;
    gridline-color: $borde;
    selection-background-color: #cce8ff;
    selection-color: $texto;
    alternate-background-color: #fafafa;
}
QHeaderView::section {
    background-color: $superficie;
    border: none;
    border-bottom: 1px solid $borde;
    padding: 6px 8px;
    font-size: 12px;
    font-weight: 600;
    color: $medio;
}
QTableView::item { padding: 6px 8px; font-size: 13px; }

/* --- campos: hairline, radio 4; el borde se acenta al enfocar --- */
QLineEdit, QComboBox, QSpinBox, QDateEdit {
    background-color: $superficie;
    border: 1px solid #cccccc;
    border-radius: 0;
    padding: 5px 8px;
    font-size: 13px;
    min-height: 22px;
}
/* Windows marca el foco con un borde inferior de 2 px, no con un halo */
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus {
    border: 1px solid #cccccc;
    border-bottom: 2px solid #0078d7;
}
QLineEdit:hover, QComboBox:hover, QSpinBox:hover { border-color: #c8c6c4; }

/* --- pestañas de módulo (QTabWidget) --- */
QTabBar::tab {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 8px 14px;
    font-size: 13px;
    color: $medio;
}
QTabBar::tab:selected {
    color: $texto;
    font-weight: 600;
    border-bottom: 2px solid ${acento_symbol};
}

/* --- scrollbars de Windows: finas, grises, sin radio --- */
QScrollBar:vertical {
    background: #f9f9f9; border: none; width: 12px;
}
QScrollBar::handle:vertical {
    background: #cdcdcd; min-height: 32px; border-radius: 0;
}
QScrollBar::handle:vertical:hover { background: #a6a6a6; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px; background: none; border: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none; border: none;
}
QScrollBar:horizontal {
    background: #f9f9f9; border: none; height: 12px;
}
QScrollBar::handle:horizontal {
    background: #cdcdcd; min-width: 32px; border-radius: 0;
}
QScrollBar::handle:horizontal:hover { background: #a6a6a6; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px; background: none; border: none;
}

/* --- barra de estado --- */
QStatusBar {
    background-color: $superficie;
    border-top: 1px solid $borde;
    font-size: 12px;
    color: $tenue;
}
QToolTip {
    background-color: $superficie;
    color: $texto;
    border: 1px solid $borde;
    padding: 4px 8px;
    font-size: 12px;
}
"""


def _paleta(tema: str | None) -> dict[str, str]:
    pal = theme.palette(tema)
    oscuro = pal.get("fondo", "").lstrip("#")[0] in "0123"
    pal.update(WIN10["oscuro" if oscuro else "claro"])
    pal.update({k: str(v) for k, v in ESCALA.items()})
    return pal


def hoja_v5(tema: str | None = None) -> str:
    """Hoja de estilo de la capa Windows 10."""
    return Template(PLANTILLA).substitute(_paleta(tema))


def tokens_win10(tema: str | None = None) -> dict[str, str]:
    """Tokens resueltos, para usarlos desde Python (gráficas, PDF, iconos)."""
    return _paleta(tema)
