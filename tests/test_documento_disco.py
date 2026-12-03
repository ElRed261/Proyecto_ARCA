"""El día que está sólo en disco se abre igual (OBS y CLI)."""

import json
import sqlite3

import pytest


@pytest.fixture
def conn():
    from oms_core.db.migrations import migrate

    conexion = sqlite3.connect(":memory:")
    conexion.row_factory = sqlite3.Row
    migrate(conexion)
    conexion.execute(
        "INSERT OR IGNORE INTO stations (id,name,provincia,latitud,longitud,"
        "elevacion,ch) VALUES ('78451','Monte Cristi','Monte Cristi',19.8,-71.6,4.0,0)"
    )
    return conexion


def test_un_dia_que_solo_esta_en_disco_abre_con_datos_y_cli(
    tmp_path, conn, monkeypatch
):
    from oms_core.services import document
    from oms_core.services.excel_transform import documento_vacio

    doc = documento_vacio("78451", "2026-03-27")
    doc["synop"]["12Z"]["datos"]["pres_est"] = "1014.8"
    doc["synop"]["12Z"]["grupos"]["1snTxTxTx"] = "10315"
    doc["cli"]["3074"]["11"]["viento_vel"] = "5.1"
    carpeta = tmp_path / "78451" / "2026" / "03"
    carpeta.mkdir(parents=True)
    (carpeta / "7845127032026.json").write_text(json.dumps(doc), encoding="utf-8")

    monkeypatch.setattr(document, "_leer_disco_permitido", lambda: True)
    monkeypatch.setattr(
        "oms_core.services.audit.resolve_base_dir", lambda _c: tmp_path
    )

    cargado = document.load_day_document(conn, "78451", "2026-03-27")

    assert cargado is not None
    assert cargado.horas["12Z"]["pres_est"] == "1014.8"
    assert cargado.horas["12Z"]["meteo_6_3"] == "10315"
    assert cargado.cli["cli3074"]["11"]["viento_vel"] == "5.1"


def test_sin_disco_y_sin_base_el_dia_no_existe(tmp_path, conn, monkeypatch):
    from oms_core.services import document

    monkeypatch.setattr(document, "_leer_disco_permitido", lambda: True)
    monkeypatch.setattr(
        "oms_core.services.audit.resolve_base_dir", lambda _c: tmp_path
    )
    assert document.load_day_document(conn, "78451", "2026-03-27") is None
