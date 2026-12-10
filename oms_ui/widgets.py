"""Shared widgets that need behaviour plain Qt does not give us.

``StyledComboBox`` exists because a QComboBox popup is built from Qt's
private container — a top-level QFrame the stylesheet selectors cannot
reach — and, being a child of the combo, it inherits the combo's
``selection-background-color`` QSS rule. The result was the dark band the
owner kept seeing along the popup's top and bottom edges plus the harsh
default blue highlight. The container only becomes reachable once the
popup is live, so the styling happens in ``showPopup``.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QPainter, QPalette
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QLabel, QPushButton, QVBoxLayout, QWidget,
)

#: object name the popup container gets so its rule only targets the popup.
POPUP_OBJECT_NAME = "omsComboPopup"

#: the flat, light surface the popup shares with the rest of the app.
POPUP_CONTAINER_QSS = (
    f"QFrame#{POPUP_OBJECT_NAME} {{ background-color: $superficie;"
    " border: 1px solid $borde; border-radius: 0; }"
    # the paging scroller Qt adds for long lists is a child widget; without
    # this it keeps the style's grey band at the bottom of the popup.
    f"QFrame#{POPUP_OBJECT_NAME} QWidget {{ background-color: $superficie; }}"
)

def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado (S1)."""
    from string import Template

    from oms_ui import theme as _theme

    return Template(plantilla).substitute(_theme.palette_actual())

_SURFACE = "$superficie"
_INK = "$texto_alt"
_SELECTION = "$borde"


class StyledComboBox(QComboBox):
    """A combo whose popup matches the app's flat, light surface."""

    def showPopup(self) -> None:
        super().showPopup()
        container = self.view().window()
        container.setObjectName(POPUP_OBJECT_NAME)
        container.setStyleSheet(_qss(POPUP_CONTAINER_QSS))
        if isinstance(container, QFrame):
            # the container is a QFrame: drop the style's own frame so no
            # second border paints outside ours
            container.setFrameShape(QFrame.Shape.NoFrame)
        view = self.view()
        palette = view.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor(_SURFACE))
        palette.setColor(QPalette.ColorRole.Text, QColor(_INK))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(_SELECTION))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(_INK))
        view.setPalette(palette)
        view.viewport().setPalette(palette)
        view.viewport().update()


class Franja(QWidget):
    """Regla corta centrada bajo un rótulo (patrón del sandbox).

    De borde a borde haría que los encabezados vecinos se leyeran como una
    sola tira; centrada y más corta que la caja de texto, marca a qué campo
    pertenece cada rótulo.
    """

    def __init__(self, color: str, alto: int = 2, proporcion: float = 0.6,
                 parent=None) -> None:
        super().__init__(parent)
        self.color = color
        self.proporcion = proporcion
        self.setFixedHeight(alto)

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        pintor = QPainter(self)
        ancho = max(8, int(self.width() * self.proporcion))
        x = (self.width() - ancho) // 2
        pintor.fillRect(x, 0, ancho, self.height(), QColor(self.color))
        pintor.end()


def encabezado_con_franja(texto: str, rol_color: str,
                          rol_texto: str = "texto") -> QWidget:
    """Encabezado de grupo del sandbox: rótulo transparente centrado con la
    franja corta (60 %) del acento de su vista debajo, centrada."""
    label = QLabel(texto)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setWordWrap(True)
    label.setStyleSheet(_qss(
        f"background: transparent; border: none; color: ${rol_texto};"
        "font-size: 11px; font-weight: 600; padding: 4px 2px;"
    ))
    holder = QWidget()
    holder.setStyleSheet("background: transparent; border: none;")
    lay = QVBoxLayout(holder)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(1)
    lay.addStretch(1)
    lay.addWidget(label)
    lay.addWidget(Franja(_qss(f"${rol_color}"), proporcion=0.6))
    lay.addStretch(1)
    return holder


#: Alto del botón de cabecera (medida del kit: 32 px).
ALTO_BOTON_CABECERA = 32

#: Acento -> (base, hover, presionado) para los estados del primario.
_ACENTOS_BOTON = {
    "acento": ("acento", "acento_hover", "azul_oscuro_presionado"),
    "azul_oscuro": ("azul_oscuro", "azul_oscuro_hover", "azul_oscuro_presionado"),
    "teal": ("teal", "teal_hover", "teal_presionado"),
    "rust": ("rust", "naranja_alt", "naranja_fuerte"),
    "verde": ("verde", "verde_hover", "verde_presionado"),
    "violeta": ("violeta", "violeta", "violeta_presionado"),
}


def boton_cabecera(texto: str, primario: bool = False,
                   rol: str = "acento") -> QPushButton:
    """Acción de cabecera con el estándar del kit, igual en todos los módulos.

    32 px de alto, esquina recta, relleno ``0 18px``, tipografía Base 15 px
    peso normal y estados propios. El primario lleva el acento de su módulo;
    el secundario es el botón estándar (gris con borde de 2 px).
    """
    from oms_ui import theme as _theme

    base, hover, presionado = _ACENTOS_BOTON.get(rol, _ACENTOS_BOTON["acento"])
    boton = QPushButton(texto)
    boton.setCursor(Qt.CursorShape.PointingHandCursor)
    boton.setFixedHeight(ALTO_BOTON_CABECERA)
    if primario:
        boton.setProperty("primary", "true")
        boton.setStyleSheet(_qss(
            f"QPushButton {{ background: ${base}; color: $sobre_acento;"
            " border: none; border-radius: 0; padding: 0 18px;"
            " font-size: 15px; font-weight: 400; }"
            f"QPushButton:hover {{ background: ${hover}; }}"
            f"QPushButton:pressed {{ background: ${presionado}; }}"
            "QPushButton:disabled { background: $borde; color: $tenue; }"
        ))
    else:
        boton.setStyleSheet(_qss(
            "QPushButton { background: $borde; color: $texto;"
            " border: 2px solid $borde_boton; border-radius: 0;"
            " padding: 0 18px; font-size: 15px; font-weight: 400; }"
            "QPushButton:hover { background: $boton_hover; }"
            "QPushButton:pressed { background: $borde; border-color: $texto; }"
        ))
    _ = _theme.palette_actual()  # valida que la paleta esté aplicada
    return boton


__all__ = ["ALTO_BOTON_CABECERA", "POPUP_CONTAINER_QSS", "POPUP_OBJECT_NAME",
           "Franja", "StyledComboBox", "boton_cabecera",
           "encabezado_con_franja"]
