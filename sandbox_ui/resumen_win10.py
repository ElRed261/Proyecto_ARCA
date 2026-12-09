"""Resumen en lenguaje Windows 10, con las tres vistas del kit y navegación real.

Contrato: `.agents/skills/oms-linea-grafica/SKILL.md`.
- **ListView triple line** para el historial.
- **Pivot** para conmutar las vistas.
- **Gráficas**: barras de extremos redondeados (kit Charts), una por día.

Las tres vistas funcionan: elegir una fila carga ese mes en la tabla y en la
gráfica; el pivot cambia de vista de verdad.
"""

from __future__ import annotations

import json
import sqlite3

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QScrollArea, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget,
)

from sandbox_ui import win10

_PAL = win10.paleta(False)


def _fondo(widget, nombre: str = "fondoResumen", color: str | None = None):
    """Pinta el fondo con selector propio: un `background:` suelto se hereda a
    todos los hijos y pisa la hoja global."""
    widget.setObjectName(nombre)
    widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    widget.setStyleSheet(
        f"QWidget#{nombre} {{ background: {color or FONDO}; }}"
    )
    return widget
A_RESUMEN = win10.acento_de("Resumen")
ACENTO = A_RESUMEN["base"]
TEXTO = _PAL["texto"]
MEDIO = _PAL["medio"]
TENUE = _PAL["tenue"]
BORDE = _PAL["borde"]
SUPERFICIE = _PAL["superficie"]
FONDO = _PAL["fondo"]
SELECCION = _PAL["seleccion"]

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")

COLUMNAS = [
    ("Dias", "Día", 60),
    ("Mayor temperatura máxima", "T máx", 70),
    ("Menor temperatura minima", "T mín", 70),
    ("Media temperatura", "T med", 70),
    ("MAxima presión nivel medio del mar", "P máx", 70),
    ("Minima presión nivel medio del mar", "P mín", 70),
    ("Lluvia", "Lluvia", 70),
    ("Velocidad media del viento", "Viento", 70),
]


def _texto(t: str, size: int = 15, peso: int = 400, color: str = TEXTO) -> QLabel:
    lbl = QLabel(t)
    lbl.setStyleSheet(
        f"font-size: {size}px; font-weight: {peso}; color: {color};"
        " background: transparent; border: none; padding: 0;"
    )
    return lbl


def _numero(valor) -> float | None:
    """'31.8' o '31,8' -> 31.8; vacío o '—' -> None. Nunca inventa."""
    if valor is None:
        return None
    texto = str(valor).strip().replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def _documentos(conn: sqlite3.Connection | None) -> list[dict]:
    if conn is None:
        return []
    try:
        filas = conn.execute(
            "SELECT s.station_id, st.name, s.year, s.month, s.data, s.created_at"
            " FROM summary_logs s LEFT JOIN stations st ON st.id = s.station_id"
            " WHERE s.kind = 'mensual'"
            " ORDER BY st.name, s.year DESC, s.month DESC"
        ).fetchall()
    except Exception as exc:  # noqa: BLE001 - nunca mentir en silencio
        print("resumen_win10: no se pudo leer summary_logs:", exc)
        return []
    salida = []
    for fila in filas:
        try:
            datos = json.loads(fila[4] or "{}")
        except (TypeError, ValueError):
            datos = {}
        salida.append({
            "estacion": fila[1] or f"Estación {fila[0]}",
            "periodo": f"{MESES[int(fila[3]) - 1].capitalize()} {fila[2]}",
            "filas": datos.get("datos", []),
            "meta": datos.get("meta", {}),
            "generado": (fila[5] or "")[:16].replace("T", " "),
        })
    return salida


