"""Capa v4 — Adwaita: suave, redondeada y espaciosa.

Fuentes:
- GNOME HIG · Header Bars: la barra superior contiene acciones al inicio, el
  **título centrado** y los menús al final; botones planos dentro de ella.
- GNOME HIG · Boxed Lists: listas agrupadas en una caja redondeada con
  separadores finos entre filas, no una tabla con rejilla.
- Adwaita: simplicidad, consistencia y accesibilidad; radios de ~12 px en
  grupos, filas altas (~38 px) y hairlines en lugar de bordes duros.
- macOS HIG · Sidebars: 225–275 pt mínimo, 350–400 máximo.
"""

from __future__ import annotations

from string import Template

from oms_ui import theme

PLANTILLA = """
/* --- header bar: título centrado, botones planos, fondo suave --- */
QWidget#headerBar {
    background-color: $panel;
    border: none;
    border-bottom: 1px solid $borde;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}
QWidget#headerBar QPushButton {
    border: none;
    background: transparent;
    padding: 5px 14px;
    border-radius: 7px;
    font-weight: 600;
}
QWidget#headerBar QPushButton:hover { background-color: $acento_suave; }

/* --- boxed list: una caja redondeada, filas con hairline --- */
QTableView, QListView, QTreeView {
    background-color: $superficie;
    border: 1px solid $borde;
    border-radius: 12px;
    font-size: 13px;
    gridline-color: transparent;
    outline: none;
}
QTableView::item, QListView::item {
    padding: 9px 10px;
    border-bottom: 1px solid $borde;
}
QTableView::item:selected, QListView::item:selected {
    background-color: $acento_suave;
    color: $acento_texto;
}
QTableView::item:hover, QListView::item:hover {
    background-color: $panel;
}
QHeaderView::section {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid $borde;
    padding: 8px 10px;
    font-size: 11px;
    font-weight: 800;
    color: $tenue;
}

/* --- controles suaves: radio generoso, sin bordes duros --- */
QPushButton {
    background-color: $superficie;
    border: 1px solid $borde;
    border-radius: 8px;
    padding: 7px 15px;
    font-weight: 600;
}
QPushButton:hover { background-color: $panel; }
QPushButton:checked { background-color: $acento_suave; border-color: $acento; }

QLineEdit, QComboBox, QSpinBox, QDateEdit {
    background-color: $panel;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 13px;
}
QLineEdit:focus, QComboBox:focus {
    background-color: $superficie;
    border: 1px solid $acento;
}

/* --- paneles: caja redondeada suave, sin sombra ni borde doble --- */
QFrame#card, QFrame#panel, QFrame#auditCard, QFrame#tCard {
    background-color: $superficie;
    border: 1px solid $borde;
    border-radius: 12px;
}
QScrollArea { border: none; background: transparent; }
QWidget#barraEstado {
    background-color: $panel;
    border-top: 1px solid $borde;
}
QLabel#barraEstadoTexto { color: $tenue; font-size: 11px; }
"""


def hoja_v4(tema: str | None = None) -> str:
    return Template(PLANTILLA).substitute(theme.palette(tema))
