"""Main window of Neo Arca — AppShell with collapsible rail (PRD F7.5).

A left rail (76px icon-only <-> 200px with labels, QSettings-persisted)
with the six Sidebar entries filtered by role through
``oms_core.services.access`` and a stacked content area. Every entry shows
its REAL page (dashboard, synoptic, summary, audit wizard + report tabs,
maintenance, stations admin): no placeholders remain. The audit observation
drill-down (station + date) opens as a dialog from the wizard.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from oms_core.db.repositories import app_config as app_config_repo
from oms_core.services import access
from oms_ui.pages.stations_admin import StationsAdminPage

#: Nav entries mirroring OLD Sidebar.jsx MODULES (id, label, accent, monogram)
#: — the role filtering itself lives in oms_core.services.access.
#: Rail entries WITHOUT "Inicio": the dashboard is the program's default
#: landing point, not a selectable module (owner round 11 — a logo will
#: replace it once the owner picks one).
#: Owner round 25: Auditoría sits RIGHT AFTER Sinóptico — the auditor works
#: next to the observation it marks, before the monthly summary.
#: Items del riel en el orden del sandbox: Panel primero y Configuracion
#: (con Seguridad) pegados al pie; el resto en el cuerpo.
_RAIL_MODULE_IDS = ("dashboard", "synoptic", "audit", "summary",
                    "maintenance", "transform", "admin")
_RAIL_PIE_IDS = ("maintenance",)
#: Paginas que no son items del riel: Seguridad vive dentro de Configuracion.
_RAIL_OCULTAS = ("admin",)

def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado (S1)."""
    from string import Template

    from oms_ui import theme as _theme

    return Template(plantilla).substitute(_theme.palette_actual())


NAV_ENTRIES = (
    ("dashboard", "Panel", "$acento_foco", "IN"),
    ("synoptic", "Sinóptico", "$acento_foco", "SI"),
    ("audit", "Auditoría", "$naranja_alt", "AU"),
    ("summary", "Resumen", "$violeta", "RE"),
    ("maintenance", "Configuración", "$teal", "CO"),
    ("transform", "Transformar", "$acento", "TR"),
    ("admin", "Seguridad", "$suave_alt", "SE"),
)

#: Familia de color de cada módulo: el icono se tiñe con ella siempre, y el
#: item activo toma su tinte por QSS (page_id).
_FAMILIA_PAGINA = {
    "dashboard": "azul_panel",
    "synoptic": "azul_oscuro",
    "audit": "rust",
    "summary": "violeta",
    "maintenance": "teal",
    "transform": "verde",
    "admin": "suave_alt",
}

#: Icono Lucide de cada entrada del riel (provisional, ver LICENSE.md).
_RAIL_ICONS = {
    "dashboard": "radar",
    "synoptic": "cloud-sun",
    "audit": "clipboard-check",
    "summary": "chart-column",
    "maintenance": "settings",
    "transform": "file-spreadsheet",
    "admin": "shield-check",
}

_RAIL_EXPANDED_WIDTH = 200
_RAIL_COLLAPSED_WIDTH = 56



from oms_ui.theme import repolish as _repolish  # noqa: E402


