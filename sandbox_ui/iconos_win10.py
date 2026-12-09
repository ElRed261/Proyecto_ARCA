"""Iconos de línea al estilo de Windows 10 (kit K4 de Justinmind).

Trazo de 1,5 px, extremos redondeados, rejilla de 24 y monocromo. Se dibujan con
QPainter: así no dependen de la fuente instalada y no aparecen cuadrados vacíos.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

GRIS = "#605e5c"
AZUL = "#0078d4"


def _lienzo(tam: int) -> tuple[QPixmap, QPainter]:
    escala = 2  # se dibuja al doble y se escala: trazo nítido en pantalla
    pm = QPixmap(tam * escala, tam * escala)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(escala, escala)
    return pm, p


def _pluma(color: str, grosor: float = 1.5) -> QPen:
    pluma = QPen(QColor(color))
    pluma.setWidthF(grosor)
    pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
    pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pluma


def dibujar(nombre: str, color: str = GRIS, tam: int = 24) -> QPixmap:
    pm, p = _lienzo(tam)
    p.setPen(_pluma(color))
    u = tam / 24.0  # unidad de la rejilla

    if nombre == "panel":
        # ventana: marco y barra superior
        p.drawRoundedRect(QRectF(3 * u, 4 * u, 18 * u, 16 * u), 2 * u, 2 * u)
        p.drawLine(QPointF(3 * u, 9 * u), QPointF(21 * u, 9 * u))
    elif nombre == "lista":
        for i in range(3):
            y = (6 + i * 6) * u
            p.drawLine(QPointF(9 * u, y), QPointF(20 * u, y))
            p.drawEllipse(QPointF(5 * u, y), 1.2 * u, 1.2 * u)
    elif nombre == "calendario":
        p.drawRoundedRect(QRectF(3 * u, 5 * u, 18 * u, 16 * u), 2 * u, 2 * u)
        p.drawLine(QPointF(3 * u, 10 * u), QPointF(21 * u, 10 * u))
        for x in (8, 16):
            p.drawLine(QPointF(x * u, 3 * u), QPointF(x * u, 7 * u))
    elif nombre == "documento":
        camino = QPainterPath()
        camino.moveTo(5 * u, 3 * u)
        camino.lineTo(14 * u, 3 * u)
        camino.lineTo(19 * u, 8 * u)
        camino.lineTo(19 * u, 21 * u)
        camino.lineTo(5 * u, 21 * u)
        camino.closeSubpath()
        p.drawPath(camino)
        p.drawLine(QPointF(14 * u, 3 * u), QPointF(14 * u, 8 * u))
        p.drawLine(QPointF(14 * u, 8 * u), QPointF(19 * u, 8 * u))
    elif nombre == "transformar":
        p.drawLine(QPointF(4 * u, 9 * u), QPointF(19 * u, 9 * u))
        p.drawLine(QPointF(15 * u, 5 * u), QPointF(19 * u, 9 * u))
        p.drawLine(QPointF(15 * u, 13 * u), QPointF(19 * u, 9 * u))
        p.drawLine(QPointF(20 * u, 16 * u), QPointF(5 * u, 16 * u))
        p.drawLine(QPointF(9 * u, 12 * u), QPointF(5 * u, 16 * u))
        p.drawLine(QPointF(9 * u, 20 * u), QPointF(5 * u, 16 * u))
    elif nombre == "ajustes":
        p.drawEllipse(QPointF(12 * u, 12 * u), 3.2 * u, 3.2 * u)
        p.drawEllipse(QPointF(12 * u, 12 * u), 7.5 * u, 7.5 * u)
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0),
                       (-0.7, -0.7), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7)):
            p.drawLine(QPointF(12 * u + dx * 7.5 * u, 12 * u + dy * 7.5 * u),
                       QPointF(12 * u + dx * 10.5 * u, 12 * u + dy * 10.5 * u))
    elif nombre == "chevron":
        p.drawLine(QPointF(9 * u, 6 * u), QPointF(15 * u, 12 * u))
        p.drawLine(QPointF(15 * u, 12 * u), QPointF(9 * u, 18 * u))
    p.end()
    return pm


def icono(nombre: str, color: str = GRIS, tam: int = 24) -> QIcon:
    return QIcon(dibujar(nombre, color, tam))


# Códigos de la fuente Segoe MDL2 Assets (la que trae el kit de Justinmind).
MDL2 = {
    "panel": "\ue80f", "lista": "\uea37", "calendario": "\ue787",
    "documento": "\ue8a5", "transformar": "\ue895", "ajustes": "\ue713",
    "chevron": "\ue76c", "carpeta": "\ue8b7", "calcular": "\ue8ef",
    "guardar": "\ue74e", "nube": "\ue9ca", "persona": "\ue77b",
    "pagina": "\ue7c3",
    "editar": "\ue70f", "reloj": "\ue81c",
}
RUTA_FUENTE = "/home/stward/.local/share/oms-design/SegoeMDL2Assets.ttf"
_familia: str | None = None


def familia_mdl2() -> str | None:
    """Registra Segoe MDL2 Assets si está disponible; None si no."""
    global _familia
    if _familia is not None:
        return _familia or None
    from pathlib import Path

    from PySide6.QtGui import QFontDatabase

    if not Path(RUTA_FUENTE).exists():
        _familia = ""
        return None
    ident = QFontDatabase.addApplicationFont(RUTA_FUENTE)
    familias = QFontDatabase.applicationFontFamilies(ident) if ident >= 0 else []
    _familia = familias[0] if familias else ""
    return _familia or None


def glifo(nombre: str, color: str = GRIS, tam: int = 20):
    """Icono desde la fuente MDL2; None si la fuente no esta instalada."""
    familia = familia_mdl2()
    codigo = MDL2.get(nombre)
    if not familia or not codigo:
        return None
    from PySide6.QtGui import QFont

    pm, p = _lienzo(tam)
    fuente = QFont(familia)
    fuente.setPixelSize(int(tam * 0.8))
    p.setFont(fuente)
    p.setPen(QColor(color))
    p.drawText(QRectF(0, 0, tam, tam), Qt.AlignmentFlag.AlignCenter, codigo)
    p.end()
    return QIcon(pm)


ICONO_DE_MODULO = {
    "Panel": "panel",
    "Sinóptico": "lista",
    "Auditoría": "calendario",
    "Resumen": "documento",
    "Transformar": "transformar",
    "Configuración": "ajustes",
}
