"""Dos días abiertos a la vez: la auditoría es trabajo comparativo."""

from PySide6.QtCore import QRect, QPoint
from PySide6.QtWidgets import QDialog, QWidget


class _FakeSelf(QWidget):
    """Stand-in del MainWindow: sólo lo que usa `_open_observation`."""

    role = "admin"

    def __init__(self) -> None:
        super().__init__()
        self.conexiones = []

    def _open_conn(self):
        self.conexiones.append(object())
        return self.conexiones[-1]

    def mapToGlobal(self, punto):  # noqa: N802 - API de Qt
        return QPoint(0, 0)

    def rect(self):  # noqa: N802 - API de Qt
        return QRect(0, 0, 800, 600)


def test_se_pueden_abrir_varios_dias_sin_bloquear(monkeypatch, qtbot):
    from oms_ui import main_window

    monkeypatch.setattr(
        "oms_core.services.audit.resolve_base_dir", lambda _conn: "."
    )
    monkeypatch.setattr(
        "oms_ui.pages.audit_observation.AuditObservationPage",
        lambda *a, **k: QWidget(),
    )

    anfitrion = _FakeSelf()
    main_window.MainWindow._open_observation(anfitrion, "78482", "2025-12-02")
    main_window.MainWindow._open_observation(anfitrion, "78482", "2025-12-01")

    assert len(anfitrion._obs_dialogs) == 2, "el segundo día tiene que poder abrirse"
    for dialogo in anfitrion._obs_dialogs:
        assert isinstance(dialogo, QDialog)
        assert not dialogo.isModal(), "una ventana modal congela el resto del módulo"
    primer, segundo = anfitrion._obs_dialogs
    assert primer.pos() != segundo.pos(), "en cascada, para verlas y saltar entre ellas"


def test_estacion_de_turno_diurno_no_muestra_horas_inexistentes(qtbot):
    """Higuero abre a las 12Z: 06Z y 09Z no son casillas vacías, no aplican."""
    import sqlite3

    from oms_core.services import audit as audit_service
    from oms_ui.pages.audit_observation import AuditObservationPage

    from oms_core.db.migrations import migrate

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    migrate(conn)
    pagina = AuditObservationPage(conn, ".", "78484", "2025-12-02", role="admin")

    assert "06Z" not in pagina.hour_buttons
    assert "09Z" not in pagina.hour_buttons
    assert pagina.active_hour == "12Z"
    assert audit_service.horas_operadas("78486") == (
        "06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z",
    )
