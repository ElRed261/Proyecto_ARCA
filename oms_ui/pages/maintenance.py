"""MaintenancePage — paths, sync panel and legacy migration (PRD F7).

PySide6 port of ``OLD/frontend/src/features/maintenance/pages/
MaintenancePage.jsx`` backed by the Qt-free ``oms_core.services.sync``
service (ADR-03: only presentation here):

- PathCards for the PathProfile roots (offline / online / summaries) with an
  honest writability probe each (``✓ carpeta escribible`` /
  ``✗ no escribible: <detail>`` — oracle strings verbatim), plus the backups
  retention card (``backups_max_age_days`` is a number, not a path, so it
  gets a spin box instead of a probe);
- sync panel (pending count, last error, retry-now through the QThread
  worker with progress, never blocking the event loop);
- legacy-migration button running the F6 one-shot migrate on the configured
  synop base, admin-gated through ``access.py`` (the service enforces it
  again with the exact oracle message).

Editing (paths save + migration) is admin-only; the sync panel is visible
to every role, exactly like the oracle.
"""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from oms_core import paths as paths_mod
from oms_core.services import access
from oms_core.services import audit as audit_service
from oms_core.services import sync as sync_service
from oms_core.services.sync_thread import SyncWorker
from oms_ui import theme as theme_mod

def _qss(plantilla: str) -> str:
    """Resuelve una plantilla QSS con la paleta del tema aplicado."""
    from string import Template

    return Template(plantilla).substitute(theme_mod.palette_actual())


#: Retention choices for the backups card (0 = not set).
_BACKUPS_MAX_DAYS = 3650


@dataclass(frozen=True)
class ProbeResult:
    writable: bool
    error: str | None = None


def probe_path(path_str: str) -> ProbeResult:
    """Honest writability probe — port of Rust ``probe_path_path``.

    Creates the directory when missing, then writes/reads/deletes a probe
    file. Any failure returns ``writable=False`` with the concrete detail;
    success is only reported after the round-trip actually worked.
    """
    if not path_str or not path_str.strip():
        return ProbeResult(False, "empty path: choose a folder first")
    path = Path(path_str)
    if path.name == "":
        return ProbeResult(False, "invalid path: must point to a directory, not a drive root")
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return ProbeResult(False, f"could not create directory '{path}': {exc}")
    if not path.is_dir():
        return ProbeResult(False, f"'{path}' exists but is not a directory")
    probe_file = path / f".arca_probe_{os.getpid()}"
    try:
        probe_file.write_text("ok", encoding="utf-8")
    except OSError as exc:
        return ProbeResult(False, f"cannot write in '{path}': {exc}")
    try:
        content = probe_file.read_text(encoding="utf-8")
    except OSError as exc:
        return ProbeResult(False, f"cannot read back the probe in '{path}': {exc}")
    finally:
        try:
            probe_file.unlink()
        except OSError:
            pass
    if content != "ok":
        return ProbeResult(False, f"odd probe in '{path}': unexpected content")
    return ProbeResult(True)


def db_path_of(conn: sqlite3.Connection, explicit: str | Path | None = None) -> Path | None:
    """Resolve the database file behind ``conn`` (the worker needs its own).

    Uses ``PRAGMA database_list`` so pages built with a bare connection
    (tests, MainWindow) still find the file; ``None`` for memory databases.
    """
    if explicit is not None:
        return Path(explicit)
    try:
        rows = conn.execute("PRAGMA database_list").fetchall()
    except Exception:  # noqa: BLE001 - best effort only, missing file is valid
        return None
    for _seq, name, filename in rows:
        if name == "main" and filename:
            return Path(filename)
    return None


