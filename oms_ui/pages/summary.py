"""SummaryPage — monthly summary screen (PRD F5 + redesign rounds).

PySide6 port of ``OLD/frontend/src/features/summary/pages/SummaryPage.jsx``
backed by the Qt-free ``oms_core.services.summary`` service (ADR-03: only
presentation here) and ``oms_core.services.excel_export``.

Redesign (round 13+), against ``OLD/IMG/Resumen Mensual.png``:

- page header with the verbatim title/subtitle and the pill actions;
  ``Tabla de Datos`` appears only once a document is loaded (the image shows
  the history state, where the oracle hides it as well);
- the violet load panel ``CARGA AUTOMÁTICA POR ESTACIÓN Y PERÍODO`` with the
  station/month/year selectors, the REAL ``Incluir correcciones (overlay)``
  switch and ``Cargar Mes``;
- ``Historial de Reportes Guardados`` as cards (period badge, station, days,
  SYNOP tag, delete + open) or the dashed empty state with the verbatim copy;
- the 31x21 table with the 21 VERBATIM Spanish headers inside the
  ``Tabla de Datos`` tab, with its meta bar and the Excel export;
- one single vertical scroll region for the page (no nested scroll boxes).

Behaviour is the F5 port unchanged: generation is one transaction, the
day-level correction mark stays on the ``Dias`` cell (only while the overlay
is on, so the mark never claims something the table does not show), and the
history is the SQLite ``kind='mensual'`` index (no OS trash files).
"""

from __future__ import annotations

import datetime as _dt
import pathlib
import sqlite3
from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from oms_core.db.repositories import stations as stations_repo
from oms_core.services import excel_export
from oms_core.services import summary as summary_service
from oms_ui.icons import lucide_icon
from oms_ui.widgets import StyledComboBox

#: Months of the year in the UI's Spanish labels (index = month number - 1).
MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)

