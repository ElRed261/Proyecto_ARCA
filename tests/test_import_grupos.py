"""La importación no puede perder grupos del AAXX."""

from oms_core.services.excel_transform import (
    GRUPOS_BASE,
    SYNOP_LABELS,

)


def test_la_temperatura_seca_no_se_confunde_con_la_maxima():
    """`1sn T T T` (seca) y `1sn Tx Tx Tx` (máxima) son grupos distintos."""
    assert SYNOP_LABELS["1snttt"] == "1snTTT"
    assert SYNOP_LABELS["1sntxtxtx"] == "1snTxTxTx"


def test_el_rocio_no_se_confunde_con_la_minima():
    """`2sn Td Td Td` (rocío) y `2sn Tn Tn Tn` (mínima) son grupos distintos."""
    assert SYNOP_LABELS["2sntdtdtd"] == "2snTdTdTd"
    assert SYNOP_LABELS["2sntntntn"] == "2snTnTnTn"


def test_el_grupo_de_lluvia_de_24_horas_se_guarda():
    assert SYNOP_LABELS["5859p24p24p24"] == "58/59P24P24P24"


def test_el_documento_tiene_slot_para_los_tres_grupos():
    from oms_core.services.excel_transform import documento_vacio

    grupos = documento_vacio("MDCY", "2026-10-07")["synop"]["12Z"]["grupos"]
    for clave in ("1snTTT", "2snTdTdTd", "58/59P24P24P24"):
        assert clave in grupos, f"falta el slot {clave}"


def test_los_decodificadores_dan_el_valor_del_grupo():
    from oms_core.services.summary import (
        decodificar_grupo_lluvia,
        decodificar_grupo_temperatura,
    )

    # Valores reales de MDCY 07/10/2026, hoja 1200Z.
    assert decodificar_grupo_temperatura("10250") == 25.0
    assert decodificar_grupo_temperatura("20236") == 23.6
    assert decodificar_grupo_lluvia("59020") == 2.0
    # Relleno de barra: no hay valor que inventar.
    assert decodificar_grupo_temperatura("10///") is None
    assert decodificar_grupo_lluvia("59///") is None


def test_el_resumen_deriva_humedad_y_lluvia_de_los_grupos(tmp_path, qtbot):
    """Ts + Td del AAXX alcanzan para HR y rocío; 58/59 da la lluvia del día."""
    import json
    import sqlite3

    from oms_core.db.migrations import migrate
    from oms_core.services import summary
    from oms_core.services.excel_transform import documento_vacio

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    migrate(conn)

    doc = documento_vacio("MDCY", "2026-10-07")
    grupos = doc["synop"]["12Z"]["grupos"]
    grupos["1snTTT"] = "10250"          # Ts = 25.0
    grupos["2snTdTdTd"] = "20236"       # Td = 23.6
    grupos["58/59P24P24P24"] = "59020"  # 2.0 mm en 24 h
    (tmp_path / "a.json").write_text(json.dumps(doc), encoding="utf-8")

    fila = summary.generate_month_from_folder(conn, tmp_path)["datos"][0]

    assert fila["Humedad media"] == 91.9, fila["Humedad media"]
    assert fila["Humedad maxima"] == 92.0
    assert fila["Humedad minima"] == 92.0
    assert fila["Punto de rocio"] == 23.6
    # Tensión de vapor = e(Td) = 29.12 hPa con las primitivas de oms_calc.
    assert fila["Tensión de vapor"] == 29.1, fila["Tensión de vapor"]
    assert fila["Lluvia"] == 2.0
