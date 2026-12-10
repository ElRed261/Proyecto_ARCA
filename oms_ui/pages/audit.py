"""AuditPage — the module's drill-down, replicated from the OLD.

Faithful port of ``OLD/.../audit/pages/AuditPage.jsx``: the orange header with
the "Reporte General de Errores" button, the clickable breadcrumb bar
(Estaciones › Estación X › Año › Mes) and the four steps as CARD GRIDS — one card
per station, year, month and day — instead of the list widgets this page used
to be. The day row carries exactly what the oracle shows: the day with its
date, the observer, the registered hours and the error/correction/unreviewed
badges plus the orange "Auditar" button.

Colours follow the oracle's accent: ``$naranja_alt`` (orange 500) for the module.
"""

from __future__ import annotations

import calendar
import datetime

import sqlite3
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from oms_core.services import access
from oms_core.services import audit as audit_service
from oms_ui.icons import lucide_icon

ACCENT = "$naranja_alt"

def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado (S1)."""
    from string import Template

    from oms_ui import theme as _theme

    return Template(plantilla).substitute(_theme.palette_actual())

_PAGE_QSS = """
QWidget#auditPage { background-color: $superficie; }
QFrame#auditCard { background: $superficie; border: 1px solid $borde;
    border-radius: 0; }
QFrame#auditCard:hover { border-color: $naranja_debil; }
QFrame#auditPanel { background: $panel_alt; border: 1px solid $borde;
    border-radius: 0; }
QFrame#crumbBar { background: $superficie; border: 1px solid $panel;
    border-radius: 0; }
QLabel#crumb { color: $suave; font-weight: 600; font-size: 13px; }
QLabel#crumbActive { color: $naranja_alt; font-weight: 600; font-size: 13px; }
QLabel#stepTitle { color: $texto; font-size: 18px; font-weight: 600; }
QLabel#cardHint { color: $suave_alt; font-size: 10px; font-weight: 600;
    }
QLabel#cardTitle { color: $texto; font-size: 16px; font-weight: 600; }
QLabel#cardFooter { color: $naranja_fuerte; font-size: 12px; font-weight: 600; }
QLabel#dayTitle { color: $texto; font-size: 15px; font-weight: 600; }
QLabel#dayMeta { color: $suave_alt; font-size: 12px; }
QPushButton#moduleTitle { color: $texto_alt; font-size: 26px; font-weight: 600;
    text-align: left; border: none; background: transparent; }
QPushButton#monthPicker { background: $superficie; color: $texto;
    border: 1px solid $borde_input; border-radius: 0; padding: 4px 12px;
    font-size: 13px; font-weight: 600; }
QPushButton#monthPicker:hover { border-color: $naranja_fuerte; color: $naranja_fuerte; }
QPushButton#reportButton { background: $naranja_fuerte; color: $sobre_acento; border: none;
    border-radius: 0; padding: 9px 16px; font-weight: 600; }
QPushButton#backButton { background: $superficie; color: $naranja_alt;
    border: 1px solid $naranja_debil; border-radius: 0; padding: 6px 14px;
    font-weight: 600; }
QPushButton#auditButton { background: $superficie; color: $texto; border: 1px solid $borde;one;
    border-radius: 0; padding: 7px 14px; font-weight: 600; }
