"""El Resumen se construye desde la carpeta de observaciones que elige el usuario."""

import json
import sqlite3

import pytest


@pytest.fixture
def conn():
    from oms_core.db.migrations import migrate

    conexion = sqlite3.connect(":memory:")
    conexion.row_factory = sqlite3.Row
    migrate(conexion)
    return conexion


def _doc(estacion: str, fecha: str, **datos) -> dict:
    from oms_core.services.excel_transform import documento_vacio

    doc = documento_vacio(estacion, fecha)
    for hora, valores in datos.items():
        doc["synop"][hora]["datos"].update(valores)
    return doc


def test_resume_solo_los_dias_de_la_carpeta(tmp_path, conn):
    from oms_core.services import summary

    (tmp_path / "a.json").write_text(
        json.dumps(_doc("78486", "2025-10-05", **{"12Z": {"pres_est": "1008.4"}})),
        encoding="utf-8",
    )
    (tmp_path / "b.json").write_text(
        json.dumps(_doc("78486", "2025-10-07", **{"15Z": {"pres_est": "1009.1"}})),
        encoding="utf-8",
    )

    doc = summary.generate_month_from_folder(conn, tmp_path)

    assert doc["meta"]["estacion"] == "78486"
    assert doc["meta"]["periodo"] == "10/2025"
    # El mes sale completo: los días sin archivo existen pero **vacíos**.
    assert doc["meta"]["total_dias"] == 31
    assert doc["meta"]["dias_del_mes"] == 31
    dias = {fila["Dias"]: fila for fila in doc["datos"]}
    assert dias["2025-10-05"]["Media presion en la estación"] == 1008.4
    assert dias["2025-10-07"]["Media presion en la estación"] == 1009.1
    # Un día sin observación no declara nada, ni siquiera lluvia 0.0.
    assert dias["2025-10-06"]["Media presion en la estación"] is None
    assert dias["2025-10-06"]["Lluvia"] is None


def test_una_carpeta_con_dos_meses_se_rechaza(tmp_path, conn):
    from oms_core.services import summary

    for fecha in ("2025-10-05", "2025-11-05"):
        (tmp_path / f"{fecha}.json").write_text(
            json.dumps(_doc("78486", fecha)), encoding="utf-8"
        )

    with pytest.raises(summary.SummaryError) as error:
        summary.leer_carpeta_de_mes(tmp_path)
    assert "mezcla meses" in str(error.value)


def test_una_carpeta_vacia_lo_dice(tmp_path, conn):
    from oms_core.services import summary

    with pytest.raises(summary.SummaryError) as error:
        summary.generate_month_from_folder(conn, tmp_path)
    assert "no hay observaciones" in str(error.value)


def test_el_boton_abre_el_explorador_y_resume_esa_carpeta(
    tmp_path, conn, monkeypatch, qtbot
):
    from PySide6.QtWidgets import QFileDialog

    from oms_ui.pages import summary as pagina

    (tmp_path / "a.json").write_text(
        json.dumps(_doc("78486", "2025-10-05")), encoding="utf-8"
    )
    monkeypatch.setattr(
        QFileDialog, "getExistingDirectory", lambda *a, **k: str(tmp_path)
    )
    vista = pagina.SummaryPage(conn)
    qtbot.addWidget(vista)
    vista.on_generate_manual()

    assert vista.doc["meta"]["periodo"] == "10/2025"
    assert vista.model.rowCount() == 31


def test_las_graficas_leen_las_columnas_del_resumen(tmp_path, conn, qtbot):
    """Sin el mapa serie→columna las gráficas quedaban vacías."""
    from oms_ui.pages import summary as pagina

    (tmp_path / "a.json").write_text(
        json.dumps(_doc(
            "78486", "2025-10-05",
            **{"12Z": {"pres_est": "1008.4", "ts": "27.4", "th": "24.1"}},
        )),
        encoding="utf-8",
    )
    vista = pagina.SummaryPage(conn)
    qtbot.addWidget(vista)
    vista.doc = __import__("oms_core.services.summary", fromlist=["x"]).generate_month_from_folder(conn, tmp_path)

    series = vista.chart_series()
    assert series, "las series no pueden quedar vacías con un documento cargado"
    assert "pest" in series, "la presión de estación tiene que llegar a la gráfica"


