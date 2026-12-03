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

    Cada página lleva su cabecera (institución, estación, período, variable y
    fecha de generación) y la gráfica escalada al área útil: antes se dibujaba a
    tamaño de widget, así que se cortaba por la derecha y las letras salían
    minúsculas.
    """
    import datetime

    from PySide6.QtCore import QMarginsF, QPoint, QRect, QSizeF, Qt
    from PySide6.QtGui import (
        QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen,
    )

    from oms_ui import theme
    from oms_ui.widgets_graficas import GRUPOS, ORDEN, GraficoGrupo

    destino = pathlib.Path(destino)
    escritor = QPdfWriter(str(destino))
    escritor.setPageLayout(
        QPageLayout(
            QPageSize(QPageSize.PageSizeId.A4),
            QPageLayout.Orientation.Landscape,
            QMarginsF(10, 10, 10, 10),
        )
    )
    escritor.setResolution(300)
    if titulo:
        escritor.setTitle(titulo)

    paleta = theme.palette_actual()
    meta = (doc or {}).get("meta") or {}
    estacion = str(meta.get("estacion") or "")
    periodo = str(meta.get("periodo") or "")
    generado = datetime.datetime.now().astimezone().strftime("%d/%m/%Y %H:%M")
    series = series_del_documento(doc)
    rumbos = rumbos_del_documento(doc)

    lienzo_pagina = QRect(0, 0, escritor.width(), escritor.height())
    margen = int(lienzo_pagina.width() * 0.02)
    alto_cabecera = int(lienzo_pagina.height() * 0.15)

    pintor = QPainter(escritor)
    try:
        for indice, grupo in enumerate(ORDEN):
            if indice:
                escritor.newPage()
            config = GRUPOS[grupo]

            # --- cabecera de la página ---
            pintor.setPen(QColor(paleta["texto"]))
            fuente = QFont()
            fuente.setPointSizeF(16)
            fuente.setBold(True)
            pintor.setFont(fuente)
            pintor.drawText(
                QRect(margen, margen, lienzo_pagina.width() - 2 * margen, 40),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                "INDOMET · Instituto Dominicano de Meteorología",
            )
            fuente.setPointSizeF(13)
            fuente.setBold(False)
            pintor.setFont(fuente)
            pintor.setPen(QColor(paleta["tenue"]))
            pintor.drawText(
                QRect(margen, margen + int(lienzo_pagina.height() * 0.035),
                      lienzo_pagina.width() - 2 * margen, 30),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                f"Estación {estacion}  ·  Período {periodo}  ·  "
                f"Resumen mensual SYNOP",
            )
            fuente.setPointSizeF(15)
            fuente.setBold(True)
            pintor.setFont(fuente)
            pintor.setPen(QColor(paleta["texto"]))
            pintor.drawText(
                QRect(margen, margen + int(lienzo_pagina.height() * 0.07),
                      lienzo_pagina.width() - 2 * margen, 34),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                f"{config['titulo']}  ({config['unidad']})",
            )
            pintor.setPen(QPen(QColor(paleta["borde"]), 1))
            linea_y = margen + int(lienzo_pagina.height() * 0.105)
            pintor.drawLine(margen, linea_y, lienzo_pagina.width() - margen, linea_y)

            # --- gráfica escalada al área útil ---
            area = QRect(
                margen,
                margen + alto_cabecera,
                lienzo_pagina.width() - 2 * margen,
                lienzo_pagina.height() - alto_cabecera - margen - int(lienzo_pagina.height() * 0.035),
            )
            lienzo = GraficoGrupo(grupo, series)
            lienzo.direcciones = rumbos
            alto, ancho = 900, 1600
            lienzo.resize(QSizeF(ancho, alto).toSize())
            fuente_datos = QFont()
            fuente_datos.setPointSizeF(11)
            lienzo.setFont(fuente_datos)
            escala = min(area.width() / ancho, area.height() / alto)
            pintor.save()
            pintor.translate(area.left(), area.top())
            pintor.scale(escala, escala)
            lienzo.render(pintor, QPoint(0, 0))
            pintor.restore()

            # pie de página
            fuente.setPointSizeF(9)
            fuente.setBold(False)
            pintor.setFont(fuente)
            pintor.setPen(QColor(paleta["tenue"]))
            pintor.drawText(
                QRect(margen, lienzo_pagina.height() - int(lienzo_pagina.height() * 0.03),
                      lienzo_pagina.width() - 2 * margen, 24),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                f"Generado {generado} · página {indice + 1} de {len(ORDEN)}",
            )
    finally:
        pintor.end()
    return destino


__all__ = ["exportar_graficas_pdf", "series_del_documento", "rumbos_del_documento"]
