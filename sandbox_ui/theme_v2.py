"""Capa de mejora v2: se agrega DESPUÉS de `theme.qss`, sobre las páginas reales.

Objetivo: sencillo y cómodo. Tres movimientos, ninguno toca la estructura:

1. **Menos bordes**: las tarjetas se separan por fondo y aire, no por líneas.
2. **Campos más cómodos**: fondo tenue sin borde, radio mayor, más alto de
   pulsación, y borde sólo al enfocar.
3. **Tipografía con más cuerpo**: base un punto más grande y títulos con más
   peso, para que la pantalla no se lea "apretada".
"""

from __future__ import annotations

from oms_ui import theme

#: Se aplica sólo a las tarjetas y controles: la estructura queda intacta.
PLANTILLA = """
/* --- superficies: agrupar por fondo, no por línea --- */
QFrame#card, QFrame#auditCard, QFrame#panel, QFrame#tCard {
    border: none;
    border-radius: 14px;
}
QScrollArea { border: none; background: transparent; }

/* --- botones: área de pulsación cómoda y radio coherente --- */
QPushButton {
    border-radius: 10px;
    padding: 9px 16px;
    font-weight: 700;
}
QPushButton:hover { background-color: $acento_suave; }

/* --- campos: sin borde en reposo, foco visible --- */
QLineEdit, QComboBox, QSpinBox, QDateEdit {
    background-color: $panel;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 8px 10px;
    selection-background-color: $acento_suave;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus {
    border: 1px solid $acento;
    background-color: $superficie;
}

/* --- tipografía: un punto más de cuerpo --- */
QLabel { font-size: 13px; }
QLineEdit, QComboBox { font-size: 13px; }

/* --- tablas: filas con aire, sin rejilla dura --- */
QTableView { border: none; gridline-color: transparent; }
QHeaderView::section {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid $borde;
    padding: 7px 6px;
    font-size: 11px;
    font-weight: 800;
}
"""


def hoja_v2(tema: str | None = None) -> str:
    """La capa v2 ya resuelta con la paleta del tema activo."""
    from string import Template

    return Template(PLANTILLA).substitute(theme.palette(tema))