def test_graficos_visibles_al_abrir_un_resumen_del_historial(tmp_path, conn, qtbot):
    """En OLD las tres pestañas están siempre; sin Gráficos el resumen no se ve."""
    from oms_core.services import summary as servicio
    from oms_ui.pages import summary as pagina

    (tmp_path / "a.json").write_text(
        json.dumps(_doc("78486", "2025-10-05",
                        **{"12Z": {"pres_est": "1008.4"}})), encoding="utf-8"
    )
    servicio.generate_month_from_folder(conn, tmp_path)

    vista = pagina.SummaryPage(conn)
    qtbot.addWidget(vista)
    # Sin documento abierto no hay ventana de resumen.
    assert vista.doc is None
    assert not vista._doc_windows

    vista.open_history_entry(0)

    assert vista.doc is not None
    # Las gráficas viven en la ventana del resumen, con vistas Datos/Gráficos.
    assert vista._doc_windows, "el resumen se abre en su ventana"
    from PySide6.QtWidgets import QPushButton

    textos = {
        b.text() for b in vista._doc_windows[0].findChildren(QPushButton)
    }
    assert {"Datos", "Gráficos"} <= textos
    assert vista.chart_series(), "y además tienen que tener datos"


def test_eliminar_un_resumen_del_historial_lo_saca_de_la_lista(tmp_path, conn, qtbot, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from oms_core.services import summary as servicio
    from oms_ui.pages import summary as pagina

    (tmp_path / "a.json").write_text(
        json.dumps(_doc("78486", "2025-10-05")), encoding="utf-8"
    )
    servicio.generate_month_from_folder(conn, tmp_path)

    vista = pagina.SummaryPage(conn)
    qtbot.addWidget(vista)
    assert len(vista.history_entries) == 1

    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes
    )
    vista.on_delete(vista.history_entries[0])

    assert vista.history_entries == [], "el resumen eliminado no puede seguir listado"
    assert servicio.list_history(conn) == []


def test_temperaturas_desde_el_grupo_sinoptico(tmp_path, conn):
    """Hay estaciones cuyo Excel sólo guarda el grupo: 1snTxTxTx / 2snTnTnTn."""
    from oms_core.services import summary
    from oms_core.services.excel_transform import documento_vacio

    doc = documento_vacio("MDCY", "2026-10-07")
    doc["synop"]["12Z"]["grupos"]["1snTxTxTx"] = "10318"  # +31.8
    doc["synop"]["12Z"]["grupos"]["2snTnTnTn"] = "20225"  # +22.5
    (tmp_path / "a.json").write_text(json.dumps(doc), encoding="utf-8")

    resumen = summary.generate_month_from_folder(conn, tmp_path)
    fila = next(f for f in resumen["datos"] if f["Dias"] == "2026-10-07")

    assert fila["Mayor temperatura máxima"] == 31.8
    assert fila["Menor temperatura minima"] == 22.5
    assert fila["Media temperatura"] == 27.2


def test_un_grupo_de_temperatura_incompleto_no_inventa(tmp_path, conn):
    from oms_core.services import summary
    from oms_core.services.excel_transform import documento_vacio

    doc = documento_vacio("MDCY", "2026-10-07")
    doc["synop"]["12Z"]["grupos"]["1snTxTxTx"] = "10///"
    (tmp_path / "a.json").write_text(json.dumps(doc), encoding="utf-8")

    fila = next(
        f for f in summary.generate_month_from_folder(conn, tmp_path)["datos"]
        if f["Dias"] == "2026-10-07"
    )
    assert fila["Mayor temperatura máxima"] is None
