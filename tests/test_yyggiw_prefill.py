"""El grupo YYGGiw se completa solo: día + hora del turno + `iw` de la estación.

Antes quedaba vacío en el 93,8 % de las horas del corpus y generaba una marca
automática por hora en la Auditoría. Nunca pisa lo que el observador escribió.
"""

from __future__ import annotations

import json

import pytest

from oms_core.services import synoptic as sv


def _datos(**extra) -> dict:
    base = {"meteo_4_irixhvv": "32466", "meteo_4_1": "21602"}
    base.update(extra)
    return base


def test_compone_dia_hora_y_digito():
    assert sv.yyggiw_derivado("2026-08-15", "12Z", "1") == "15121"
    assert sv.yyggiw_derivado("2026-08-15", "06Z", "0") == "15060"
    assert sv.yyggiw_derivado("2026-12-03", "00Z", "2") == "03002"


def test_hora_invalida_no_inventa():
    assert sv.yyggiw_derivado("2026-08-15", "13Z", "1") == ""
    assert sv.yyggiw_derivado("2026-08-15", "12Z", "x") == ""


def test_iw_por_defecto_sin_configurar(fresh_db):
    assert sv.iw_de_estacion(fresh_db, "78486") == sv.IW_POR_DEFECTO


def test_iw_configurable_y_validado(fresh_db):
    sv.definir_iw_de_estacion(fresh_db, "78486", "0")
    assert sv.iw_de_estacion(fresh_db, "78486") == "0"
    with pytest.raises(ValueError):
        sv.definir_iw_de_estacion(fresh_db, "78486", "12")


def test_al_guardar_se_completa_lo_que_viene_vacio(fresh_db):
    sv.save_day(fresh_db, "78486", "2026-08-15", {"12Z": _datos()}, observer="OBS")
    doc = json.loads(
        fresh_db.execute(
            "SELECT data FROM summary_logs WHERE kind='diario'").fetchone()["data"]
    )
    assert doc["synop"]["12Z"]["grupos"]["YYGGiw"] == "15121"


def test_un_valor_escrito_manda(fresh_db):
    sv.save_day(
        fresh_db, "78486", "2026-08-15",
        {"12Z": _datos(meteo_2_1="99999")}, observer="OBS",
    )
    doc = json.loads(
        fresh_db.execute(
            "SELECT data FROM summary_logs WHERE kind='diario'").fetchone()["data"]
    )
    assert doc["synop"]["12Z"]["grupos"]["YYGGiw"] == "99999"


def test_usa_el_iw_de_la_estacion(fresh_db):
    sv.definir_iw_de_estacion(fresh_db, "78486", "3")
    sv.save_day(fresh_db, "78486", "2026-08-15", {"18Z": _datos()}, observer="OBS")
    doc = json.loads(
        fresh_db.execute(
            "SELECT data FROM summary_logs WHERE kind='diario'").fetchone()["data"]
    )
    assert doc["synop"]["18Z"]["grupos"]["YYGGiw"] == "15183"