# ---------------------------------------------------------------- gráfica --
class GraficoBarras(QWidget):
    """Barras de extremos redondeados, una serie por temperatura (kit Charts)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.filas: list[dict] = []
        self.setMinimumHeight(320)
        self.setStyleSheet(f"background: {SUPERFICIE}; border: none;")

    def set_filas(self, filas: list[dict]) -> None:
        self.filas = filas
        self.update()

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(SUPERFICIE))
        if not self.filas:
            p.setPen(QPen(QColor(TENUE)))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Elegí un resumen en el historial")
            return

        margen_izq, margen_der, margen_sup, margen_inf = 48, 16, 24, 36
        ancho = self.width() - margen_izq - margen_der
        alto = self.height() - margen_sup - margen_inf
        maximos = [_numero(f.get("Mayor temperatura máxima")) for f in self.filas]
        minimos = [_numero(f.get("Menor temperatura minima")) for f in self.filas]
        valores = [v for v in maximos + minimos if v is not None]
        if not valores:
            p.setPen(QPen(QColor(TENUE)))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Este resumen no trae temperaturas cargadas")
            return
        techo, piso = max(valores) + 1, min(valores) - 1
        rango = max(techo - piso, 1)

        def y_de(valor: float) -> float:
            return margen_sup + alto * (1 - (valor - piso) / rango)

        # guías horizontales y rótulos del eje
        fuente = QFont()
        fuente.setPixelSize(11)
        p.setFont(fuente)
        for i in range(5):
            valor = piso + rango * i / 4
            y = y_de(valor)
            p.setPen(QPen(QColor("#ededed"), 1))
            p.drawLine(margen_izq, int(y), margen_izq + ancho, int(y))
            p.setPen(QPen(QColor(TENUE)))
            p.drawText(QRectF(0, y - 8, margen_izq - 8, 16),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       f"{valor:.0f}")

        n = len(self.filas)
        paso = ancho / max(n, 1)
        ancho_barra = max(3.0, paso * 0.28)
        for i, fila in enumerate(self.filas):
            x = margen_izq + i * paso
            for j, (valor, color) in enumerate(
                    ((maximos[i], ACENTO), (minimos[i], "#a6a6a6"))):
                if valor is None:
                    continue
                y = y_de(valor)
                # las dos series van lado a lado: superpuestas parecían apiladas
                x_barra = x + paso * 0.5 - ancho_barra - 1 + j * (ancho_barra + 2)
                caja = QRectF(x_barra, y, ancho_barra,
                              margen_sup + alto - y)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(color))
                p.drawRoundedRect(caja, ancho_barra / 2, ancho_barra / 2)
            if n <= 12 or i % 5 == 0:
                p.setPen(QPen(QColor(TENUE)))
                p.drawText(QRectF(x, margen_sup + alto + 8, paso, 16),
                           Qt.AlignmentFlag.AlignCenter, str(i + 1))
        p.end()


# ------------------------------------------------------------------ fila ---
class FilaResumen(QFrame):
    """ListView de triple línea del kit: título, subtítulo y metadatos."""

    elegida = Signal(dict)

    def __init__(self, doc: dict, ultima: bool = False) -> None:
        super().__init__()
        self.doc = doc
        self.setObjectName("filaResumen")
        # sin esto, el QSS no pinta el fondo del QFrame: sólo el de sus hijos
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(72)
        self._ultima = ultima
        self._activa = False
        self.setStyleSheet(self._hoja())

        h = QHBoxLayout(self)
        h.setContentsMargins(16, 0, 12, 0)
        h.setSpacing(12)

        col = QVBoxLayout()
        col.setSpacing(1)
        col.addWidget(_texto(doc["periodo"], 15, 600))
        col.addWidget(_texto(doc["estacion"], 13, 400, MEDIO))
        detalle = f"{len(doc['filas'])} días · generado {doc['generado']}"
        col.addWidget(_texto(detalle, 12, 400, TENUE))
        h.addLayout(col)
        h.addStretch(1)

        self.quitar = QPushButton("Quitar")
        self.quitar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.quitar.setFixedHeight(26)
        self.quitar.setVisible(False)
        self.quitar.setStyleSheet(
            "QPushButton { border: none; background: transparent;"
            f" color: {MEDIO}; font-size: 12px; padding: 0 8px; }}"
            "QPushButton:hover { background: #fde7e9; color: #a4262c; }"
        )
        h.addWidget(self.quitar)
        h.addWidget(_texto("\u203a", 18, 400, TENUE))

    def _hoja(self) -> str:
        fondo = SELECCION if self._activa else SUPERFICIE
        barra = f"border-left: 3px solid {ACENTO};" if self._activa else \
                "border-left: 3px solid transparent;"
        borde = "" if self._ultima else f"border-bottom: 1px solid {BORDE};"
        return (f"QFrame#filaResumen {{ background: {fondo}; {barra} {borde}"
                " border-right: none; border-top: none; }"
                "QFrame#filaResumen:hover { background: #f7f7f7; }")

    def marcar(self, activa: bool) -> None:
        self._activa = activa
        self.setStyleSheet(self._hoja())

    def mousePressEvent(self, _e) -> None:  # noqa: N802 - API de Qt
        self.elegida.emit(self.doc)

    def enterEvent(self, _e) -> None:  # noqa: N802
        self.quitar.setVisible(True)

    def leaveEvent(self, _e) -> None:  # noqa: N802
        self.quitar.setVisible(False)


# ---------------------------------------------------------------- página ---
class ResumenWin10(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None) -> None:
        super().__init__(parent)
        self.docs = _documentos(conn)
        self.filas: list[FilaResumen] = []
        _fondo(self)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        # cabecera integrada: texto sobre el blanco, sin franja ni borde
        barra = QWidget()
        hb = QHBoxLayout(barra)
        hb.setContentsMargins(32, 24, 32, 12)
        col = QVBoxLayout()
        col.setSpacing(2)
        titulo = _texto("Resumen mensual", *win10.TIPOS["subheader"])
        titulo.setObjectName("titulo")
        col.addWidget(titulo)
        self.subtitulo = _texto("Historial de reportes generados",
                                *win10.TIPOS["caption_alt"], MEDIO)
        self.subtitulo.setObjectName("subtitulo")
        col.addWidget(self.subtitulo)
        hb.addLayout(col)
        hb.addStretch(1)
        cargar = QPushButton("Cargar mes")
        cargar.setFixedHeight(32)
        cargar.setCursor(Qt.CursorShape.PointingHandCursor)
        cargar.setStyleSheet(
            f"QPushButton {{ background: {A_RESUMEN['base']}; color: white;"
            " border: none; padding: 0 18px; font-size: 15px;"
            " font-weight: 400; }"
            f"QPushButton:hover {{ background: {A_RESUMEN['hover']}; }}"
        )
        hb.addWidget(cargar, 0, Qt.AlignmentFlag.AlignVCenter)
        raiz.addWidget(barra)

        # pivot
        pivotes = QWidget()
        pivotes.setObjectName("pivotesResumen")
        pivotes.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        pivotes.setStyleSheet(
            "QWidget#pivotesResumen {"
            f" background: {FONDO}; }}"
        )
        pp = QHBoxLayout(pivotes)
        pp.setContentsMargins(24, 0, 24, 0)
        pp.setSpacing(28)
        self.botones_pivot: dict[str, QPushButton] = {}
        for nombre in ("Historial", "Tabla", "Gráficos"):
            b = QPushButton(nombre)
            b.setFlat(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, n=nombre: self.mostrar_vista(n))
            pp.addWidget(b)
            self.botones_pivot[nombre] = b
        pp.addStretch(1)
        raiz.addWidget(pivotes)

        # vistas
        self.pila = QStackedWidget()
        self.pila.addWidget(self._vista_historial())
        self.pila.addWidget(self._vista_tabla())
        self.pila.addWidget(self._vista_graficos())
        raiz.addWidget(self.pila, 1)

        self.mostrar_vista("Historial")
        if self.docs:
            self._elegir(self.docs[0])

    # ------------------------------------------------------------- vistas --
    def _vista_historial(self) -> QWidget:
        contenedor = QWidget()
        _fondo(contenedor)
        cv = QVBoxLayout(contenedor)
        cv.setContentsMargins(24, 16, 24, 16)
        cv.setSpacing(12)

        if not self.docs:
            cv.addWidget(_texto("Todavía no hay resúmenes generados.", 15, 400, MEDIO))
        grupos: dict[str, list[dict]] = {}
        for doc in self.docs:
            grupos.setdefault(doc["estacion"], []).append(doc)
        for estacion, docs in grupos.items():
            cab = QHBoxLayout()
            cab.addWidget(_texto(estacion, 16, 600))
            cab.addStretch(1)
            cab.addWidget(_texto(f"{len(docs)} resúmenes", 12, 400, TENUE))
            cv.addLayout(cab)
            caja = QFrame()
            caja.setStyleSheet(
                f"QFrame {{ background: {SUPERFICIE};"
                f" border: 1px solid {BORDE}; }}"
            )
            dentro = QVBoxLayout(caja)
            dentro.setContentsMargins(0, 0, 0, 0)
            dentro.setSpacing(0)
            for i, doc in enumerate(docs):
                fila = FilaResumen(doc, ultima=i == len(docs) - 1)
                fila.elegida.connect(self._elegir)
                self.filas.append(fila)
                dentro.addWidget(fila)
            cv.addWidget(caja)
        cv.addStretch(1)
        cv.addWidget(_texto(f"{len(self.docs)} resúmenes", 12, 400, TENUE))

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        area.viewport().setStyleSheet("background: transparent;")
        area.setWidget(contenedor)
        return area

    def _vista_tabla(self) -> QWidget:
        contenedor = QWidget()
        _fondo(contenedor)
        cv = QVBoxLayout(contenedor)
        cv.setContentsMargins(24, 16, 24, 16)
        cv.setSpacing(8)
        self.titulo_tabla = _texto("—", 15, 600)
        cv.addWidget(self.titulo_tabla)
        self.tabla = QTableWidget(0, len(COLUMNAS))
        self.tabla.setHorizontalHeaderLabels([c[1] for c in COLUMNAS])
        self.tabla.setAlternatingRowColors(True)
        self.tabla.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.setStyleSheet(
            f"QTableWidget {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE}; gridline-color: #ededed;"
            " alternate-background-color: #fafafa; font-size: 13px; }"
            f"QHeaderView::section {{ background: {SUPERFICIE};"
            f" border: none; border-bottom: 1px solid {BORDE};"
            f" padding: 6px 8px; font-size: 12px; font-weight: 600;"
            f" color: {MEDIO}; }}"
            f"QTableWidget::item:selected {{ background: {SELECCION};"
            " color: #1f1f1f; }"
        )
        cabecera = self.tabla.horizontalHeader()
        cabecera.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        cv.addWidget(self.tabla, 1)
        return contenedor

    def _vista_graficos(self) -> QWidget:
        contenedor = QWidget()
        _fondo(contenedor)
        cv = QVBoxLayout(contenedor)
        cv.setContentsMargins(24, 16, 24, 16)
        cv.setSpacing(8)
        self.titulo_grafico = _texto("—", 15, 600)
        cv.addWidget(self.titulo_grafico)
        leyenda = QHBoxLayout()
        leyenda.setSpacing(16)
        for nombre, color in (("T máxima", ACENTO), ("T mínima", "#a6a6a6")):
            punto = QLabel()
            punto.setFixedSize(10, 10)
            punto.setStyleSheet(f"background: {color}; border-radius: 5px;")
            leyenda.addWidget(punto)
            leyenda.addWidget(_texto(nombre, 12, 400, MEDIO))
        leyenda.addStretch(1)
        cv.addLayout(leyenda)
        caja = QFrame()
        caja.setStyleSheet(
            f"QFrame {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE}; }}"
        )
        caja.setMinimumHeight(340)
        cl = QVBoxLayout(caja)
        cl.setContentsMargins(8, 8, 8, 8)
        self.grafico = GraficoBarras()
        cl.addWidget(self.grafico)
        cv.addWidget(caja, 1)
        return contenedor

    # ------------------------------------------------------------ acciones --
    def mostrar_vista(self, nombre: str) -> None:
        indice = {"Historial": 0, "Tabla": 1, "Gráficos": 2}[nombre]
        self.pila.setCurrentIndex(indice)
        for etiqueta, boton in self.botones_pivot.items():
            activa = etiqueta == nombre
            boton.setStyleSheet(
                "QPushButton { border: none; background: transparent;"
                f" color: {TEXTO if activa else MEDIO};"
                f" padding: 11px 2px {9 if activa else 10}px 2px;"
                f" font-size: 15px; font-weight: {600 if activa else 400};"
                + (f" border-bottom: 2px solid {ACENTO};" if activa else "")
                + " }"
                f"QPushButton:hover {{ color: {TEXTO}; }}"
            )

    def _elegir(self, doc: dict) -> None:
        """Selecciona un resumen: lo marca y lo carga en tabla y gráfica."""
        for fila in self.filas:
            fila.marcar(fila.doc is doc)
        self.subtitulo.setText(
            f"{doc['estacion']} · {doc['periodo']} · {len(doc['filas'])} días")
        self.titulo_tabla.setText(f"{doc['estacion']} — {doc['periodo']}")
        self.titulo_grafico.setText(
            f"{doc['estacion']} — {doc['periodo']} · temperaturas por día")

        self.tabla.setRowCount(len(doc["filas"]))
        for r, fila in enumerate(doc["filas"]):
            for c, (clave, _rotulo, _ancho) in enumerate(COLUMNAS):
                valor = fila.get(clave, "")
                item = QTableWidgetItem(str(valor) if valor not in (None, "")
                                        else "—")
                if c:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight
                                          | Qt.AlignmentFlag.AlignVCenter)
                self.tabla.setItem(r, c, item)
        self.grafico.set_filas(doc["filas"])
