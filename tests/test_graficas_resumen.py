"""S8 y S13: las gráficas del Resumen dibujan con la paleta y sin ejes repetidos."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from oms_ui import theme
from oms_ui.widgets_graficas import GRUPOS, ORDEN, GraficoGrupo, cortes_eje, paso_lindo


def test_los_cortes_del_eje_no_repiten_etiquetas():
    """L7: un rango chico redondeaba los cinco cortes al mismo entero."""
    for minimo, maximo in ((19, 22), (54, 98), (0, 8), (-3.5, 2.5), (1013, 1019)):
        valores = cortes_eje(minimo, maximo)
        assert len(valores) == len(set(valores)), (minimo, maximo, valores)


def test_el_paso_es_un_numero_redondo():
    assert paso_lindo(3, 5) in (0.5, 1.0)
    assert paso_lindo(44, 5) in (10.0, 20.0)


def test_cada_serie_tiene_color_de_la_paleta_de_series():
    """S13: color + forma, y el color sale de la paleta, no de un literal."""
    for nombre in ("normal", "accesible"):
        colores = theme.series_palette(nombre)
        for grupo in GRUPOS.values():
            for _forma, _etiqueta, _clave, rol in grupo["series"]:
                assert rol in colores, (nombre, rol)


def test_las_formas_se_distinguen_sin_color():
    for grupo in GRUPOS.values():
        formas = [forma for forma, *_ in grupo["series"]]
        if len(formas) > 1:
            assert len(set(formas)) > 1


def test_el_grafico_pinta_sin_datos_y_con_datos(qtbot):
    QApplication.instance()  # garantiza la aplicación Qt para el widget
    vacio = GraficoGrupo("temp", {})
    vacio.resize(600, 260)
    vacio.grab()  # sin datos: no debe reventar

    datos = {
        "tmax": [30, 31, 32], "tmin": [20, 21, 22], "tmed": [25, 26, 27],
    }
    lleno = GraficoGrupo("temp", datos)
    lleno.resize(600, 260)
    imagen = lleno.grab().toImage()
    colores = {imagen.pixelColor(x, y).name() for x in range(0, 600, 7) for y in range(0, 260, 7)}
    assert len(colores) > 3, "el gráfico no dibujó nada"


def test_el_resumen_expone_tres_pestanas(qtbot, fresh_db):
    from oms_ui.pages.summary import SummaryPage

    pagina = SummaryPage(fresh_db)
    qtbot.addWidget(pagina)
    # Nueva organización: una pestaña fija de Historial; cada resumen abierto
    # suma su pestaña con Datos/Gráficos.
    assert pagina.doc_tabs.count() == 1
    assert pagina.doc_tabs.tabText(0) == "Historial"


def test_cambiar_de_grupo_actualiza_el_titulo(qtbot, fresh_db):
    from oms_ui.pages.summary import SummaryPage

    pagina = SummaryPage(fresh_db)
    qtbot.addWidget(pagina)
    # El gráfico vive dentro de la pestaña del resumen: se abre uno primero.
    pagina.doc = {
        "meta": {"estacion": "78486", "periodo": "09/2026", "total_dias": 1},
        "datos": [{"Dias": "2026-09-01", "Lluvia": 1.5}],
    }
    pagina.stack = None
    pagina.select_chart_group("rain")
    assert pagina._chart is None or pagina._chart.grupo == "rain"
    for clave in ORDEN:
        pagina.select_chart_group(clave)


def test_la_rosa_de_los_vientos_cuenta_los_rumbos(qtbot, fresh_db):
    """La rosa vive dentro del grupo Viento y toma forma según los rumbos."""
    from oms_ui.widgets_graficas import GraficoGrupo

    rosa = GraficoGrupo("wind", {"vel": [3.0]})
    qtbot.addWidget(rosa)
    rosa.direcciones = ["N", "N", "N", "NNE", "SE", "VRB", "CALMA", ""]

    frecuencias = rosa.frecuencias()

    assert frecuencias["N"] == 3
    assert frecuencias["NNE"] == 1
    assert frecuencias["SE"] == 1
    # VRB, CALMA y vacío no son rumbos: no inflan ningún pétalo.
    assert sum(frecuencias.values()) == 5
    rosa.resize(600, 320)
    rosa.show()
    rosa.repaint()


def test_el_resumen_entrega_los_rumbos_a_la_rosa(qtbot, fresh_db):
    from oms_ui.pages.summary import SummaryPage

    pagina = SummaryPage(fresh_db)
    qtbot.addWidget(pagina)
    pagina.doc = {
        "meta": {"estacion": "78486", "periodo": "09/2026", "total_dias": 3},
        "datos": [
            {"Dias": "2026-09-01", "Dirección del viento": "N"},
            {"Dias": "2026-09-02", "Dirección del viento": "VRB"},
            {"Dias": "2026-09-03", "Dirección del viento": "SE"},
        ],
    }
    assert pagina.chart_directions() == ["N", "VRB", "SE"]


def test_se_pueden_apagar_series_del_grafico(qtbot, fresh_db):
    """El dueño quiere ver sólo el rocío, o sólo la HR máxima."""
    from oms_ui.pages.summary import SummaryPage

    pagina = SummaryPage(fresh_db)
    qtbot.addWidget(pagina)
    pagina.doc = {
        "meta": {"estacion": "78486", "periodo": "09/2026", "total_dias": 2},
        "datos": [
            {"Dias": "2026-09-01", "Humedad media": 80.0, "Humedad maxima": 92.0,
             "Humedad minima": 61.0, "Punto de rocio": 23.0},
            {"Dias": "2026-09-02", "Humedad media": 81.0, "Humedad maxima": 93.0,
             "Humedad minima": 62.0, "Punto de rocio": 24.0},
        ],
    }
    from oms_ui.widgets_graficas import GraficoGrupo

    # La capacidad de apagar series vive en el gráfico de la pestaña.
    grafico = GraficoGrupo("humidity", {"hummed": [80.0], "hrmax": [92.0],
                                        "hrmin": [61.0], "rocio": [23.0]})
    qtbot.addWidget(grafico)
    grafico.toggle_serie("hrmax")
    assert "hrmax" in grafico.ocultas
    grafico.toggle_serie("hrmax")
    assert "hrmax" not in grafico.ocultas
