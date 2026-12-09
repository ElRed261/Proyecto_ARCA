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
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from oms_core.db.repositories import app_config as app_config_repo
from oms_core.services import access
def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado (S1)."""
    from string import Template

    from oms_ui import theme as _theme

    return Template(plantilla).substitute(_theme.palette_actual())

from oms_ui.pages.stations_admin import StationsAdminPage

#: Nav entries mirroring OLD Sidebar.jsx MODULES (id, label, accent, monogram)
#: — the role filtering itself lives in oms_core.services.access.
#: Rail entries WITHOUT "Inicio": the dashboard is the program's default
#: landing point, not a selectable module (owner round 11 — a logo will
#: replace it once the owner picks one).
#: Owner round 25: Auditoría sits RIGHT AFTER Sinóptico — the auditor works
#: next to the observation it marks, before the monthly summary.
_RAIL_MODULE_IDS = ("synoptic", "audit", "summary", "maintenance",
                   "transform", "admin")

NAV_ENTRIES = (
    ("dashboard", "Inicio", "$acento_foco", "IN"),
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
        self.statusBar().showMessage("Listo")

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
        rail = QWidget()
        rail.setObjectName("rail")
        layout = QVBoxLayout(rail)
        layout.setContentsMargins(8, 12, 8, 12)
        layout.setSpacing(4)

        # owner round 11: a logo mark (identity TBD by the owner) — also the
        # home click target: tapping it returns to the default landing page
        from PySide6.QtWidgets import QLabel

        fila_logo = QWidget()
        # Sin esto el contenedor pinta el fondo de ventana sobre el riel.
        fila_logo.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        fila_logo_layout = QHBoxLayout(fila_logo)
        fila_logo_layout.setContentsMargins(0, 0, 0, 0)
        fila_logo_layout.setSpacing(6)
        self._rail_logo_icon = QLabel()
        self._rail_logo_icon.setObjectName("railLogoIcon")
        fila_logo_layout.addWidget(self._rail_logo_icon)
        self._rail_logo = QLabel("OMS")
        self._rail_logo.setObjectName("railLogo")
        self._rail_logo.setAlignment(
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        )
        fila_logo_layout.addWidget(self._rail_logo)
        self._rail_logo_suffix = QLabel("· Observations")
        self._rail_logo_suffix.setObjectName("railLogoSub")
        self._rail_logo_suffix.setAlignment(
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        )
        fila_logo_layout.addWidget(self._rail_logo_suffix, 1)
        # Tanto la fila como la etiqueta navegan a Inicio: el usuario hace clic
        # en el icono, en el texto o en el hueco entre ambos.
        self._rail_logo_row = fila_logo
        for zona in (fila_logo, self._rail_logo):
            zona.setCursor(Qt.CursorShape.PointingHandCursor)
            zona.setToolTip("Inicio")
            zona.mousePressEvent = lambda _event: self._navigate_to("dashboard")
        layout.addWidget(fila_logo)

        self._rail_buttons: dict[str, QPushButton] = {}
        for page_id, label, accent, mono in NAV_ENTRIES:
            if page_id not in _RAIL_MODULE_IDS:  # Inicio is NOT an option
                continue
            if not access.can_access(self.role, page_id):
                continue
            button = QPushButton()
            button.setProperty("page_id", page_id)
            button.setProperty("rail", "nav")
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setFixedHeight(48)
            button.setToolTip(label)
            button.clicked.connect(lambda _=False, p=page_id: self._navigate_to(p))
            self._rail_buttons[page_id] = button
            layout.addWidget(button)
            if not hasattr(self, "_franjas"):
                self._franjas: dict[str, _FranjaNav] = {}
            self._franjas[page_id] = _FranjaNav(parent=rail)

        layout.addStretch(1)

        if self.email:
            from PySide6.QtWidgets import QLabel

            self._email_label = QLabel(self.email)
            self._email_label.setObjectName("railEmail")
            # Sin PlainText, Qt lee el correo como enlace y lo pinta azul
            # y subrayado, ignorando el QSS.
            self._email_label.setTextFormat(Qt.TextFormat.PlainText)
            self._email_label.setToolTip(self.email)
            layout.addWidget(self._email_label)

        # owner round 11 (Gemini-style): NO «/» toggle button — clicking the
        # rail's empty space collapses when expanded, expands when collapsed
        self._toggle_button = None
        rail.mousePressEvent = lambda _event: self.toggle_rail()

        self._logout_button = QPushButton("Salir")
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

        acento = theme.palette_actual()["acento"]
        self._rail_logo_icon.setPixmap(rail_icon("radar", acento, 20).pixmap(20, 20))
        for page_id, label, _accent, _mono in NAV_ENTRIES:
            button = self._rail_buttons.get(page_id)
            if button is None:
                continue
            button.setProperty("collapsed", "true" if collapsed else "false")
            # Colapsado: sólo el icono, sin el monograma (pedido del dueño).
            button.setText("" if collapsed else f"  {label}")
            button.setIconSize(QSize(16, 16))
            familia = theme.palette_actual()[_FAMILIA_PAGINA.get(page_id, "acento")]
            button.setIcon(rail_icon(_RAIL_ICONS.get(page_id, "radar"), familia))
            _repolish(button)
        # Colapsado queda sólo la marca: el nombre completo no entra en 76 px.
        self._rail_logo.setText("OMS")
        self._rail_logo.setVisible(not collapsed)
        self._rail_logo_suffix.setVisible(not collapsed)
        if hasattr(self, "_email_label"):
            self._email_label.setVisible(not collapsed)
            # Elipsis según el ancho real del riel: si se colapsa o cambia la
            # fuente, el texto se recorta donde entra y el correo completo
            # queda en el tooltip.
            from PySide6.QtGui import QFontMetrics

            self._email_label.setText(
                QFontMetrics(self._email_label.font()).elidedText(
                    self.email or "",
                    Qt.TextElideMode.ElideRight,
                    _RAIL_EXPANDED_WIDTH - 32,
                )
            )
        if hasattr(self, "_logout_button"):
            self._logout_button.setText("⏻" if collapsed else "Salir")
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

    def resizeEvent(self, evento) -> None:  # noqa: N802 - API de Qt
        super().resizeEvent(evento)
        self._posicionar_franjas()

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

        tabs = QTabWidget()
        wizard = AuditPage(
            conn,
            resolve_base_dir(conn),
            role=self.role,
            on_open_day=self._open_observation,
            on_open_report=lambda: tabs.setCurrentIndex(1),
        )
        tabs.addTab(wizard, "Revisar")
        tabs.addTab(AuditReportPage(conn, role=self.role), "Reporte")
        # the module's orange, not the application default: the switch between
        # reviewing and reporting is part of the audit screen (owner round 29)
        tabs.setStyleSheet(_qss(
            "QTabWidget::pane { border: none; background: $panel_alt; }"
            "QTabBar::tab { background: $superficie; color: $suave;"
            " border: 1px solid $borde; border-bottom: none;"
            " border-top-left-radius: 10px; border-top-right-radius: 10px;"
            " padding: 9px 22px; margin-right: 4px; font-weight: 600;"
            " font-size: 13px; }"
            "QTabBar::tab:hover { color: $naranja_fuerte; }"
            "QTabBar::tab:selected { background: $naranja_alt; color: $superficie;"
            " border-color: $naranja_alt; }"
        ))
        return tabs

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

            return MaintenancePage(conn, role=self.role, db_path=self._db_path)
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

    def resizeEvent(self, event) -> None:
        """Watch for a frame that outgrows the usable screen (restore path)."""
        super().resizeEvent(event)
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
