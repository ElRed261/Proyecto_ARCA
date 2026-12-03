"""Excel export for the monthly summary (PRD F5).

Port of ``OLD/frontend/src-tauri/src/monthly_summary/json_pipeline.rs::

export_to_excel`` in openpyxl terms: ONE worksheet, the 21 verbatim oracle
headers (bold), numbers written as numbers, strings as strings, nulls as
empty cells. Qt-free (ADR-03). The dependency is pip-installed into the
running venv (parent-authorized F5 toolchain addition).
"""

from __future__ import annotations

import pathlib
from typing import Any

import openpyxl
from openpyxl.styles import Font

from oms_core.services.summary import HEADERS, INTEGER_HEADERS


def export_to_excel(doc: dict[str, Any], out_path: str | pathlib.Path) -> pathlib.Path:
    """Write the monthly summary doc to ``out_path`` and return it.

    Row 1 holds the header (bold, verbatim keys). Cells hold the exact value
    from the document: numbers stay numbers, direction columns stay strings,
    ``null`` cells are left empty.
    """
    out_path = pathlib.Path(out_path)
    workbook = openpyxl.Workbook()
    worksheet = workbook.active

    bold = Font(bold=True)
    for column, header in enumerate(HEADERS, start=1):
        worksheet.cell(row=1, column=column, value=header).font = bold

    for row_index, kpis in enumerate(doc.get("datos") or [], start=2):
        for column, header in enumerate(HEADERS, start=1):
            value = kpis.get(header)
            if value is not None:
                cell = worksheet.cell(row=row_index, column=column, value=value)
                if header in INTEGER_HEADERS:
                    cell.number_format = "0"

    worksheet.title = "Datos"
    _hojas_por_variable(workbook, doc)
    workbook.save(out_path)
    return out_path


#: Una hoja por variable, con las columnas del Resumen y su gráfico nativo.
HOJAS: dict[str, tuple[str, ...]] = {
    "Temperatura": (
        "Mayor temperatura máxima", "Menor temperatura minima", "Media temperatura",
    ),
    "Presion": (
        "MAxima presión nivel medio del mar", "Minima presión nivel medio del mar",
        "Media presión nivel medio del mar", "Media presion en la estación",
    ),
    "Lluvia": ("Lluvia",),
    "Viento": (
        "Velocidad media del viento", "Recorrido del viento",
        "Dirección del viento", "Velocidad máxima y direccion",
    ),
    "Humedad": (
        "Humedad media", "Humedad maxima", "Humedad minima",
        "Punto de rocio", "Tensión de vapor",
    ),
    "Nubosidad": ("Nuvocidad dia", "Nuvocidad noche", "Media de nuvocidad"),
}


def _hojas_por_variable(workbook, doc: dict[str, Any]) -> None:
    """Cada variable en su hoja, con sus valores y su gráfico."""
    from openpyxl.chart import BarChart, LineChart, Reference

    filas = list(doc.get("datos") or [])
    for nombre, columnas in HOJAS.items():
        hoja = workbook.create_sheet(nombre[:31])
        hoja.cell(row=1, column=1, value="Día").font = Font(bold=True)
        for indice, columna in enumerate(columnas, start=2):
            hoja.cell(row=1, column=indice, value=columna).font = Font(bold=True)
        for fila, kpis in enumerate(filas, start=2):
            dia = str(kpis.get("Dias") or "")[-2:]
            hoja.cell(row=fila, column=1, value=int(dia) if dia.isdigit() else None)
            for indice, columna in enumerate(columnas, start=2):
                valor = kpis.get(columna)
                if isinstance(valor, (int, float)):
                    celda = hoja.cell(row=fila, column=indice, value=valor)
                    celda.number_format = "0.0" if nombre != "Nubosidad" else "0"
        if not filas:
            continue
        grafico = BarChart() if nombre in ("Lluvia", "Nubosidad") else LineChart()
        grafico.title = nombre
        grafico.height, grafico.width = 8, 18
        datos = Reference(hoja, min_col=2, min_row=1,
                          max_col=1 + len(columnas), max_row=len(filas) + 1)
        grafico.add_data(datos, titles_from_data=True)
        hoja.add_chart(grafico, "A" + str(len(filas) + 4))


__all__ = ["export_to_excel", "HOJAS"]
