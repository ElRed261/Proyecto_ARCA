"""Shared pytest helpers for the Neo Arca test suite.

Makes the repository root importable (tests/ is not a package) and provides
database helpers shared by the F1 test modules.
"""

import os
import sys
from pathlib import Path

# Qt tests must never open a window: force the offscreen platform before any
# QApplication can exist (pytest-qt creates one lazily).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import pytest  # noqa: E402 - después de fijar el entorno de Qt

from oms_core.db import migrations  # noqa: E402 - después de fijar el entorno de Qt
from oms_core.db.connection import connect  # noqa: E402 - después de fijar el entorno de Qt
from oms_core.services import synoptic as synoptic_service  # noqa: E402 - después de fijar el entorno de Qt

FIXTURES = Path(__file__).resolve().parent / "fixtures"
IMPORTER_FIXTURES = FIXTURES / "importer"


_PUBLICAR_REAL = synoptic_service._publicar_en_arbol


def _publicar_solo_si_se_pide(conn, station, fecha):
    """Publish to the tree only for the test module that asks for it."""
    if os.environ.get("OMS_TESTS_ARBOL_REAL") == "1":
        _PUBLICAR_REAL(conn, station, fecha)


@pytest.fixture(autouse=True)
def _archivo_real_intocable(monkeypatch):
    """No test may write into the user's real archive.

    A save publishes the day JSON to the offline tree (spec S4), and with no
    profile configured that tree resolves to ``~/Documentos/OMS``. The suite
    once overwrote 18 real day documents before this barrier existed; only the
    sync tests opt in (``OMS_TESTS_ARBOL_REAL``), and they redirect the default
    root to tmp themselves.
    """
    monkeypatch.setattr(
        synoptic_service, "_publicar_en_arbol", _publicar_solo_si_se_pide
    )


@pytest.fixture(autouse=True)
def _lectura_de_disco_intocable(monkeypatch):
    """Ningún test lee el corpus synop del usuario desde disco.

    El respaldo de disco de `load_day_document` resuelve `~/Documentos/OMS`; sin
    esta barrera, un test con base vacía abría el día real del dueño. El test que
    ejercita el respaldo lo vuelve a prender con un corpus temporal.
    """
    from oms_core.services import document

    monkeypatch.setattr(document, "_leer_disco_permitido", lambda: False)


@pytest.fixture(autouse=True)
def _cheap_bcrypt(monkeypatch):
    """Hash passwords at the bcrypt minimum during tests.

    Production keeps cost 12 (~0.24 s per hash, deliberately slow against
    brute force), but the suite hashed hundreds of passwords and that single
    constant was the whole cost of the auth module. A hash made here still
    verifies normally, so the login paths stay real.
    """
    from oms_core.services import auth

    monkeypatch.setattr(auth, "DEFAULT_BCRYPT_COST", 4, raising=False)


@pytest.fixture()
def fresh_db(tmp_path):
    """Open a WAL connection and migrate it to the latest version."""
    conn = connect(tmp_path / "test.db")
    migrations.migrate(conn)
    yield conn
    conn.close()
