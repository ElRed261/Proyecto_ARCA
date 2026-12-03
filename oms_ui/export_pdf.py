"""Exporta las gráficas del Resumen a PDF: una página por variable."""

from __future__ import annotations

import pathlib
from typing import Any


def series_del_documento(doc: dict[str, Any]) -> dict[str, list[float]]:
    """Las series numéricas del documento, con las claves de las gráficas."""
    from oms_ui.pages.summary import SERIES_A_COLUMNA

    filas = list((doc or {}).get("datos") or [])
    series: dict[str, list[float]] = {}
    for clave, columna in SERIES_A_COLUMNA.items():
        valores = [
            float(fila[columna])
            for fila in filas
            if isinstance(fila.get(columna), (int, float))
            and not isinstance(fila.get(columna), bool)
        ]
        if valores:
            series[clave] = valores
    return series


def rumbos_del_documento(doc: dict[str, Any]) -> list[str]:
    filas = list((doc or {}).get("datos") or [])
    return [
        str(fila.get("Dirección del viento") or "").strip()
        for fila in filas
        if str(fila.get("Dirección del viento") or "").strip()
    ]


def exportar_graficas_pdf(
    doc: dict[str, Any], destino: str | pathlib.Path, *, titulo: str = ""
) -> pathlib.Path:
    """Escribe un PDF con una página por gráfica y devuelve la ruta.

    Usa la misma pintura que la pantalla (`GraficoGrupo`), así el PDF y la app
    no pueden divergir: si la gráfica cambia, el PDF cambia con ella.
    """
    from PySide6.QtCore import QMarginsF, QPoint, QSizeF
    from PySide6.QtGui import QPageLayout, QPageSize, QPainter, QPdfWriter

    from oms_ui.widgets_graficas import ORDEN, GraficoGrupo

    destino = pathlib.Path(destino)
    escritor = QPdfWriter(str(destino))
    escritor.setPageLayout(
        QPageLayout(
            QPageSize(QPageSize.PageSizeId.A4),
            QPageLayout.Orientation.Landscape,
            QMarginsF(12, 12, 12, 12),
        )
    )
    escritor.setResolution(150)
    if titulo:
        escritor.setTitle(titulo)

    series = series_del_documento(doc)
    rumbos = rumbos_del_documento(doc)
    pintor = QPainter(escritor)
    try:
        for indice, grupo in enumerate(ORDEN):
            if indice:
                escritor.newPage()
            lienzo = GraficoGrupo(grupo, series)
            lienzo.direcciones = rumbos
            lienzo.resize(QSizeF(1500, 1000).toSize())
            lienzo.render(pintor, QPoint(0, 0))
    finally:
        pintor.end()
    return destino


__all__ = ["exportar_graficas_pdf", "series_del_documento", "rumbos_del_documento"]
