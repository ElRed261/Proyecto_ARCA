"""DashboardPage — Panel principal reconstruido desde el sandbox.

Estructura de `sandbox_ui/pages_win10.py::PanelWin10`: cabecera integrada,
KPI en tiles grises, mosaicos de módulos clicables y secciones con etiqueta
y franja corta. La funcionalidad es la real: estaciones del alcance del rol
con su avance de hoy y del mes, avisos de bloqueo y estado de sincronización.

Test contract preserved: ``StationCard.code_label``/``today_label``/
``month_label`` texts, the clickable ``go_button``, ``station_cards`` dict,
``sync_label``/``sync_detail_label``/``sync_button``, ``lock_label``.
"""

from __future__ import annotations

import datetime as _dt
import sqlite3
from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from oms_core.db.repositories import observations as observations_repo
from oms_core.db.repositories import stations as stations_repo
from oms_core.services import access
from oms_core.services import sync as sync_service
from oms_ui import theme
from oms_ui.elevacion import elevar
from oms_ui.icons_svg import rail_icon
from oms_ui.widgets import Franja, _qss

#: Hours of a complete synoptic day (mirrors the oracle HOURS list).
HOURS_PER_DAY = 8

_CARD_ACCENTS = ("blue", "teal", "violet", "orange", "gray")

#: Mosaicos del Panel: (nombre visible, page_id, descripcion, icono, rol).
_MODULOS = (
    ("Panel", "dashboard", "Estado global y accesos rápidos",
     "radar", "azul_panel"),
    ("Sinóptico", "synoptic", "Captura de observaciones por hora",
     "cloud-sun", "azul_oscuro"),
    ("Auditoría", "audit", "Revisión y marcas de calidad",
     "clipboard-check", "rust"),
    ("Resumen", "summary", "Reportes mensuales y exportación",
     "chart-column", "violeta"),
    ("Transformar", "transform", "De planillas Excel a SYNOP",
     "file-spreadsheet", "verde"),
    ("Configuración", "maintenance", "Preferencias, rutas y usuarios",
     "settings", "teal"),
)


def _accent_for(code: str) -> str:
    """Stable accent per station (IMG module-tile language)."""
    return _CARD_ACCENTS[abs(hash(code)) % len(_CARD_ACCENTS)]


def _monogram(name: str, code: str) -> str:
    parts = [w for w in name.split() if w]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    text = (name or code).strip()
    return (text[:2] if len(text) >= 2 else (text + "•")[:2]).upper()


def _tile(parent: QWidget | None = None) -> QFrame:
    """Superficie del sistema de capas del sandbox: panel plano sin borde."""
    frame = QFrame(parent)
    frame.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    frame.setStyleSheet(_qss(
        "background: $panel; border: none; border-radius: 0;"
    ))
    return frame


def _etiqueta_seccion(texto: str, rol_color: str) -> QWidget:
    """Rótulo de sección del sandbox: 13 px Semibold con franja corta debajo."""
    holder = QWidget()
    holder.setStyleSheet("background: transparent; border: none;")
    lay = QVBoxLayout(holder)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(3)
    label = QLabel(texto)
    label.setStyleSheet(_qss(
        "background: transparent; border: none; color: $texto;"
        "font-size: 13px; font-weight: 600;"
    ))
    lay.addWidget(label)
    franja = Franja(_qss(f"${rol_color}"), proporcion=1.0)
    franja.setFixedWidth(44)
    lay.addWidget(franja)
    return holder