# -- module palette (the violet identity of the summary module) --------------
def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado (S1)."""
    from string import Template

    from oms_ui import theme as _theme

    return Template(plantilla).substitute(_theme.palette_actual())

_VIOLET = "$violeta"
_VIOLET_DEEP = "$violeta_fuerte"
_VIOLET_LIGHT = "$violeta_suave"
_VIOLET_LINE = "$violeta_borde"
_INK = "$texto_alt"
_SLATE = "$suave_alt"
_FAINT = "$tenue"
_BORDER = "$borde"
_PAGE = "$superficie"
_EMERALD = "$ok"

#: The cell mark (background) for days with approved corrections.
_MARK = None  # se construye con la paleta activa

_TAB_HISTORY = 0
_TAB_TABLE = 1
_TAB_CHARTS = 2


def _label(text: str, *, size: int = 13, weight: int = 600,
           color: str = _INK, extra: str = "") -> QLabel:
    """A label with the inline styling this page uses everywhere.

    Page-level QSS descendant rules do not paint reliably in this app
    (learned in the OBS rounds), so every widget carries its own style.
    """
    widget = QLabel(text)
    widget.setStyleSheet(_qss(
        f"QLabel {{ font-size: {size}px; font-weight: {weight};"
        f" color: {color}; background: transparent; {extra} }}"
    ))
    return widget


def _pill_qss(active: bool) -> str:
    """Pivot del kit: texto grande sin caja; el activo va en negro.

    Nombre histórico: hoy pinta el Pivot de la skill (20 px Light, activo en
    el texto principal, inactivo en el terciario, sin subrayado)."""
    if active:
        return (
            "QPushButton { background-color: transparent; color: $violeta;"
            " border: none; border-bottom: 2px solid $violeta;"
            " padding: 6px 10px; font-size: 17px; font-weight: 600; }"
        )
    return (
        "QPushButton { background-color: transparent; color: $suave;"
        " border: none; padding: 6px 10px; font-size: 17px;"
        " font-weight: 300; }"
        "QPushButton:hover { color: $texto; }"
    )


def _filled_qss(color: str = _VIOLET, hover: str = _VIOLET_DEEP) -> str:
    return _qss(
        f"QPushButton {{ background-color: {color}; color: $superficie;"
        " border: none; border-radius: 0; padding: 10px 18px;"
        " font-size: 13px; font-weight: 600; }"
        f"QPushButton:hover {{ background-color: {hover}; }}"
        "QPushButton:disabled { background-color: $borde; color: $tenue; }"
    )


class _ClickableFrame(QFrame):
    """A card that reports clicks (the history entries open on click)."""

    clicked = Signal()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class SummaryTableModel(QAbstractTableModel):
    """31x21 model over the generated document's ``datos`` rows.

    The 21 headers are the verbatim oracle strings; numbers keep their type
    for the export path (Qt.EditRole) and render as-is for the screen; nulls
    render empty. The corrections indicator lives on the Dias cell
    (background + tooltip count), never altering the displayed values.
    """

    def __init__(self, doc: dict[str, Any] | None = None,
                 corrections: dict[int, int] | None = None, parent=None) -> None:
        super().__init__(parent)
        self._rows: list[dict[str, Any]] = list((doc or {}).get("datos") or [])
        self._corrections = dict(corrections or {})

    def set_document(self, doc: dict[str, Any],
                     corrections: dict[int, int] | None = None) -> None:
        self.beginResetModel()
        self._rows = list((doc or {}).get("datos") or [])
        self._corrections = dict(corrections or {})
        self.endResetModel()

    def corrections(self) -> dict[int, int]:
        return dict(self._corrections)

    # -- model contract ------------------------------------------------------

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return len(self._rows)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return len(summary_service.HEADERS)

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return summary_service.HEADERS[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self._rows):
            return None
        header = summary_service.HEADERS[index.column()]
        row = self._rows[index.row()]
        value = row.get(header)
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            if value is None or value == "":
                return "" if role == Qt.ItemDataRole.DisplayRole else None
            if role == Qt.ItemDataRole.DisplayRole:
                return summary_service.display_value(header, value)
            return value
        if role == Qt.ItemDataRole.TextAlignmentRole and header != "Dias":
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.BackgroundRole:
            day = self._day_of_row(index.row())
            if day in self._corrections:
                return QBrush(QColor(_qss("$ambar_fondo")))
        if role == Qt.ItemDataRole.ToolTipRole:
            day = self._day_of_row(index.row())
            count = self._corrections.get(day)
            if count:
                return f"Correcciones aplicadas: {count}"
        return None

    def _day_of_row(self, row_index: int) -> int:
        try:
            return int(str(self._rows[row_index].get("Dias", ""))[-2:])
        except (ValueError, TypeError):
            return row_index + 1


#: Serie de gráfica → nombre de columna del Resumen. Las dos listas viven
#: separadas (una es del oráculo, la otra de las gráficas) y sin este puente no
#: se cruzan.
SERIES_A_COLUMNA: dict[str, str] = {
    "tmax": "Mayor temperatura máxima",
    "tmin": "Menor temperatura minima",
    "tmed": "Media temperatura",
    "pmax": "MAxima presión nivel medio del mar",
    "pmin": "Minima presión nivel medio del mar",
    "pmed": "Media presión nivel medio del mar",
    "pest": "Media presion en la estación",
    "lluvia": "Lluvia",
    "vel": "Velocidad media del viento",
    "recorrido": "Recorrido del viento",
    "nubdia": "Nuvocidad dia",
    "nubnoche": "Nuvocidad noche",
    "nubmed": "Media de nuvocidad",
    "hrmax": "Humedad maxima",
    "hrmin": "Humedad minima",
    "hummed": "Humedad media",
    "rocio": "Punto de rocio",
}


def estadisticas_del_grupo(
    grupo: str, config: dict, series: dict[str, list[float]], rumbos: list[str]
) -> list[tuple[str, str]]:
    """Etiqueta y texto de las tres tarjetas del grupo.

    La usan la pantalla y el PDF: si cambia el criterio, cambia en los dos.
    """
    unidad = config["unidad"]
    secundaria = config.get("secundario")
    valores = [
        v
        for _f, _n, clave, _r in config["series"]
        if clave != secundaria
        for v in series.get(clave, [])
    ]
    if grupo == "wind":
        velocidades = series.get("vel", [])
        comunes: dict[str, int] = {}
        for direccion in rumbos:
            if direccion and direccion not in ("VRB", "CALMA", "N/A"):
                comunes[direccion] = comunes.get(direccion, 0) + 1
        rumbo = max(comunes, key=comunes.get) if comunes else "—"
        def fmt(v):
            return "—" if v is None else f"{v:.1f} km/h"
        return [
            ("VEL. MÁX", fmt(max(velocidades)) if velocidades else "—"),
            ("PROMEDIO", fmt(sum(velocidades) / len(velocidades)) if velocidades else "—"),
            ("DIRECCIÓN MÁS COMÚN", rumbo),
        ]
    if grupo == "clouds":
        def entero(v):
            return 0 if v is None else int(round(v))
        con_dato = sum(1 for v in valores if v)
        return [
            ("MÁXIMO", f"{entero(max(valores))} octavos" if valores else "—"),
            ("MÍNIMO", f"{entero(min(valores))} octavos" if valores else "—"),
            ("DÍAS CON DATO", str(con_dato)),
        ]
    if valores:
        sufijo = f" {unidad}"
        return [
            ("MÁXIMO", f"{max(valores):.1f}{sufijo}"),
            ("MÍNIMO", f"{min(valores):.1f}{sufijo}"),
            ("PROMEDIO", f"{sum(valores) / len(valores):.1f}{sufijo}"),
        ]
    return [("MÁXIMO", "—"), ("MÍNIMO", "—"), ("PROMEDIO", "—")]


class SummaryPage(QWidget):
    """The monthly summary screen (station/month/year -> generate -> table)."""

    def __init__(self, conn: sqlite3.Connection, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.conn = conn
        self.doc: dict[str, Any] | None = None
        self.stack = None  # stack del documento activo (pestaña abierta)
        self._chart = None  # gráfico del documento activo
        self._historial_completo: list[dict[str, Any]] = []
        self._doc_windows: list[QWidget] = []
        self._corrections: dict[int, int] = {}
        self.history_entries: list[dict[str, Any]] = []
        self.history_cards: list[QWidget] = []

        # -- selectors (public names: the tests drive them directly) ---------
        self.station_combo = StyledComboBox()
        for station in stations_repo.list_stations(conn, include_inactive=True):
            # the oracle shows the station NAME and keeps the key as value
            self.station_combo.addItem(station.name or station.id, station.id)
        self.station_combo.setMinimumWidth(200)

        self.month_combo = StyledComboBox()
        for name in MONTHS:
            self.month_combo.addItem(name)
        self.month_combo.setFixedWidth(150)

        self.year_combo = StyledComboBox()
        current_year = _dt.date.today().year
        for year in range(2020, current_year + 3):
            self.year_combo.addItem(str(year))
        self.year_combo.setCurrentText(str(current_year))
        self.year_combo.setFixedWidth(120)

        self.include_corrections = QCheckBox("Incluir correcciones (overlay)")
        self.include_corrections.setChecked(False)  # the image shows it off

        self.generate_button = QPushButton("Cargar Mes")  # retirado de la UI
        self.generate_button.setIcon(lucide_icon("plus", _qss("$superficie"), 16))
        self.generate_button.setStyleSheet(_qss(_filled_qss()))
        self.generate_button.setFixedHeight(42)

        from oms_ui.widgets import boton_cabecera

        self.manual_button = boton_cabecera(
            "Generar Manual", primario=True, rol="violeta"
        )

        self.history_tab_button = QPushButton("Historial")
        self.table_tab_button = QPushButton("Tabla")
        self.charts_tab_button = QPushButton("Gráficos")
        self._tab_buttons = (
            self.history_tab_button, self.table_tab_button, self.charts_tab_button,
        )
        for button in self._tab_buttons:
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            # Los pivotes viven ahora dentro de la pestaña de cada resumen;
            # en la cabecera quedaban duplicados.
            button.setVisible(False)

        self.export_button = QPushButton("Exportar Excel")
        self.export_button.setIcon(lucide_icon("download", _qss("$superficie"), 16))
        self.export_button.setStyleSheet(_qss(_filled_qss(_EMERALD, "$ok_texto")))

        self.pdf_button = QPushButton("Gráficas PDF")
        self.pdf_button.setIcon(lucide_icon("download", _qss("$violeta_fuerte"), 16))
        self.pdf_button.setStyleSheet(_qss(
            "QPushButton { background: $violeta_suave; color: $violeta_fuerte;"
            " border: 1px solid $violeta_borde; border-radius: 0;"
            " padding: 8px 14px; font-size: 12px; font-weight: 600; }"
        ))
        self.pdf_button.clicked.connect(self.on_export_pdf)

        self.table = QTableView()
        self.model = SummaryTableModel()
        self.table.setModel(self.model)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setStyleSheet(_qss(
            "QProgressBar { background-color: $superficie; border: none;"
            " border-radius: 0; }"
            f"QProgressBar::chunk {{ background-color: {_VIOLET};"
            " border-radius: 0; }"
        ))

        self.status_label = QLabel("")
        self.status_label.setStyleSheet(_qss(
            f"QLabel {{ font-size: 12px; font-weight: 600; color: {_EMERALD};"
            " background: transparent; }"
        ))

        self._build_ui()
        self._switch_tab(_TAB_HISTORY)
        self.refresh_history()
        self._sync_tab_visibility()  # no document yet: history tab only

    # ---------------------------------------------------------------- UI

    def _build_ui(self) -> None:
        self.setWindowTitle("Resumen Mensual SYNOP")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_qss(
            f"QScrollArea {{ background-color: {_PAGE}; border: none; }}"
            f"QScrollArea > QWidget > QWidget {{ background-color: {_PAGE}; }}"
        ))
        scroll.viewport().setStyleSheet(_qss(f"background-color: {_PAGE};"))

        content = QWidget()
        content.setStyleSheet(_qss(f"background-color: {_PAGE};"))
        page = QVBoxLayout(content)
        page.setContentsMargins(32, 24, 32, 32)
        page.setSpacing(20)
        page.addLayout(self._build_header())
        page.addWidget(self._build_card())
        page.addStretch(1)

        scroll.setWidget(content)
        root.addWidget(scroll)

        self.generate_button.clicked.connect(self.on_generate)
        self.manual_button.clicked.connect(self.on_generate_manual)
        self.export_button.clicked.connect(self.on_export)

        # Método enlazado, no lambda: Qt desconecta solo cuando la página se
        # destruye. Con lambdas, el cambio de texto emitido durante el cierre
        # tocaba widgets ya muertos y el proceso abortaba (segfault).
        self.station_combo.currentTextChanged.connect(self._on_filtro_cambiado)
        self.month_combo.currentTextChanged.connect(self._on_filtro_cambiado)
        self.year_combo.currentTextChanged.connect(self._on_filtro_cambiado)

        # Los pivotes de la cabecera quedaron fuera: las vistas se cambian en
        # la ventana de cada resumen, así que no se conectan.
        for boton in (self.history_tab_button, self.table_tab_button,
                      self.charts_tab_button):
            boton.hide()

    def _build_header(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(_label("Resumen mensual", size=34, weight=300))
        self.subtitle_label = _label("", size=13, weight=400, color=_SLATE)
        title_box.addWidget(self.subtitle_label)
        self._update_subtitle()
        row.addLayout(title_box)
        row.addStretch(1)

        row.addWidget(self.history_tab_button)
        row.addWidget(self.table_tab_button)
        row.addWidget(self.charts_tab_button)
        row.addSpacing(4)
        row.addWidget(self.manual_button)
        return row

    def _on_filtro_cambiado(self, _texto: str = "") -> None:
        """Slot de los selectores: refresca el subtítulo si la página vive."""
        if getattr(self, "_destruyendo", False):
            return
        self._update_subtitle()

    def _update_subtitle(self) -> None:
        """Subtitulo del sandbox: estacion · periodo (· dias si hay documento)."""
        if not hasattr(self, "subtitle_label"):
            return
        estacion = self.station_combo.currentText().strip()
        periodo = (
            f"{self.month_combo.currentText()} {self.year_combo.currentText()}"
        ).strip()
        texto = f"{estacion} · {periodo}".strip(" ·")
        if self.doc:
            dias = len(self.doc.get("datos") or [])
            if dias:
                texto += f" · {dias} días"
        self.subtitle_label.setText(texto)

    def _build_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet(_qss(
            "QFrame#card { background-color: transparent;"
            " border: none; border-radius: 0; }"
        ))
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(0)
        # El panel de carga automática (estación + período) sale de la pantalla:
        # el resumen se construye desde la carpeta de observaciones elegida.
        # Se construye igual para conservar sus widgets, pero no se muestra.
        self._panel_auto = self._build_panel()
        self._panel_auto.setVisible(False)
        layout.addWidget(self.status_label)
        layout.addSpacing(8)

        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(20)
        # Columna de estaciones, como en Auditoría.
        cuerpo.addWidget(self._station_list(), 0)
        # A la derecha, todo el espacio: historial de la estación y los
        # resúmenes abiertos, cada uno en su pestaña.
        self.doc_tabs = QTabWidget()
        self.doc_tabs.setDocumentMode(True)
        self.doc_tabs.setStyleSheet(_qss(
            "QTabWidget::pane { border: none; background: transparent; }"
            "QTabBar::tab { background: $pestana; color: $suave; border: none;"
            " border-radius: 0; padding: 8px 16px; font-size: 13px;"
            " font-weight: 300; }"
            "QTabBar::tab:selected { background: $superficie; color: $texto;"
            " font-weight: 600; }"
        ))
        self.doc_tabs.currentChanged.connect(self._on_tab_changed)
        self.history_page = self._build_history_view()
        self.doc_tabs.addTab(self.history_page, "Historial")
        cuerpo.addWidget(self.doc_tabs, 1)
        layout.addLayout(cuerpo)
        return card

    # -- estaciones (columna izquierda) ---------------------------------

    def _station_list(self) -> QWidget:
        """Estaciones con historial, en columna fija como Auditoría."""
        lista = QFrame()
        lista.setObjectName("summaryStations")
        lista.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        lista.setFixedWidth(272)
        lista.setStyleSheet(_qss(
            "QFrame#summaryStations { background: $panel; border: none;"
            " border-radius: 0; }"
        ))
        col = QVBoxLayout(lista)
        col.setContentsMargins(14, 12, 14, 14)
        col.setSpacing(8)
        cabecera = _label("ESTACIONES", size=11, weight=600)
        cabecera.setStyleSheet(_qss(
            "background: transparent; color: $texto; font-size: 11px;"
            " font-weight: 600;"
            "border-bottom: 2px solid $violeta; padding-bottom: 5px;"
        ))
        col.addWidget(cabecera)
        self._stations_host = QWidget()
        self._stations_host.setStyleSheet("background: transparent; border: none;")
        self._stations_layout = QVBoxLayout(self._stations_host)
        self._stations_layout.setContentsMargins(0, 0, 0, 0)
        self._stations_layout.setSpacing(2)
        col.addWidget(self._stations_host)
        col.addStretch(1)
        self._station_rows: dict[str, QFrame] = {}
        self.selected_station_summary: str | None = None
        return lista

    def _pintar_estaciones(self) -> None:
        """Una fila por estación con historial (o todas si no hay historial)."""
        while self._stations_layout.count():
            item = self._stations_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        self._station_rows = {}
        # Los nombres se resuelven ANTES de pintar: sin esto la lista caía al
        # código de la estación.
        self._nombres_estacion()
        # Clave = el id con el que el historial guarda la estación.
        nombres = list(dict.fromkeys(
            e["station"] for e in self._historial_completo
        ))
        if not nombres and self.selected_station_summary:
            nombres = [self.selected_station_summary]
        for codigo in nombres:
            activa = codigo == self.selected_station_summary
            fila = QFrame()
            fila.setObjectName("filaEstacionResumen")
            fila.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            fila.setFixedHeight(52)
            fila.setCursor(Qt.CursorShape.PointingHandCursor)
            fila.setStyleSheet(_qss(
                "QFrame#filaEstacionResumen { background: $superficie;"
                " border: none; }"
                "QFrame#filaEstacionResumen:hover { background: $pestana; }"
            ))
            h = QHBoxLayout(fila)
            h.setContentsMargins(12, 0, 12, 0)
            h.setSpacing(10)
            punto = QLabel()
            punto.setFixedSize(8, 8)
            punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            punto.setStyleSheet(_qss(
                f"background: {'$violeta' if activa else '$tenue'};"
                " border: none; border-radius: 4px;"
            ))
            h.addWidget(punto, 0, Qt.AlignmentFlag.AlignVCenter)
            textos = QVBoxLayout()
            textos.setSpacing(1)
            textos.addWidget(_label(
                self._station_name(codigo), size=15, weight=600
            ))
            cuantos = sum(1 for e in self._historial_completo
                          if e["station"] == codigo)
            textos.addWidget(_label(
                f"{cuantos} resumen" + ("" if cuantos == 1 else "es"),
                size=12, weight=400, color=_SLATE,
            ))
            h.addLayout(textos, 1)
            fila.mousePressEvent = (
                lambda _e, c=codigo: self._elegir_estacion_resumen(c)
            )
            self._stations_layout.addWidget(fila)
            self._station_rows[codigo] = fila

    def _elegir_estacion_resumen(self, codigo: str) -> None:
        self.selected_station_summary = codigo
        self._pintar_estaciones()
        self.refresh_history()
        self.doc_tabs.setCurrentWidget(self.history_page)

    def _build_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setStyleSheet(_qss(
            "QFrame#panel { background-color: $violeta_suave;"
            f" border: 1px solid {_VIOLET_LINE}; border-radius: 0; }}"
        ))
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        head = QHBoxLayout()
        head.setSpacing(8)
        gauge = QLabel()
        gauge.setPixmap(lucide_icon("gauge", _VIOLET, 16).pixmap(QSize(16, 16)))
        gauge.setStyleSheet("background: transparent;")
        head.addWidget(gauge)
        head.addWidget(_label(
            "CARGA AUTOMÁTICA POR ESTACIÓN Y PERÍODO",
            size=11, weight=800, color="$violeta_fuerte", extra="",
        ))
        head.addStretch(1)
        layout.addLayout(head)

        fields = QHBoxLayout()
        fields.setSpacing(16)
        fields.addLayout(self._field("Estación Meteorológica", self.station_combo), 1)
        fields.addLayout(self._field("Mes", self.month_combo))
        fields.addLayout(self._field("Año", self.year_combo))
        self.include_corrections.setStyleSheet(_qss(
            f"QCheckBox {{ font-size: 13px; font-weight: 600; color: $texto;"
            " background: transparent; spacing: 8px; }"
            f"QCheckBox::indicator {{ width: 17px; height: 17px;"
            f" border: 1px solid $borde_input; border-radius: 0;"
            " background-color: $superficie; }"
            f"QCheckBox::indicator:checked {{ background-color: {_VIOLET};"
            " border-color: $violeta_fuerte; }"
        ))
        fields.addWidget(self.include_corrections, 0, Qt.AlignmentFlag.AlignBottom)
        # Un solo camino: se elige la carpeta del mes. El botón automático
        # («Cargar Mes») generaba desde la base y dejaba días vacíos que el
        # usuario no había pedido; queda fuera de la pantalla.
        self.generate_button.setVisible(False)
        self.generate_button.setParent(None)
        layout.addLayout(fields)
        layout.addWidget(self.progress)
        self.progress.hide()
        return panel

    def _field(self, caption: str, widget: QWidget) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(6)
        box.addWidget(_label(caption, size=12, weight=600, color=_SLATE))
        if isinstance(widget, StyledComboBox):
            widget.setStyleSheet(_qss(
                f"QComboBox {{ background-color: $superficie; border: 1px solid"
                f" {_BORDER}; border-radius: 0; padding: 8px 12px;"
                f" font-size: 13px; font-weight: 500; color: {_INK}; }}"
                "QComboBox::drop-down { border: none; width: 22px; }"
            ))
        box.addWidget(widget)
        return box

    def _build_history_view(self) -> QWidget:
        view = QWidget()
        layout = QVBoxLayout(view)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addSpacing(2)
        self.history_title = _label("RESÚMENES RECIENTES", size=11, weight=600)
        self.history_title.setStyleSheet(_qss(
            "background: transparent; color: $texto; font-size: 11px;"
            " font-weight: 600;"
            "border-bottom: 2px solid $violeta; padding-bottom: 5px;"
        ))
        layout.addWidget(self.history_title)
        layout.addSpacing(8)

        self.empty_state = QFrame()
        self.empty_state.setObjectName("empty")
        self.empty_state.setStyleSheet(_qss(
            "QFrame#empty { background-color: $panel_alt;"
            " border: 1px dashed $borde_input; border-radius: 0; }"
        ))
        self.empty_state.setMaximumHeight(240)
        empty = QVBoxLayout(self.empty_state)
        empty.setContentsMargins(32, 24, 32, 24)
        empty.setSpacing(12)
        icon = QLabel()
        icon.setPixmap(lucide_icon("file-warning", _FAINT, 48).pixmap(QSize(48, 48)))
        icon.setStyleSheet("background: transparent;")
        empty.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)
        empty.addWidget(_label("No hay resúmenes", size=18, weight=900),
                        0, Qt.AlignmentFlag.AlignHCenter)
        body = _label(
            "Selecciona una estación y un período arriba para generar tu "
            "primer resumen mensual, o importa archivos manualmente.",
            size=14, weight=400, color=_SLATE,
        )
        body.setWordWrap(True)
        body.setFixedWidth(440)
        body.setMinimumHeight(66)  # three wrapped lines, never clipped
        empty.addWidget(body, 0, Qt.AlignmentFlag.AlignHCenter)

        self.history_box = QWidget()
        self.history_box.setStyleSheet(_qss("background-color: $superficie;"))
        self.history_layout = QVBoxLayout(self.history_box)
        self.history_layout.setContentsMargins(12, 12, 12, 12)
        self.history_layout.setSpacing(4)

        layout.addWidget(self.empty_state)
        layout.addWidget(self.history_box)
        # Sin este stretch el sobrante se reparte alrededor y el vacio queda
        # flotando en el medio en vez de pegado arriba.
        layout.addStretch(1)
        return view

    def _build_charts_view(self) -> QWidget:
        """Pestaña Gráficas: sidebar de variables, tres tarjetas y el gráfico."""
        from oms_ui.widgets_graficas import GRUPOS, ORDEN, GraficoGrupo

        view = QWidget()
        layout = QHBoxLayout(view)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # sidebar de variables
        sidebar = QWidget()
        sidebar.setFixedWidth(200)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(6)
        side.addWidget(_label("VARIABLES", size=10, weight=800, color=_FAINT))
        self._chart_buttons: dict[str, QPushButton] = {}
        for clave in ORDEN:
            button = QPushButton(GRUPOS[clave]["titulo"])
            button.clicked.connect(lambda _=False, c=clave: self.select_chart_group(c))
            side.addWidget(button)
            self._chart_buttons[clave] = button
        side.addStretch(1)
        layout.addWidget(sidebar)

        # tarjetas + gráfico
        derecha = QVBoxLayout()
        derecha.setSpacing(12)
        tarjetas = QHBoxLayout()
        tarjetas.setSpacing(12)
        self._chart_cards: list[tuple[QLabel, QLabel]] = []
        for _ in range(3):
            card = QFrame()
            card.setObjectName("card")
            card.setStyleSheet(_qss(
                "QFrame#card { background-color: $superficie;"
                " border: 1px solid $borde; border-radius: 0; }"
            ))
            col = QVBoxLayout(card)
            col.setContentsMargins(14, 10, 14, 10)
            caption = _label("", size=10, weight=800, color=_FAINT)
            valor = _label("", size=22, weight=900)
            col.addWidget(caption)
            col.addWidget(valor)
            tarjetas.addWidget(card)
            self._chart_cards.append((caption, valor))
        derecha.addLayout(tarjetas)

        self._chart_title = _label("", size=13, weight=800)
        derecha.addWidget(self._chart_title)
        # Botones para mostrar u ocultar cada serie del grupo activo.
        self._series_row = QHBoxLayout()
        self._series_row.setSpacing(6)
        self._serie_buttons: dict[str, QPushButton] = {}
        derecha.addLayout(self._series_row)

        self._chart_empty = QFrame()
        self._chart_empty.setObjectName("chartEmpty")
        self._chart_empty.setStyleSheet(_qss(
            "QFrame#chartEmpty { background-color: $fondo;"
            " border: 1px dashed $borde_input; border-radius: 0; }"
        ))
        vacio = QVBoxLayout(self._chart_empty)
        vacio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icono = QLabel()
        icono.setPixmap(lucide_icon("bar-chart-3", _qss("$tenue"), 28).pixmap(QSize(28, 28)))
        icono.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vacio.addWidget(icono)
        titulo_vacio = _label("Sin datos del período", size=13, weight=800)
        titulo_vacio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vacio.addWidget(titulo_vacio)
        ayuda = _label(
            "Elegí la carpeta del mes con «Generar Manual» para ver sus gráficas.",
            size=11, weight=500, color=_SLATE,
        )
        ayuda.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ayuda.setWordWrap(True)
        vacio.addWidget(ayuda)
        derecha.addWidget(self._chart_empty, 1)

        self._chart = GraficoGrupo(ORDEN[0], {})
        derecha.addWidget(self._chart, 1)
        layout.addLayout(derecha, 1)

        self._chart_group = ORDEN[0]
        self.select_chart_group(ORDEN[0])

        # El Resumen tiene UNA sola zona de scroll (regla del dueño: el doble
        # scroll fue un bug). El gráfico entra por altura, no por scroll propio.
        self._chart.setFixedHeight(260)
        return view

    def select_chart_group(self, grupo: str) -> None:
        """Cambia el grupo activo: sidebar, tarjetas y gráfico a la vez."""
        from oms_ui.widgets_graficas import GRUPOS

        if grupo not in GRUPOS:
            return
        self._chart_group = grupo
        config = GRUPOS[grupo]
        if getattr(self, "_chart", None) is None:
            return
        self._chart.grupo = grupo
        self._chart.datos = self.chart_series()
        hay_series = bool(self._chart.datos)
        self._chart.setVisible(hay_series)
        self._chart_empty.setVisible(not hay_series)
        self._reconstruir_botones_de_series()
        # La rosa de los vientos necesita los rumbos del período, no series.
        self._chart.direcciones = self.chart_directions()
        self._chart_title.setText(
            f"GRÁFICO DE {config['titulo'].upper()} ({config['unidad']})"
        )
        for boton, clave in zip(self._chart_buttons.values(), GRUPOS):
            activo = clave == grupo
            boton.setStyleSheet(_qss(
                "QPushButton {"
                "  background-color: %s; color: %s;"
                "  border: none; border-left: 3px solid %s;"
                "  border-radius: 0; padding: 9px 14px;"
                "  font-size: 12px; font-weight: %s; text-align: left; }"
                % (
                    "$violeta_suave" if activo else "transparent",
                    "$violeta_fuerte" if activo else "$texto",
                    "$violeta_fuerte" if activo else "transparent",
                    "800" if activo else "600",
                )
            ))
        # Estadísticas del grupo: máximo, mínimo y promedio de sus series
        # principales (las del eje izquierdo), como en OLD.
        secundaria = config.get("secundario")
        valores = [
            v
            for _f, _n, clave, _r in config["series"]
            if clave != secundaria
            for v in self._chart._serie(clave)
        ]
        estadisticas = self._estadisticas(grupo, config, valores)
        con_datos = any(texto not in ("—", "") for _e, texto in estadisticas)
        for caption, valor in self._chart_cards:
            caption.parentWidget().setVisible(con_datos)
        if con_datos:
            for (caption, valor), (etiqueta, texto) in zip(
                self._chart_cards, estadisticas
            ):
                caption.setText(etiqueta)
                valor.setText(texto)
        self._chart.update()

    def chart_series(self) -> dict[str, list[float]]:
        """Series del documento activo.

        Las filas del Resumen vienen con los **nombres de columna** del oráculo
        («Mayor temperatura máxima»), no con claves cortas: sin este mapa las
        gráficas quedaban vacías.
        """
        filas = list((self.doc or {}).get("datos") or [])
        series: dict[str, list[float]] = {}
        for clave, columna in SERIES_A_COLUMNA.items():
            valores = [
                float(fila[columna])
                for fila in filas
                if isinstance(fila.get(columna), (int, float))
                and not isinstance(fila.get(columna), bool)
            ]
            if valores:
                series[clave] = valores
        return series

    def _reconstruir_botones_de_series(self) -> None:
        """Un botón por serie del grupo: prender y apagar qué se ve."""
        from oms_ui.widgets_graficas import GRUPOS

        while self._series_row.count():
            item = self._series_row.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        self._serie_buttons = {}
        config = GRUPOS.get(self._chart.grupo, {})
        series = config.get("series", ())
        if len(series) < 2:
            # Con una sola variable no hay nada que prender ni apagar.
            self._series_row.addStretch(1)
            return
        for _forma, nombre, clave, _rol in series:
            boton = QPushButton(nombre)
            boton.setObjectName("serieToggle")
            boton.setCheckable(True)
            boton.setChecked(clave not in self._chart.ocultas)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.clicked.connect(self._alternar_serie_desde_boton)
            boton.setProperty("clave", clave)
            self._estilar_boton_serie(boton, clave not in self._chart.ocultas)
            self._series_row.addWidget(boton)
            self._serie_buttons[clave] = boton
        self._series_row.addStretch(1)

    def _alternar_serie_desde_boton(self) -> None:
        """Apaga o prende la serie del botón y refresca su estado visual."""
        boton = self.sender()
        if boton is None:
            return
        clave = boton.property("clave")
        if not clave:
            return
        self._chart.toggle_serie(str(clave))
        self._estilar_boton_serie(boton, boton.isChecked())

    def _estilar_boton_serie(self, boton: QPushButton, activo: bool) -> None:
        """Cada botón lleva el color de su serie; activo se rellena con él."""
        from oms_ui.widgets_graficas import GRUPOS

        clave = str(boton.property("clave") or "")
        config = GRUPOS.get(self._chart.grupo, {})
        rol = next(
            (r for _f, _n, c, r in config.get("series", ()) if c == clave), "acento"
        )
        from oms_ui import theme as theme_mod

        color = theme_mod.series_palette().get(rol) or theme_mod.palette_actual()["acento"]
        paleta = theme_mod.palette_actual()
        # El color va en un punto de la izquierda: la píldora no compite con
        # el gráfico y sigue identificando la serie, como la leyenda.
        punto = f"• {boton.text().lstrip('• ')}"
        boton.setText(punto)
        if activo:
            boton.setStyleSheet(
                "QPushButton#serieToggle {"
                f"  background-color: {paleta['superficie']}; color: {paleta['texto']};"
                f"  border: 1px solid {paleta['borde']}; border-radius: 0;"
                "  padding: 4px 12px; font-size: 11px; font-weight: 600; }"
            )
            boton.setProperty("punto", color)
        else:
            boton.setStyleSheet(
                "QPushButton#serieToggle {"
                "  background-color: transparent; color: %s;"
                f"  border: 1px dashed {paleta['borde']}; border-radius: 0;"
                "  padding: 4px 12px; font-size: 11px; font-weight: 600; }"
                % paleta["tenue"]
            )

    def _estadisticas(self, grupo: str, config: dict, valores: list) -> list:
        """Delegado: la misma función que usa el PDF."""
        return estadisticas_del_grupo(
            grupo, config, self.chart_series(), self.chart_directions()
        )

    def chart_directions(self) -> list[str]:
        """Rumbos del período para la rosa de los vientos."""
        filas = list((self.doc or {}).get("datos") or [])
        return [
            str(fila.get("Dirección del viento") or "").strip()
            for fila in filas
            if str(fila.get("Dirección del viento") or "").strip()
        ]

    def _build_table_view(self) -> QWidget:
        view = QWidget()
        layout = QVBoxLayout(view)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        meta = QHBoxLayout()
        meta.setSpacing(16)
        self.meta_title = _label("", size=17, weight=800)
        self.meta_detail = _label("", size=13, weight=500, color=_SLATE)
        meta.addWidget(self.meta_title)
        meta.addWidget(self.meta_detail)
        meta.addStretch(1)
        meta.addWidget(self.export_button)
        meta.addWidget(self.pdf_button)
        layout.addLayout(meta)

        self.table.setMinimumHeight(520)
        self.table.verticalHeader().setDefaultSectionSize(30)
        self.table.setStyleSheet(_qss(
            f"QTableView {{ background-color: $superficie; border: 1px solid {_BORDER};"
            " border-radius: 0; gridline-color: $borde;"
            f" font-size: 12px; color: {_INK}; selection-background-color: $violeta_borde;"
            " selection-color: $texto_alt; }"
            "QHeaderView::section { background-color: $banda; color: $superficie;"
            " font-size: 11px; font-weight: 600; padding: 8px 6px; border: none;"
            " border-right: 1px solid $texto; }"
            "QTableView QTableCornerButton::section { background-color: $banda; }"
        ))
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.table, 1)
        return view

    # ------------------------------------------------------------ tab state

    def _switch_tab(self, index: int) -> None:
        if self.stack is not None:
            self.stack.setCurrentIndex(index)
        if index == _TAB_CHARTS:
            self.select_chart_group(getattr(self, "_chart_group", "temp"))
        for position, button in enumerate(self._tab_buttons):
            button.setStyleSheet(_qss(_pill_qss(position == index)))

    def _sync_tab_visibility(self) -> None:
        """Historial, Tabla y Gráficos: las tres siempre, como en OLD.

        Antes se ocultaba Gráficos y no había forma de llegar a las gráficas de
        un resumen abierto desde el historial.
        """
        # Las vistas se cambian dentro de la ventana de cada resumen: estos
        # pivotes de cabecera ya no se muestran nunca.
        for boton in (self.table_tab_button, self.charts_tab_button):
            boton.hide()
        has_doc = self.doc is not None
        if (
            not has_doc and self.stack is not None
            and self.stack.currentIndex() != _TAB_HISTORY
        ):
            self._switch_tab(_TAB_HISTORY)

    # ------------------------------------------------------------ handlers

    def on_generate(self) -> None:
        station = self.station_combo.currentData() or self.station_combo.currentText()
        if not station:
            return
        year = int(self.year_combo.currentText() or 0)
        month = self.month_combo.currentIndex() + 1
        overlay = self.include_corrections.isChecked()
        self._begin_progress()
        try:
            self.doc = summary_service.generate_month(
                self.conn, station, year, month, overlay=overlay)
        except (summary_service.SummaryError, sqlite3.Error) as exc:
            self._status(str(exc), error=True)
            return
        finally:
            self._end_progress()
        self._corrections = (
            summary_service.corrections_by_day(self.conn, station, year, month)
            if overlay else {}
        )
        self.model.set_document(self.doc, self._corrections)
        self._refresh_meta()
        marked = sum(1 for count in self._corrections.values() if count)
        self._status(
            f"Resumen generado exitosamente ({self.doc['meta']['total_dias']} días,"
            f" {marked} con correcciones)"
        )
        self.refresh_history()
        self._sync_tab_visibility()
        self._switch_tab(_TAB_TABLE)

    def on_generate_manual(self) -> None:
        """``Generar Manual``: el usuario elige la carpeta del mes a resumir.

        No adivina nada: abre el explorador de archivos, lee los JSON de
        observación de esa carpeta y resume exactamente esos días.
        """
        from PySide6.QtWidgets import QFileDialog

        # Siempre abre en la carpeta de observaciones synop configurada, no en
        # el home: es donde viven los meses que el usuario viene a resumir.
        from oms_core.services.audit import resolve_base_dir

        try:
            inicio = resolve_base_dir(self.conn)
        except Exception:
            inicio = pathlib.Path.home() / "Documentos" / "OMS" / "synop"
        carpeta = QFileDialog.getExistingDirectory(
            self, "Seleccionar la carpeta del mes", str(inicio)
        )
        if not carpeta:
            return
        overlay = self.include_corrections.isChecked()
        self._begin_progress()
        try:
            self.doc = summary_service.generate_month_from_folder(
                self.conn, carpeta, overlay=overlay
            )
        except (summary_service.SummaryError, sqlite3.Error) as exc:
            self._status(str(exc), error=True)
            return
        finally:
            self._end_progress()
        meta = self.doc["meta"]
        self._corrections = (
            summary_service.corrections_by_day(
                self.conn,
                meta["estacion"],
                int(meta["periodo"][3:]),
                int(meta["periodo"][:2]),
            )
            if overlay and meta.get("estacion") else {}
        )
        self.model.set_document(self.doc, self._corrections)
        self._refresh_meta()
        dias_con_dato = sum(
            1 for fila in self.doc["datos"]
            if any(v not in (None, "") and str(v).strip()
                   for k, v in fila.items() if k != "Dias")
        )
        aviso = f" · {meta['ilegibles']} archivo(s) ilegible(s)" if meta.get("ilegibles") else ""
        self._status(
            f"Resumen de {carpeta.split('/')[-1]} · {meta['estacion']} {meta['periodo']}: "
            f"{dias_con_dato} día(s) con observación de {meta['total_dias']}{aviso}"
        )
        self.refresh_history()
        self._sync_tab_visibility()
        self._switch_tab(_TAB_TABLE)

    def on_generate_manual_legacy(self) -> None:
        """Camino anterior: generaba el mes seleccionado sin preguntar."""
        self.on_generate()

    def on_export_pdf(self) -> None:
        """Exporta una página por gráfica a un PDF."""
        if self.doc is None:
            self._status("Genera o carga un resumen antes de exportar", error=True)
            return
        from oms_ui.export_pdf import exportar_graficas_pdf

        meta = self.doc.get("meta") or {}
        defecto = (
            f"graficas_{meta.get('estacion', 'resumen')}_"
            f"{meta.get('periodo', '').replace('/', '_')}.pdf"
        )
        ruta, _filtro = QFileDialog.getSaveFileName(
            self, "Exportar gráficas a PDF", defecto, "PDF (*.pdf)"
        )
        if not ruta:
            return
        try:
            destino = exportar_graficas_pdf(
                self.doc, ruta,
                titulo=f"{meta.get('estacion', '')} {meta.get('periodo', '')}".strip(),
            )
        except OSError as exc:
            self._status(f"No se pudo exportar: {exc}", error=True)
            return
        self._status(f"Gráficas exportadas en {destino.name}")

    def on_export(self) -> None:
        if self.doc is None:
            self._status("Genera o carga un resumen antes de exportar", error=True)
            return
        meta = self.doc.get("meta") or {}
        default = (
            f"resumen_{meta.get('estacion', 'resumen')}_"
            f"{meta.get('periodo', '').replace('/', '_')}.xlsx"
        )
        path, _filter = QFileDialog.getSaveFileName(
            self, "Exportar a Excel", default, "Excel (*.xlsx)"
        )
        if not path:
            return
        self.export_doc_to(path)

    def export_doc_to(self, path) -> str:
        """Write the current doc to ``path``; shared by the button handler
        and the tests (no native dialogs in the flow they exercise)."""
        out = excel_export.export_to_excel(self.doc, path)
        self._status(f"Exportado a Excel correctamente: {out}")
        return str(out)

    def on_delete(self, entry: dict[str, Any] | None = None) -> None:
        if entry is None:
            return
        confirmed = QMessageBox.question(
            self, "Enviar a la papelera",
            "¿Está seguro que desea enviar a la papelera el resumen generado "
            f"para la estación \"{entry['station']}\" del período "
            f"\"{entry['period']}\"?",
        )
        if confirmed != QMessageBox.StandardButton.Yes:
            return
        summary_service.delete_doc(
            self.conn, entry["station"], entry["year"], entry["month"])
        if self.doc is not None:
            meta = self.doc.get("meta") or {}
            if (meta.get("estacion") == entry["station"]
                    and meta.get("periodo") == entry["period"]):
                self.doc = None
                self.model.set_document({})
                self._corrections = {}
        self.refresh_history()
        self._sync_tab_visibility()
        self._switch_tab(_TAB_HISTORY)
        self._status("Resumen enviado a la papelera exitosamente")

    def open_history_entry(self, index: int) -> None:
        """Abre el resumen en una pestaña nueva con Datos y Gráficos."""
        if not 0 <= index < len(self.history_entries):
            return
        entry = self.history_entries[index]
        doc = summary_service.load_doc(
            self.conn, entry["station"], entry["year"], entry["month"])
        if doc is None:
            return
        overlay = self.include_corrections.isChecked()
        correcciones = (
            summary_service.corrections_by_day(
                self.conn, entry["station"], entry["year"], entry["month"])
            if overlay else {}
        )
        self.doc = doc
        self._corrections = correcciones
        self.model.set_document(doc, correcciones)
        self._refresh_meta()

        pagina, stack, tabla, modelo, combo, grafico = self._doc_tab(
            doc, correcciones
        )
        titulo = f"{entry['period']} · {entry['station_name']}"
        # Ventana flotante: cada resumen se abre aparte, con sus vistas.
        from PySide6.QtWidgets import QDialog

        ventana = QDialog(self)
        ventana.setWindowTitle(f"Resumen {titulo}")
        ventana.setWindowModality(Qt.WindowModality.NonModal)
        ventana.setWindowFlag(Qt.WindowType.Window, True)
        caja = QVBoxLayout(ventana)
        caja.setContentsMargins(20, 16, 20, 16)
        caja.addWidget(pagina)
        ventana.resize(1080, 700)
        ventana.show()
        self._doc_windows.append(ventana)
        # Alias del documento activo (contrato que usan los tests y el export).
        self.stack = stack
        self.table = tabla
        self.model = modelo
        self._chart_combo = combo
        self._chart_widget = grafico
        self.tab_doc_page = pagina
        self._sync_tab_visibility()
        self._status(f"Resumen cargado: {entry['station']} · {entry['period']}")

    def _doc_tab(self, doc: dict, correcciones: dict):
        """Ventana de un resumen: Datos (tabla) y Gráficos (variables a la
        derecha, como estaba antes)."""
        from oms_ui.widgets_graficas import GRUPOS, ORDEN, GraficoGrupo

        # Las series se calculan con el documento de ESTA ventana.
        doc_previo = self.doc
        self.doc = doc
        series = self.chart_series()
        direcciones = self.chart_directions()
        self.doc = doc_previo

        pagina = QWidget()
        pagina.setObjectName("ventanaResumen")
        pagina.setStyleSheet(_qss(
            "QWidget#ventanaResumen { background: transparent; border: none; }"
        ))
        col = QVBoxLayout(pagina)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(12)

        pivotes = QHBoxLayout()
        pivotes.setSpacing(6)
        datos_btn = QPushButton("Datos")
        graficos_btn = QPushButton("Gráficos")
        for boton in (datos_btn, graficos_btn):
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setStyleSheet(_qss(_pill_qss(False)))
            pivotes.addWidget(boton)
        pivotes.addStretch(1)
        col.addLayout(pivotes)

        stack = QStackedWidget()

        # ---- Datos: tabla con los encabezados completos ------------------
        tabla = QTableView()
        modelo = SummaryTableModel()
        modelo.set_document(doc, correcciones)
        tabla.setModel(modelo)
        tabla.setAlternatingRowColors(True)
        tabla.setWordWrap(False)
        tabla.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        tabla.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        tabla.horizontalHeader().setStretchLastSection(True)
        tabla.horizontalHeader().setFixedHeight(34)
        tabla.setHorizontalScrollMode(QTableView.ScrollMode.ScrollPerPixel)
        tabla.verticalHeader().setDefaultSectionSize(28)
        # Excel en Datos; PDF en Gráficos (cada uno donde tiene sentido).
        fila_datos = QHBoxLayout()
        fila_datos.addStretch(1)
        from oms_ui.widgets import boton_cabecera

        boton_excel = boton_cabecera("Exportar Excel")
        boton_excel.clicked.connect(lambda: exportar(doc, "excel"))
        fila_datos.addWidget(boton_excel)

        caja_datos = QWidget()
        cd = QVBoxLayout(caja_datos)
        cd.setContentsMargins(0, 0, 0, 0)
        cd.setSpacing(8)
        cd.addLayout(fila_datos)
        cd.addWidget(tabla, 1)
        stack.addWidget(caja_datos)

        # ---- Gráficos: variables a la derecha ----------------------------
        graficos = QWidget()
        gl = QHBoxLayout(graficos)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.setSpacing(16)

        centro = QVBoxLayout()
        centro.setSpacing(8)
        fila_series = QHBoxLayout()
        fila_series.setSpacing(12)
        fila_pdf = QHBoxLayout()
        fila_pdf.addStretch(1)
        boton_pdf = boton_cabecera("Exportar PDF")
        boton_pdf.clicked.connect(lambda: exportar(doc, "pdf"))
        fila_pdf.addWidget(boton_pdf)
        centro.addLayout(fila_pdf)
        centro.addLayout(fila_series)
        grafico = GraficoGrupo("temp", series)
        grafico.direcciones = direcciones
        centro.addWidget(grafico, 1)
        gl.addLayout(centro, 1)

        # Barra de variables (la organización anterior)
        barra = QWidget()
        barra.setFixedWidth(200)
        barra.setStyleSheet("background: transparent; border: none;")
        bl = QVBoxLayout(barra)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(6)
        rotulo = QLabel("VARIABLES")
        rotulo.setStyleSheet(_qss(
            "background: transparent; color: $tenue; font-size: 10px;"
            "font-weight: 600;"
        ))
        bl.addWidget(rotulo)
        botones_grupo: dict[str, QPushButton] = {}
        for clave in ORDEN:
            boton = QPushButton(GRUPOS[clave]["titulo"])
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setStyleSheet(_qss(_pill_qss(False)))
            boton.clicked.connect(
                lambda _f=False, c=clave: elegir_grupo(c)
            )
            bl.addWidget(boton)
            botones_grupo[clave] = boton
        bl.addStretch(1)
        gl.addWidget(barra, 0)

        casillas: dict[str, QCheckBox] = {}

        def _alternar(clave_serie: str) -> None:
            actual = grafico_ref[0]
            if clave_serie in actual.ocultas:
                actual.ocultas.discard(clave_serie)
            else:
                actual.ocultas.add(clave_serie)
            actual.update()

        def elegir_grupo(clave: str) -> None:
            config = GRUPOS[clave]
            datos = {
                serie: series.get(serie, [])
                for _f, _e, serie, _r in config["series"]
            }
            while fila_series.count():
                item = fila_series.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.setParent(None)
                    w.deleteLater()
            casillas.clear()
            for _forma, etiqueta, clave_serie, _rol in config["series"]:
                check = QCheckBox(etiqueta)
                check.setChecked(True)
                check.stateChanged.connect(
                    lambda _st, c=clave_serie: _alternar(c)
                )
                fila_series.addWidget(check)
                casillas[clave_serie] = check
            fila_series.addStretch(1)

            anterior = grafico_ref[0]
            ocultas = set(getattr(anterior, "ocultas", set()))
            centro.removeWidget(anterior)
            anterior.deleteLater()
            nuevo = GraficoGrupo(clave, datos)
            nuevo.ocultas = ocultas & set(datos)
            nuevo.direcciones = direcciones
            centro.addWidget(nuevo, 1)
            grafico_ref[0] = nuevo
            self._chart = nuevo
            self._chart_group = clave
            for clave_grupo, boton_grupo in botones_grupo.items():
                boton_grupo.setStyleSheet(
                    _qss(_pill_qss(clave_grupo == clave))
                )

        grafico_ref = [grafico]
        self._chart = grafico
        stack.addWidget(graficos)

        def exportar(doc_arg: dict, tipo: str) -> None:
            """Exporta ESTE documento, no el de la página."""
            previo = self.doc
            self.doc = doc_arg
            try:
                if tipo == "excel":
                    self.on_export()
                else:
                    self.on_export_pdf()
            finally:
                self.doc = previo

        def ver_datos() -> None:
            stack.setCurrentIndex(0)
            datos_btn.setStyleSheet(_qss(_pill_qss(True)))
            graficos_btn.setStyleSheet(_qss(_pill_qss(False)))

        def ver_graficos() -> None:
            stack.setCurrentIndex(1)
            datos_btn.setStyleSheet(_qss(_pill_qss(False)))
            graficos_btn.setStyleSheet(_qss(_pill_qss(True)))
            elegir_grupo(getattr(self, "_chart_group", ORDEN[0]))

        datos_btn.clicked.connect(ver_datos)
        graficos_btn.clicked.connect(ver_graficos)
        ver_datos()

        col.addWidget(stack, 1)
        return pagina, stack, tabla, modelo, botones_grupo, grafico

    def _on_tab_changed(self, indice: int) -> None:
        """La pestaña de Historial no tiene documento activo."""
        pagina = self.doc_tabs.widget(indice)
        if pagina is self.history_page:
            return

    # -------------------------------------------------------------- helpers

    def _nombres_estacion(self) -> None:
        """Nombres legibles por id; ante cualquier fallo, el código mismo."""
        self._station_names: dict[str, str] = {}
        try:
            filas = self.conn.execute("SELECT id, name FROM stations").fetchall()
        except Exception:  # noqa: BLE001 - el historial nunca se cae por esto
            return
        for fila in filas:
            try:
                self._station_names[str(fila[0])] = str(fila[1])
            except Exception:  # noqa: BLE001
                continue

    def _station_name(self, station_id: str) -> str:
        return getattr(self, "_station_names", {}).get(station_id, station_id)

    def refresh_history(self) -> None:
        self._update_subtitle()
        self._historial_completo = list(summary_service.list_history(self.conn))
        filtrados = [
            e for e in self._historial_completo
            if self.selected_station_summary
            and e["station"] == self.selected_station_summary
        ]
        # Sin estación elegida se muestran los RECIENTES (no todo agrupado).
        self.history_entries = (
            filtrados[:12] if filtrados
            else self._historial_completo[:12]
        )
        self._pintar_estaciones()
        while self.history_layout.count():
            item = self.history_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        self.history_cards = []
        self._nombres_estacion()
        if hasattr(self, "history_title"):
            self.history_title.setText(
                f"RESÚMENES DE {self._station_name(self.selected_station_summary)}".upper()
                if self.selected_station_summary else "RESÚMENES RECIENTES"
            )
        estacion_previa: str | None = None
        for index, entry in enumerate(self.history_entries):
            if entry["station"] != estacion_previa:
                estacion_previa = entry["station"]
                cabecera = _label(
                    self._station_name(entry["station"]), size=16, weight=300)
                cabecera.setContentsMargins(4, 6, 0, 2)
                self.history_layout.addWidget(cabecera)
            cargo = dict(entry)
            cargo["station_name"] = self._station_name(entry["station"])
            entry["station_name"] = cargo["station_name"]
            card = self._make_card(cargo, index)
            self.history_cards.append(card)
            self.history_layout.addWidget(card)
        self.history_layout.addStretch(1)

        has_entries = bool(self.history_entries)
        self.empty_state.setVisible(not has_entries)
        self.history_box.setVisible(has_entries)

    def _make_card(self, entry: dict[str, Any], index: int) -> QWidget:
        card = _ClickableFrame()
        card.setObjectName("historyCard")
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setFixedHeight(81)  # ListView triple linea del kit
        card.setStyleSheet(_qss(
            "QFrame#historyCard { background-color: $superficie;"
            " border: none; border-radius: 0; }"
            "QFrame#historyCard:hover { background-color: $acento_fondo; }"
        ))
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        row = QHBoxLayout(card)
        row.setContentsMargins(15, 0, 15, 0)
        row.setSpacing(14)

        text_box = QVBoxLayout()
        text_box.setSpacing(1)
        text_box.setContentsMargins(0, 10, 0, 10)
        text_box.addWidget(_label(entry["period"], size=15, weight=600))
        text_box.addWidget(_label(
            entry["station_name"], size=13, weight=400, color=_SLATE,
        ))
        detalle = f"{entry['total_dias']} días analizados"
        if entry.get("generado"):
            detalle += f" · generado {str(entry['generado'])[:16].replace('T', ' ')}"
        text_box.addWidget(_label(
            detalle, size=13, weight=400, color=_SLATE,
        ))
        row.addLayout(text_box)
        row.addStretch(1)

        delete = QPushButton()
        delete.setObjectName("deleteSummary")
        delete.setIcon(lucide_icon("trash-2", _qss("$error_texto"), 18))
        delete.setToolTip("Eliminar resumen")
        delete.setCursor(Qt.CursorShape.PointingHandCursor)
        delete.setFixedSize(34, 34)
        delete.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        delete.setStyleSheet(_qss(
            "QPushButton { background: transparent; border: none;"
            " border-radius: 0; }"
            "QPushButton:hover { background-color: $error_suave; }"
        ))
        delete.clicked.connect(lambda _=False, e=entry: self.on_delete(e))
        row.addWidget(delete)

        arrow = QLabel()
        arrow.setPixmap(lucide_icon("arrow-right", _VIOLET, 16).pixmap(QSize(16, 16)))
        arrow.setStyleSheet("background: transparent;")
        row.addWidget(arrow)

        card.clicked.connect(lambda i=index: self.open_history_entry(i))
        return card

    def _refresh_meta(self) -> None:
        meta = (self.doc or {}).get("meta") or {}
        if not hasattr(self, "meta_title"):
            # Las pestañas de documento no llevan la cabecera de metadatos.
            return
        self.meta_title.setText(str(meta.get("estacion", "")))
        self.meta_detail.setText(
            f"Período: {meta.get('periodo', '')}   ·   "
            f"Días analizados: {meta.get('total_dias', 0)}"
        )

    def _begin_progress(self) -> None:
        self.progress.setRange(0, 0)  # busy indicator while SQLite runs
        self.progress.show()
        self._status("Generando resumen…")

    def _end_progress(self) -> None:
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.progress.hide()

    def _status(self, text: str, *, error: bool = False) -> None:
        color = "$error_fuerte" if error else _EMERALD
        self.status_label.setText(text)
        self.status_label.setStyleSheet(_qss(
            f"QLabel {{ font-size: 12px; font-weight: 600; color: {color};"
            " background: transparent; }"
        ))


__all__ = ["MONTHS", "SummaryPage", "SummaryTableModel"]
