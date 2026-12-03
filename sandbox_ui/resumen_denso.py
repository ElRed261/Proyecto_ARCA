"""Resumen en clave de escritorio: datos primero, gráfica pequeña, sin tarjetas.

Lo que hace que el Resumen se sienta «web» es el título hero, cuatro tarjetas
flotantes y un panel blanco enorme. Acá: barra de contexto, franja de cifras
separadas por hairlines y la tabla como vista principal.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

PALETA = {
    "texto": "#0d1b2a", "medio": "#4a5b70", "tenue": "#7b8a9d",
    "acento": "#034885", "suave": "#e8eff6", "linea": "#dfe6ee",
}

FILAS = [
    ("01", "31.2", "24.8", "28.0", "1014.6", "0.4", "6.8", "54.7"),
    ("02", "32.0", "25.1", "28.6", "1014.1", "0.0", "5.8", "46.6"),
    ("03", "30.8", "24.4", "27.6", "1013.9", "12.6", "7.4", "59.5"),
    ("04", "31.6", "25.0", "28.3", "1013.5", "3.1", "6.2", "49.8"),
    ("05", "32.4", "25.4", "28.9", "1013.2", "0.0", "5.1", "41.0"),
    ("06", "31.0", "24.9", "27.9", "1012.8", "7.8", "8.9", "71.4"),
]
COLUMNAS = ("DÍA", "T. MÁX", "T. MÍN", "T. MED", "PRESIÓN", "LLUVIA",
            "VIENTO", "RECORRIDO")


class MiniGrafico(QWidget):
    """Una sola serie, sin rejilla vertical y con los días marcados."""

    def __init__(self, datos: list[float]) -> None:
        super().__init__()
        self.datos = datos
        self.setFixedHeight(150)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#ffffff"))
        if len(self.datos) < 2:
            return
        izq, der, arr, aba = 34, 8, 8, 20
        caja = QRectF(izq, arr, self.width() - izq - der, self.height() - arr - aba)
        menor, mayor = min(self.datos), max(self.datos)
        rango = (mayor - menor) or 1.0
        p.setPen(QPen(QColor(PALETA["linea"]), 1, Qt.PenStyle.DotLine))
        for paso in range(3):
            y = caja.top() + caja.height() * paso / 2
            p.drawLine(QPointF(caja.left(), y), QPointF(caja.right(), y))
        puntos = [QPointF(caja.left() + caja.width() * i / (len(self.datos) - 1),
                          caja.bottom() - (v - menor) / rango * caja.height())
                  for i, v in enumerate(self.datos)]
        area = QPainterPath()
        area.moveTo(puntos[0])
        for punto in puntos[1:]:
            area.lineTo(punto)
        area.lineTo(QPointF(puntos[-1].x(), caja.bottom()))
        area.lineTo(QPointF(puntos[0].x(), caja.bottom()))
        relleno = QColor(PALETA["acento"])
        relleno.setAlpha(26)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(relleno)
        p.drawPath(area)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(PALETA["acento"]), 2))
        camino = QPainterPath()
        camino.moveTo(puntos[0])
        for punto in puntos[1:]:
            camino.lineTo(punto)
        p.drawPath(camino)
        p.setPen(QColor(PALETA["tenue"]))
        p.setFont(QFont("", 8))
        for i in range(len(self.datos)):
            x = caja.left() + caja.width() * i / (len(self.datos) - 1)
            p.drawText(QRectF(x - 8, caja.bottom() + 3, 16, 12),
                       Qt.AlignmentFlag.AlignCenter, str(i + 1))


class ResumenDenso(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        caja = QVBoxLayout(self)
        caja.setContentsMargins(14, 10, 14, 10)
        caja.setSpacing(10)

        # --- barra de contexto de la vista (no un título hero) ---
        barra = QHBoxLayout()
        barra.setSpacing(10)
        titulo = QLabel("Central 78486 · septiembre 2026")
        titulo.setStyleSheet(
            f"font-size: 13px; font-weight: 800; color: {PALETA['texto']};"
        )
        barra.addWidget(titulo)
        barra.addStretch(1)
        for texto in ("Cargar mes", "Gráficas PDF", "Exportar"):
            boton = QPushButton(texto)
            barra.addWidget(boton)
        caja.addLayout(barra)

        # --- franja de cifras: números grandes separados por hairlines ---
        franja = QWidget()
        franja.setStyleSheet(
            f"background: #ffffff; border: 1px solid {PALETA['linea']};"
            " border-radius: 12px;"
        )
        fila = QHBoxLayout(franja)
        fila.setContentsMargins(18, 12, 18, 14)
        fila.setSpacing(0)
        for indice, (rotulo, valor, unidad) in enumerate((
            ("MÁXIMA", "36.0", "°C"), ("MÍNIMA", "24.8", "°C"),
            ("PROMEDIO", "30.2", "°C"), ("LLUVIA", "118.4", "mm"),
            ("DÍAS CON DATO", "31", ""),
        )):
            if indice:
                separador = QWidget()
                separador.setFixedWidth(1)
                separador.setStyleSheet(f"background: {PALETA['linea']};")
                fila.addWidget(separador)
            celda = QVBoxLayout()
            celda.setSpacing(2)
            etiqueta = QLabel(rotulo)
            etiqueta.setStyleSheet(
                f"font-size: 10px; font-weight: 800; color: {PALETA['tenue']};"
            )
            celda.addWidget(etiqueta)
            linea_valor = QHBoxLayout()
            linea_valor.setSpacing(3)
            numero = QLabel(valor)
            numero.setStyleSheet(
                f"font-size: 22px; font-weight: 800; color: {PALETA['texto']};"
            )
            linea_valor.addWidget(numero)
            if unidad:
                sufijo = QLabel(unidad)
                sufijo.setStyleSheet(
                    f"font-size: 11px; font-weight: 600; color: {PALETA['tenue']};"
                )
                linea_valor.addWidget(sufijo, 0, Qt.AlignmentFlag.AlignBottom)
            linea_valor.addStretch(1)
            celda.addLayout(linea_valor)
            contenedor = QWidget()
            contenedor.setLayout(celda)
            fila.addWidget(contenedor, 1)
        caja.addWidget(franja)

        # --- la tabla es la vista principal ---
        tabla = QTableWidget(len(FILAS), len(COLUMNAS))
        tabla.setHorizontalHeaderLabels(COLUMNAS)
        tabla.verticalHeader().setVisible(False)
        tabla.setShowGrid(False)
        tabla.verticalHeader().setDefaultSectionSize(24)
        tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        tabla.setStyleSheet(
            "QTableWidget { background: #ffffff;"
            f" border: 1px solid {PALETA['linea']}; border-radius: 12px;"
            " gridline-color: transparent; }"
            "QTableWidget::item { padding: 4px 8px;"
            f" border-bottom: 1px solid {PALETA['linea']}; }}"
            "QHeaderView::section { background: transparent; border: none;"
            f" border-bottom: 1px solid {PALETA['linea']}; color: {PALETA['tenue']};"
            " font-size: 10px; font-weight: 800; padding: 6px 8px; }"
        )
        cabecera = tabla.horizontalHeader()
        cabecera.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for fila_idx, valores in enumerate(FILAS):
            for columna, valor in enumerate(valores):
                celda = QTableWidgetItem(valor)
                alinear = (Qt.AlignmentFlag.AlignLeft if columna == 0
                           else Qt.AlignmentFlag.AlignRight)
                celda.setTextAlignment(alinear | Qt.AlignmentFlag.AlignVCenter)
                tabla.setItem(fila_idx, columna, celda)
        caja.addWidget(tabla, 1)

        # --- gráfica chica al pie, no un panel enorme ---
        panel = QWidget()
        panel.setStyleSheet(
            f"background: #ffffff; border: 1px solid {PALETA['linea']};"
            " border-radius: 12px;"
        )
        dentro = QVBoxLayout(panel)
        dentro.setContentsMargins(14, 10, 14, 10)
        dentro.setSpacing(6)
        rotulo = QLabel("Temperatura media por día")
        rotulo.setStyleSheet(
            f"font-size: 11px; font-weight: 800; color: {PALETA['tenue']};"
        )
        dentro.addWidget(rotulo)
        dentro.addWidget(MiniGrafico([28.0, 28.6, 27.6, 28.3, 28.9, 27.9]))
        caja.addWidget(panel)
