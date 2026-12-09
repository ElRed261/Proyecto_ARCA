"""Profundidad de Windows 10 (Guía 11: Depth 4 / 8 / 16 / 64).

QSS no tiene `box-shadow`, así que la elevación se aplica con
`QGraphicsDropShadowEffect`. El kit sólo eleva lo que flota: los mosaicos, las
filas señaladas, los menús y las barras de comando. Las superficies planas no
llevan sombra.
"""

from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QWidget

from sandbox_ui.win10 import PROFUNDIDAD


def elevar(widget: QWidget, nivel: int = 4, oscuro: bool = False) -> QWidget:
    """Aplica la sombra del nivel pedido. Acepta 4, 8, 16 o 64."""
    difuminado, desplazamiento, alfa = PROFUNDIDAD[nivel]
    efecto = QGraphicsDropShadowEffect(widget)
    efecto.setBlurRadius(difuminado)
    efecto.setOffset(0, desplazamiento)
    # La sombra no puede ser negra pura sobre fondo oscuro: no se leería.
    efecto.setColor(QColor(0, 0, 0, alfa + (18 if oscuro else 0)))
    widget.setGraphicsEffect(efecto)
    return widget


NIVELES = tuple(PROFUNDIDAD)