class PathCard(QFrame):
    """Una raiz editable como fila de ajuste del sandbox: titulo en
    negrita, descripcion tenue, campo y acciones Probar/Explorar."""

    def __init__(self, title: str, hint: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("pathCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(_qss(
            "QFrame#pathCard { background: transparent; border: none;"
            " border-bottom: 1px solid $borde; border-radius: 0;"
            " padding-bottom: 10px; }"
        ))
        self.field_name = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 10)
        layout.setSpacing(4)
        titulo = QLabel(title)
        titulo.setStyleSheet(_qss(
            "background: transparent; border: none; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        layout.addWidget(titulo)
        self.hint_label = QLabel(hint)
        self.hint_label.setWordWrap(True)
        self.hint_label.setStyleSheet(_qss(
            "background: transparent; border: none; color: $suave;"
            "font-size: 12px;"
        ))
        layout.addWidget(self.hint_label)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("/ruta/de/guardado")
        layout.addWidget(self.edit)
        row = QHBoxLayout()
        _boton_kit = _qss(
            "QPushButton { background: $borde; border: 2px solid $borde_boton;"
            " border-radius: 0; padding: 0 14px; min-height: 26px;"
            " font-size: 12px; color: $texto; }"
            "QPushButton:hover { background: $boton_hover; }"
        )
        self.probe_button = QPushButton("Probar")
        self.probe_button.setStyleSheet(_boton_kit)
        self.probe_button.clicked.connect(self.run_probe)
        self.explore_button = QPushButton("Explorar")
        self.explore_button.setStyleSheet(_boton_kit)
        self.explore_button.clicked.connect(self.explore)
        self.result_label = QLabel("")
        self.result_label.setTextFormat(Qt.RichText)
        self.result_label.setStyleSheet(_qss(
            "background: transparent; border: none;"
        ))
        row.addWidget(self.probe_button)
        row.addWidget(self.explore_button)
        row.addWidget(self.result_label, 1)
        layout.addLayout(row)

    def run_probe(self) -> ProbeResult:
        result = probe_path(self.edit.text())
        if result.writable:
            self.result_label.setText("✓ carpeta escribible")
        else:
            self.result_label.setText(f"✗ no escribible: {result.error or 'sin detalle'}")
        return result

    def explore(self) -> None:
        picked = QFileDialog.getExistingDirectory(self, "Elegir carpeta", self.edit.text())
        if picked:
            self.edit.setText(picked)
            self.run_probe()


class MaintenancePage(QWidget):
    """Paths configuration + sync status + legacy migration."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        role: str = "admin",
        db_path: str | Path | None = None,
        transport: sync_service.Transport | None = None,
        parent: QWidget | None = None,
        on_navigate: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.conn = conn
        self.role = role
        self._db_path = db_path_of(conn, db_path)
        self._transport = transport
        self._on_navigate = on_navigate
        self._worker: SyncWorker | None = None
        self.can_edit = access.can_access(role, "admin")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 20, 32, 12)
        layout.setSpacing(14)

        # ---- cabecera integrada del sandbox ------------------------------
        cabecera = QHBoxLayout()
        cabecera.setSpacing(12)
        textos = QVBoxLayout()
        textos.setSpacing(0)
        titulo = QLabel("Configuración")
        titulo.setStyleSheet(_qss(
            "background: transparent; color: $texto;"
            "font-size: 34px; font-weight: 300;"
        ))
        textos.addWidget(titulo)
        subtitulo = QLabel("Preferencias y rutas de datos")
        subtitulo.setStyleSheet(_qss(
            "background: transparent; color: $suave; font-size: 13px;"
        ))
        textos.addWidget(subtitulo)
        cabecera.addLayout(textos)
        cabecera.addStretch(1)
        if self.can_edit:
            from oms_ui.widgets import boton_cabecera

            self.save_button = boton_cabecera(
                "Guardar", primario=True, rol="azul_oscuro"
            )
            self.save_button.clicked.connect(self.save_profile)
            cabecera.addWidget(self.save_button, 0, Qt.AlignmentFlag.AlignTop)
        else:
            self.save_button = None
        layout.addLayout(cabecera)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(28)

        # ---- navegacion lateral (patron del sandbox) -----------------------
        nav = QVBoxLayout()
        nav.setSpacing(2)
        self._nav_botones: list[QPushButton] = []
        self._nav_secciones = ["General", "Datos", "Seguridad", "Sincronización"]
        for indice, nombre in enumerate(self._nav_secciones):
            boton = QPushButton(nombre)
            boton.setFixedHeight(36)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setStyleSheet(self._nav_estilo(indice == 0))
            boton.clicked.connect(
                lambda _checked=False, i=indice: self._ir_a_seccion(i)
            )
            nav.addWidget(boton)
            self._nav_botones.append(boton)
        nav.addStretch(1)
        nav_holder = QWidget()
        nav_holder.setLayout(nav)
        nav_holder.setFixedWidth(176)
        nav_holder.setStyleSheet("background: transparent; border: none;")
        content_layout.addWidget(nav_holder, 0, Qt.AlignmentFlag.AlignTop)

        self._stack = QStackedWidget()

        def _seccion(titulo_txt: str) -> tuple[QWidget, QVBoxLayout]:
            pagina = QWidget()
            pagina.setObjectName("seccionConfig")
            pagina.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            pagina.setStyleSheet(_qss(
                "QWidget#seccionConfig { background: transparent;"
                " border: none; }"
            ))
            col = QVBoxLayout(pagina)
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(14)
            head = QLabel(titulo_txt)
            head.setStyleSheet(_qss(
                "background: transparent; border: none; color: $texto;"
                "font-size: 20px; font-weight: 300;"
            ))
            col.addWidget(head)
            return pagina, col

        # ---- General: apariencia ---------------------------------------
        pagina_general, col_general = _seccion("General")

        def _fila_ajuste(rotulo: str, detalle: str) -> tuple[QFrame, QHBoxLayout]:
            """Fila de ajuste del sandbox: titulo, detalle tenue y control."""
            fila = QFrame()
            fila.setObjectName("filaAjuste")
            fila.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            fila.setStyleSheet(_qss(
                "QFrame#filaAjuste { background: $superficie; border: none;"
                " border-bottom: 1px solid $panel; }"
                "QFrame#filaAjuste:hover { background: $pestana; }"
            ))
            fila.setFixedHeight(56)
            h = QHBoxLayout(fila)
            h.setContentsMargins(15, 0, 15, 0)
            c = QVBoxLayout()
            c.setSpacing(1)
            t = QLabel(rotulo)
            t.setStyleSheet(_qss(
                "background: transparent; border: none; color: $texto;"
                "font-size: 15px; font-weight: 600;"
            ))
            c.addWidget(t)
            d = QLabel(detalle)
            d.setStyleSheet(_qss(
                "background: transparent; border: none; color: $tenue;"
                "font-size: 12px;"
            ))
            c.addWidget(d)
            h.addLayout(c, 1)
            return fila, h

        fila_idioma, h_idioma = _fila_ajuste(
            "Idioma", "Español (Latinoamérica)"
        )
        col_general.addWidget(fila_idioma)

        fila_tema_w, h_tema = _fila_ajuste(
            "Tema", "Claro u oscuro según tu preferencia"
        )
        fila_tema = h_tema
        self.theme_combo = QComboBox()
        for clave in theme_mod.THEMES:
            self.theme_combo.addItem(theme_mod.ETIQUETAS[clave], clave)
        actual = theme_mod.current_theme()
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(actual)))
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        self.theme_label = QLabel(f"Activo: {theme_mod.ETIQUETAS[actual]}")
        self.theme_label.setStyleSheet(_qss(
            "background: transparent; border: none; color: $suave;"
            "font-size: 12px;"
        ))
        fila_tema.addWidget(self.theme_label, 0, Qt.AlignmentFlag.AlignVCenter)
        fila_tema.addWidget(self.theme_combo, 0, Qt.AlignmentFlag.AlignVCenter)
        col_general.addWidget(fila_tema_w)
        col_general.addStretch(1)
        self._stack.addWidget(pagina_general)

        # ---- Datos: rutas, estructura, respaldos y migracion legacy -----
        pagina_datos, col_datos = _seccion("Datos")
        self.cards: dict[str, PathCard] = {}
        for field_name, title, hint in (
            (
                "offline_root",
                "Raíz offline (local)",
                "Carpeta local donde viven las observaciones.",
            ),
            (
                "online_root",
                "Raíz online (Drive Desktop)",
                "Carpeta sincronizada. Sin ella, el dato queda offline y se reintenta.",
            ),
            (
                "summaries_dir",
                "Carpeta de resúmenes",
                "Opcional: carpeta aparte para el Resumen Mensual.",
            ),
        ):
            card = PathCard(title, hint)
            card.field_name = field_name
            card.edit.setEnabled(self.can_edit)
            card.probe_button.setEnabled(self.can_edit)
            card.explore_button.setEnabled(self.can_edit)
            self.cards[field_name] = card
            col_datos.addWidget(card)

        col_datos.addWidget(self._build_layout_box())

        backups_row = QHBoxLayout()
        textos_backups = QVBoxLayout()
        textos_backups.setSpacing(1)
        backups_titulo = QLabel("Antigüedad máxima de respaldos")
        backups_titulo.setStyleSheet(_qss(
            "background: transparent; border: none; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        textos_backups.addWidget(backups_titulo)
        backups_desc = QLabel("En días, 0 = sin definir")
        backups_desc.setStyleSheet(_qss(
            "background: transparent; border: none; color: $suave;"
            "font-size: 12px;"
        ))
        textos_backups.addWidget(backups_desc)
        backups_row.addLayout(textos_backups, 1)
        self.backups_spin = QSpinBox()
        self.backups_spin.setRange(0, _BACKUPS_MAX_DAYS)
        self.backups_spin.setEnabled(self.can_edit)
        backups_row.addWidget(self.backups_spin)
        col_datos.addLayout(backups_row)

        if not self.can_edit:
            col_datos.addWidget(
                QLabel("Solo un administrador puede modificar las rutas.")
            )
        self.save_label = QLabel("")
        col_datos.addWidget(self.save_label)

        # ---- migracion legacy (admin only) ------------------------------
        if self.can_edit:
            self.migrate_button = QPushButton("Migrar carpetas de meses legacy (one-shot)")
            self.migrate_button.clicked.connect(self.migrate_legacy)
            col_datos.addWidget(self.migrate_button)
            self.migrate_label = QLabel("")
            self.migrate_label.setWordWrap(True)
            col_datos.addWidget(self.migrate_label)
        else:
            self.migrate_button = None
            self.migrate_label = None
        col_datos.addStretch(1)
        self._stack.addWidget(pagina_datos)

        # ---- Sincronizacion ----------------------------------------------
        pagina_sync, col_sync = _seccion("Sincronización")
        self.pending_label = QLabel("Pendientes de enviar: …")
        self.pending_label.setStyleSheet(_qss(
            "background: transparent; border: none; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        col_sync.addWidget(self.pending_label)
        self.last_error_label = QLabel("")
        self.last_error_label.setWordWrap(True)
        col_sync.addWidget(self.last_error_label)
        self.error_list = QListWidget()
        self.error_list.setMaximumHeight(90)
        col_sync.addWidget(self.error_list)
        retry_row = QHBoxLayout()
        self.retry_button = QPushButton("Reintentar ahora")
        self.retry_button.clicked.connect(self.retry_now)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        retry_row.addWidget(self.retry_button)
        retry_row.addWidget(self.progress_bar, 1)
        col_sync.addLayout(retry_row)
        self.sync_status_label = QLabel("")
        self.sync_status_label.setWordWrap(True)
        col_sync.addWidget(self.sync_status_label)
        col_sync.addStretch(1)
        self._stack.addWidget(pagina_sync)

        # ---- Seguridad: la administracion vive dentro de Configuracion ----
        pagina_seguridad, col_seg = _seccion("Seguridad")
        fila_seg = QFrame()
        fila_seg.setObjectName("filaAjuste")
        fila_seg.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        fila_seg.setStyleSheet(_qss(
            "QFrame#filaAjuste { background: $superficie; border: none;"
            " border-bottom: 1px solid $panel; }"
            "QFrame#filaAjuste:hover { background: $pestana; }"
        ))
        fila_seg.setFixedHeight(56)
        h_seg = QHBoxLayout(fila_seg)
        h_seg.setContentsMargins(15, 0, 15, 0)
        c_seg = QVBoxLayout()
        c_seg.setSpacing(1)
        t_seg = QLabel("Usuarios y estaciones")
        t_seg.setStyleSheet(_qss(
            "background: transparent; border: none; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        c_seg.addWidget(t_seg)
        d_seg = QLabel("Altas, bajas y estaciones asignadas por usuario")
        d_seg.setStyleSheet(_qss(
            "background: transparent; border: none; color: $tenue;"
            "font-size: 12px;"
        ))
        c_seg.addWidget(d_seg)
        h_seg.addLayout(c_seg, 1)
        abrir_seg = QPushButton("Abrir")
        abrir_seg.setCursor(Qt.CursorShape.PointingHandCursor)
        abrir_seg.setStyleSheet(_qss(
            "QPushButton { background: transparent; border: none;"
            " color: $teal; font-size: 13px; font-weight: 600; padding: 0 4px; }"
            "QPushButton:hover { color: $teal_borde; }"
        ))
        abrir_seg.clicked.connect(self._abrir_seguridad)
        abrir_seg.setEnabled(self._on_navigate is not None)
        h_seg.addWidget(abrir_seg, 0, Qt.AlignmentFlag.AlignVCenter)
        col_seg.addWidget(fila_seg)
        col_seg.addStretch(1)
        self._stack.insertWidget(2, pagina_seguridad)
        self._stack.setMaximumWidth(760)
        content_layout.addWidget(self._stack, 0)
        content_layout.addStretch(1)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        self._load_profile()
        self.refresh_sync()

    # ------------------------------------------------------------------ paths

    def _nav_estilo(self, activo: bool) -> str:
        """Sub-navegacion de ajustes del sandbox: plana, activo en negrita."""
        return _qss(
            "QPushButton { text-align: left; border: none; border-radius: 0;"
            " padding: 0 12px; font-size: 14px;"
            f" font-weight: {'600' if activo else '400'};"
            f" color: {'$texto' if activo else '$suave'};"
            f" background: {'$pestana' if activo else 'transparent'}; }}"
            "QPushButton:hover { background: $pestana; }"
        )

    def _ir_a_seccion(self, indice: int) -> None:
        self._stack.setCurrentIndex(indice)
        for i, boton in enumerate(self._nav_botones):
            boton.setStyleSheet(self._nav_estilo(i == indice))

    def _abrir_seguridad(self) -> None:
        if self._on_navigate is not None:
            self._on_navigate("admin")

    def _load_profile(self) -> None:
        try:
            profile = paths_mod.get_path_profile(self.conn)
        except paths_mod.PathConfigError as exc:
            self.save_label.setText(f"No se pudo leer la configuración: {exc}")
            return
        if profile is None:
            return
        self.cards["offline_root"].edit.setText(profile.offline_root or "")
        self.cards["online_root"].edit.setText(profile.online_root or "")
        self.cards["summaries_dir"].edit.setText(profile.summaries_dir or "")
        self.backups_spin.setValue(profile.backups_max_age_days or 0)

    def current_profile(self) -> paths_mod.PathProfile:
        backups = self.backups_spin.value()
        return paths_mod.PathProfile(
            offline_root=self.cards["offline_root"].edit.text(),
            online_root=self.cards["online_root"].edit.text() or None,
            backups_max_age_days=backups if backups > 0 else None,
            summaries_dir=self.cards["summaries_dir"].edit.text() or None,
        )

    def _on_theme_changed(self, _index: int) -> None:
        """Cambia el tema en caliente y lo deja guardado (docs/DISENO_OMS.md §1)."""
        elegido = theme_mod.set_theme(str(self.theme_combo.currentData() or ""))
        app = QApplication.instance()
        if app is not None:
            theme_mod.apply_theme(app, elegido)
        self.theme_label.setText(f"Activo: {theme_mod.ETIQUETAS[elegido]}")

    def save_profile(self) -> bool:
        try:
            paths_mod.set_path_profile(self.conn, self.current_profile())
        except paths_mod.PathConfigError as exc:
            self.save_label.setText(f"No se pudo guardar: {exc}")
            return False
        self.save_label.setText("Configuración de rutas guardada")
        return True

    def _build_layout_box(self) -> QGroupBox:
        """Read-only view of the section tree created inside the root.

        The admin sees where each kind of file lands without having to open
        the folder; the tree is created automatically on startup.
        """
        box = QWidget()
        rows = QVBoxLayout(box)
        rows.setContentsMargins(0, 8, 0, 8)
        titulo = QLabel("Estructura dentro de la raíz")
        titulo.setStyleSheet(_qss(
            "background: transparent; border: none; color: $texto;"
            "font-size: 15px; font-weight: 600;"
        ))
        rows.addWidget(titulo)
        for section, description in (
            ("synop", "observaciones sinópticas y CLI — <ESTACIÓN>/<AÑO>/<MES>/"),
            ("resumenes", "resúmenes mensuales — <ESTACIÓN>/<AÑO>/<MES>/"),
            ("exportaciones", "Excel y PDF exportados"),
            ("respaldos", "respaldos de base y JSON"),
        ):
            label = QLabel(f"{section}/ — {description}")
            label.setWordWrap(True)
            rows.addWidget(label)
        hint = QLabel(
            "Se crea sola bajo la raíz resuelta (por defecto "
            f"{paths_mod.default_documents_root()})."
        )
        hint.setWordWrap(True)
        rows.addWidget(hint)
        return box

    # ------------------------------------------------------------------ sync

    def _resolve_bases(self) -> tuple[str, str | None]:
        """Offline base + optional online base behind the current profile."""
        try:
            profile = paths_mod.get_path_profile(self.conn)
        except paths_mod.PathConfigError:
            profile = None
        default = str(paths_mod.default_documents_root())
        offline = profile.offline_root if profile and profile.offline_root else default
        online = profile.online_root if profile and profile.online_root else None
        return offline, online

    def refresh_sync(self) -> None:
        try:
            status = sync_service.get_sync_status(self.conn)
        except Exception as exc:  # noqa: BLE001 - panel must never break the page
            self.pending_label.setText("Pendientes de enviar: …")
            self.last_error_label.setText(f"No se pudo leer el estado: {exc}")
            return
        self.pending_label.setText(
            f"Pendientes de enviar: {status.pending} · Enviadas con éxito: {status.synced}"
        )
        self.last_error_label.setText(
            f"Último error: {status.last_error}" if status.last_error else ""
        )
        self.error_list.clear()
        self.error_list.addItems(
            f"{item.station_code} — {item.relative_path}: {item.detail}"
            for item in status.last_errors
        )

    def retry_now(self) -> None:
        # ALWAYS through the QThread worker: the event loop must stay alive
        # while the retry runs (PRD R3). ``transport`` is only a test hook
        # for deterministic runs without a Drive mount.
        if self._worker is not None and self._worker.isRunning():
            return
        if self._db_path is None:
            self.sync_status_label.setText("Reintento no disponible: base en memoria.")
            return
        offline, online = self._resolve_bases()
        if online is None:
            self.sync_status_label.setText("Sin raíz online configurada: nada que reintentar.")
            return
        self._worker = SyncWorker(
            self._db_path, offline, online, force=True, transport=self._transport
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.outcome.connect(self._on_outcome)
        self.retry_button.setEnabled(False)
        self.sync_status_label.setText("Sincronizando…")
        self._worker.start()

    def _on_progress(self, done: int, total: int) -> None:
        self.progress_bar.setValue(int(100 * done / total) if total else 100)

    def _on_outcome(self, outcome: dict) -> None:
        self.retry_button.setEnabled(True)
        self.progress_bar.setValue(100)
        self._show_outcome(outcome)
        self.refresh_sync()
        self._worker = None

    def _show_outcome(self, outcome: dict) -> None:
        if outcome.get("error"):
            self.sync_status_label.setText(f"Fallo del reintento: {outcome['error']}")
        elif outcome.get("marked_synced", 0) > 0:
            self.sync_status_label.setText(f"Sincronizados: {outcome['marked_synced']}")
        elif outcome.get("last_error"):
            self.sync_status_label.setText(f"Sin éxito: {outcome['last_error']}")
        else:
            self.sync_status_label.setText("Nada pendiente por reintentar")

    # -------------------------------------------------------------- migration

    def _synop_base(self) -> Path:
        offline, _online = self._resolve_bases()
        return Path(offline) / "synop"

    def migrate_legacy(self) -> None:
        try:
            stats = audit_service.migrate_legacy_month_dirs(self._synop_base(), role=self.role)
        except PermissionError as exc:
            if self.migrate_label is not None:
                self.migrate_label.setText(f"No autorizado: {exc}")
            return
        except Exception as exc:  # noqa: BLE001 - report, never raise
            if self.migrate_label is not None:
                self.migrate_label.setText(f"No se pudo migrar: {exc}")
            return
        if self.migrate_label is not None:
            self.migrate_label.setText(
                f"Migración completa: {stats['renamed_dirs']} carpetas,"
                f" {stats['moved_files']} archivos"
            )
