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
            # Las alturas se miden con la fuente: a 300 dpi una fuente de 15 pt
            # mide ~62 px, así que los rectángulos fijos cortaban las letras.
            alto_pagina = lienzo_pagina.height()
            ancho_util = lienzo_pagina.width() - 2 * margen

            fuente = QFont()
            fuente.setPointSizeF(15)
            fuente.setBold(True)
            pintor.setFont(fuente)
            alto_linea = pintor.fontMetrics().height()

            fuente.setPointSizeF(15)
            fuente.setBold(True)
            pintor.setFont(fuente)
            pintor.setPen(QColor(paleta["texto"]))
            pintor.drawText(
                QRect(margen, margen, ancho_util, alto_linea),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                "INDOMET · Instituto Dominicano de Meteorología",
            )
            y = margen + int(alto_linea * 1.25)

            fuente.setPointSizeF(12)
            fuente.setBold(False)
            pintor.setFont(fuente)
            alto_linea = pintor.fontMetrics().height()
            pintor.setPen(QColor(paleta["tenue"]))
            pintor.drawText(
                QRect(margen, y, ancho_util, alto_linea),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                f"Estación {estacion}  ·  Período {periodo}  ·  Resumen mensual SYNOP",
            )
            y += int(alto_linea * 1.35)

            fuente.setPointSizeF(14)
            fuente.setBold(True)
            pintor.setFont(fuente)
            alto_linea = pintor.fontMetrics().height()
            pintor.setPen(QColor(paleta["texto"]))
            pintor.drawText(
                QRect(margen, y, ancho_util, alto_linea),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                f"{config['titulo']}  ({config['unidad']})",
            )
            y += alto_linea + int(alto_pagina * 0.012)

            pintor.setPen(QPen(QColor(paleta["borde"]), 1))
            pintor.drawLine(margen, y, lienzo_pagina.width() - margen, y)
            y += int(alto_pagina * 0.015)

            # --- tarjetas de valores (estilo tablero) ---
            from oms_ui.pages.summary import estadisticas_del_grupo

            tarjetas = estadisticas_del_grupo(grupo, config, series, rumbos)
            alto_tarjeta = int(alto_pagina * 0.095)
            ancho_tarjeta = (ancho_util - 2 * int(ancho_util * 0.012)) // 3
            fuente_valor = QFont()
            fuente_valor.setPointSizeF(17)
            fuente_valor.setBold(True)
            fuente_rotulo = QFont()
            fuente_rotulo.setPointSizeF(8.5)
            fuente_rotulo.setBold(True)
            for posicion, (rotulo, texto) in enumerate(tarjetas):
                x = margen + posicion * (ancho_tarjeta + int(ancho_util * 0.012))
                caja = QRect(x, y, ancho_tarjeta, alto_tarjeta)
                pintor.setPen(QPen(QColor(paleta["borde"]), 1))
                pintor.setBrush(QColor(paleta["superficie"]))
                pintor.drawRoundedRect(caja, 8, 8)
                pintor.setBrush(Qt.BrushStyle.NoBrush)
                pintor.setFont(fuente_rotulo)
                pintor.setPen(QColor(paleta["tenue"]))
                pintor.drawText(
                    QRect(x + 14, y + 8, ancho_tarjeta - 28,
                          pintor.fontMetrics().height()),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    rotulo,
                )
                pintor.setFont(fuente_valor)
                pintor.setPen(QColor(paleta["texto"]))
                pintor.drawText(
                    QRect(
                        x + 14,
                        y + int(alto_tarjeta * 0.40),
                        ancho_tarjeta - 28,
                        int(alto_tarjeta * 0.46),
                    ),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    str(texto),
                )
            y += alto_tarjeta + int(alto_pagina * 0.022)

            # --- gráfica escalada al área útil ---
            area = QRect(
                margen,
                y,
                ancho_util,
                lienzo_pagina.height() - y - margen - int(alto_pagina * 0.04),
            )
            lienzo = GraficoGrupo(grupo, series)
            lienzo.direcciones = rumbos
            # Lienzo lógico chico y con la proporción del área útil: al escalarlo
            # el texto crece en proporción y la gráfica llena la página.
            ancho = 820
            alto = max(360, int(ancho * area.height() / max(1, area.width())))
            lienzo.resize(QSizeF(ancho, alto).toSize())
            fuente_datos = QFont()
            fuente_datos.setPointSizeF(9)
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
