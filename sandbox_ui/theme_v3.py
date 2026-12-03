"""Capa «escritorio» — densidad y cromo nativo, tomada de las guías de plataforma.

Fuentes consultadas:
- macOS App Design (SaglitzDesign): cuerpo 13pt, sidebar | contenido | inspector
  (~250–280pt), sin botón «Aplicar», divisores arrastrables.
- Windows/WinUI para LOB: tamaño de control usable, barra de comandos para pocos
  comandos frecuentes, barra de estado al pie, control de vista de lista.
- NN/g sobre tablas densas: la tabla es la vista, no la tarjeta.

Lo que hace que algo «se sienta web» y acá se elimina: radios grandes, tarjetas
flotantes, títulos hero, aire excesivo y ausencia de cromo persistente.
"""

from __future__ import annotations

from string import Template

from oms_ui import theme

PLANTILLA = """
/* --- densidad de escritorio: filas de 24-26px, texto de 11-12px --- */
QWidget { font-size: 12px; }
QLabel { font-size: 12px; }
QLineEdit, QComboBox, QSpinBox, QDateEdit {
    font-size: 12px;
    min-height: 18px;
    padding: 3px 7px;
    border-radius: 3px;
    border: 1px solid $borde;
    background-color: $superficie;
}
QLineEdit:focus, QComboBox:focus { border: 1px solid $acento; }

/* --- botones: densidad, radio chico, sin aire de landing --- */
QPushButton {
    font-size: 12px;
    min-height: 20px;
    padding: 4px 12px;
    border-radius: 4px;
    border: 1px solid $borde;
    background-color: $superficie;
    font-weight: 600;
}
QPushButton:hover { background-color: $acento_suave; border-color: $acento; }
QPushButton:checked, QPushButton:pressed {
    background-color: $acento_suave;
    border-color: $acento;
    color: $acento_texto;
}

/* --- superficies planas: separar con líneas de 1px, no con tarjetas --- */
QFrame#card, QFrame#auditCard, QFrame#panel, QFrame#tCard {
    border: 1px solid $borde;
    border-radius: 3px;
    background-color: $superficie;
}

/* --- listas y tablas: densidad y alineación de escritorio --- */
QTableView, QListView, QTreeView {
    font-size: 12px;
    gridline-color: $borde;
    border: 1px solid $borde;
    border-radius: 2px;
}
QHeaderView::section {
    background-color: $panel;
    border: none;
    border-right: 1px solid $borde;
    border-bottom: 1px solid $borde;
    padding: 3px 6px;
    font-size: 11px;
    font-weight: 700;
}
QScrollBar:vertical { width: 12px; }
QScrollBar:horizontal { height: 12px; }

/* --- barra de estado y de comandos: el cromo que dice «programa» --- */
QWidget#barraComandos {
    background-color: $panel;
    border-bottom: 1px solid $borde;
}
QWidget#barraEstado {
    background-color: $panel;
    border-top: 1px solid $borde;
}
QLabel#barraEstadoTexto { color: $tenue; font-size: 11px; }
QPushButton#comandoBarra {
    border: none;
    background: transparent;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#comandoBarra:hover { background-color: $acento_suave; border-radius: 3px; }
"""


def hoja_v3(tema: str | None = None) -> str:
    return Template(PLANTILLA).substitute(theme.palette(tema))
