"""Resumen reconstruido en el lenguaje de Windows 10 (kits K2–K5 de Justinmind).

Reglas tomadas de los kits:
- K3: escala tipográfica con saltos reales (20 título, 15 base, 12 caption).
- K4: iconos de línea monocromos, rejilla de 24, un solo trazo.
- K5: superficies blancas sobre gris, tarjetas de radio 4 con hairline, pestañas
  pivot con subrayado, menús contextuales con sombra.
- K2: barras de extremos redondeados y fila de progreso con el valor a la derecha.

Nada de pastillas de fondo en el riel: el activo se marca con una barra de
acento de 3 px (lenguaje de Windows, no de web).
"""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

ACENTO = "#0078d4"
TEXTO = "#1f1f1f"
MEDIO = "#605e5c"
TENUE = "#8a8886"
BORDE = "#e1dfdd"
SUPERFICIE = "#ffffff"
FONDO = "#f3f3f3"

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")

# Del set de iconos de Windows 10 (K4): trazo fino, monocromo.
ICONO_DOC = "▭"
ICONO_CHEVRON = "\u203a"


def _resumenes(conn: sqlite3.Connection | None) -> dict[str, list[dict]]:
    grupos: dict[str, list[dict]] = {}
    if conn is None:
        return grupos
    try:
        filas = conn.execute(
            "SELECT s.station_id, st.name, s.year, s.month, s.created_at"
            " FROM summary_logs s LEFT JOIN stations st ON st.id = s.station_id"
            " WHERE s.kind = 'mensual'"
            " ORDER BY st.name, s.year DESC, s.month DESC"
        ).fetchall()
    except Exception as exc:  # noqa: BLE001 - el sandbox nunca se rompe
        print("resumen_win10: no se pudo leer summary_logs:", exc)
        return grupos
    for fila in filas:
        nombre = fila[1] or f"Estación {fila[0]}"
        grupos.setdefault(nombre, []).append({
            "periodo": f"{MESES[int(fila[3]) - 1].capitalize()} {fila[2]}",
            "codigo": fila[0],
            "dias": None,
        })
    return grupos


def _texto(t: str, size: int = 15, peso: int = 400, color: str = TEXTO) -> QLabel:
    lbl = QLabel(t)
    lbl.setStyleSheet(
        f"font-size: {size}px; font-weight: {peso}; color: {color};"
        " background: transparent; border: none; padding: 0;"
    )
    return lbl


class Fila(QFrame):
    """Fila de 56 px: icono, período, detalle y chevron."""

    def __init__(self, datos: dict, ultima: bool = False) -> None:
        super().__init__()
        self.setObjectName("fila")
        if ultima:
            self.setStyleSheet(
                "QFrame#fila { background: transparent; border: none; }"
            )
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(56)
        fila = QHBoxLayout(self)
        fila.setContentsMargins(16, 0, 12, 0)
        fila.setSpacing(14)

        # Icono de documento (K4: trazo fino, 1,5 px, monocromo), dibujado
        # con un QFrame: dos trazos no dependen de la fuente instalada.
        icono = QFrame()
        icono.setFixedSize(14, 17)
        icono.setStyleSheet(
            f"QFrame {{ background: transparent; border: 1.5px solid {MEDIO};"
            " border-radius: 2px; }"
        )
        hueco = QWidget()
        hueco.setFixedWidth(30)
        cajita = QHBoxLayout(hueco)
        cajita.setContentsMargins(8, 0, 0, 0)
        cajita.addWidget(icono)
        fila.addWidget(hueco)

        columna = QVBoxLayout()
        columna.setSpacing(1)
        columna.addWidget(_texto(datos["periodo"], 15, 600))
        detalle = "Resumen mensual del período"
        if datos.get("dias"):
            detalle += f" · {datos['dias']} días"
        columna.addWidget(_texto(detalle, 12, 400, TENUE))
        fila.addLayout(columna)
        fila.addStretch(1)

        quitar = QPushButton("Quitar")
        quitar.setCursor(Qt.CursorShape.PointingHandCursor)
        quitar.setVisible(False)
        quitar.setStyleSheet(
            "QPushButton { border: none; background: transparent;"
            f" color: {MEDIO}; font-size: 13px; padding: 2px 8px;"
            " border-radius: 4px; }"
            "QPushButton:hover { background: #fde7e9; color: #a4262c; }"
        )
        fila.addWidget(quitar)

        fila.addWidget(_texto(ICONO_CHEVRON, 18, 400, TENUE))

    def enterEvent(self, _e) -> None:  # noqa: N802 - API de Qt
        for hijo in self.findChildren(QPushButton):
            hijo.setVisible(True)

    def leaveEvent(self, _e) -> None:  # noqa: N802 - API de Qt
        for hijo in self.findChildren(QPushButton):
            hijo.setVisible(False)