QPushButton#auditButton:hover { border-color: $naranja_fuerte; color: $naranja_fuerte; }
"""


def day_badge(conn: sqlite3.Connection, station_id: str, day: dict) -> str:
    """The day's badge text: counts plus whether the audit was closed.

    The row renders individual pills (like the oracle), but the RULE of what a
    day says lives here so callers and tests share one wording.
    """
    closed = audit_service.get_audit_day(
        conn, station_id=station_id, fecha=day["date"]
    )
    badges: list[str] = []
    if day.get("error_count"):
        count = day["error_count"]
        badges.append(f"{count} error" + ("" if count == 1 else "es"))
    if day.get("correction_count"):
        count = day["correction_count"]
        badges.append(f"{count} corrección" + ("" if count == 1 else "es"))
    badges.append("auditado" if closed is not None else "sin auditar")
    return f" ({', '.join(badges)})"


class _Card(QFrame):
    """A clickable card (the oracle's divs with onClick)."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("auditCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event) -> None:  # QMouseEvent
        self.clicked.emit()
        super().mousePressEvent(event)


#: pill styles: red errors, emerald corrections, slate unreviewed
_BADGE_STYLES: dict[str, str] = {
    "error": "background: $error_suave; color: $error_fuerte; border: 1px solid $error_suave;",
    "ok": "background: $ok_fondo; color: $ok_texto; border: 1px solid $ok_borde;",
    "muted": "background: $panel; color: $tenue; border: 1px solid $borde;",
}


class _Badge(QLabel):
    """Small pill: red errors, emerald corrections, slate unreviewed."""

    def __init__(self, text: str, kind: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setStyleSheet(
            _BADGE_STYLES.get(kind, _BADGE_STYLES["muted"])
            + "border-radius: 0; padding: 3px 9px; font-size: 11px;"
            "font-weight: 600;"
        )


# --------------------------------------------------------------- widgets E

def _entero_en_rango(valor, defecto: int, minimo: int, maximo: int) -> int:
    """Entero del período, acotado al rango: nunca produce un año absurdo."""
    try:
        numero = int(str(valor).strip())
    except (TypeError, ValueError):
        return defecto
    return max(minimo, min(maximo, numero))


def _combo_compacto(width: int) -> QComboBox:
    combo = QComboBox()
    combo.setFixedWidth(width)
    combo.setFixedHeight(28)
    combo.setStyleSheet(_qss(
        "QComboBox { background: $superficie; border: 1px solid $borde_input;"
        " border-radius: 0; padding: 2px 8px; color: $texto; font-size: 12px; }"
    ))
    return combo


def _label_cabecera(texto: str) -> QLabel:
    lab = QLabel(texto)
    lab.setStyleSheet(_qss(
        "color: $suave_alt; font-size: 10px; font-weight: 600;"
        "background: transparent;"
    ))
    return lab


def _label_titulo(texto: str, px: int = 17) -> QLabel:
    lab = QLabel(texto)
    lab.setStyleSheet(_qss(
        f"color: $texto_alt; font-size: {px}px; font-weight: 600;"
        "background: transparent;"
    ))
    return lab


def _label_meta(texto: str) -> QLabel:
    lab = QLabel(texto)
    lab.setStyleSheet(_qss(
        "color: $suave_alt; font-size: 11px; background: transparent;"
    ))
    return lab


def _punto(color: str) -> QLabel:
    """Punto de la leyenda: recibe el rol ya resuelto por la plantilla."""
    lab = QLabel()
    lab.setFixedSize(7, 7)
    lab.setStyleSheet(_qss(f"background: ${color}; border-radius: 0;"))
    return lab


def _monograma(nombre: str) -> QLabel:
    iniciales = "".join(parte[0] for parte in nombre.split()[:2]).upper() or "??"
    lab = QLabel(iniciales)
    lab.setFixedSize(38, 38)
    lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lab.setStyleSheet(_qss(
        "background: $naranja_fondo; color: $naranja_fuerte; border-radius: 0;"
        "font-weight: 600; font-size: 13px;"
    ))
    return lab


def _tarjeta_conteo(titulo: str, valor: str) -> QFrame:
    caja = QFrame()
    caja.setObjectName("countCard")
    col = QVBoxLayout(caja)
    col.setContentsMargins(12, 8, 12, 8)
    col.setSpacing(0)
    alfa = {"PENDIENTES": "error", "POR APROBAR": "ok"}.get(titulo, "marca")
    col.addWidget(_tarjeta_texto(titulo, alfa, chico=True))
    col.addWidget(_tarjeta_texto(valor, alfa))
    return caja


def _tarjeta_texto(texto: str, alfa: str, *, chico: bool = False) -> QLabel:
    if alfa == "error":
        fondo, tinta = "$error_suave", "$error_texto"
    elif alfa == "ok":
        fondo, tinta = "$ok_fondo", "$ok_texto"
    else:
        fondo, tinta = ("$naranja_fondo", "$naranja_fuerte")
    lab = QLabel(texto)
    if chico:
        lab.setParent(None)  # se re-parenta en el layout de la tarjeta
        lab.setStyleSheet(_qss(
            f"background: {fondo}; color: {tinta}; font-size: 9px;"
            "font-weight: 600; border-radius: 0;"
        ))
    else:
        lab.setStyleSheet(_qss(
            f"background: {fondo}; color: {tinta}; font-size: 20px;"
            "font-weight: 600; border-radius: 0;"
        ))
    return lab


def _boton_primario(texto: str) -> QPushButton:
    boton = QPushButton(texto)
    boton.setObjectName("pendingButton")
    return boton


def _boton_chevron(texto: str) -> QPushButton:
    boton = QPushButton(texto)
    boton.setObjectName("ghost")
    boton.setFixedWidth(32)
    return boton


class _StationRow(QFrame):
    """Una estación de la lista: punto de estado, nombre y código."""

    clicked = Signal()

    def __init__(self, nombre: str, codigo: str, activa: bool,
                 parent: QWidget | None = None, estado: str = "sin") -> None:
        super().__init__(parent)
        self.setObjectName("stationRowActive" if activa else "stationRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(_qss(
            ("QFrame#stationRowActive { background: $superficie; border: none; }")
            if activa else
            ("QFrame#stationRow { background: $superficie; border: none; }"
             "QFrame#stationRow:hover { background: $acento_fondo; }")
        ))
        self.setFixedHeight(52)
        col = QHBoxLayout(self)
        col.setContentsMargins(12, 0, 12, 0)
        col.setSpacing(10)
        punto = QLabel()
        punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        punto.setFixedSize(8, 8)
        _rol_punto = {"con": "$ok", "pendiente": "$error_texto"}.get(estado, "$tenue")
        punto.setStyleSheet(_qss(
            f"background: {_rol_punto}; border: none; border-radius: 4px;"
        ))
        col.addWidget(punto, 0, Qt.AlignmentFlag.AlignVCenter)
        texto = QVBoxLayout()
        texto.setSpacing(1)
        titulo = _label_titulo(nombre, px=15)
        titulo.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        texto.addWidget(titulo)
        codigo_lbl = _label_meta(codigo)
        codigo_lbl.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 12px;"
        ))
        texto.addWidget(codigo_lbl)
        col.addLayout(texto, 1)
        if activa:
            flecha = QLabel("›")
            flecha.setStyleSheet(_qss(
                "color: $rust; font-size: 13px; font-weight: 600;"
                "background: transparent;"
            ))
            col.addWidget(flecha)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - API de Qt
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


