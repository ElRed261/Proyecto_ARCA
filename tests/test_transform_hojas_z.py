"""Lector de hojas Z: el bloque «Cálculos de Estación» real.

La planilla deja cada dato del bloque 3 filas debajo de su rótulo (dos filas
vacías o de fórmula en medio); «Pres. Est.» es la excepción y va 1 fila
debajo. Las pruebas arman hojas sintéticas con esa geometría: ninguna lee el
corpus real del dueño.
"""

from __future__ import annotations

import pytest

openpyxl = pytest.importorskip("openpyxl", reason="openpyxl no instalado")

from oms_core.services import excel_transform as xt  # noqa: E402


def _celda(ws, fila: int, col: int, valor) -> None:
    ws.cell(row=fila, column=col, value=valor)


def _bloque_calculos(ws, banda: int, *, ts="24.6", th="23.6",
                     pres_est=1012.1, p3=0.0, p24=1011.4,
                     tmax="25.5", tmin="22.5", tmax24="33.6", tmin24=22.0,
                     ll="0.0", ll24="5.3") -> None:
    """Bloque real: rótulos en banda+2 / +6 / +10, valores +5 / +7 / +9 / +13."""
    cabecera = ["Calculos de Estación", "", "Presión de la Estación",
                "P 3 Horas", "P 24 Horas", "Máx. / Min.", "Máx. / Min. (24 H)"]
    for j, texto in enumerate(cabecera, start=1):
        _celda(ws, banda, j, texto)
    labels1 = ["Ts.", "Pr.", "Let.. Barom.", "P 3", "P 24", "T Máx.", "T Máx."]
    for j, texto in enumerate(labels1, start=1):
        _celda(ws, banda + 2, j, texto)
    for j, valor in enumerate([ts, 23.198, "", p3, p24, tmax, tmax24], start=1):
        _celda(ws, banda + 5, j, valor)
    labels2 = ["Th.", "Tv.", "Pres. Est.", "Let..", "Let..", "T Min.", "T Min."]
    for j, texto in enumerate(labels2, start=1):
        _celda(ws, banda + 6, j, texto)
    _celda(ws, banda + 7, 3, pres_est)          # «Pres. Est.» va 1 fila debajo
    for j, valor in enumerate([th, 28.44, 3.5, 1012.1, 1012.1, tmin, tmin24],
                              start=1):
        _celda(ws, banda + 9, j, valor)
    labels3 = ["Dif.", "Hr.", "Pres. NMM", "Dif.", "Dif.", "LL", "LL"]
    for j, texto in enumerate(labels3, start=1):
        _celda(ws, banda + 10, j, texto)
    for j, valor in enumerate([1.0, 91.98, 1015.6, 1012.1, 0.7, ll, ll24],
                              start=1):
        _celda(ws, banda + 13, j, valor)


def _hoja_grupos(ws, *, con_apoyo: bool = True) -> None:
    """Grilla AAXX: el valor de cada grupo vive justo debajo del rótulo."""
    _celda(ws, 2, 1, "AAXX")
    _celda(ws, 2, 2, "78484")
    _celda(ws, 2, 3, "2026-10-17")
    rotulos = ["Nddff", "7wwW1W2", "8NhCLCMCH", "1snTTT", "2snTdTdTd",
               "58/59 P24P24P24"]
    valores = ["20000", "7054/", "82200", "10246", "20232", "58007"]
    for j, (r, v) in enumerate(zip(rotulos, valores, strict=True), start=1):
        _celda(ws, 6, j, r)
        _celda(ws, 7, j, v)
    for j in range(6, 8):
        _celda(ws, 8, j, "8NsChs hs")
        _celda(ws, 9, j, "8")
    if con_apoyo:
        # Etiquetas de apoyo de la hoja de cálculo, debajo de la banda: no son
        # grupos sinópticos y no deben crear 8NsChshs_5/_6.
        for j in (9, 10):
            _celda(ws, 34, j, "8NsChs hs")
            _celda(ws, 35, j, 8.0)


