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
        decodificar_grupo_p24,
        decodificar_grupo_precipitacion,
        decodificar_grupo_temperatura,
    )

    # Valores reales de MDCY 07/10/2026, hoja 1200Z.
    assert decodificar_grupo_temperatura("10250") == 25.0
    assert decodificar_grupo_temperatura("20236") == 23.6
    # 58/59 es la PRESIÓN de 24 h, no la lluvia: 009 → 0,9 hPa.
    assert decodificar_grupo_p24("58009") == 0.9
    # La lluvia está en 6RRRtr: RRR = 020 décimas → 2,0 mm.
    assert decodificar_grupo_precipitacion("60201") == 2.0
    # Relleno de barra: no hay valor que inventar.
    assert decodificar_grupo_temperatura("10///") is None
    assert decodificar_grupo_precipitacion("6///") is None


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
    grupos["6RRRtr"] = "60201"          # 2,0 mm de lluvia (RRR=020)
    grupos["58/59P24P24P24"] = "58009"  # 0.9 hPa: presión de 24 h, NO lluvia
    (tmp_path / "a.json").write_text(json.dumps(doc), encoding="utf-8")

    fila = next(
        f for f in summary.generate_month_from_folder(conn, tmp_path)["datos"]
        if f["Dias"] == "2026-10-07"
    )

    assert fila["Humedad media"] == 91.9, fila["Humedad media"]
    assert fila["Humedad maxima"] == 92.0
    assert fila["Humedad minima"] == 92.0
    assert fila["Punto de rocio"] == 23.6
    # Tensión de vapor = e(Td) = 29.12 hPa con las primitivas de oms_calc.
    assert fila["Tensión de vapor"] == 29.1, fila["Tensión de vapor"]
    assert fila["Lluvia"] == 2.0


def test_el_sinoptico_conserva_los_grupos_que_la_grilla_no_edita(tmp_path):
    """Guardar una hora no puede borrar Ts, Td ni la lluvia de 24 h."""
    import json
    import sqlite3

    from oms_core.db.migrations import migrate
    from oms_core.services import synoptic
    from oms_core.services.excel_transform import documento_vacio

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    migrate(conn)
    conn.execute(
        "INSERT OR IGNORE INTO stations (id,name,provincia,latitud,longitud,"
        "elevacion,ch) VALUES ('MDCY','Catey','Samana',19.2,-69.4,4.0,0)"
    )
    doc = documento_vacio("MDCY", "2026-10-02")
    doc["synop"]["12Z"]["grupos"].update({
        "1snTTT": "10244",
        "2snTdTdTd": "20230",
        "6RRRtr": "60201",
    })
    conn.execute(
        "INSERT INTO summary_logs (station_id, year, month, day, kind, data)"
        " VALUES ('MDCY', 2026, 10, 2, 'diario', ?)",
        (json.dumps(doc),),
    )

    # Lo que la grilla sí edita: presión e identificación. Nada más.
    synoptic.save_hour(
        conn, station="MDCY", fecha="2026-10-02", hora="12Z",
        data={"pres_est": "1012.2", "meteo_4_irixhvv": "32466"},
    )

    guardado = json.loads(
        conn.execute("SELECT data FROM summary_logs").fetchone()["data"]
    )
    grupos = guardado["synop"]["12Z"]["grupos"]
    assert grupos["1snTTT"] == "10244"
    assert grupos["2snTdTdTd"] == "20230"
    assert grupos["6RRRtr"] == "60201"
    assert guardado["synop"]["12Z"]["datos"]["pres_est"] == "1012.2"


def test_las_columnas_del_3074_se_resuelven_por_rotulo():
    """La dirección no puede leerse como velocidad (la tabla fija fallaba)."""
    from oms_core.services.excel_transform import _columna_por_rotulo

    hoja = [
        [],
        ["", "", "", "", "", "", "", "TEMPERATU", "", "HUMEDAD", "", "", "VIENTO"],
        ["", "", "Estación", "NMM", "Altímetro", "", "", "TERMOMETR", "", "PTO R",
         "T VAP", "HR", "DIR.", "VEL."],
        ["", "", "", "", "", "", "", "SECO", "HUMEDO"],
    ]
    assert _columna_por_rotulo(hoja, ("DIR.", "DIR")) == "M"
    assert _columna_por_rotulo(hoja, ("VEL.", "VEL")) == "N"
    assert _columna_por_rotulo(hoja, ("Altímetro",)) == "E"
    assert _columna_por_rotulo(hoja, ("SECO",)) == "H"
    assert _columna_por_rotulo(hoja, ("Inexistente",)) is None


def test_solo_codigos_de_estacion_reales():
    """AAXX, CATEY o 78458 no son estaciones: creaban carpetas fantasma."""
    from oms_core.services.excel_transform import _es_codigo_de_estacion as ok

    validos = {"MDCY", "78486"}
    assert ok("MDCY", validos)
    assert ok("78486", validos)
    for falso in ("AAXX", "CATEY", "MDBH", "78458", "1234", ""):
        assert not ok(falso, validos), f"{falso!r} no es una estación"
    # Sin tabla, se conserva la regla por forma.
    assert ok("78458", None)


def test_la_lluvia_del_dia_es_la_ventana_de_15z_a_12z_del_siguiente():
    """Criterio del dueño: acumulado de 15Z del día D a 12Z del día D+1."""
    from oms_core.services.excel_transform import documento_vacio
    from oms_core.services.summary import lluvia_de_ventana

    dia18 = documento_vacio("78486", "2025-08-18")
    for hora, valor in (("15Z", "2.4"), ("18Z", "2.3"), ("12Z", "9.9")):
        dia18["synop"][hora]["datos"]["LL"] = valor
    dia19 = documento_vacio("78486", "2025-08-19")
    for hora, valor in (("06Z", "1.0"), ("09Z", "0.5")):
        dia19["synop"][hora]["datos"]["LL"] = valor

    documentos = {18: dia18, 19: dia19}

    # Ventana que arranca el 18: 15Z+18Z del 18 y 06Z+09Z del 19.
    assert lluvia_de_ventana(documentos, 18) == 6.2
    # El 12Z del día 18 cierra la ventana que arrancó el 17 (que no existe).
    assert lluvia_de_ventana(documentos, 17) == 9.9
    # Sin documentos no inventa.
    assert lluvia_de_ventana({}, 18) is None
