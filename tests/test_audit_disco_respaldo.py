"""Auditoría: un día que sólo existe como JSON en disco tiene que abrir con datos.

El calendario cuenta los días del corpus **y** de la base; abrir la observación
leía sólo la base, así que 3.846 días listados abrían vacíos ("Observacion no
encontrada"). Este test fija el respaldo: mismo camino que el Sinóptico
(`document.load_day_document`).
"""

from __future__ import annotations

import json

import pytest

from oms_core.services import audit as audit_service
from oms_core.services import document


def _documento_v3(**datos) -> dict:
    """Documento diario en el esquema que escribe la aplicación (v3)."""
    hora = {
        "observador": "OBSERVADOR DE PRUEBA",
        "datos": datos or {"ts": "25.9", "th": "25.4", "pres_est": "1011.8"},
        "grupos": {"IrIXHVV": "32466", "Nddff": "21602"},
    }
    return {
        "schema_version": "ESQUEMA-NUEVO-v3",
        "meta": {"estacion": "78486", "fecha": "01/10/2026"},
        "synop": {"06Z": hora, "09Z": dict(hora)},
        "cli": {},
    }


@pytest.fixture()
def corpus_en_disco(tmp_path, monkeypatch):
    """Corpus temporal y lectura de disco habilitada (la suite la apaga)."""
    monkeypatch.setattr(document, "_leer_disco_permitido", lambda: True)
    monkeypatch.setenv("ARCA_BASE_DIR", str(tmp_path))
    carpeta = tmp_path / "synop" / "78486" / "2026" / "10"
    carpeta.mkdir(parents=True)
    (carpeta / "7848601102026.json").write_text(
        json.dumps(_documento_v3()), encoding="utf-8"
    )
    return tmp_path


def test_un_dia_solo_en_disco_abre_con_datos(fresh_db, corpus_en_disco):
    """Sin fila en summary_logs, la observación se arma desde el JSON."""
    assert fresh_db.execute("SELECT COUNT(*) FROM summary_logs").fetchone()[0] == 0

    vista = audit_service.load_observation_with_audit(fresh_db, "78486", "2026-10-01")
    observacion = vista["observation"]

    hora = observacion.get("06Z")
    assert isinstance(hora, dict), "la hora del documento tiene que estar"
    assert hora["ts"] == "25.9"
    assert hora["observador"] == "OBSERVADOR DE PRUEBA"
    assert observacion["09Z"]["pres_est"] == "1011.8"
    assert observacion["station_id"] == "78486"


def test_sin_disco_ni_base_sigue_avisando(fresh_db, corpus_en_disco):
    """Un día inexistente en las dos fuentes conserva el error explícito."""
    with pytest.raises(audit_service.AuditError, match="no encontrada"):
        audit_service.load_observation_with_audit(fresh_db, "78486", "2026-10-07")


def test_la_base_manda_cuando_tiene_el_dia(fresh_db, corpus_en_disco):
    """Si la fila existe en la base, se lee la base y no el disco."""
    from oms_core.db.repositories.summaries import upsert_summary_doc

    # el disco dice 25.9; la base dice 30.1 y tiene que ganar
    upsert_summary_doc(
        fresh_db, station_id="78486", year=2026, month=10, kind="diario",
        data=json.dumps(_documento_v3(ts="30.1")), sha256="x", day=1,
    )

    vista = audit_service.load_observation_with_audit(fresh_db, "78486", "2026-10-01")
    assert vista["observation"]["06Z"]["ts"] == "30.1"