class GrupoEstacion(QWidget):
    """Encabezado de estación + tarjeta blanca con sus resúmenes."""

    def __init__(self, estacion: str, filas: list[dict]) -> None:
        super().__init__()
        caja = QVBoxLayout(self)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(8)

        cabecera = QHBoxLayout()
        cabecera.setContentsMargins(0, 0, 0, 0)
        cabecera.addWidget(_texto(estacion, 16, 600))
        cabecera.addStretch(1)
        cabecera.addWidget(_texto(f"{len(filas)} resúmenes", 12, 400, TENUE))
        caja.addLayout(cabecera)

        tarjeta = QFrame()
        tarjeta.setObjectName("card")
        tarjeta.setStyleSheet(
            "QFrame#card { background: " + SUPERFICIE + ";"
            f" border: 1px solid {BORDE}; border-radius: 4px; }}"
        )
        dentro = QVBoxLayout(tarjeta)
        dentro.setContentsMargins(0, 0, 0, 0)
        dentro.setSpacing(0)
        for i, datos in enumerate(filas):
            dentro.addWidget(Fila(datos, ultima=i == len(filas) - 1))
        caja.addWidget(tarjeta)


class ResumenWin10(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setStyleSheet(f"background: {FONDO};")
        caja = QVBoxLayout(self)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(0)

        # cabecera de 48 px: título 20 semibold + acción primaria
        cabecera = QWidget()
        cabecera.setObjectName("headerBar")
        cabecera.setFixedHeight(48)
        hb = QHBoxLayout(cabecera)
        hb.setContentsMargins(16, 0, 12, 0)
        hb.addWidget(_texto("Resumen mensual", 20, 600))
        hb.addStretch(1)
        cargar = QPushButton("Cargar mes")
        cargar.setObjectName("primario")
        cargar.setCursor(Qt.CursorShape.PointingHandCursor)
        cargar.setFixedHeight(32)
        cargar.setStyleSheet(
            f"QPushButton {{ background: {ACENTO}; color: white; border: none;"
            " border-radius: 4px; padding: 0 18px; font-size: 13px;"
            " font-weight: 600; }"
            "QPushButton:hover { background: #106ebe; }"
        )
        hb.addWidget(cargar)
        caja.addWidget(cabecera)

        # pestañas pivot: subrayado de acento
        pivotes = QWidget()
        pivotes.setStyleSheet(
            f"QWidget {{ background: {SUPERFICIE};"
            f" border-bottom: 1px solid {BORDE}; }}"
        )
        pp = QHBoxLayout(pivotes)
        pp.setContentsMargins(16, 0, 16, 0)
        pp.setSpacing(24)
        self.pivotes: dict[str, QPushButton] = {}
        for texto in ("Historial", "Tabla", "Gráficos"):
            b = QPushButton(texto)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFlat(True)
            b.clicked.connect(lambda _=False, t=texto: self._elegir_vista(t))
            pp.addWidget(b)
            self.pivotes[texto] = b
        pp.addStretch(1)
        caja.addWidget(pivotes)
        self._elegir_vista("Historial")

        contenido = QWidget()
        contenido.setStyleSheet(f"background: {FONDO};")
        cv = QVBoxLayout(contenido)
        cv.setContentsMargins(24, 16, 24, 16)
        cv.setSpacing(16)

        grupos = _resumenes(conn)
        if not grupos:
            cv.addWidget(_texto("Todavía no hay resúmenes generados.", 15,
                                400, MEDIO))
        for estacion, filas in grupos.items():
            cv.addWidget(GrupoEstacion(estacion, filas))
        cv.addStretch(1)
        total = sum(len(v) for v in grupos.values())
        cv.addWidget(_texto(f"{total} resúmenes en {len(grupos)} "
                            f"estación{'es' if len(grupos) != 1 else ''}",
                            12, 400, TENUE))
        caja.addWidget(contenido)

    def _elegir_vista(self, activa: str) -> None:
        for texto, boton in getattr(self, "pivotes", {}).items():
            on = texto == activa
            boton.setStyleSheet(
                "QPushButton { border: none; background: transparent;"
                f" color: {TEXTO if on else MEDIO};"
                f" padding: 11px 2px {9 if on else 10}px 2px; font-size: 15px;"
                f" font-weight: {600 if on else 400};"
                + (f" border-bottom: 2px solid {ACENTO};" if on else "")
                + " }"
                f"QPushButton:hover {{ color: {TEXTO}; }}"
            )