def _libro(tmp_path, *, horas=("1200Z",), banda=19, lluvias=None, **kw):
    ruta = tmp_path / "MDJB 17102026.xlsx"
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for i, nombre in enumerate(horas):
        ws = wb.create_sheet(nombre)
        _hoja_grupos(ws)
        _bloque_calculos(ws, banda + (6 if i else 0), **kw)
    if lluvias is not None:
        ws = wb.create_sheet("FORMULAS")
        _celda(ws, 13, 12, "Lluvias")
        for d, valor in enumerate(lluvias, start=1):
            _celda(ws, 13 + d, 12, valor)
    wb.save(ruta)
    return ruta


def _doc(tmp_path, **kw):
    rep = xt.analizar(_libro(tmp_path, **kw), codigos_validos={"78484"})
    assert rep["resultado"] == "procesado", rep["resultado"]
    return rep["documento"]


def test_bloque_de_calculos_llena_todos_los_datos(tmp_path):
    doc = _doc(tmp_path)
    assert doc["meta"]["estacion"] == "78484"
    assert doc["meta"]["fecha"] == "2026-10-17"
    datos = doc["synop"]["12Z"]["datos"]
    assert datos["ts"] == "24.6"
    assert datos["th"] == "23.6"
    assert datos["pres_est"] == "1012.1"
    assert datos["p24"] == "1011.4"
    assert datos["Tmax"] == "25.5"
    assert datos["Tmin"] == "22.5"
    assert datos["Tmax_24h"] == "33.6"
    assert datos["Tmin_24h"] == "22"
    assert datos["LL_24h"] == "5.3"


def test_hora_de_madrugada_con_la_banda_mas_abajo(tmp_path):
    doc = _doc(tmp_path, horas=("0006Z", "1200Z"), banda=24)
    for hora in ("06Z", "12Z"):
        assert doc["synop"][hora]["datos"]["ts"] == "24.6"
        assert doc["synop"][hora]["datos"]["th"] == "23.6"


def test_casilla_vacia_queda_vacia_y_no_se_inventa(tmp_path):
    doc = _doc(tmp_path, ts="", th="")
    datos = doc["synop"]["12Z"]["datos"]
    assert datos["ts"] == ""
    assert datos["th"] == ""
    assert datos["pres_est"] == "1012.1"


def test_grupos_siguen_en_la_fila_de_abajo_sin_etiquetas_de_apoyo(tmp_path):
    grupos = _doc(tmp_path)["synop"]["12Z"]["grupos"]
    assert grupos["Nddff"] == "20000"
    assert grupos["1snTTT"] == "10246"
    assert grupos["2snTdTdTd"] == "20232"
    assert grupos["58/59P24P24P24"] == "58007"
    assert grupos["8NsChshs_1"] == "8"
    assert grupos["8NsChshs_2"] == "8"
    assert grupos["8NsChshs_5"] == ""
    assert grupos["8NsChshs_6"] == ""


def test_presiones_truncadas_recuperan_el_millar(tmp_path):
    doc = _doc(tmp_path, p3=12.5, p24=13.0, pres_est=13.4)
    datos = doc["synop"]["12Z"]["datos"]
    assert datos["pres_est"] == "1013.4"
    assert datos["p3"] == "1012.5"
    assert datos["p24"] == "1013"


def test_lluvia_con_unidad_pegada_y_codigo_inapreciable(tmp_path):
    doc = _doc(tmp_path, horas=("1200Z",), lluvias=[
        "0.0MM", "0.5 mm", "2.8mm", "0.0M.M.", "0,0", "INAP", "0.4", "9.8ML",
    ])
    ll = {h: doc["synop"][h]["datos"]["LL"] for h in
          ("06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z")}
    assert ll["06Z"] == ""
    assert ll["09Z"] == "0.5"
    assert ll["12Z"] == "2.8"
    assert ll["15Z"] == ""
    assert ll["18Z"] == ""
    assert ll["21Z"] == "INAP"
    assert ll["00Z"] == "0.4"
    assert ll["03Z"] == "9.8"