class _FranjaNav(QWidget):
    """Franja del ítem activo del riel: corta y centrada sobre el texto.

    Port de la del sandbox: el centro no es el del panel sino el del nombre
    del módulo, medido con la métrica real; contraído se centra en el icono.
    """

    def __init__(self, color: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.color = color
        self.centro: int | None = None
        self.largo = 56
        self.setFixedHeight(2)

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        if not self.color or self.centro is None:
            return
        from PySide6.QtGui import QColor, QPainter

        largo = min(self.largo, max(8, self.width() - 16))
        x = self.centro - largo // 2
        x = max(8, min(x, self.width() - 8 - largo))
        pintor = QPainter(self)
        pintor.fillRect(x, 0, largo, self.height(), QColor(self.color))
        pintor.end()


#: Rol de paleta de la franja del riel por módulo (su acento oscuro).
_FRANJA_ROL = {
    "dashboard": "azul_panel",
    "synoptic": "azul_oscuro",
    "audit": "rust",
    "summary": "violeta",
    "maintenance": "teal",
    "transform": "verde",
    "admin": "suave_alt",
}


class MainWindow(QMainWindow):
    """Application shell. Emits :attr:`logout_requested` from the Salir button."""

    logout_requested = Signal()

    def __init__(
        self,
        role: str,
        db_path: str | Path | sqlite3.Connection,
        email: str | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Neo Arca")
        self.role = role
        self.email = email
        self._conn = db_path if isinstance(db_path, sqlite3.Connection) else None
        self._db_path = None if self._conn is not None else Path(db_path)
        self._pages: dict[str, QWidget] = {}  # before rail: selection refresh reads it
        self._settings = QSettings("NeoArca", "shell")
        self._collapsed = self._settings.value("rail_collapsed", False, type=bool)

        # maximize -> restore clamp: WM restore used to leave the frame taller
        # than the usable screen, pushing the titlebar AND the bottom bar out
        # of reach. Debounced so it never fights the event-storm of a
        # maximize/restore transition nor the user's manual resizes.
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(80)
        self._fit_timer.timeout.connect(self._refit_clamp)

        self.stack = QStackedWidget()

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_rail())
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        # La skill manda: no hay barra de estado al pie en Windows 10.
        self.statusBar().setVisible(False)

        for page_id, _label, _accent, _mono in NAV_ENTRIES:
            if not access.can_access(role, page_id):
                continue
            self._pages[page_id] = self._build_page(page_id)
            self.stack.addWidget(self._pages[page_id])
        self._refresh_rail_selection()
        if self._pages:
            self.stack.setCurrentIndex(0)

    # -- rail ------------------------------------------------------------

    def _build_rail(self) -> QWidget:
        """Nav Pane del sandbox: hamburguesa y usuario arriba, modulos en el
        cuerpo, Configuracion y Salir al pie. Contraido: solo iconos."""
        rail = QWidget()
        rail.setObjectName("rail")
        layout = QVBoxLayout(rail)
        layout.setContentsMargins(0, 0, 0, 12)
        layout.setSpacing(4)

        from oms_ui import theme as _theme

        paleta = _theme.palette_actual()

        # -- cabecera del riel: hamburguesa + usuario (como el sandbox) ----
        fila_top = QHBoxLayout()
        fila_top.setContentsMargins(4, 0, 8, 0)
        fila_top.setSpacing(8)
        self._toggle_button = QPushButton()
        self._toggle_button.setObjectName("railToggle")
        self._toggle_button.setFixedSize(48, 48)
        self._toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_button.setToolTip("Contraer/expandir el panel")
        self._toggle_button.setStyleSheet(
            "QPushButton#railToggle { background: transparent; border: none;"
            " border-radius: 0; padding: 0; }"
            f"QPushButton#railToggle:hover {{ background: {paleta['superficie']}; }}"
        )
        self._toggle_button.clicked.connect(self.toggle_rail)
        fila_top.addWidget(self._toggle_button)
        if self.email:
            from PySide6.QtWidgets import QLabel

            self._email_label = QLabel(self.email)
            self._email_label.setObjectName("railEmail")
            self._email_label.setTextFormat(Qt.TextFormat.PlainText)
            self._email_label.setToolTip(self.email)
            self._email_label.setStyleSheet(
                "QLabel#railEmail { background: transparent; border: none;"
                f" color: {paleta['texto']}; font-size: 15px; font-weight: 600; }}"
            )
            fila_top.addWidget(self._email_label, 1)
        layout.addLayout(fila_top)

        # -- botones de modulo ----------------------------------------------
        self._rail_buttons: dict[str, QPushButton] = {}
        self._franjas: dict[str, _FranjaNav] = {}

        def _crear_boton(page_id: str, label: str) -> QPushButton:
            button = QPushButton()
            button.setProperty("page_id", page_id)
            button.setProperty("rail", "nav")
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            button.setFixedHeight(48)
            button.setToolTip(label)
            button.clicked.connect(
                lambda _=False, p=page_id: self._navigate_to(p)
            )
            self._rail_buttons[page_id] = button
            self._franjas[page_id] = _FranjaNav(parent=rail)
            return button

        entradas = {
            pid: label for pid, label, _a, _m in NAV_ENTRIES
        }
        for page_id in _RAIL_MODULE_IDS:
            if page_id in _RAIL_PIE_IDS or page_id in _RAIL_OCULTAS:
                continue
            if not access.can_access(self.role, page_id):
                continue
            layout.addWidget(_crear_boton(page_id, entradas[page_id]))

        layout.addStretch(1)
        for page_id in _RAIL_PIE_IDS:
            if page_id in _RAIL_OCULTAS:
                continue
            if access.can_access(self.role, page_id):
                layout.addWidget(_crear_boton(page_id, entradas[page_id]))

        # Click en el vacio del riel tambien alterna (comportamiento previo).
        rail.mousePressEvent = lambda _event: self.toggle_rail()

        self._logout_button = QPushButton("Salir")
        self._logout_button.setProperty("rail", "nav")
        self._logout_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self._logout_button.setFixedHeight(48)
        self._logout_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._logout_button.setToolTip("Salir")
        self._logout_button.clicked.connect(self.logout_requested.emit)
        layout.addWidget(self._logout_button)

        self._rail_widget = rail
        self._apply_rail_mode()
        return rail

    def _apply_rail_mode(self) -> None:
        collapsed = self._collapsed
        self._rail_widget.setFixedWidth(
            _RAIL_COLLAPSED_WIDTH if collapsed else _RAIL_EXPANDED_WIDTH
        )
        self._rail_widget.setProperty("collapsed", "true" if collapsed else "false")
        from PySide6.QtCore import QSize

        from oms_ui import theme
        from oms_ui.icons_svg import rail_icon

        paleta = theme.palette_actual()
        # Hamburguesa del Nav Pane: icono "menu" del set Lucide del main.
        icono_menu = rail_icon("menu", paleta["icono"], 20)
        if icono_menu.pixmap(20, 20).isNull():
            self._toggle_button.setText("\u2630")
            self._toggle_button.setIcon(QIcon())
        else:
            self._toggle_button.setText("")
            self._toggle_button.setIcon(icono_menu)
            self._toggle_button.setIconSize(QSize(20, 20))
        for page_id, label, _accent, _mono in NAV_ENTRIES:
            button = self._rail_buttons.get(page_id)
            if button is None:
                continue
            button.setProperty("collapsed", "true" if collapsed else "false")
            # Colapsado: sólo el icono (como el Nav Pane contraido).
            button.setText("" if collapsed else label)
            button.setIconSize(QSize(16, 16))
            # El Nav Pane del sandbox usa glifos monocromos, no por modulo.
            button.setIcon(
                rail_icon(_RAIL_ICONS.get(page_id, "radar"), paleta["icono"])
            )
            _repolish(button)
        if hasattr(self, "_email_label"):
            self._email_label.setVisible(not collapsed)
            from PySide6.QtGui import QFontMetrics

            self._email_label.setText(
                QFontMetrics(self._email_label.font()).elidedText(
                    self.email or "",
                    Qt.TextElideMode.ElideRight,
                    _RAIL_EXPANDED_WIDTH - 68,
                )
            )
        if hasattr(self, "_logout_button"):
            _icono_salir = rail_icon("log-out", paleta["icono"], 16)
            if _icono_salir.pixmap(16, 16).isNull():
                self._logout_button.setText("⏻" if collapsed else "Salir")
                self._logout_button.setIcon(QIcon())
            else:
                self._logout_button.setText("" if collapsed else "Salir")
                self._logout_button.setIcon(_icono_salir)
                self._logout_button.setIconSize(QSize(16, 16))
            self._logout_button.setToolTip("Salir")
        self._refresh_rail_selection()

    def toggle_rail(self) -> None:
        """Flip collapsed state and persist it (oracle Sidebar behavior)."""
        self._collapsed = not self._collapsed
        self._settings.setValue("rail_collapsed", self._collapsed)
        self._apply_rail_mode()

    @property
    def rail_collapsed(self) -> bool:
        return self._collapsed

    def _refresh_rail_selection(self) -> None:
        current = self.stack.currentWidget() if self._pages else None
        for page_id, button in self._rail_buttons.items():
            active = self._pages.get(page_id) is current
            button.setProperty("active", "true" if active else "false")
            _repolish(button)
        self._posicionar_franjas()

    def _posicionar_franjas(self) -> None:
        """Coloca la franja del módulo activo bajo su botón, centrada en el texto."""
        franjas = getattr(self, "_franjas", None)
        if not franjas:
            return
        from PySide6.QtGui import QFontMetrics
        from PySide6.QtWidgets import QStyle, QStyleOptionButton

        from oms_ui import theme

        paleta = theme.palette_actual()
        for page_id, franja in franjas.items():
            button = self._rail_buttons.get(page_id)
            if button is None or button.property("active") != "true":
                franja.color = None
                franja.hide()
                continue
            franja.color = paleta[_FRANJA_ROL.get(page_id, "azul_oscuro")]
            if self._collapsed:
                franja.centro = 28
                franja.largo = 40
            else:
                opcion = QStyleOptionButton()
                opcion.initFrom(button)
                opcion.text = button.text()
                opcion.iconSize = button.iconSize()
                contenidos = button.style().subElementRect(
                    QStyle.SubElement.SE_PushButtonContents, opcion, button
                )
                ancho = QFontMetrics(button.font()).horizontalAdvance(button.text())
                franja.centro = contenidos.x() + ancho // 2
                franja.largo = 56
            franja.resize(button.width(), 2)
            franja.move(button.x(), button.y() + button.height() - 2)
            franja.show()
            franja.update()


    def showEvent(self, evento) -> None:  # noqa: N802 - API de Qt
        super().showEvent(evento)
        self._posicionar_franjas()

    # -- pages (unchanged builders) ---------------------------------------

    def _open_conn(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        from oms_core.db.connection import connect

        return connect(self._db_path)

    def _assigned_station(self, conn: sqlite3.Connection) -> str | None:
        try:
            return app_config_repo.get(conn, "assigned_station") or None
        except Exception:  # noqa: BLE001 - a broken KV never breaks the shell
            return None

    def _navigate_to(self, page_id: str) -> None:
        try:
            index = self.visible_pages().index(page_id)
        except ValueError:
            return
        self.stack.setCurrentIndex(index)
        self._refresh_rail_selection()

    def _open_observation(self, station: str, fecha: str) -> None:
        """Abre un día para auditar sin bloquear: se pueden tener varios.

        Era `dialog.exec()` —modal—, así que el primer día abierto congelaba la
        ventana y no dejaba abrir un segundo. Ahora son ventanas independientes
        que viven a la par, para comparar días mientras se audita.
        """
        from oms_core.services.audit import resolve_base_dir
        from oms_ui.pages.audit_observation import AuditObservationPage

        conn = self._open_conn()
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Auditoría {station} {fecha}")
        # Non-modal: la auditoría es trabajo comparativo entre días.
        dialog.setWindowModality(Qt.WindowModality.NonModal)
        dialog.setWindowFlag(Qt.WindowType.Window, True)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(
            AuditObservationPage(
                conn, resolve_base_dir(conn), station, fecha, role=self.role
            )
        )
        dialog.resize(1180, 780)
        if not hasattr(self, "_obs_dialogs"):
            self._obs_dialogs: list[QDialog] = []
        dialog.destroyed.connect(
            lambda *_: self._obs_dialogs.remove(dialog)
            if dialog in self._obs_dialogs else None
        )
        self._obs_dialogs.append(dialog)
        # En cascada, para que se vea que hay varias y se pueda saltar entre ellas.
        desplazamiento = 28 * (len(self._obs_dialogs) - 1)
        posicion = self.mapToGlobal(self.rect().topLeft())
        dialog.move(posicion.x() + 120 + desplazamiento,
                    posicion.y() + 80 + desplazamiento)
        dialog.show()

    def _build_audit(self, conn: sqlite3.Connection) -> QWidget:
        from oms_core.services.audit import resolve_base_dir
        from oms_ui.pages.audit import AuditPage
        from oms_ui.pages.audit_report import AuditReportPage

        # Sin pestanas (el sandbox no las tiene): el reporte se abre desde
        # el boton de la cabecera de Auditoria y se vuelve con un volver.
        contenedor = QWidget()
        col = QVBoxLayout(contenedor)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(4)
        volver = QPushButton("‹ Volver a revisar")
        volver.setCursor(Qt.CursorShape.PointingHandCursor)
        volver.setStyleSheet(_qss(
            "QPushButton { background: transparent; border: none;"
            " color: $suave; font-size: 13px; padding: 4px 8px;"
            " text-align: left; }"
            "QPushButton:hover { background: $pestana; color: $texto; }"
        ))
        volver.hide()
        col.addWidget(volver)
        stack = QStackedWidget()
        contenedor._stack = stack
        contenedor._volver = volver
        wizard = AuditPage(
            conn,
            resolve_base_dir(conn),
            role=self.role,
            on_open_day=self._open_observation,
            on_open_report=lambda: (
                stack.setCurrentIndex(1),
                volver.show(),
            ),
        )
        stack.addWidget(wizard)
        stack.addWidget(AuditReportPage(conn, role=self.role))
        volver.clicked.connect(
            lambda: (stack.setCurrentIndex(0), volver.hide())
        )
        col.addWidget(stack, 1)
        return contenedor

    def _build_page(self, page_id: str) -> QWidget:
        conn = self._open_conn()
        if page_id == "admin":
            return StationsAdminPage(conn)
        if page_id == "audit":
            return self._build_audit(conn)
        if page_id == "summary":
            from oms_ui.pages.summary import SummaryPage

            return SummaryPage(conn)
        if page_id == "synoptic":
            from oms_ui.pages.synoptic import SynopticPage

            return SynopticPage(conn, role=self.role)
        if page_id == "dashboard":
            from oms_ui.pages.dashboard import DashboardPage

            return DashboardPage(
                conn,
                role=self.role,
                assigned_station=self._assigned_station(conn),
                on_navigate=self._navigate_to,
            )
        if page_id == "maintenance":
            from oms_ui.pages.maintenance import MaintenancePage

            return MaintenancePage(
                conn,
                role=self.role,
                db_path=self._db_path,
                on_navigate=self._navigate_to,
            )
        if page_id == "transform":
            from oms_ui.pages.transformar import TransformarPage

            return TransformarPage(conn)
        raise AssertionError(f"unknown page id: {page_id!r} (no placeholders remain)")

    def _on_nav(self, row: int) -> None:
        """Kept for API compatibility (rail calls _navigate_to directly)."""
        if 0 <= row < len(self.visible_pages()):
            self._navigate_to(self.visible_pages()[row])

    def visible_pages(self) -> list[str]:
        """Ids of the nav entries the current role can open, in nav order."""
        return [pid for pid, _label, _accent, _mono in NAV_ENTRIES if pid in self._pages]

    def status(self, message: str, timeout: int = 5000) -> None:
        """Global status-bar message (toast equivalent)."""
        self.statusBar().showMessage(message, timeout)

    def resizeEvent(self, event) -> None:  # noqa: N802 - API de Qt
        """Reubica las franjas del riel y vigila que la ventana no se pase de
        la pantalla. Antes eran DOS resizeEvent y el segundo sombreaba al
        primero: las franjas quedaban sin reubicar al cambiar el tamaño."""
        super().resizeEvent(event)
        self._posicionar_franjas()
        if self.isMaximized() or not self.isVisible():
            return
        screen = self.screen()
        if screen is None:
            screen = QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        frame = self.frameGeometry()
        if (frame.width() > avail.width() or frame.height() > avail.height()) \
                and not self._fit_timer.isActive():
            self._fit_timer.start()

    def _refit_clamp(self) -> None:
        """Re-apply the screen fit after a maximize/restore transition."""
        if self.isMaximized() or not self.isVisible():
            return
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        frame = self.frameGeometry()
        if frame.width() > avail.width() or frame.height() > avail.height():
            self.fit_to_screen()

    def fit_to_screen(self, fraction: float = 0.92) -> None:
        """Size to the usable desktop so the titlebar is always visible.

        A hardcoded 1280x800 on <1080p screens pushes the titlebar out of
        reach (and hides the bottom bar). Never fullscreen: windowed,
        decorated and fully reachable, whatever the resolution.
        """
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        width = min(int(avail.width() * fraction), 1280)
        height = min(int(avail.height() * fraction), 800)
        self.resize(width, height)
        frame = self.frameGeometry()
        frame.moveCenter(avail.center())
        self.move(frame.topLeft())
