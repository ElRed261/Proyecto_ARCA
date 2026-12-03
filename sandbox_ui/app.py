"""Sandbox de UI/UX — corre aparte, no toca `oms_ui/`.

    QT_QPA_PLATFORM=offscreen .venv-gil/bin/python sandbox_ui/app.py
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from sandbox_ui import theme2 as T

SERIE = ["30.2", "31.0", "30.6", "31.4", "30.8", "29.9", "30.1", "31.6",
         "30.9", "31.2", "30.4", "30.0", "31.8", "30.7", "30.3", "31.1"]


def _q(texto: str, px: int, peso: int = 500, color: str | None = None) -> QLabel:
    etiqueta = QLabel(texto)
    etiqueta.setStyleSheet(
        f"color: {color or T.BASE['texto']}; font-size: {px}px;"
        f" font-weight: {peso}; background: transparent;"
    )
    return etiqueta


class Tarjeta(QFrame):
    """Tarjeta sin borde: se define por su fondo, su radio y su aire."""

    def __init__(self, parent=None, *, fondo: str | None = None) -> None:
        super().__init__(parent)
        color = fondo or T.BASE["superficie"]
        self.setStyleSheet(
            f"QFrame {{ background: {color};"
            f" border-radius: {T.RADIO['tarjeta']}px; border: none; }}"
        )


class Cifra(Tarjeta):
    """Un número grande con su rótulo arriba y su unidad al lado."""

    def __init__(self, rotulo: str, valor: str, unidad: str = "", parent=None) -> None:
        super().__init__(parent)
        caja = QVBoxLayout(self)
        caja.setContentsMargins(22, 18, 22, 20)
        caja.setSpacing(10)
        caja.addWidget(_q(rotulo.upper(), T.TIPO["rotulo"], 700, T.BASE["tenue"]))
        fila = QHBoxLayout()
        fila.setSpacing(4)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.addWidget(_q(valor, T.TIPO["dato"], 800))
        if unidad:
            pie = _q(unidad, T.TIPO["cuerpo"], 600, T.BASE["tenue"])
            fila.addWidget(pie, 0, Qt.AlignmentFlag.AlignBottom)
        fila.addStretch(1)
        caja.addLayout(fila)


class Grafico(QWidget):
    """Serie única en un tono: nada compite con el dato."""

    def __init__(self, datos: list[float], parent=None) -> None:
        super().__init__(parent)
        self.datos = datos
        self.setMinimumHeight(260)

    def paintEvent(self, _event) -> None:  # noqa: N802 - API de Qt
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.fillRect(self.rect(), QColor(T.BASE["superficie"]))
        if len(self.datos) < 2:
            return

        izq, der, arr, aba = 44, 16, 18, 34
        caja = QRectF(izq, arr, self.width() - izq - der, self.height() - arr - aba)
        menor, mayor = min(self.datos), max(self.datos)
        rango = (mayor - menor) or 1.0

        # rejilla horizontal tenue, sin verticales
        pintor.setPen(QPen(QColor(T.BASE["borde_fino"]), 1, Qt.PenStyle.DotLine))
        for paso in range(4):
            y = caja.top() + caja.height() * paso / 3
            pintor.drawLine(QPointF(caja.left(), y), QPointF(caja.right(), y))
            valor = mayor - rango * paso / 3
            pintor.setPen(QColor(T.BASE["tenue"]))
            pintor.setFont(QFont("", 9))
            pintor.drawText(
                QRectF(0, y - 8, izq - 8, 16),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                f"{valor:.1f}" if rango < 3 else f"{valor:.0f}",
            )
            pintor.setPen(QPen(QColor(T.BASE["borde_fino"]), 1, Qt.PenStyle.DotLine))

        puntos = []
        for indice, valor in enumerate(self.datos):
            x = caja.left() + caja.width() * indice / (len(self.datos) - 1)
            y = caja.bottom() - (valor - menor) / rango * caja.height()
            puntos.append(QPointF(x, y))

        # área suave del mismo tono
        area = QPainterPath()
        area.moveTo(puntos[0])
        for punto in puntos[1:]:
            area.lineTo(punto)
        area.lineTo(QPointF(puntos[-1].x(), caja.bottom()))
        area.lineTo(QPointF(puntos[0].x(), caja.bottom()))
        relleno = QColor(T.BASE["acento"])
        relleno.setAlpha(28)
        pintor.setPen(Qt.PenStyle.NoPen)
        pintor.setBrush(relleno)
        pintor.drawPath(area)

        # línea del acento, 2px
        pintor.setBrush(Qt.BrushStyle.NoBrush)
        pintor.setPen(QPen(QColor(T.BASE["acento"]), 2))
        camino = QPainterPath()
        camino.moveTo(puntos[0])
        for punto in puntos[1:]:
            camino.lineTo(punto)
        pintor.drawPath(camino)

        # punto final marcado
        pintor.setPen(QPen(QColor(T.BASE["superficie"]), 2))
        pintor.setBrush(QColor(T.BASE["acento"]))
        pintor.drawEllipse(puntos[-1], 4, 4)

        # días
        pintor.setPen(QColor(T.BASE["tenue"]))
        pintor.setFont(QFont("", 9))
        for indice in range(len(self.datos)):
            x = caja.left() + caja.width() * indice / (len(self.datos) - 1)
            pintor.drawText(
                QRectF(x - 10, caja.bottom() + 6, 20, 14),
                Qt.AlignmentFlag.AlignCenter, str(indice + 1),
            )


class PantallaResumen(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        caja = QVBoxLayout(self)
        caja.setContentsMargins(34, 28, 34, 28)
        caja.setSpacing(T.ESPACIO[3])

        # --- cabecera: título grande, subtítulo, período a la derecha ---
        cabecera = QHBoxLayout()
        izq = QVBoxLayout()
        izq.setSpacing(6)
        izq.addWidget(_q("Estación Central 78486", T.TIPO["hero"], 800))
        izq.addWidget(_q("Resumen mensual · septiembre 2026",
                         T.TIPO["cuerpo"], 500, T.BASE["texto_medio"]))
        cabecera.addLayout(izq)
        cabecera.addStretch(1)
        boton = QPushButton("Cargar mes")
        boton.setCursor(Qt.CursorShape.PointingHandCursor)
        boton.setStyleSheet(
            f"QPushButton {{ background: {T.BASE['acento']}; color: white;"
            f" border: none; border-radius: 10px; padding: 12px 22px;"
            f" font-size: {T.TIPO['cuerpo']}px; font-weight: 700; }}"
            f"QPushButton:hover {{ background: {T.BASE['acento_hover']}; }}"
        )
        cabecera.addWidget(boton, 0, Qt.AlignmentFlag.AlignBottom)
        caja.addLayout(cabecera)

        # --- cifras: cuatro, sin bordes, sobre el fondo ---
        fila = QHBoxLayout()
        fila.setSpacing(T.ESPACIO[2])
        for rotulo, valor, unidad in (
            ("Máxima", "36.0", "°C"), ("Mínima", "24.8", "°C"),
            ("Promedio", "30.2", "°C"), ("Lluvia del mes", "118.4", "mm"),
        ):
            fila.addWidget(Cifra(rotulo, valor, unidad))
        caja.addLayout(fila)

        # --- gráfica en su panel, con aire interno ---
        panel = Tarjeta(fondo=T.BASE["superficie"])
        dentro = QVBoxLayout(panel)
        dentro.setContentsMargins(24, 20, 24, 18)
        dentro.setSpacing(14)
        encabezado = QHBoxLayout()
        encabezado.addWidget(_q("Temperatura promedio por día", T.TIPO["seccion"], 700))
        encabezado.addStretch(1)
        punto = QLabel("●")
        punto.setStyleSheet(f"color: {T.BASE['acento']}; font-size: 10px; background: none;")
        encabezado.addWidget(punto)
        encabezado.addWidget(
            _q("Promedio diario", T.TIPO["rotulo"], 600, T.BASE["texto_medio"])
        )
        dentro.addLayout(encabezado)
        dentro.addWidget(Grafico([float(v) for v in SERIE]), 1)
        caja.addWidget(panel, 1)


class Riel(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(84)
        self.setStyleSheet(f"background: {T.BASE['superficie']};")
        caja = QVBoxLayout(self)
        caja.setContentsMargins(14, 22, 14, 22)
        caja.setSpacing(10)
        marca = _q("◉", 26, 800, T.BASE["acento"])
        marca.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caja.addWidget(marca)
        caja.addSpacing(18)
        for icono, clave, activo in (
            ("▤", "resumen", True), ("≋", "sinoptico", False),
            ("☑", "auditoria", False), ("⇄", "transformar", False),
        ):
            boton = QLabel(icono)
            color = T.MODULOS[clave] if activo else T.BASE["tenue"]
            fondo = T.BASE["acento_suave"] if activo else "transparent"
            boton.setAlignment(Qt.AlignmentFlag.AlignCenter)
            boton.setFixedHeight(46)
            boton.setStyleSheet(
                f"color: {color}; background: {fondo}; border-radius: 10px;"
                f" font-size: 20px;"
            )
            caja.addWidget(boton)
        caja.addStretch(1)


class Ventana(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("OMS · sandbox de diseño")
        self.resize(1440, 900)
        self.setStyleSheet(f"background: {T.BASE['fondo']};")
        fila = QHBoxLayout(self)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(0)
        fila.addWidget(Riel())
        fila.addWidget(PantallaResumen(), 1)


def main() -> int:
    app = QApplication(sys.argv)
    ventana = Ventana()
    destino = os.environ.get("OMS_SANDBOX_CAPTURE")
    if destino:
        ventana.show()
        app.processEvents()
        ventana.grab().save(destino)
        return 0
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