class _Mosaico(QFrame):
    """Mosaico de módulo clicable (tile del sandbox con Depth 4)."""

    def __init__(self, nombre: str, descripcion: str, icono: str,
                 color: str, al_pulsar: Callable[[], None] | None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(_qss(
            "background: $panel; border: none; border-radius: 0;"
        ))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._al_pulsar = al_pulsar
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        fila = QHBoxLayout()
        fila.setSpacing(14)
        icono_lbl = QLabel()
        icono_lbl.setFixedSize(32, 32)
        icono_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icono_lbl.setPixmap(rail_icon(icono, color, 28).pixmap(28, 28))
        fila.addWidget(icono_lbl)
        textos = QVBoxLayout()
        textos.setSpacing(1)
        nombre_lbl = QLabel(nombre)
        nombre_lbl.setStyleSheet(_qss(
            "background: transparent; border: none; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        textos.addWidget(nombre_lbl)
        desc_lbl = QLabel(descripcion)
        desc_lbl.setStyleSheet(_qss(
            "background: transparent; border: none; color: $tenue;"
            "font-size: 12px;"
        ))
        textos.addWidget(desc_lbl)
        fila.addLayout(textos)
        fila.addStretch(1)
        lay.addLayout(fila)
        elevar(self, 4, oscuro=theme.applied_theme() == "oscuro")

    def mousePressEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        if self._al_pulsar is not None:
            self._al_pulsar()


class StationCard(QFrame):
    """Fila de estación con el idioma del sandbox: punto de estado, nombre,
    código y acción de texto. Sin cuadrados de color ni botón con caja.

    Test contract preserved: ``code_label``/``today_label``/``month_label``
    texts and the clickable ``go_button`` keep their semantics.
    """

    def __init__(
        self,
        code: str,
        name: str,
        done: int,
        month_days: int,
        on_go: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("stationCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.code = code
        self._on_go = on_go
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(12)
        self.setStyleSheet(_qss(
            "QFrame#stationCard { background: transparent; border: none;"
            " border-bottom: 1px solid $panel; border-radius: 0; }"
        ))

        punto = QLabel()
        punto.setFixedSize(7, 7)
        punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        punto.setStyleSheet(_qss(
            "background: $ok; border: none; border-radius: 3px;"
            if done
            else "background: $tenue; border: none; border-radius: 3px;"
        ))
        layout.addWidget(punto, 0, Qt.AlignmentFlag.AlignVCenter)

        textos = QVBoxLayout()
        textos.setSpacing(1)
        title = QLabel(name)
        title.setProperty("cardTitle", True)
        title.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        title.setWordWrap(True)
        textos.addWidget(title)
        self.code_label = QLabel(code)
        self.code_label.setProperty("cardSub", True)
        self.code_label.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 12px;"
        ))
        textos.addWidget(self.code_label)
        layout.addLayout(textos, 1)

        self.today_label = QLabel(f"Hoy: {done}/{HOURS_PER_DAY}")
        self.today_label.setStyleSheet(_qss(
            "background: transparent; color: $texto; font-size: 13px;"
        ))
        layout.addWidget(self.today_label, 0, Qt.AlignmentFlag.AlignVCenter)
        self.month_label = QLabel(f"{month_days} días con datos este mes")
        self.month_label.setProperty("cardSub", True)
        self.month_label.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 12px;"
        ))
        layout.addWidget(self.month_label, 0, Qt.AlignmentFlag.AlignVCenter)

        self.go_button = QPushButton("Abrir →")
        self.go_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.go_button.setStyleSheet(_qss(
            "QPushButton { background: transparent; border: none;"
            " color: $acento; font-size: 12px; font-weight: 600; padding: 0 4px; }"
            "QPushButton:hover { color: $acento_hover; }"
        ))
        if on_go is not None:
            self.go_button.clicked.connect(on_go)
        layout.addWidget(self.go_button, 0, Qt.AlignmentFlag.AlignVCenter)

    def mousePressEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        if self._on_go is not None:
            self._on_go()


class DashboardPage(QWidget):
    """Panel principal: cabecera, KPIs, módulos, estaciones y sincronización."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        role: str = "observador",
        assigned_station: str | None = None,
        on_navigate: Callable[[str], None] | None = None,
        today: _dt.date | str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.conn = conn
        self.role = role
        self.assigned_station = assigned_station
        self._on_navigate = on_navigate
        self.today_iso = self._coerce_today(today)

        try:
            self.scope: str | None = access.scope_for(role, assigned_station)
        except PermissionError:
            self.scope = None
        self.privileged = self.scope == "all"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 20, 32, 12)
        layout.setSpacing(14)

        # ---- cabecera integrada (patrón del sandbox) ---------------------
        year, month, day = self.today_iso.split("-")
        cabecera = QHBoxLayout()
        textos = QVBoxLayout()
        textos.setSpacing(0)
        titulo = QLabel("Panel principal")
        titulo.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 34px; font-weight: 300;"
        ))
        textos.addWidget(titulo)
        subtitulo = QLabel("Estado del sistema")
        subtitulo.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 13px;"
        ))
        textos.addWidget(subtitulo)
        cabecera.addLayout(textos)
        cabecera.addStretch(1)
        layout.addLayout(cabecera)

        self.lock_label = QLabel("")
        layout.addWidget(self.lock_label)

        stations = {s.id: s for s in stations_repo.list_stations(conn)}
        if self.scope is None:
            codes: list[str] = []
            self.lock_label.setText(
                f"Sin estación asignada: el rol '{role}' requiere una estación asignada"
            )
        else:
            codes = (
                sorted(stations)
                if self.scope == "all"
                else ([self.scope] if self.scope in stations else [])
            )
            if assigned_station:
                name = (
                    stations[assigned_station].name
                    if assigned_station in stations
                    else assigned_station
                )
                if self.privileged:
                    self.lock_label.setText(
                        f"Instancia bloqueada a {name} ({assigned_station})"
                    )
                else:
                    self.lock_label.setText(
                        f"Tu estación: {name} ({assigned_station})"
                    )
            elif not self.privileged:
                self.lock_label.setText(
                    f"Sin estación asignada: el rol '{role}' requiere una estación asignada"
                )

        # Tarjetas de estación (datos reales; el conteo alimenta el KPI).
        self.station_cards: dict[str, StationCard] = {}
        self._card_codes: list[str] = []
        total_hoy = 0
        for code in codes:
            day_rows = observations_repo.get_day(conn, code, self.today_iso)
            done = min(len(day_rows), HOURS_PER_DAY)
            total_hoy += done
            month_rows = observations_repo.get_month(
                conn, code, int(year), int(month)
            )
            month_days = len({obs.fecha for obs in month_rows})
            card = StationCard(
                code,
                stations[code].name,
                done,
                month_days,
                on_go=self._go("synoptic"),
            )
            self.station_cards[code] = card
            self._card_codes.append(code)

        # ---- cuerpo con scroll (estructura del sandbox) ------------------
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        cuerpo = QWidget()
        cuerpo.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        cv = QVBoxLayout(cuerpo)
        cv.setContentsMargins(0, 6, 0, 0)
        cv.setSpacing(20)
        cuerpo.setObjectName("panelCuerpo")
        cuerpo.setStyleSheet(_qss(
            "QWidget#panelCuerpo { background: $superficie; border: none; }"
        ))
        scroll.viewport().setObjectName("panelScroll")
        scroll.viewport().setStyleSheet(_qss(
            "QWidget#panelScroll { background: $superficie; border: none; }"
        ))
        scroll.setWidget(cuerpo)
        self._scroll = scroll
        layout.addWidget(scroll, 1)

        # KPI en tiles grises, con cifras reales.
        total_posible = len(codes) * HOURS_PER_DAY
        try:
            resumenes = conn.execute(
                "SELECT COUNT(*) FROM summary_logs WHERE kind='mensual'"
            ).fetchone()[0]
        except Exception:  # noqa: BLE001 - el KPI degrada, la pagina no
            resumenes = 0
        kpis = QHBoxLayout()
        kpis.setSpacing(16)
        for valor, rotulo, detalle, rol_detalle in (
            (str(len(codes)), "Estaciones activas",
             f"{total_hoy}/{total_posible} horas registradas hoy", "$ok"),
            (str(resumenes or 0), "Resúmenes generados", "este mes", "$suave"),
        ):
            caja = _tile(cuerpo)
            c = QVBoxLayout(caja)
            c.setContentsMargins(16, 14, 16, 14)
            c.setSpacing(2)
            rot = QLabel(rotulo)
            rot.setStyleSheet(_qss(
                "background: transparent; border: none; color: $suave;"
                "font-size: 12px;"
            ))
            c.addWidget(rot)
            val = QLabel(valor)
            val.setStyleSheet(_qss(
                "background: transparent; border: none; color: $texto;"
                "font-size: 34px; font-weight: 300;"
            ))
            c.addWidget(val)
            det = QLabel(detalle)
            det.setStyleSheet(_qss(
                f"background: transparent; border: none; color: {rol_detalle};"
                "font-size: 12px;"
            ))
            c.addWidget(det)
            kpis.addWidget(caja, 1)
        cv.addLayout(kpis)

        # Módulos: mosaicos clicables que navegan (solo los del rol).
        paleta = theme.palette_actual()
        visibles = [
            m for m in _MODULOS if access.can_access(role, m[1])
        ]
        if visibles:
            cv.addWidget(_etiqueta_seccion("Módulos", "azul_panel"))
            grilla = QGridLayout()
            grilla.setSpacing(16)
            for i, (nombre, page_id, desc, icono, rol) in enumerate(visibles):
                mosaico = _Mosaico(
                    nombre, desc, icono, paleta[rol],
                    al_pulsar=self._go(page_id), parent=cuerpo,
                )
                grilla.addWidget(mosaico, i // 3, i % 3)
            cv.addLayout(grilla)

        # Actividad reciente: ultimos resumenes guardados (datos reales).
        cv.addLayout(self._actividad_reciente(cuerpo))

        # Estaciones del alcance (acceso rápido real al Sinóptico).
        cv.addWidget(_etiqueta_seccion("Estaciones", "azul_panel"))
        self._grid = QGridLayout()
        self._grid.setSpacing(12)
        self._cards_box = QWidget()
        self._cards_box.setLayout(self._grid)
        self._cards_box.setStyleSheet("background: transparent; border: none;")
        cv.addWidget(self._cards_box)
        self._relayout_cards()

        # ---- sync badge ---------------------------------------------------
        try:
            sync_status = sync_service.get_sync_status(conn)
            pending, synced = sync_status.pending, sync_status.synced
        except Exception:  # noqa: BLE001 - badge degrades, page stays usable
            pending, synced = 0, 0
        badge = _tile(cuerpo)
        brow = QHBoxLayout(badge)
        brow.setContentsMargins(16, 12, 16, 12)
        brow.setSpacing(16)
        if pending > 0:
            self.sync_label = QLabel(f"{pending} pendientes de envío")
        else:
            self.sync_label = QLabel("Sincronización al día")
        self.sync_label.setStyleSheet(_qss(
            "background: transparent; border: none; color: $texto;"
        ))
        self.sync_detail_label = QLabel(f"{synced} enviadas con éxito")
        self.sync_detail_label.setStyleSheet(_qss(
            "background: transparent; border: none; color: $suave;"
        ))
        self.sync_button = QPushButton("Ver sincronización →")
        self.sync_button.setProperty("link", "blue")
        go_sync = self._go("maintenance")
        if go_sync is not None:
            self.sync_button.clicked.connect(go_sync)
        brow.addWidget(self.sync_label)
        brow.addWidget(self.sync_detail_label)
        brow.addStretch(1)
        brow.addWidget(self.sync_button)
        cv.addWidget(badge)
        cv.addStretch(1)

    def _actividad_reciente(self, parent: QWidget) -> QVBoxLayout:
        """Seccion Actividad reciente del sandbox con datos reales."""
        seccion = QVBoxLayout()
        seccion.setSpacing(8)
        cab = QHBoxLayout()
        cab.addWidget(_etiqueta_seccion("Actividad reciente", "azul_panel"))
        cab.addStretch(1)
        ver_todo = QPushButton("Ver todo")
        ver_todo.setStyleSheet(_qss(
            "QPushButton { background: transparent; border: none;"
            " color: $acento; font-size: 12px; padding: 0; }"
            "QPushButton:hover { color: $acento_hover; }"
        ))
        go = self._go("summary")
        if go is not None:
            ver_todo.clicked.connect(go)
        cab.addWidget(ver_todo, 0, Qt.AlignmentFlag.AlignBottom)
        seccion.addLayout(cab)
        meses = ("", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                 "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre",
                 "Diciembre")
        filas: list[tuple[str, str, str]] = []
        try:
            for station_id, year, month, created in self.conn.execute(
                "SELECT station_id, year, month, created_at FROM summary_logs"
                " WHERE kind='mensual' ORDER BY created_at DESC LIMIT 4"
            ):
                hora = str(created or "")[11:16] or "—"
                mes_txt = meses[int(month)] if str(month).isdigit() and 1 <= int(month) <= 12 else str(month)
                filas.append((
                    "Resumen generado",
                    f"{station_id} · {mes_txt} {year}",
                    hora,
                ))
        except Exception:  # noqa: BLE001 - sin tabla/limpio: seccion vacia
            filas = []
        if not filas:
            vacio = QLabel("Sin actividad reciente")
            vacio.setStyleSheet(_qss(
                "background: transparent; border: none; color: $suave;"
                "font-size: 12px;"
            ))
            seccion.addWidget(vacio)
        for titulo, detalle, hora in filas:
            fila = QWidget(parent)
            fila.setObjectName("actividadFila")
            fila.setStyleSheet(_qss(
                "QWidget#actividadFila { background: transparent; border: none; }"
            ))
            h = QHBoxLayout(fila)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(10)
            punto = QLabel()
            punto.setFixedSize(7, 7)
            punto.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            punto.setStyleSheet(_qss(
                "background: $tenue; border: none; border-radius: 3px;"
            ))
            h.addWidget(punto, 0, Qt.AlignmentFlag.AlignVCenter)
            textos = QVBoxLayout()
            textos.setSpacing(1)
            t = QLabel(titulo)
            t.setStyleSheet(_qss(
                "background: transparent; border: none; color: $texto;"
                "font-size: 15px; font-weight: 600;"
            ))
            textos.addWidget(t)
            d = QLabel(detalle)
            d.setStyleSheet(_qss(
                "background: transparent; border: none; color: $suave;"
                "font-size: 12px;"
            ))
            textos.addWidget(d)
            h.addLayout(textos, 1)
            hora_lbl = QLabel(hora)
            hora_lbl.setStyleSheet(_qss(
                "background: transparent; border: none; color: $suave;"
                "font-size: 12px;"
            ))
            h.addWidget(hora_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
            seccion.addWidget(fila)
        return seccion

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # El ancho util se asienta despues del polish del scroll: reprogramar.
        from PySide6.QtCore import QTimer

        QTimer.singleShot(0, self._relayout_cards)

    def _relayout_cards(self) -> None:
        """Una sola columna: la lista del sandbox, sin tarjetas en grilla."""
        for index, code in enumerate(self._card_codes):
            self._grid.addWidget(self.station_cards[code], index, 0)

    @staticmethod
    def _coerce_today(today: _dt.date | str | None) -> str:
        if today is None:
            return _dt.date.today().isoformat()
        if isinstance(today, _dt.date):
            return today.isoformat()
        _dt.date.fromisoformat(today)  # fail fast on garbage
        return today

    def _go(self, page_id: str) -> Callable[[], None] | None:
        if self._on_navigate is None:
            return None

        def _navigate() -> None:
            assert self._on_navigate is not None
            self._on_navigate(page_id)

        return _navigate
