"""Depth de Windows 10 (Guía 11: Depth 4 / 8 / 16 / 64) para el programa real.

QSS no tiene `box-shadow`, así que la elevación se aplica con
`QGraphicsDropShadowEffect`. Port de `sandbox_ui/elevacion.py`.
"""

from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QWidget

#: nivel -> (difuminado, desplazamiento, alfa)
PROFUNDIDAD: dict[int, tuple[int, int, int]] = {
    4: (6, 1, 40),
    8: (10, 2, 50),
    16: (18, 4, 60),
    64: (40, 8, 80),
}


def elevar(widget: QWidget, nivel: int = 4, oscuro: bool = False) -> QWidget:
    """Aplica la sombra del nivel pedido. Acepta 4, 8, 16 o 64."""
    difuminado, desplazamiento, alfa = PROFUNDIDAD[nivel]
    efecto = QGraphicsDropShadowEffect(widget)
    efecto.setBlurRadius(difuminado)
    efecto.setOffset(0, desplazamiento)
    efecto.setColor(QColor(0, 0, 0, alfa + (18 if oscuro else 0)))
    widget.setGraphicsEffect(efecto)
    return widget
