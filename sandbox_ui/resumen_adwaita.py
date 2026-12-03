"""Resumen · pestaña Historial como gestor, agrupada por estación.

Decisiones del dueño: sin botón «⋯», sin códigos (nombres de estación), los
resúmenes de cada estación en orden descendente, y el color del módulo aplicado.
"""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

P = {
    "texto": "#0d1b2a", "medio": "#4a5b70", "tenue": "#7b8a9d",
    "acento": "#7c3aed", "acento_suave": "#f3e8ff", "acento_hover": "#6d28d9",
    "linea": "#e3eaf2", "superficie": "#ffffff", "hover": "#f6f9fc",
}

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def _resumenes(conn: sqlite3.Connection | None) -> dict[str, list[tuple[str, str]]]:
    """{nombre de estación: [(período, días)]} en orden descendente."""
    grupos: dict[str, list[tuple[str, str]]] = {}
    if conn is None:
        return grupos
    try:
        filas = conn.execute(
            "SELECT s.station_id, st.name, s.year, s.month"
            " FROM summary_logs s LEFT JOIN stations st ON st.id = s.station_id"
            " WHERE s.kind = 'mensual'"
            " ORDER BY st.name, s.year DESC, s.month DESC"
        ).fetchall()
    except Exception:  # noqa: BLE001 - el sandbox no se rompe
        return grupos
    for fila in filas:
        nombre = fila[1] or f"Estación {fila[0]}"
        periodo = f"{MESES[int(fila[3]) - 1].capitalize()} {fila[2]}"
        grupos.setdefault(nombre, []).append((periodo, f"{fila[0]}"))
    return grupos


class Fila(QFrame):
    """Fila de resumen: superficie sólo al pasar el mouse, no caja propia."""

    def __init__(self, periodo: str, codigo: str, ultima: bool = False) -> None:
        super().__init__()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            "QFrame { background: transparent;"
            + ("" if ultima else f" border-bottom: 1px solid {P['linea']};")
            + " }"
        )
        fila = QHBoxLayout(self)
        fila.setContentsMargins(18, 10, 14, 10)
        fila.setSpacing(12)
        icono = QLabel("▤")
        icono.setStyleSheet(
            f"color: {P['acento']}; font-size: 13px;"
            " border: none; background: transparent;"
        )
        fila.addWidget(icono)
        nombre = QLabel(periodo)
        nombre.setStyleSheet(
            f"font-size: 13px; font-weight: 600; color: {P['texto']};"
            " border: none; background: transparent; padding: 0;"
        )
        fila.addWidget(nombre)
        meta = QLabel("Resumen mensual del período")
        meta.setStyleSheet(
            f"font-size: 11px; color: {P['tenue']};"
            " border: none; background: transparent; padding: 0;"
        )
        fila.addWidget(meta)
        fila.addStretch(1)
        quitar = QPushButton("Quitar")
        quitar.setCursor(Qt.CursorShape.PointingHandCursor)
        quitar.setVisible(False)
        quitar.setStyleSheet(
            "QPushButton { border: none; background: transparent;"
            f" color: {P['tenue']}; font-size: 12px; padding: 3px 9px;"
            " border-radius: 6px; }"
            "QPushButton:hover { background: #fdecec; color: #b42318; }"
        )
        fila.addWidget(quitar)
        flecha = QLabel("›")
        flecha.setStyleSheet(
            f"color: {P['tenue']}; font-size: 15px;"
            " border: none; background: transparent;"
        )
        fila.addWidget(flecha)

    def enterEvent(self, _e) -> None:  # noqa: N802 - API de Qt
        for hijo in self.findChildren(QPushButton):
            hijo.setVisible(True)
        self.setStyleSheet(
            "QFrame { background: " + P["hover"] + ";"
            + (" border-bottom: 1px solid " + P["linea"] + ";" if False else "")
            + " }"
        )

    def leaveEvent(self, _e) -> None:  # noqa: N802 - API de Qt
        for hijo in self.findChildren(QPushButton):
            hijo.setVisible(False)


