"""Capa v5 — Windows 10, con los valores medidos del kit oficial de Justinmind.

Fuente de verdad: `~/Descargas/wix rule/LIGHT.jpl` y `DARK.jpl` (44 widgets UWP
cada uno). Reglas y tablas en `.agents/skills/oms-win10-ui/SKILL.md`.

Lo que define el look de Windows 10 y no de web:
- peso **Light (300)** en casi todo el texto
- bordes de **2 px** en los controles (`#7a7a7a` TextBox, `#cccccc` botón)
- negro puro `#000000` como texto principal
- esquina recta (radio 0) salvo el Toggle Switch
"""

from __future__ import annotations

from string import Template

from oms_ui import theme

# --- tokens del kit -------------------------------------------------------
WIN10 = {
    "claro": {
        "fondo": "#f3f3f3",
        "superficie": "#ffffff",
        "texto": "#000000",
        "medio": "#666666",
        "tenue": "#848484",
        "borde": "#cccccc",
        "borde_campo": "#7a7a7a",
        "acento_kit": "#1974d5",
        "pestana": "#e6e6e6",
        "menu": "#f2f2f2",
    },
    "oscuro": {
        "fondo": "#202020",
        "superficie": "#000000",
        "texto": "#ffffff",
        "medio": "#cfcfcf",
        "tenue": "#9d9d9d",
        "borde": "#3d3d3d",
        "borde_campo": "#8a8a8a",
        "acento_kit": "#1974d5",
        "pestana": "#1f1f1f",
        "menu": "#2b2b2b",
    },
}

# pesos del kit: 200 (Light) casi todo, 600 sólo en el título del ListView
PESOS = {"light": 300, "normal": 400, "semibold": 600}

PLANTILLA = """
/* ---- tipografía: Windows 10 es Light. El peso 600 es sólo del ListView ---- */
* {
    font-family: "Segoe UI", "Noto Sans", "Cantarell", sans-serif;
    font-size: 15px;
    font-weight: ${light};
    color: $texto;
}
QMainWindow, QDialog, QScrollArea, QStackedWidget { background-color: $fondo; }

/* La hoja base de oms_ui pinta TODO QWidget con el gris del escritorio: eso
   hace que cada QLabel tape el fondo de la fila que lo contiene. */
QLabel { background: transparent; border: none; }

/* ---- cabecera de vista: Title 24 px Light ---- */
QWidget#headerBar {
    background-color: $superficie;
    border: none;
    border-bottom: 1px solid $borde;
    min-height: 56px;
    max-height: 56px;
}
QWidget#headerBar QLabel#titulo { font-size: 24px; font-weight: ${light}; }
QWidget#headerBar QLabel#subtitulo {
    font-size: 13px; font-weight: ${light}; color: $medio;
}

/* ---- botón estándar del kit: #cccccc con borde de 2 px ---- */
QPushButton {
    background-color: #cccccc;
    border: 2px solid #cccccc;
    border-radius: 0;
    padding: 0 18px;
    min-height: 28px;
    max-height: 32px;
    font-size: 15px;
    font-weight: ${normal};
    color: #020202;
}
QPushButton:hover { background-color: #999999; border-color: #999999; }
QPushButton:pressed { background-color: #cccccc; border-color: #7a7a7a; }
QPushButton:disabled {
    background-color: #cccccc; border-color: #cccccc;
    color: #a3a3a3; font-weight: ${light};
}

/* ---- botón primario: acento con borde de 2 px ---- */
QPushButton#primario {
    background-color: ${acento_kit};
    border: 2px solid ${acento_kit};
    color: #ffffff;
    font-weight: ${normal};
}
QPushButton#primario:hover { background-color: #106ebe; border-color: #106ebe; }
QPushButton#primario:pressed { background-color: ${acento_kit}; border-color: #0a457f; }
QPushButton#primario:disabled {
    background-color: #999999; border-color: #999999; color: #000000;
}

/* ---- campos: borde de 2 px, #7a7a7a; el foco lo lleva el acento ---- */
QLineEdit, QComboBox, QSpinBox, QDateEdit, QPlainTextEdit {
    background-color: $superficie;
    border: 2px solid $borde_campo;
    border-radius: 0;
    padding: 0 8px;
    min-height: 28px;
    max-height: 32px;
    font-size: 15px;
    font-weight: ${normal};
    color: $texto;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus {
    border: 2px solid ${acento_kit};
}
QLineEdit::placeholder { color: #676767; }

/* ---- paneles: blanco, sin borde (la separación la hace el espacio) ---- */
QFrame#card { background-color: $superficie; border: none; }

/* ---- tablas ---- */
QTableView, QTreeView, QListView {
    background-color: $superficie;
    border: none;
    gridline-color: #e6e6e6;
    selection-background-color: #f0f6fc;
    selection-color: $texto;
    alternate-background-color: #fafafa;
}
QHeaderView::section {
    background-color: $superficie;
    border: none;
    border-bottom: 1px solid $borde;
    padding: 6px 8px;
    font-size: 13px;
    font-weight: ${normal};
    color: $medio;
}
QTableView::item { padding: 6px 8px; font-size: 15px; font-weight: ${light}; }

/* ---- barra de pestañas del kit: #e6e6e6 ---- */
QTabBar::tab {
    background: $pestana;
    border: none;
    padding: 8px 14px;
    font-size: 12px;
    font-weight: ${light};
    color: #5d5d5d;
}
QTabBar::tab:selected { background: $superficie; color: $texto; }

/* ---- scrollbars de Windows: finas, grises, sin radio ---- */
QScrollBar:vertical { background: #f9f9f9; border: none; width: 12px; }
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
QScrollBar:horizontal { background: #f9f9f9; border: none; height: 12px; }
QScrollBar::handle:horizontal {
    background: #cdcdcd; min-width: 32px; border-radius: 0;
}
QScrollBar::handle:horizontal:hover { background: #a6a6a6; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px; background: none; border: none;
}

/* ---- menú contextual del kit: #f2f2f2 con hover #93c2e5 ---- */
QMenu {
    background-color: $menu;
    border: 1px solid #cdcdcd;
    padding: 2px;
}
QMenu::item { padding: 6px 24px 6px 12px; font-size: 15px; color: $texto; }
QMenu::item:selected { background-color: #93c2e5; color: #000000; }

QStatusBar {
    background-color: $superficie;
    border-top: 1px solid $borde;
    font-size: 12px;
    font-weight: ${light};
    color: $tenue;
}
QToolTip {
    background-color: $superficie;
    color: $texto;
    border: 1px solid #cdcdcd;
    padding: 4px 8px;
    font-size: 12px;
}
"""


def _paleta(tema: str | None) -> dict[str, str]:
    pal = theme.palette(tema)
    oscuro = pal.get("fondo", "").lstrip("#")[:1] in "0123"
    pal.update(WIN10["oscuro" if oscuro else "claro"])
    pal.update({k: str(v) for k, v in PESOS.items()})
    return pal


def hoja_v5(tema: str | None = None) -> str:
    """Hoja de estilo de la capa Windows 10, con los valores del kit."""
    return Template(PLANTILLA).substitute(_paleta(tema))


def tokens_win10(tema: str | None = None) -> dict[str, str]:
    """Tokens resueltos para usarlos desde Python (gráficas, PDF, iconos)."""
    return _paleta(tema)
