"""La Transformación de Excel guarda también el día en la base.

La Auditoría (y el Sinóptico y el Resumen) leen de SQLite: el árbol de JSON es
la publicación. Convertir sin guardar en ``summary_logs`` dejaba el día con el
documento viejo, así que la planilla nueva no se veía en la aplicación.
"""

from __future__ import annotations

import json

import pytest

openpyxl = pytest.importorskip("openpyxl", reason="openpyxl no instalado")

from oms_core.db.repositories import summaries as summaries_repo  # noqa: E402
from oms_core.services import audit as audit_service  # noqa: E402
from oms_core.services import corpus_import  # noqa: E402
from oms_core.services import excel_transform as xt  # noqa: E402


def _hoja_1200(ws, *, ts="24.6", th="23.6") -> None:
    def c(f, col, v):
        ws.cell(row=f, column=col, value=v)

    c(2, 1, "AAXX")
    c(2, 2, "78484")
    c(2, 3, "2026-10-17")
    c(6, 1, "1snTTT")
    c(7, 1, "10246")
    cabecera = ["Calculos de Estación", "", "Presión de la Estación",
                "P 3 Horas", "P 24 Horas", "Máx. / Min.", "Máx. / Min. (24 H)"]
    for j, texto in enumerate(cabecera, start=1):
        c(19, j, texto)
    for j, texto in enumerate(["Ts.", "Pr.", "P 3", "P 24", "T Máx.", "T Máx."],
                              start=1):
        c(21, j, texto)
    for j, v in enumerate([ts, 23.198, 1011.4, "25.5", "33.6"], start=1):
        c(24, j, v)
    for j, texto in enumerate(["Th.", "Tv.", "Pres. Est."], start=1):
        c(25, j, texto)
    c(26, 3, 1012.1)
    c(28, 1, th)


def _excel(tmp_path):
    ruta = tmp_path / "MDJB 17102026.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "1200Z"
    _hoja_1200(ws)
    wb.save(ruta)
    return ruta


def test_transformar_con_base_guarda_el_dia_que_lee_la_auditoria(fresh_db,
                                                                 tmp_path):
    _excel(tmp_path)
    reporte = xt.convertir_carpeta(
        tmp_path, tmp_path / "synop", estaciones=lambda _c: "78484",
        codigos_validos={"78484"}, conn=fresh_db,
    )
    assert reporte["resumen"]["procesados"] == 1
    assert reporte["resumen"]["en_base"] == 1
    assert reporte["resumen"]["base_fallida"] == 0

    data = audit_service.load_observation_with_audit(fresh_db, "78484",
                                                     "2026-10-17")
    assert data["observation"]["12Z"]["ts"] == "24.6"
    assert data["observation"]["12Z"]["th"] == "23.6"


def test_transformar_reemplaza_el_dia_viejo_en_la_base(fresh_db, tmp_path):
    _excel(tmp_path)
    viejo = {"meta": {"estacion": "78484", "fecha": "2026-10-17"},
             "synop": {"12Z": {"datos": {"ts": "", "th": ""}}}}
    summaries_repo.upsert_summary_doc(
        fresh_db, station_id="78484", year=2026, month=10, kind="diario",
        data=json.dumps(viejo), sha256=None, day=17,
    )
    xt.convertir_carpeta(
        tmp_path, tmp_path / "synop", estaciones=lambda _c: "78484",
        codigos_validos={"78484"}, conn=fresh_db,
    )
    data = audit_service.load_observation_with_audit(fresh_db, "78484",
                                                     "2026-10-17")
    assert data["observation"]["12Z"]["ts"] == "24.6"


def test_sin_base_no_toca_sqlite(fresh_db, tmp_path):
    _excel(tmp_path)
    xt.convertir_carpeta(tmp_path, tmp_path / "synop",
                         estaciones=lambda _c: "78484",
                         codigos_validos={"78484"})
    fila = fresh_db.execute(
        "SELECT 1 FROM summary_logs WHERE station_id = '78484'"
    ).fetchone()
    assert fila is None


def test_importar_corpus_reemplazar_permite_pisar_un_conflicto(fresh_db,
                                                               tmp_path):
    _excel(tmp_path)
    xt.convertir_carpeta(tmp_path, tmp_path / "synop",
                         estaciones=lambda _c: "78484",
                         codigos_validos={"78484"})
    ruta = next((tmp_path / "synop").rglob("*.json"))
    viejo = {"meta": {"estacion": "78484", "fecha": "2026-10-17"},
             "synop": {"12Z": {"datos": {"ts": "", "th": ""}}}}
    summaries_repo.upsert_summary_doc(
        fresh_db, station_id="78484", year=2026, month=10, kind="diario",
        data=json.dumps(viejo), sha256=None, day=17,
    )

    sin = corpus_import.importar_corpus(fresh_db, tmp_path / "synop",
                                        dry_run=False)
    assert len(sin.conflictos) == 1
    assert json.loads(fresh_db.execute(
        "SELECT data FROM summary_logs WHERE station_id='78484' AND day=17"
    ).fetchone()[0])["synop"]["12Z"]["datos"]["ts"] == ""

    con = corpus_import.importar_corpus(fresh_db, tmp_path / "synop",
                                        dry_run=False, reemplazar=True)
    assert con.importados == 1
    doc = json.loads(fresh_db.execute(
        "SELECT data FROM summary_logs WHERE station_id='78484' AND day=17"
    ).fetchone()[0])
    assert doc["meta"]["estacion"] == json.loads(ruta.read_text())["meta"]["estacion"]
    assert doc["synop"]["12Z"]["datos"]["ts"] == "24.6"
