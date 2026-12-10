"""Importación del corpus en disco: idempotente y sin pisar la base."""

from __future__ import annotations

import json

from oms_core.services import corpus_import


def _doc(fecha: str = "01102026", estacion: str = "78486", ts: str = "25.9") -> dict:
    return {
        "schema_version": "ESQUEMA-NUEVO-v3",
        "meta": {"estacion": estacion, "fecha": fecha},
        "synop": {"06Z": {"observador": "OBS", "datos": {"ts": ts}, "grupos": {}}},
        "cli": {},
    }


def _escribir(tmp_path, doc, nombre="a.json"):
    carpeta = tmp_path / "78486" / "2026" / "10"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / nombre
    ruta.write_text(json.dumps(doc), encoding="utf-8")
    return ruta


def _fila(conn, day=1):
    return conn.execute(
        "SELECT data FROM summary_logs WHERE station_id='78486' AND year=2026"
        " AND month=10 AND kind='diario' AND day=?", (day,)
    ).fetchone()


def test_dry_run_no_escribe(fresh_db, tmp_path):
    ruta = _escribir(tmp_path, _doc())
    reporte = corpus_import.importar_corpus(fresh_db, tmp_path, dry_run=True)
    assert reporte.importados == 1
    assert _fila(fresh_db) is None


def test_importa_el_dia_que_falta(fresh_db, tmp_path):
    _escribir(tmp_path, _doc())
    reporte = corpus_import.importar_corpus(fresh_db, tmp_path, dry_run=False)
    assert reporte.importados == 1
    fila = _fila(fresh_db)
    assert fila is not None
    assert json.loads(fila["data"])["synop"]["06Z"]["datos"]["ts"] == "25.9"


def test_es_idempotente(fresh_db, tmp_path):
    _escribir(tmp_path, _doc())
    corpus_import.importar_corpus(fresh_db, tmp_path, dry_run=False)
    segundo = corpus_import.importar_corpus(fresh_db, tmp_path, dry_run=False)
    assert segundo.importados == 0
    assert segundo.ya_en_base == 1
    assert fresh_db.execute(
        "SELECT COUNT(*) FROM summary_logs WHERE kind='diario'").fetchone()[0] == 1


def test_no_pisa_lo_que_ya_tiene_la_base(fresh_db, tmp_path):
    from oms_core.db.repositories.summaries import upsert_summary_doc

    upsert_summary_doc(
        fresh_db, station_id="78486", year=2026, month=10, kind="diario",
        data=json.dumps(_doc(ts="30.1")), sha256="x", day=1,
    )
    _escribir(tmp_path, _doc(ts="20.0"))
    reporte = corpus_import.importar_corpus(fresh_db, tmp_path, dry_run=False)
    assert reporte.conflictos and reporte.importados == 0
    assert json.loads(_fila(fresh_db)["data"])["synop"]["06Z"]["datos"]["ts"] == "30.1"


def test_un_documento_roto_se_rechaza_con_motivo(fresh_db, tmp_path):
    _escribir(tmp_path, {"meta": {"estacion": "78486"}}, nombre="roto.json")
    reporte = corpus_import.importar_corpus(fresh_db, tmp_path, dry_run=False)
    assert reporte.rechazados
    assert "fecha" in reporte.rechazados[0][1]
    assert _fila(fresh_db) is None


def test_acepta_fecha_iso_y_ddmmyyyy(fresh_db, tmp_path):
    _escribir(tmp_path, _doc(fecha="2026-10-01"), nombre="iso.json")
    reporte = corpus_import.importar_corpus(fresh_db, tmp_path, dry_run=False)
    assert reporte.importados == 1
