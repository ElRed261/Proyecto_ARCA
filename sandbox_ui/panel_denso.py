"""Panel de escritorio: lista densa + inspector, según las guías de plataforma.

`sidebar | contenido | inspector` es el layout de macOS para apps de trabajo; la
tabla es la vista (NN/g), no la tarjeta. Presentado en el sandbox para comparar
carácter, no para reemplazar todavía la pantalla real.
"""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)


def _texto(texto: str, px: int = 12, peso: int = 500, color: str | None = None) -> QLabel:
    etiqueta = QLabel(texto)
    etiqueta.setStyleSheet(
        f"font-size: {px}px; font-weight: {peso};"
        f" color: {color or ''}; background: transparent;"
    )
    return etiqueta


class Inspector(QWidget):
    """Propiedades del ítem seleccionado, sin botón de guardar."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(280)
        caja = QVBoxLayout(self)
        caja.setContentsMargins(16, 14, 16, 14)
        caja.setSpacing(12)
        self.titulo = _texto("", 14, 800)
        caja.addWidget(self.titulo)
        self.propiedades: dict[str, QLabel] = {}
        for clave in ("Código", "Provincia", "Estado", "Días observados",
                      "Último dato", "Turno"):
            fila = QVBoxLayout()
            fila.setSpacing(2)
            fila.addWidget(_texto(clave.upper(), 10, 700, "#7b8a9d"))
            valor = _texto("—", 12, 600)
            fila.addWidget(valor)
            self.propiedades[clave] = valor
            caja.addLayout(fila)
        caja.addStretch(1)
        caja.addWidget(_texto("Sin botón Guardar: los cambios se aplican al salir "
                              "del campo.", 10, 500, "#7b8a9d"))

    def mostrar(self, fila: dict[str, str]) -> None:
        self.titulo.setText(fila.get("nombre", ""))
        for clave in ("Código", "Provincia", "Estado", "Turno"):
            self.propiedades[clave].setText(fila.get(clave, "—"))


class PanelDenso(QWidget):
    """Barra de búsqueda + tabla densa + inspector."""

    def __init__(self, conn: sqlite3.Connection, parent=None) -> None:
        super().__init__(parent)
        self.conn = conn
        caja = QVBoxLayout(self)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(0)

        # --- barra de herramientas de la vista ---
        barra = QWidget()
        barra.setFixedHeight(40)
        fila = QHBoxLayout(barra)
        fila.setContentsMargins(10, 6, 10, 6)
        fila.setSpacing(6)
        fila.addWidget(_texto("Estaciones", 13, 800))
        fila.addSpacing(10)
        self.busqueda = QLineEdit()
        self.busqueda.setPlaceholderText("Filtrar por nombre o código…")
        self.busqueda.setFixedWidth(260)
        self.busqueda.textChanged.connect(self._filtrar)
        fila.addWidget(self.busqueda)
        fila.addStretch(1)
        for texto in ("Actualizar", "Exportar"):
            boton = QPushButton(texto)
            boton.setFlat(True)
            fila.addWidget(boton)
        caja.addWidget(barra)

        cuerpo = QHBoxLayout()
        cuerpo.setContentsMargins(10, 0, 10, 10)
        cuerpo.setSpacing(10)

        self.tabla = QTableWidget(0, 5)
        self.tabla.setHorizontalHeaderLabels(
            ["", "ESTACIÓN", "CÓDIGO", "PROVINCIA", "TURNO"]
        )
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.setShowGrid(False)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla.verticalHeader().setDefaultSectionSize(26)
        cabecera = self.tabla.horizontalHeader()
        cabecera.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tabla.setColumnWidth(0, 34)
        cabecera.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for columna, ancho in ((2, 90), (3, 150), (4, 110)):
            cabecera.setSectionResizeMode(columna, QHeaderView.ResizeMode.Fixed)
            self.tabla.setColumnWidth(columna, ancho)
        self.tabla.itemSelectionChanged.connect(self._seleccionar)
        cuerpo.addWidget(self.tabla, 1)

        self.inspector = Inspector()
        cuerpo.addWidget(self.inspector)
        caja.addLayout(cuerpo, 1)

        self._cargar()

    # -- datos ------------------------------------------------------------

    def _cargar(self) -> None:
        filas = []
        try:
            registros = self.conn.execute(
                "SELECT id, name, provincia, is_active FROM stations"
                " ORDER BY name"
            ).fetchall()
        except Exception:  # noqa: BLE001 - el sandbox no debe romperse
            registros = []
        for registro in registros:
            filas.append({
                "codigo": str(registro[0]),
                "nombre": str(registro[1]),
                "provincia": str(registro[2] or "—"),
                "estado": "Activa" if registro[3] else "Inactiva",
                "turno": "24 h" if str(registro[0]) in
                {"78486", "78479", "78485", "78460", "78457"} else "12Z",
            })
        self._pintar(filas)

    def _pintar(self, filas: list[dict[str, str]]) -> None:
        self.tabla.setRowCount(len(filas))
        for indice, fila in enumerate(filas):
            monograma = QTableWidgetItem(fila["nombre"][:2].upper())
            monograma.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla.setItem(indice, 0, monograma)
            self.tabla.setItem(indice, 1, QTableWidgetItem(fila["nombre"]))
            self.tabla.setItem(indice, 2, QTableWidgetItem(fila["codigo"]))
            self.tabla.setItem(indice, 3, QTableWidgetItem(fila["provincia"]))
            self.tabla.setItem(indice, 4, QTableWidgetItem(fila["turno"]))
            for columna in range(5):
                celda = self.tabla.item(indice, columna)
                celda.setForeground(QColor("#0d1b2a"))
        if filas:
            self.tabla.selectRow(0)

    def _seleccionar(self) -> None:
        actual = self.tabla.currentRow()
        if actual < 0:
            return
        fila = {
            "nombre": self.tabla.item(actual, 1).text(),
            "Código": self.tabla.item(actual, 2).text(),
            "Provincia": self.tabla.item(actual, 3).text(),
            "Estado": "Activa",
            "Turno": self.tabla.item(actual, 4).text(),
        }
        self.inspector.mostrar(fila)

    def _filtrar(self, texto: str) -> None:
        aguja = texto.strip().lower()
        for indice in range(self.tabla.rowCount()):
            contenido = " ".join(
                self.tabla.item(indice, c).text().lower() for c in (1, 2, 3)
            )
            self.tabla.setRowHidden(indice, bool(aguja) and aguja not in contenido)
