"""Resumen reconstruido en Adwaita: conmutador de vistas, una acción y una lista.

Nada de título hero, nada de tarjetas apiladas: cabecera de vista, conmutador
`linked` (patrón Adwaita), acción primaria única y una **boxed list** con las
filas separadas por hairlines.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

P = {
    "texto": "#0d1b2a", "medio": "#4a5b70", "tenue": "#7b8a9d",
    "violeta": "#7c3aed", "violeta_suave": "#f3e8ff", "violeta_borde": "#e9d5ff",
    "linea": "#e3eaf2", "superficie": "#ffffff", "hover": "#f6f9fc",
}

RESUMENES = [
    ("08/2025", "78486", "31 días", "Hoy 09:12"),
    ("06/2025", "78486", "30 días", "Ayer 18:40"),
]


class Fila(QFrame):
    """Una fila de la boxed list: sin caja propia, sólo separador inferior."""

    def __init__(self, periodo: str, estacion: str, dias: str, cuando: str,
                 ultima: bool = False) -> None:
        super().__init__()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            "QFrame { background: transparent;"
            + ("" if ultima else f" border-bottom: 1px solid {P['linea']};")
            + " }"
        )
        fila = QHBoxLayout(self)
        fila.setContentsMargins(16, 11, 12, 11)
        fila.setSpacing(14)
        periodo_lbl = QLabel(periodo)
        periodo_lbl.setFixedWidth(64)
        periodo_lbl.setStyleSheet(
            f"font-size: 12px; font-weight: 800; color: {P['violeta']};"
        )
        fila.addWidget(periodo_lbl)
        columna = QVBoxLayout()
        columna.setSpacing(1)
        nombre = QLabel(f"Estación {estacion}")
        nombre.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {P['texto']};")
        detalle = QLabel(f"{dias} analizados · {cuando}")
        detalle.setStyleSheet(f"font-size: 11px; color: {P['tenue']};")
        columna.addWidget(nombre)
        columna.addWidget(detalle)
        fila.addLayout(columna)
        fila.addStretch(1)
        quitar = QPushButton("Quitar")
        quitar.setCursor(Qt.CursorShape.PointingHandCursor)
        quitar.setStyleSheet(
            "QPushButton { border: none; background: transparent;"
            f" color: {P['tenue']}; font-size: 12px; padding: 4px 10px;"
            " border-radius: 7px; }"
            f"QPushButton:hover {{ background: #fdecec; color: #b42318; }}"
        )
        fila.addWidget(quitar)
        chevron = QLabel("›")
        chevron.setStyleSheet(f"font-size: 16px; color: {P['tenue']};")
        fila.addWidget(chevron)


class ResumenAdwaita(QWidget):
    def _elegir_vista(self, activa: str) -> None:
        """Marca la pestaña activa con color y línea inferior, sin botón."""
        for texto, boton in getattr(self, "pestanas", {}).items():
            on = texto == activa
            boton.setStyleSheet(
                "QPushButton { border: none; background: transparent;"
                f" color: {P['violeta'] if on else P['tenue']};"
                f" padding: 8px 2px {7 if on else 6}px 2px; font-size: 12px;"
                f" font-weight: {800 if on else 600};"
                + (f" border-bottom: 2px solid {P['violeta']};" if on else "")
                + " }"
                f"QPushButton:hover {{ color: {P['violeta']}; }}"
            )

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        caja = QVBoxLayout(self)
        caja.setContentsMargins(18, 14, 18, 14)
        caja.setSpacing(14)

        # --- cabecera de la vista: título moderado + acción primaria única ---
        cabecera = QHBoxLayout()
        cabecera.setSpacing(10)
        titulo = QLabel("Resumen mensual")
        titulo.setStyleSheet(f"font-size: 15px; font-weight: 800; color: {P['texto']};")
        cabecera.addWidget(titulo)
        cabecera.addStretch(1)
        mas = QPushButton("⋯")
        mas.setFixedWidth(34)
        mas.setCursor(Qt.CursorShape.PointingHandCursor)
        mas.setStyleSheet(
            "QPushButton { border: 1px solid " + P["linea"] + ";"
            f" background: {P['superficie']}; border-radius: 8px;"
            " padding: 6px 0; font-size: 14px; }"
            f"QPushButton:hover {{ background: {P['hover']}; }}"
        )
        cabecera.addWidget(mas)
        cargar = QPushButton("Cargar mes")
        cargar.setCursor(Qt.CursorShape.PointingHandCursor)
        cargar.setStyleSheet(
            f"QPushButton {{ background: {P['violeta']}; color: white; border: none;"
            " border-radius: 8px; padding: 7px 16px; font-size: 13px;"
            " font-weight: 700; }"
            f"QPushButton:hover {{ background: #6d28d9; }}"
        )
        cabecera.addWidget(cargar)
        caja.addLayout(cabecera)

        # --- pestañas de vista: texto con línea inferior, NO botones que
        # quedan presionados. La activa se marca con color y subrayado.
        pestanas = QWidget()
        pestanas.setStyleSheet(
            f"QWidget {{ background: transparent;"
            f" border-bottom: 1px solid {P['linea']}; }}"
        )
        fila = QHBoxLayout(pestanas)
        fila.setContentsMargins(2, 0, 0, 0)
        fila.setSpacing(22)
        self.pestanas: dict[str, QPushButton] = {}
        for indice, texto in enumerate(("Historial", "Tabla", "Gráficos")):
            boton = QPushButton(texto)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setFlat(True)
            boton.clicked.connect(lambda _=False, t=texto: self._elegir_vista(t))
            fila.addWidget(boton)
            self.pestanas[texto] = boton
        fila.addStretch(1)
        caja.addWidget(pestanas)
        self._elegir_vista("Historial")

        # --- boxed list: una sola caja, filas con hairline ---
        lista = QFrame()
        lista.setStyleSheet(
            f"QFrame#listaResumenes {{ background: {P['superficie']};"
            f" border: 1px solid {P['linea']}; border-radius: 12px; }}"
        )
        lista.setObjectName("listaResumenes")
        dentro = QVBoxLayout(lista)
        dentro.setContentsMargins(0, 0, 0, 0)
        dentro.setSpacing(0)
        for indice, (periodo, estacion, dias, cuando) in enumerate(RESUMENES):
            dentro.addWidget(Fila(periodo, estacion, dias, cuando,
                                  ultima=indice == len(RESUMENES) - 1))
        caja.addWidget(lista)
        caja.addStretch(1)

        # --- pie de la vista: el estado va acá, no repetido en cada fila ---
        pie = QLabel("2 resúmenes guardados · 78486 · agosto 2025")
        pie.setStyleSheet(f"color: {P['tenue']}; font-size: 11px;")
        caja.addWidget(pie)
