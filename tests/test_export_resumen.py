"""El Resumen se exporta a Excel con una hoja por variable y a PDF por gráfica."""

import sqlite3

import pytest


@pytest.fixture
def conn():
    from oms_core.db.migrations import migrate

    conexion = sqlite3.connect(":memory:")
    conexion.row_factory = sqlite3.Row
    migrate(conexion)
    return conexion


def _documento():
    filas = []
    for dia in range(1, 11):
        filas.append({
            "Dias": f"2026-09-{dia:02d}",
            "Mayor temperatura máxima": 30.0 + dia / 10,
            "Media temperatura": 27.0,
            "Media presion en la estación": 1013.0,
            "Lluvia": 0.5 * dia,
            "Velocidad media del viento": 8.0,
            "Recorrido del viento": 64.0,
            "Dirección del viento": "SE" if dia % 2 else "N",
            "Humedad media": 80.0,
            "Nuvocidad dia": float(dia % 8),
        })
    return {"meta": {"estacion": "78486", "periodo": "09/2026"}, "datos": filas}


def test_excel_con_una_hoja_por_variable(tmp_path):
    import openpyxl

    from oms_core.services.excel_export import HOJAS, export_to_excel

    destino = export_to_excel(_documento(), tmp_path / "resumen.xlsx")

    libro = openpyxl.load_workbook(destino)
    assert libro.sheetnames[0] == "Datos"
    for nombre in HOJAS:
        assert nombre in libro.sheetnames
    # Cada hoja trae su encabezado y sus valores.
    hoja = libro["Temperatura"]
    assert hoja.cell(row=1, column=2).value == "Mayor temperatura máxima"
    assert hoja.cell(row=2, column=1).value == 1
    assert hoja.cell(row=2, column=2).value == 30.1


def test_pdf_con_una_pagina_por_grafica(tmp_path, qtbot):
    from oms_ui.export_pdf import exportar_graficas_pdf

    destino = exportar_graficas_pdf(
        _documento(), tmp_path / "graficas.pdf", titulo="78486 09/2026"
    )

    datos = destino.read_bytes()
    assert datos.startswith(b"%PDF-")
    assert len(datos) > 5000
    # Una página por grupo de la barra lateral.
    assert datos.count(b"/Type /Page") >= 6