class _DayCell(QFrame):
    """Celda del calendario: sin caja, círculo del número y punto de estado."""

    clicked = Signal()

    def __init__(self, dia: int, estado: str, texto: str,
                 parent: QWidget | None = None, hoy: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("dayCell")
        self.estado = estado
        self.texto = texto
        self.setStyleSheet("background: transparent; border: none;")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        col = QVBoxLayout(self)
        col.setContentsMargins(1, 2, 1, 2)
        col.setSpacing(0)
        numero = QLabel(str(dia))
        numero.setFixedSize(34, 34)
        numero.setAlignment(Qt.AlignmentFlag.AlignCenter)
        numero.setToolTip(texto)
        if estado == "pendiente":
            tinta = "$error_texto"
        elif estado == "con":
            tinta = "$texto"
        else:
            tinta = "$tenue"
        borde = "border: 2px solid $rust;" if hoy else "border: none;"
        numero.setStyleSheet(_qss(
            f"QLabel {{ background: transparent; color: {tinta}; {borde}"
            "border-radius: 17px; font-size: 15px; font-weight: 600; }"
            "QLabel:hover { background: $pestana; }"
        ))
        col.addWidget(numero, 0, Qt.AlignmentFlag.AlignHCenter)
        punto = QLabel()
        punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        punto.setFixedSize(5, 5)
        rol_punto = {"con": "$ok", "pendiente": "$error_texto"}.get(estado, "$tenue")
        punto.setStyleSheet(_qss(
            f"background: {rol_punto}; border: none; border-radius: 2px;"
        ))
        col.addWidget(punto, 0, Qt.AlignmentFlag.AlignHCenter)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - API de Qt
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


class AuditPage(QWidget):
    """Stations -> years -> months -> days drill-down (oracle look)."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        base_dir: str | Path,
        role: str = "admin",
        on_open_day: Callable[[str, str], None] | None = None,
        on_open_report: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.conn = conn
        self.base_dir = Path(base_dir)
        self.role = role
        self.denied = not access.can_access(role, "audit")
        self._on_open_day = on_open_day
        self._on_open_report = on_open_report

        self.step = 1
        self.selected_station: str | None = None
        self.selected_year: str | None = None
        self.selected_month: str | None = None
        self.station_cards: list[_Card] = []
        self.year_cards: list[_Card] = []
        self.month_cards: list[_Card] = []
        self.day_rows: list[QFrame] = []

        self.setObjectName("auditPage")
        self.setStyleSheet(_qss(_PAGE_QSS))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 24, 32, 16)
        outer.setSpacing(12)

        if self.denied:
            self.denial_label = QLabel(
                "Acceso denegado: la auditoría requiere rol admin o control_calidad."
            )
            outer.addWidget(self.denial_label)
            self.back_button = QPushButton("← Volver al Dashboard")
            self.report_button = QPushButton("Reporte General de Errores")
            self.breadcrumb_label = QLabel("Estaciones")
            self.status_label = QLabel("")
            return

        self._build_header(outer)

        self.panel = QFrame()
        self.panel.setObjectName("auditPanel")
        self.panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.panel.setStyleSheet(_qss(
            "background: $superficie; border: none; border-radius: 0;"
        ))
        self.panel_layout = QVBoxLayout(self.panel)
        self.panel_layout.setContentsMargins(18, 16, 18, 18)
        self.panel_layout.setSpacing(12)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.panel)
        outer.addWidget(scroll, 1)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet(_qss("color: $tenue; font-size: 11px;"))
        outer.addWidget(self.status_label)

        self._set_step(1)

    # ---------------------------------------------------------------- header

    def _build_header(self, outer: QVBoxLayout) -> None:
        header = QHBoxLayout()
        # the owner did not want a back button here: the rail and the
        # breadcrumbs already move you
        self.back_button = QPushButton("← Volver al Dashboard")
        self.back_button.hide()
        self.back_button.clicked.connect(self._on_back)

        titles = QVBoxLayout()
        titles.setSpacing(0)
        self.title_label = QLabel("Auditoría")
        self.title_label.setObjectName("moduleTitle")
        self.title_label.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 34px; font-weight: 300;"
        ))
        self.subtitle_label = QLabel(
            "Control de Calidad, Marcado de Errores y Superposición de Correcciones"
        )
        self.subtitle_label.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 13px;"
        ))
        titles.addWidget(self.title_label)
        titles.addWidget(self.subtitle_label)
        header.addLayout(titles, 1)

        from oms_ui.widgets import boton_cabecera

        self.report_button = boton_cabecera(
            "Reporte General de Errores", primario=True, rol="rust"
        )
        self.report_button.setObjectName("reportButton")
        self.report_button.clicked.connect(self._open_report)
        header.addWidget(self.report_button, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addLayout(header)

    # ------------------------------------------------------- explorador (E)

    def _set_step(self, step: int) -> None:
        """Compatibilidad con el asistente anterior: los pasos 2/3 no existen.

        La ventana es una sola (lista + panel + calendario), así que cualquier
        paso distinto de 1 y 4 se trata como la ventana del explorador.
        """
        self.step = 1 if step in (1, 2, 3) else 4
        self._clear_panel()
        self._render_explorador()

    def _clear_panel(self) -> None:
        while self.panel_layout.count():
            item = self.panel_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            layout = item.layout()
            if layout is not None:
                while layout.count():
                    child = layout.takeAt(0)
                    if child.widget() is not None:
                        child.widget().deleteLater()

    def _render_explorador(self) -> None:
        """La ventana única: estaciones a la izquierda, resumen y calendario."""
        self.station_cards = []
        self.year_cards = []
        self.month_cards = []
        self.day_rows = []
        stations = audit_service.browse_stations(self.base_dir, self.conn)
        self.stations_list = stations
        if not stations:
            self.panel_layout.addWidget(
                self._empty_state(
                    "radio", "No se encontraron directorios de estaciones en synop."
                )
            )
            self.panel_layout.addStretch(1)
            return
        if not self.selected_station:
            self.selected_station = stations[0].get("code")
        self._asegurar_periodo()

        nombre = self._station_name(self.selected_station) or self.selected_station or ""
        periodo = self._periodo_texto()
        if hasattr(self, "subtitle_label"):
            self.subtitle_label.setText(f"{nombre} — {periodo}".strip(" —"))
        resumen = audit_service.station_month_summary(
            self.base_dir, self.conn,
            self.selected_station or "",
            self.selected_year or str(datetime.date.today().year),
            self.selected_month or f"{datetime.date.today().month:02d}",
        )
        self.month_summary = resumen

        fila = QHBoxLayout()
        fila.setSpacing(20)
        # AlignTop: cada tarjeta conserva su alto de contenido; así la leyenda
        # del calendario no se sale de su caja.
        fila.addWidget(
            self._calendario(resumen), 1, Qt.AlignmentFlag.AlignTop
        )
        fila.addWidget(
            self._station_list(stations), 0, Qt.AlignmentFlag.AlignTop
        )
        columna = QVBoxLayout()
        columna.setSpacing(20)
        columna.addLayout(fila)
        columna.addWidget(self._hallazgos(resumen))
        columna.addStretch(1)
        self.panel_layout.addLayout(columna, 1)

    def _asegurar_periodo(self) -> None:
        """Período por defecto: el mes con datos más reciente de la estación.

        Sin período no hay calendario que pintar, y elegir "hoy" mostraría un
        mes vacío casi siempre: se toma el último mes con dato.
        """
        if self.selected_year and self.selected_month:
            return
        anios = audit_service.browse_years_with_data(
            self.base_dir, self.conn, self.selected_station or ""
        )
        if not anios:
            hoy = datetime.date.today()
            self.selected_year = self.selected_year or f"{hoy.year:04d}"
            self.selected_month = self.selected_month or f"{hoy.month:02d}"
            return
        self.selected_year = self.selected_year or anios[0]
        meses = audit_service.browse_months_with_data(
            self.base_dir, self.conn, self.selected_station or "", self.selected_year
        )
        self.selected_month = self.selected_month or (meses[-1] if meses else "01")

    # -- lista ------------------------------------------------------------

    def _station_list(self, stations: list[dict[str, str]]) -> QWidget:
        lista = QFrame()
        lista.setObjectName("auditCard")
        lista.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        lista.setFixedWidth(272)
        lista.setStyleSheet(_qss(
            "background: $panel; border: none; border-radius: 0;"
        ))
        col = QVBoxLayout(lista)
        col.setContentsMargins(14, 12, 14, 14)
        col.setSpacing(8)
        cabecera = _label_cabecera("ESTACIONES")
        cabecera.setStyleSheet(_qss(
            "background: transparent; color: $texto; font-size: 11px;"
            "font-weight: 600;"
            "border-bottom: 2px solid $rust; padding-bottom: 5px;"
        ))
        col.addWidget(cabecera)
        # Contenedor con scroll propio: la tarjeta no crece con la cantidad
        # de estaciones, así el calendario y los hallazgos caben en pantalla.
        host = QWidget()
        host.setStyleSheet("background: transparent; border: none;")
        host_l = QVBoxLayout(host)
        host_l.setContentsMargins(0, 0, 0, 0)
        host_l.setSpacing(2)
        for station in stations:
            codigo = str(station.get("code") or "")
            nombre = station.get("name") or codigo
            activa = codigo == self.selected_station
            try:
                _res = audit_service.station_month_summary(
                    self.base_dir, self.conn, codigo,
                    self.selected_year or str(datetime.date.today().year),
                    self.selected_month or f"{datetime.date.today().month:02d}",
                )
                estado = (
                    "pendiente" if _res["pendientes"]
                    else "con" if _res["dias_con_datos"] else "sin"
                )
            except Exception:  # noqa: BLE001 - el punto degrada a sin datos
                estado = "sin"
            fila = _StationRow(nombre, codigo, activa, estado=estado)
            fila.clicked.connect(
                lambda _checked=False, c=codigo: self._on_station_clicked(c)
            )
            host_l.addWidget(fila)
            self.station_cards.append(fila)
        host_l.addStretch(1)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        area.setWidget(host)
        # Alto del área de estaciones = alto del calendario (misma línea base).
        area.setFixedHeight(256)
        col.addWidget(area)
        return lista

    def _hallazgos(self, resumen: dict) -> QWidget:
        """Hallazgos del mes como en el sandbox: filas punto/campo/nota/valor
        con los conteos reales del resumen del mes."""
        panel = QFrame()
        panel.setObjectName("auditCard")
        panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        panel.setStyleSheet(_qss(
            "background: $panel; border: none; border-radius: 0;"
        ))
        col = QVBoxLayout(panel)
        col.setContentsMargins(14, 12, 14, 14)
        col.setSpacing(8)
        ultimo = resumen.get("ultimo") or ""
        titulo = (
            f"HALLAZGOS DEL DÍA {int(ultimo[8:10])}" if len(ultimo) >= 10
            else "HALLAZGOS DEL MES"
        )
        cabecera = _label_cabecera(titulo)
        cabecera.setStyleSheet(_qss(
            "background: transparent; color: $texto; font-size: 11px;"
            "font-weight: 600;"
            "border-bottom: 2px solid $rust; padding-bottom: 5px;"
        ))
        col.addWidget(cabecera)
        pendientes = int(resumen["pendientes"])
        por_aprobar = int(resumen["por_aprobar"])
        filas = (
            ("$error_texto" if pendientes else "$ok", "Marcas sin corregir",
             "errores abiertos en el mes", str(pendientes)),
            ("$ok", "Correcciones por aprobar",
             "en espera de revisión", str(por_aprobar)),
            ("$ok", "Días con datos",
             f"en {self._mes_texto().lower()}", str(resumen["dias_con_datos"])),
            ("$tenue", "Último día con dato",
             "observación registrada más reciente",
             self._fecha_corta(resumen["ultimo"])),
        )
        for rol, campo, nota, valor in filas:
            fila = QFrame()
            fila.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            fila.setStyleSheet(_qss(
                "background: $superficie; border: none; border-radius: 0;"
            ))
            h = QHBoxLayout(fila)
            h.setContentsMargins(12, 8, 12, 8)
            h.setSpacing(10)
            punto = QLabel()
            punto.setFixedSize(7, 7)
            punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            punto.setStyleSheet(_qss(
                f"background: {rol}; border: none; border-radius: 3px;"
            ))
            h.addWidget(punto, 0, Qt.AlignmentFlag.AlignVCenter)
            textos = QVBoxLayout()
            textos.setSpacing(1)
            t = QLabel(campo)
            t.setStyleSheet(_qss(
                "background: transparent; border: none; color: $texto;"
                "font-size: 15px; font-weight: 600;"
            ))
            textos.addWidget(t)
            d = QLabel(nota)
            d.setStyleSheet(_qss(
                "background: transparent; border: none; color: $suave;"
                "font-size: 12px;"
            ))
            textos.addWidget(d)
            h.addLayout(textos, 1)
            v = QLabel(valor)
            v.setStyleSheet(_qss(
                "background: transparent; border: none; color: $suave;"
                "font-size: 13px;"
            ))
            h.addWidget(v, 0, Qt.AlignmentFlag.AlignVCenter)
            col.addWidget(fila)
        return panel

    def _periodo_texto(self) -> str:
        mes = audit_service.MONTH_NAMES.get(
            self.selected_month or "", self.selected_month or ""
        )
        return f"{self.selected_year or ''}".strip() and f"{mes} {self.selected_year}" or mes

    @staticmethod
    def _fecha_corta(fecha: str) -> str:
        if not fecha or len(fecha) < 10:
            return "—"
        return f"{fecha[8:10]}/{fecha[5:7]}"

    # -- calendario -------------------------------------------------------

    def _fila_mes(self) -> QHBoxLayout:
        """Título del calendario: el período abre el selector; ‹ › cambian el mes."""
        fila = QHBoxLayout()
        fila.setSpacing(8)
        fila.setContentsMargins(0, 0, 0, 0)
        self.month_button = QPushButton(self._mes_texto())
        self.month_button.setObjectName("monthPicker")
        self.month_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.month_button.setToolTip("Elegir año y mes")
        self.month_button.setStyleSheet(_qss(
            "QPushButton { background: transparent; border: none;"
            "color: $texto; font-size: 24px; font-weight: 300;"
            "text-align: left; padding: 0; }"
            "QPushButton:hover { color: $rust; }"
        ))
        self.month_button.clicked.connect(self._abrir_selector_periodo)
        fila.addWidget(self.month_button)
        fila.addStretch(1)
        for simbolo, delta, attr in (("‹", -1, "month_prev_button"),
                                     ("›", 1, "month_next_button")):
            boton = QPushButton(simbolo)
            boton.setFixedSize(28, 28)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setStyleSheet(_qss(
                "QPushButton { background: transparent; border: none;"
                "font-size: 20px; color: $suave; padding: 0; }"
                "QPushButton:hover { background: $pestana; color: $texto; }"
            ))
            boton.clicked.connect(
                lambda _checked=False, d=delta: self._cambiar_mes(d)
            )
            setattr(self, attr, boton)
            fila.addWidget(boton)
        return fila

    def _abrir_selector_periodo(self) -> None:
        """Popup de período: años con dato arriba, meses en rejilla debajo."""
        menu = QMenu(self)
        anios = audit_service.browse_years_with_data(
            self.base_dir, self.conn, self.selected_station or ""
        ) or [str(datetime.date.today().year)]
        sub_anio = menu.addMenu("Año")
        for anio in anios:
            accion = sub_anio.addAction(anio)
            accion.setCheckable(True)
            accion.setChecked(anio == self.selected_year)
            accion.triggered.connect(
                lambda _checked=False, a=anio: self._elegir_periodo(anio=a)
            )
        sub_mes = menu.addMenu("Mes")
        for numero in range(1, 13):
            clave = f"{numero:02d}"
            nombre = audit_service.MONTH_NAMES.get(clave, clave).capitalize()
            accion = sub_mes.addAction(nombre)
            accion.setCheckable(True)
            accion.setChecked(clave == self.selected_month)
            accion.triggered.connect(
                lambda _checked=False, m=clave: self._elegir_periodo(mes=m)
            )
        menu.exec(self.month_button.mapToGlobal(self.month_button.rect().bottomLeft()))

    def _elegir_periodo(self, *, anio: str | None = None, mes: str | None = None) -> None:
        if anio:
            self.selected_year = str(anio)
        if mes:
            self.selected_month = str(mes)
        self._recargar_panel()

    def _mes_texto(self) -> str:
        mes = audit_service.MONTH_NAMES.get(self.selected_month or "", "")
        return f"{mes.capitalize() if mes else ''} {self.selected_year or ''}".strip()

    def _on_year_pick(self, _indice: int = -1) -> None:
        anio = self.year_combo.currentData()
        if anio and anio != self.selected_year:
            self.selected_year = str(anio)
            self._recargar_panel()

    def _on_month_pick(self, _indice: int = -1) -> None:
        mes = self.month_combo.currentData()
        if mes and mes != self.selected_month:
            self.selected_month = str(mes)
            self._recargar_panel()

    def _recargar_panel(self) -> None:
        self._clear_panel()
        self._render_explorador()

    def _cambiar_mes(self, delta: int) -> None:
        """‹ › del calendario: mueve el mes y lo recarga, como el de la PC."""
        hoy = datetime.date.today()
        year = _entero_en_rango(self.selected_year, hoy.year, 2000, 2100)
        month = _entero_en_rango(self.selected_month, hoy.month, 1, 12)
        # aritmética de índice continuo y validación de rango: un mes corrupto
        # no puede producir un año absurdo como 4666.
        indice = year * 12 + (month - 1) + int(delta)
        anio, mes = divmod(indice, 12)
        self.selected_year = f"{max(2000, min(2100, anio)):04d}"
        self.selected_month = f"{mes + 1:02d}"
        self._recargar_panel()

    def _calendario(self, resumen: dict) -> QWidget:
        """Tarjeta del calendario: título, letras, grilla sin bordes y leyenda."""
        caja = QFrame()
        caja.setObjectName("calendarBox")
        caja.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        caja.setStyleSheet(_qss(
            "background: $panel; border: none; border-radius: 0;"
        ))
        col = QVBoxLayout(caja)
        col.setContentsMargins(20, 12, 20, 12)
        col.setSpacing(4)
        col.addLayout(self._fila_mes())
        # Interlineado título -> letras: 20 px (con 8 todavía se veían cerca).
        col.addSpacing(20)

        letras = QGridLayout()
        letras.setContentsMargins(0, 0, 0, 0)
        letras.setSpacing(0)
        for j, nombre in enumerate(("L", "M", "X", "J", "V", "S", "D")):
            cabecera = QLabel(nombre)
            cabecera.setFixedHeight(18)
            cabecera.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cabecera.setStyleSheet(_qss(
                "background: transparent; color: $texto;"
                "font-size: 12px; font-weight: 600; border: none;"
            ))
            letras.addWidget(cabecera, 0, j)
        col.addLayout(letras)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(0)
        year = int(self.selected_year or datetime.date.today().year)
        month = int(self.selected_month or datetime.date.today().month)
        hoy = datetime.date.today()
        dias = calendar.monthrange(year, month)[1]
        primero = datetime.date(year, month, 1).weekday()  # lunes = 0
        por_dia = resumen.get("por_dia") or {}
        for dia in range(1, dias + 1):
            posicion = primero + dia - 1
            fecha = f"{year:04d}-{month:02d}-{dia:02d}"
            datos = por_dia.get(fecha)
            if datos is None:
                estado, texto = "sin", "—"
            elif datos["errores"]:
                estado, texto = "pendiente", str(datos["errores"])
            else:
                estado, texto = "con", str(datos["correcciones"] or "1")
            celda = _DayCell(
                dia, estado, texto,
                hoy=(hoy.year == year and hoy.month == month and hoy.day == dia),
            )
            celda.clicked.connect(
                lambda _checked=False, f=fecha, e=estado: self._on_day_clicked(f, e)
            )
            grid.addWidget(celda, posicion // 7, posicion % 7)
            self.day_rows.append(celda)
        col.addLayout(grid)
        # Sin este stretch el alto sobrante se reparte entre las filas y el
        # calendario parece estirado (huecos gigantes entre numeros).
        col.addStretch(1)

        leyenda = QHBoxLayout()
        leyenda.setSpacing(6)
        leyenda.addStretch(1)
        for rol, texto in (
            ("ok", "con observación"),
            ("error_texto", "con marcas"),
            ("tenue", "sin datos"),
        ):
            punto = QLabel()
            punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            punto.setFixedSize(6, 6)
            punto.setStyleSheet(_qss(
                f"background: ${rol}; border: none; border-radius: 3px;"
            ))
            leyenda.addWidget(punto)
            leyenda.addWidget(_label_meta(texto))
            leyenda.addSpacing(10)
        leyenda.addStretch(1)
        col.addLayout(leyenda)
        return caja

    def _on_day_clicked(self, fecha: str, estado: str) -> None:
        """Un día con dato abre su auditoría; un día vacío no inventa nada."""
        if estado == "sin":
            # El período es un botón desde que se cambiaron las flechas: no
            # queda ningún `month_label` al que escribirle.
            mes = audit_service.MONTH_NAMES.get(self.selected_month or "", "")
            periodo = f"{mes.capitalize()} {self.selected_year or ''}".strip()
            # El botón del período sólo existe después del primer render: si
            # todavía no se pintó, el aviso va al pie y no se rompe el clic.
            boton = getattr(self, "month_button", None)
            if boton is not None:
                boton.setText(periodo)
            self.status_label.setText(f"{fecha} · sin observación registrada")
            return
        self.selected_month = fecha[5:7]
        self.selected_year = fecha[:4]
        self._open_day_for(fecha)

    def _step_title(self, icon: str, text: str) -> QWidget:
        holder = QWidget()
        holder.setStyleSheet(_qss("background: transparent;"))
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        glyph = QLabel()
        glyph.setPixmap(lucide_icon(icon, ACCENT, 18).pixmap(18, 18))
        title = QLabel(text)
        title.setObjectName("stepTitle")
        row.addWidget(glyph)
        row.addWidget(title, 1)
        return holder

    def _empty_state(self, icon: str, message: str) -> QWidget:
        box = QFrame()
        box.setObjectName("auditCard")
        column = QVBoxLayout(box)
        column.setContentsMargins(20, 40, 20, 40)
        column.setSpacing(8)
        glyph = QLabel()
        glyph.setPixmap(lucide_icon(icon, _qss("$borde_input"), 40).pixmap(40, 40))
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text = QLabel(message)
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text.setStyleSheet(_qss("color: $suave_alt; font-weight: 600;"))
        column.addWidget(glyph)
        column.addWidget(text)
        return box

    def _grid(self, columns: int) -> tuple[QWidget, QGridLayout]:
        holder = QWidget()
        holder.setObjectName("cardStrip")
        holder.setStyleSheet(_qss(
            "QWidget#cardStrip, QWidget#cardStrip > QWidget { background: transparent; }"
        ))
        grid = QGridLayout(holder)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        for column in range(columns):
            grid.setColumnStretch(column, 1)
        return holder, grid

    # ------------------------------------------------------------- stations

    def _render_stations(self) -> None:
        self.station_cards = []
        self.panel_layout.addWidget(
            self._step_title("radio", "Seleccione una Estación Meteorológica")
        )
        stations = audit_service.browse_stations(self.base_dir, self.conn)
        self.stations_list = stations  # name kept: callers/tests read it
        if not stations:
            self.panel_layout.addWidget(
                self._empty_state(
                    "radio",
                    "No se encontraron directorios de estaciones en synop.",
                )
            )
            self.panel_layout.addStretch(1)
            return
        holder, grid = self._grid(4)
        for index, station in enumerate(stations):
            card = _Card()
            column = QVBoxLayout(card)
            column.setContentsMargins(14, 12, 14, 12)
            column.setSpacing(4)
            hint = QLabel("ESTACIÓN")
            hint.setObjectName("cardHint")
            name = QLabel(station.get("name") or station.get("code", ""))
            name.setObjectName("cardTitle")
            footer = QHBoxLayout()
            explorar = QLabel("Explorar años")
            explorar.setObjectName("cardFooter")
            arrow = QLabel()
            arrow.setPixmap(
                lucide_icon("chevron-right", _qss("$tenue"), 14).pixmap(14, 14)
            )
            footer.addWidget(explorar)
            footer.addStretch(1)
            footer.addWidget(arrow)
            column.addWidget(hint)
            column.addWidget(name)
            column.addLayout(footer)
            code = station.get("code")
            card.clicked.connect(
                lambda _checked=False, c=code: self._on_station_clicked(c)
            )
            grid.addWidget(card, index // 4, index % 4)
            self.station_cards.append(card)
        self.panel_layout.addWidget(holder)
        self.panel_layout.addStretch(1)

    def _station_name(self, code: str | None) -> str:
        for station in getattr(self, "stations_list", []) or []:
            if station.get("code") == code:
                return station.get("name") or code or ""
        return code or ""

    def _on_station_clicked(self, code: str | None) -> None:
        if not code:
            return
        self.selected_station = code
        self.selected_year = None
        self.selected_month = None
        self._set_step(2)

    # ---------------------------------------------------------------- years

    def _render_years(self) -> None:
        self.year_cards = []
        self.panel_layout.addWidget(
            self._step_title("calendar", "Seleccione el Año de Observación")
        )
        years = audit_service.browse_years(
            self.base_dir, self.selected_station or ""
        )
        self.years_list = years
        if not years:
            self.panel_layout.addWidget(
                self._empty_state(
                    "calendar", "No hay carpetas de años para esta estación."
                )
            )
            self.panel_layout.addStretch(1)
            return
        holder, grid = self._grid(4)
        for index, year in enumerate(years):
            card = _Card()
            column = QVBoxLayout(card)
            column.setContentsMargins(14, 16, 14, 16)
            column.setSpacing(2)
            glyph = QLabel()
            glyph.setPixmap(lucide_icon("calendar", _qss("$tenue"), 26).pixmap(26, 26))
            glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label = QLabel(str(year))
            label.setObjectName("cardTitle")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            column.addWidget(glyph)
            column.addWidget(label)
            card.clicked.connect(lambda y=year: self._on_year_clicked(y))
            grid.addWidget(card, index // 4, index % 4)
            self.year_cards.append(card)
        self.panel_layout.addWidget(holder)
        self.panel_layout.addStretch(1)

    def _on_year_clicked(self, year: str | None) -> None:
        if not year:
            return
        self.selected_year = str(year)
        self.selected_month = None
        self._set_step(3)

    # --------------------------------------------------------------- months

    def _render_months(self) -> None:
        self.month_cards = []
        self.panel_layout.addWidget(self._step_title("calendar-days", "Seleccione el Mes"))
        months = audit_service.browse_months(
            self.base_dir, self.selected_station or "", self.selected_year or ""
        )
        self.months_list = months
        if not months:
            self.panel_layout.addWidget(
                self._empty_state(
                    "calendar-days",
                    "No hay carpetas de meses registradas en este año.",
                )
            )
            self.panel_layout.addStretch(1)
            return
        holder, grid = self._grid(4)
        for index, month in enumerate(months):
            card = _Card()
            column = QVBoxLayout(card)
            column.setContentsMargins(14, 12, 14, 12)
            column.setSpacing(2)
            hint = QLabel(f"Mes {month}")
            hint.setObjectName("cardFooter")
            name = QLabel(audit_service.MONTH_NAMES.get(month, month))
            name.setObjectName("cardTitle")
            column.addWidget(hint)
            column.addWidget(name)
            card.clicked.connect(lambda m=month: self._on_month_clicked(m))
            grid.addWidget(card, index // 4, index % 4)
            self.month_cards.append(card)
        self.panel_layout.addWidget(holder)
        self.panel_layout.addStretch(1)

    def _on_month_clicked(self, month: str | None) -> None:
        if not month:
            return
        self.selected_month = str(month)
        self._set_step(4)

    # ----------------------------------------------------------------- days

    def _render_days(self) -> None:
        self.day_rows = []
        month_name = audit_service.MONTH_NAMES.get(
            self.selected_month or "", self.selected_month or ""
        )
        self.panel_layout.addWidget(
            self._step_title(
                "file-text",
                f"Listado de Días — Estación {self._station_name(self.selected_station)}"
                f" ({month_name} {self.selected_year})",
            )
        )
        days = audit_service.browse_days(
            self.base_dir,
            self.conn,
            self.selected_station or "",
            self.selected_year or "",
            self.selected_month or "",
        )
        self.days_list = days
        if not days:
            self.panel_layout.addWidget(
                self._empty_state(
                    "file-text",
                    "No se encontraron observaciones persistidas en este mes.",
                )
            )
            self.panel_layout.addStretch(1)
            return
        for day in days:
            self.panel_layout.addWidget(self._day_row(day))
        self.panel_layout.addStretch(1)

    def _day_row(self, day: dict) -> QFrame:
        row_frame = QFrame()
        row_frame.setObjectName("auditCard")
        row = QHBoxLayout(row_frame)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(12)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        day_number = str(day.get("date", "")).split("-")[-1]
        title = QLabel(f"Día {day_number} ({day.get('date')})")
        title.setObjectName("dayTitle")
        texts.addWidget(title)
        meta = QHBoxLayout()
        meta.setSpacing(14)
        observer = QLabel(f"Obs: {day.get('observador') or 'Desconocido'}")
        observer.setObjectName("dayMeta")
        hours = QLabel(f"Horas: {day.get('horas_registradas', 0)}")
        hours.setObjectName("dayMeta")
        meta.addWidget(observer)
        meta.addWidget(hours)
        meta.addStretch(1)
        texts.addLayout(meta)
        row.addLayout(texts, 1)

        closed = audit_service.get_audit_day(
            self.conn, station_id=self.selected_station or "", fecha=day["date"]
        )
        badges = QHBoxLayout()
        badges.setSpacing(6)
        if day.get("error_count"):
            count = day["error_count"]
            badges.addWidget(
                _Badge(f"{count} {'Error' if count == 1 else 'Errores'}", "error")
            )
        if day.get("correction_count"):
            count = day["correction_count"]
            badges.addWidget(
                _Badge(
                    f"{count} {'Corrección' if count == 1 else 'Correcciones'}",
                    "ok",
                )
            )
        if closed is not None:
            badges.addWidget(_Badge("Cerrado", "muted"))
        elif not day.get("error_count") and not day.get("correction_count"):
            badges.addWidget(_Badge("Sin auditar", "muted"))
        row.addLayout(badges, 0)

        audit_button = QPushButton("  Auditar")
        audit_button.setObjectName("auditButton")
        audit_button.setIcon(lucide_icon("chevron-right", _qss("$naranja_fuerte"), 14))
        audit_button.clicked.connect(
            lambda: self._open_day_for(day.get("date", ""))
        )
        row.addWidget(audit_button, 0)
        self.day_rows.append(row_frame)
        return row_frame

    # --------------------------------------------------------------- events

    def _open_day_for(self, date: str) -> None:
        if self._on_open_day is not None and self.selected_station:
            self._on_open_day(self.selected_station, date)

    def _open_report(self) -> None:
        if self._on_open_report is not None:
            self._on_open_report()

    def _on_back(self) -> None:
        if self.step > 1:
            self._set_step(self.step - 1)
            return
        parent = self.parent()
        while parent is not None and not hasattr(parent, "show_page"):
            parent = parent.parent()
        if parent is not None:
            parent.show_page("dashboard")


__all__ = ["AuditPage", "day_badge"]
