"""La app pasa al conversor la lista de códigos válidos y abre en synop."""

import sqlite3

import pytest


@pytest.fixture
def conn():
    from oms_core.db.migrations import migrate

    conexion = sqlite3.connect(":memory:")
    conexion.row_factory = sqlite3.Row
    migrate(conexion)
    conexion.execute(
        "INSERT OR IGNORE INTO stations (id,name,provincia,latitud,longitud,"
        "elevacion,ch) VALUES ('MDCY','Catey','Samana',19.2,-69.4,4.0,0)"
    )
    return conexion


def test_la_conversion_de_la_ui_valida_contra_la_base(monkeypatch, tmp_path, conn):
    """Sin la lista, AAXX o CATEY se guardaban como estaciones inexistentes."""
    from oms_ui.pages import transformar

    capturado = {}

    def falsa(carpeta, destino, **kwargs):
        capturado.update(kwargs)
        return {"filas": [], "resumen": {}}

    monkeypatch.setattr(transformar.excel_transform, "convertir_carpeta", falsa)
    hilo = transformar._Conversion(
        str(tmp_path), tmp_path, True,
        lambda _c: "MDCY",
        codigos_validos={"MDCY", "78486"},
    )
    hilo.run()

    assert capturado["codigos_validos"] == {"MDCY", "78486"}


def test_los_codigos_salen_de_la_tabla_de_estaciones(conn, qtbot, monkeypatch):
    from oms_ui.pages import transformar

    monkeypatch.setattr(transformar, "destino_synop", lambda _c: "/tmp/destino")
    pagina = transformar.TransformarPage(conn)
    qtbot.addWidget(pagina)
    # La migración siembra las estaciones del proyecto: la lista es la tabla.
    codigos = pagina._codigos_de_la_base()
    assert "MDCY" in codigos and "78486" in codigos
    assert "AAXX" not in codigos and "CATEY" not in codigos