class GrupoEstacion(QWidget):
    """Una estación con todos sus resúmenes, en una caja redondeada."""

    def __init__(self, estacion: str, filas: list[tuple[str, str]]) -> None:
        super().__init__()
        caja = QVBoxLayout(self)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(4)
        cabecera = QHBoxLayout()
        cabecera.setContentsMargins(4, 0, 4, 0)
        titulo = QLabel(estacion)
        titulo.setStyleSheet(
            f"font-size: 12px; font-weight: 800; color: {P['medio']};"
        )
        cabecera.addWidget(titulo)
        cuenta = QLabel(f"{len(filas)} resumen(es)")
        cuenta.setStyleSheet(f"font-size: 11px; color: {P['tenue']};")
        cabecera.addStretch(1)
        cabecera.addWidget(cuenta)
        caja.addLayout(cabecera)

        lista = QFrame()
        lista.setStyleSheet(
            f"QFrame {{ background: {P['superficie']};"
            f" border: 1px solid {P['linea']}; border-radius: 12px; }}"
        )
        dentro = QVBoxLayout(lista)
        dentro.setContentsMargins(0, 0, 0, 0)
        dentro.setSpacing(0)
        for indice, (periodo, codigo) in enumerate(filas):
            dentro.addWidget(Fila(periodo, codigo, ultima=indice == len(filas) - 1))
        caja.addWidget(lista)


class ResumenAdwaita(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None) -> None:
        super().__init__(parent)
        self.conn = conn
        self.setStyleSheet("background: transparent;")
        caja = QVBoxLayout(self)
        caja.setContentsMargins(18, 14, 18, 14)
        caja.setSpacing(12)

        cabecera = QHBoxLayout()
        cabecera.setSpacing(10)
        titulo = QLabel("Resumen mensual")
        titulo.setStyleSheet(f"font-size: 15px; font-weight: 800; color: {P['texto']};")
        cabecera.addWidget(titulo)
        cabecera.addStretch(1)
        cargar = QPushButton("Cargar mes")
        cargar.setCursor(Qt.CursorShape.PointingHandCursor)
        cargar.setStyleSheet(
            f"QPushButton {{ background: {P['acento']}; color: white; border: none;"
            " border-radius: 8px; padding: 7px 16px; font-size: 13px;"
            " font-weight: 700; }"
            f"QPushButton:hover {{ background: {P['acento_hover']}; }}"
        )
        cabecera.addWidget(cargar)
        caja.addLayout(cabecera)

        pestanas = QWidget()
        pestanas.setStyleSheet(
            f"QWidget {{ background: transparent;"
            f" border-bottom: 1px solid {P['linea']}; }}"
        )
        fila = QHBoxLayout(pestanas)
        fila.setContentsMargins(2, 0, 0, 0)
        fila.setSpacing(22)
        self.pestanas: dict[str, QPushButton] = {}
        for texto in ("Historial", "Tabla", "Gráficos"):
            boton = QPushButton(texto)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setFlat(True)
            boton.clicked.connect(lambda _=False, t=texto: self._elegir_vista(t))
            fila.addWidget(boton)
            self.pestanas[texto] = boton
        fila.addStretch(1)
        caja.addWidget(pestanas)
        self._elegir_vista("Historial")

        grupos = _resumenes(conn)
        if not grupos:
            vacio = QLabel("Todavía no hay resúmenes generados.")
            vacio.setStyleSheet(f"color: {P['tenue']}; font-size: 12px;")
            caja.addWidget(vacio)
        for estacion, filas in grupos.items():
            caja.addWidget(GrupoEstacion(estacion, filas))
        caja.addStretch(1)

        total = sum(len(v) for v in grupos.values())
        pie = QLabel(f"{total} resumen(es) en {len(grupos)} estación(es)")
        pie.setStyleSheet(f"color: {P['tenue']}; font-size: 11px;")
        caja.addWidget(pie)

    def _elegir_vista(self, activa: str) -> None:
        for texto, boton in getattr(self, "pestanas", {}).items():
            on = texto == activa
            boton.setStyleSheet(
                "QPushButton { border: none; background: transparent;"
                f" color: {P['acento'] if on else P['tenue']};"
                f" padding: 8px 2px {7 if on else 6}px 2px; font-size: 12px;"
                f" font-weight: {800 if on else 600};"
                + (f" border-bottom: 2px solid {P['acento']};" if on else "")
                + " }"
                f"QPushButton:hover {{ color: {P['acento']}; }}"
            )
