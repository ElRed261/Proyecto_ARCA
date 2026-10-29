"""Mockups de la ventana de Estaciones del módulo de Auditoría.

Cuatro opciones de presentación para la misma ventana, con la paleta de la
línea gráfica (ningún tono inventado) y datos verosímiles de las 12 estaciones.

    QT_QPA_PLATFORM=offscreen .venv-gil/bin/python tools/mockup_estaciones.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import QSize, Qt  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from oms_ui.theme import PALETTES, load_fonts  # noqa: E402
from tools.mockup_opciones_auditoria import (  # noqa: E402
    _t,
    pastilla,
    punto,
    primario,
    tarjeta,
)

ANCHO, ALTO = 1366, 768
SALIDA = Path("Migración/evidencias/DISENO_NUEVO/audit-opciones")


def tarjeta(p: dict) -> QFrame:
    t = QFrame()
    t.setObjectName("tarjeta")
    t.setStyleSheet(
        f"QFrame#tarjeta {{ background: {p['superficie']};"
        f" border: 1px solid {p['borde']}; border-radius: 12px; }}"
    )
    return t


def pastilla(p: dict, texto: str, *, fondo="panel_alt", tinta="suave", px=12, peso=700) -> QFrame:
    b = QFrame()
    b.setObjectName("pastilla")
    b.setStyleSheet(
        f"QFrame#pastilla {{ background: {p[fondo]};"
        f" border: 1px solid {p['borde_input']}; border-radius: 8px; }}"
    )
    h = QHBoxLayout(b)
    h.setContentsMargins(12, 7, 12, 7)
    h.addWidget(_t(p, texto, px=px, peso=peso, color=tinta))
    return b


ESTACIONES = (
    ("78485", "Las Américas", 12, 4, "07/12"),
    ("78486", "Central", 7, 2, "05/12"),
    ("78482", "Barahona", 0, 6, "01/12"),
    ("78481", "Cabrera", 3, 1, "02/12"),
    ("MDCY", "El Catey", 5, 0, "03/12"),
    ("78484", "Higüero", 9, 3, "04/12"),
    ("78483", "Santiago", 2, 0, "06/12"),
    ("78487", "Puerto Plata", 11, 5, "04/12"),
    ("78488", "La Romana", 2, 1, "02/12"),
    ("78489", "Punta Cana", 6, 2, "05/12"),
    ("78490", "San Isidro", 8, 3, "06/12"),
    ("78491", "Monte Cristi", 4, 1, "01/12"),
)


def entrada(p: dict, titulo: str, subtitulo: str) -> tuple[QWidget, QVBoxLayout]:
    raiz = QWidget()
    v = QVBoxLayout(raiz)
    v.setContentsMargins(24, 16, 24, 12)
    v.setSpacing(12)
    v.addWidget(_t(p, titulo, px=26, peso=800, color="texto_alt"))
    v.addWidget(_t(p, subtitulo, px=12, color="suave_alt"))
    return raiz, v


def monograma(p: dict, nombre: str, *, tinta="acento", fondo="acento_suave") -> QLabel:
    init = "".join(p.split()[0] if "américas" not in p.lower() else "LA"
                   for p in nombre.split()[:1])[:2].upper()
    chapa = QLabel(init)
    chapa.setFixedSize(38, 38)
    chapa.setAlignment(Qt.AlignmentFlag.AlignCenter)
    chapa.setStyleSheet(
        f"background: {p[fondo]}; color: {p[tinta]}; border-radius: 19px;"
        "font-weight: 800; font-size: 13px;"
    )
    return chapa


# ------------------------------------------------------------------ opción A

def opcionA_tarjetas_actuales(p: dict) -> QWidget:
    """Las tarjetas del mockup actual: etiqueta + nombre + enlace."""
    raiz, v = entrada(p, "Módulo de Auditoría",
                      "Control de Calidad, Marcado de Errores y Superposición de Correcciones")
    fila_t = QHBoxLayout()
    fila_t.addStretch(1)
    fila_t.addWidget(primario(p, "Reporte General de Errores"))
    v.addLayout(fila_t)

    card_wrap = tarjeta(p)
    col = QVBoxLayout(card_wrap)
    col.setContentsMargins(16, 14, 16, 16)
    col.setSpacing(16)
    col.addWidget(_t(p, "Seleccione una Estación Meteorológica", px=15, peso=800,
                     color="texto_alt"))

    grid = QGridLayout()
    grid.setHorizontalSpacing(14)
    grid.setVerticalSpacing(14)
    for i, (codigo, nombre, _err, _corr, _ult) in enumerate(ESTACIONES):
        card = QFrame()
        card.setObjectName("tarjeta")
        card.setStyleSheet(
            f"QFrame#tarjeta {{ background: {p['superficie']};"
            f" border: 1px solid {p['borde']}; border-radius: 10px; }}"
        )
        c = QVBoxLayout(card)
        c.setContentsMargins(14, 12, 14, 12)
        c.setSpacing(3)
        c.addWidget(_t(p, "ESTACIÓN", px=10, peso=800, color="suave_alt"))
        c.addWidget(_t(p, nombre, px=14, peso=700, color="texto"))
        pie = QHBoxLayout()
        pie.addWidget(_t(p, "Explorar años", px=12, peso=700, color="acento"))
        pie.addStretch(1)
        pie.addWidget(_t(p, "›", px=14, peso=700, color="acento"))
        c.addLayout(pie)
        grid.addWidget(card, i // 4, i % 4)
    col.addLayout(grid)
    col.addStretch(1)
    pie = QHBoxLayout()
    pie.addWidget(_t(p, "12 estaciones disponibles · el panel se llena desde summary_logs y el árbol",
                     px=11, color="tenue"))
    pie.addStretch(1)
    col.addLayout(pie)
    v.addWidget(card_wrap, 1)
    return raiz


# ------------------------------------------------------------------ opción B

def opcionB_tarjetas_estado(p: dict) -> QWidget:
    """Las mismas tarjetas, con el estado de trabajo dentro de cada una."""
    raiz, v = entrada(p, "Módulo de Auditoría",
                      "12 estaciones · 58 marcas pendientes · 28 correcciones por aprobar")
    fila_t = QHBoxLayout()
    fila_t.addStretch(1)
    fila_t.addWidget(primario(p, "Reporte General de Errores"))
    v.addLayout(fila_t)

    wrap = tarjeta(p)
    col = QVBoxLayout(wrap)
    col.setContentsMargins(16, 14, 16, 16)
    col.setSpacing(16)
    col.addWidget(_t(p, "Seleccione una Estación Meteorológica", px=15, peso=800,
                     color="texto_alt"))
    grid = QGridLayout()
    grid.setHorizontalSpacing(14)
    grid.setVerticalSpacing(14)
    for i, (codigo, nombre, err, corr, ult) in enumerate(ESTACIONES):
        card = QFrame()
        card.setStyleSheet(
            f"QFrame#tarjeta {{ background: {p['superficie']}; border: 1px solid"
            f" {'#a3b9cf' if (nombre == 'Las Américas') else p['borde']};"
            "border-radius: 10px; }"
        )
        c = QVBoxLayout(card)
        c.setContentsMargins(14, 12, 14, 12)
        c.setSpacing(6)
        fila_n = QHBoxLayout()
        fila_n.addWidget(monograma(p, nombre))
        textos = QVBoxLayout()
        textos.setSpacing(0)
        textos.addWidget(_t(p, "ESTACIÓN", px=9, peso=800, color="suave_alt"))
        textos.addWidget(_t(p, f"{nombre} · {codigo}" if codigo.startswith("78")
                            else f"{nombre} ({codigo})",
                            px=13, peso=800, color="texto_alt"))
        fila_n.addLayout(textos, 1)
        c.addLayout(fila_n)
        pills = QHBoxLayout()
        pills.setSpacing(4)
        pills.addWidget(pastilla(p, f"{err} err", fondo="error_suave",
                                 tinta="error_texto", px=9, peso=800))
        pills.addWidget(pastilla(p, f"{corr} corr", fondo="ok_fondo",
                                 tinta="ok_texto", px=9, peso=800))
        pills.addStretch(1)
        pills.addWidget(_t(p, f"último {ult}", px=10, color="tenue"))
        c.addLayout(pills)
        pie = QHBoxLayout()
        pie.addWidget(_t(p, "Explorar meses", px=12, peso=700, color="acento"))
        pie.addStretch(1)
        pie.addWidget(_t(p, "›", px=14, peso=700, color="acento"))
        c.addLayout(pie)
        grid.addWidget(card, i // 4, i % 4)
    col.addLayout(grid)
    col.addStretch(1)
    ped = QHBoxLayout()
    ped.addWidget(_t(p, "Pendientes primero: la estación con más marcas queda arriba",
                     px=11, color="tenue"))
    ped.addStretch(1)
    col.addLayout(ped)
    v.addWidget(wrap, 1)
    return raiz


# ------------------------------------------------------------------ opción C

def opcionC_tabla_densa(p: dict) -> QWidget:
    """Tabla densa: una fila por estación, otendo de un vistazo."""
    raiz, v = entrada(p, "Módulo de Auditoría",
                      "12 estaciones · ordenada por pendientes · filtro arriba a la derecha")
    fila_t = QHBoxLayout()
    busqueda = QLineEdit()
    busqueda.setPlaceholderText("Buscar estación…")
    busqueda.setStyleSheet(
        f"background: {p['superficie']}; border: 1px solid {p['borde_input']};"
        f"border-radius: 8px; padding: 8px 12px; color: {p['texto']};"
    )
    busqueda.setFixedWidth(280)
    fila_t.addStretch(1)
    fila_t.addWidget(busqueda)
    fila_t.addWidget(primario(p, "Reporte General de Errores"))
    v.addLayout(fila_t)

    card = tarjeta(p)
    col = QVBoxLayout(card)
    col.setContentsMargins(8, 6, 8, 10)
    col.setSpacing(0)
    cab = QHBoxLayout()
    cab.setContentsMargins(10, 8, 10, 8)
    cab.setSpacing(10)
    for texto, ancho in (("ESTACIÓN", 300), ("CÓDIGO", 110), ("PENDIENTES", 110),
                         ("CORREGIDOS", 110), ("ÚLTIMO TRABAJO", 140), ("", 0)):
        lab = _t(p, texto, px=11, peso=800, color="suave_alt")
        if ancho:
            lab.setFixedWidth(ancho)
        cab.addWidget(lab)
        if texto == "":
            cab.addStretch(1)
    col.addLayout(cab)
    for i, (codigo, nombre, err, corr, ult) in enumerate(ESTACIONES):
        fila = QWidget()
        if i % 2 == 0:
            fila.setStyleSheet(f"background: {p['panel_alt']}; border-radius: 8px;")
        h = QHBoxLayout(fila)
        h.setContentsMargins(10, 7, 10, 7)
        h.setSpacing(10)
        h.addWidget(monograma(p, nombre))
        nom = _t(p, nombre, px=13, peso=700, color="texto_alt")
        nom.setFixedWidth(254)
        h.addWidget(nom, 0)
        cod = _t(p, codigo, px=12, color="suave")
        cod.setFixedWidth(100)
        h.addWidget(cod, 0)
        p1 = pastilla(p, f"{err}", fondo="error_suave", tinta="error_texto", px=10, peso=800)
        p1.setFixedWidth(92)
        h.addWidget(p1, 0)
        p2 = pastilla(p, f"{corr}", fondo="ok_fondo", tinta="ok_texto", px=10, peso=800)
        p2.setFixedWidth(92)
        h.addWidget(p2, 0)
        ult_lab = _t(p, f"07 días · {ult}", px=11, color="suave")
        h.addWidget(ult_lab, 1)
        h.addWidget(_t(p, "›", px=14, peso=700, color="acento"))
        col.addWidget(fila)
    pie = QHBoxLayout()
    pie.addWidget(_t(p, "58 marcas pendientes · 28 correcciones por aprobar en el sistema",
                     px=11, color="tenue"))
    pie.addStretch(1)
    col.addLayout(pie)
    v.addWidget(card, 1)
    return raiz


# ------------------------------------------------------------------ opción D

def opcionD_explorador(p: dict) -> QWidget:
    """Explorador: lista a la izquierda, panel de la estación a la derecha."""
    raiz, v = entrada(p, "Módulo de Auditoría",
                      "La barra lista las estaciones; el panel derecho resume la elegida")
    cuerpo = QHBoxLayout()
    cuerpo.setSpacing(14)

    lista = tarjeta(p)
    lv = QVBoxLayout(lista)
    lv.setContentsMargins(8, 8, 8, 8)
    lv.setSpacing(2)
    lv.addWidget(_t(p, "ESTACIONES · 12", px=10, peso=800, color="suave_alt"))
    for i, (codigo, nombre, err, corr, _ult) in enumerate(ESTACIONES):
        activa = nombre == "Las Américas"
        fila = QWidget()
        if activa:
            fila.setStyleSheet(
                f"background: {p['acento_suave']};"
                "border-left: 3px solid #034885; border-radius: 6px;"
            )
        h = QHBoxLayout(fila)
        h.setContentsMargins(6, 5, 6, 5)
        h.setSpacing(8)
        h.addWidget(monograma(p, nombre, tinta="acento_texto" if activa else "acento",
                              fondo="superficie" if activa else "panel_alt"))
        tn = QVBoxLayout()
        tn.setSpacing(0)
        tn.addWidget(_t(p, nombre, px=12, peso=800 if activa else 700,
                        color="texto" if activa else "texto_alt"))
        tn.addWidget(_t(p, codigo, px=10, color="tenue"))
        h.addLayout(tn, 1)
        if activa:
            h.addWidget(_t(p, "›", px=13, peso=800, color="acento_texto"))
        lv.addWidget(fila)
    cuerpo.addWidget(lista, 0)

    panel = tarjeta(p)
    pv = QVBoxLayout(panel)
    pv.setContentsMargins(20, 16, 20, 16)
    pv.setSpacing(10)
    pv.addWidget(monograma(p, "Las Américas"))
    pv.addWidget(_t(p, "Las Américas · 78485", px=17, peso=800, color="texto_alt"), 1)
    resumen = QHBoxLayout()
    resumen.setSpacing(12)
    for titulo, valor, fondo, tinta in (("PENDIENTES", "12", "error_suave", "error_texto"),
                                        ("POR APROBAR", "4", "ok_fondo", "ok_texto"),
                                        ("DÍAS CON DATOS", "30", "panel", "suave"),
                                        ("ÚLTIMO DÍA", "07/12", "acento_suave", "acento_texto")):
        caja = QFrame()
        caja.setStyleSheet(
            f"background: {p[fondo]}; border-radius: 10px;"
        )
        cajav = QVBoxLayout(caja)
        cajav.setContentsMargins(12, 10, 12, 10)
        cajav.setSpacing(1)
        cajav.addWidget(_t(p, titulo, px=9, peso=800, color=tinta))
        cajav.addWidget(_t(p, valor, px=22, peso=800, color=tinta))
        resumen.addWidget(caja, 1)
    pv.addLayout(resumen)
    pv.addWidget(_t(p, "Mes en curso · diciembre 2025", px=11, peso=800, color="suave_alt"))

    rejilla = QGridLayout()
    rejilla.setHorizontalSpacing(6)
    rejilla.setVerticalSpacing(6)
    rejilla.setAlignment(Qt.AlignmentFlag.AlignTop)
    orden = ((2, "error_texto"), (5, "error_texto"), (9, "ok_texto"),
             (12, "ok_texto"), (16, "limpio"), (19, "limpio"),
             (23, "limpio"), (26, "limpio"), (30, "limpio"))
    for i, (dia, est) in enumerate(orden):
        cw = QFrame()
        cw.setFixedSize(66, 52)
        cw.setObjectName("diaCell")
        borde_dia = f"border: 1px solid {p['error_texto']};" if est == "error_texto" else ""
        cw.setStyleSheet(
            f"QFrame#diaCell {{ background:"
            f" {'#f8f9fb' if i % 2 == 0 else p['superficie']}; {borde_dia}"
            "border-radius: 8px; }"
        )
        cvv = QVBoxLayout(cw)
        cvv.setContentsMargins(0, 6, 0, 3)
        cvv.addWidget(_t(p, str(dia), px=11, peso=800, color=est,
                         extra="text-align: center;"))
        cvv.addWidget(_t(p, "3" if est == "error_texto" else ("1" if est == "ok_texto" else "—"),
                         px=9, color=est if est != "limpio" else "tenue",
                         extra="text-align: center;"))
        rejilla.addWidget(cw, i // 5, i % 5)
    pv.addLayout(rejilla)
    acc = QHBoxLayout()
    acc.addStretch(1)
    acc.addWidget(primario(p, "Continuar auditoría →"))
    pv.addLayout(acc)
    cuerpo.addWidget(panel, 1)
    v.addLayout(cuerpo, 1)
    return raiz




def opcionE_lista_calendario(p: dict) -> QWidget:
    """C + D: lista a la izquierda, panel con conteos y calendario cuadrado."""
    raiz, v = entrada(p, "Módulo de Auditoría",
                      "La lista tuya queda a la izquierda; el panel resume y muestra el mes")
    cuerpo = QHBoxLayout()
    cuerpo.setSpacing(14)

    # ---- lista (C) ------------------------------------------------------
    lista_card = tarjeta(p)
    lv = QVBoxLayout(lista_card)
    lv.setContentsMargins(8, 8, 8, 8)
    lv.setSpacing(2)
    lv.addWidget(_t(p, "ESTACIONES · 12", px=10, peso=800, color="suave_alt"))
    for codigo, nombre, _err, _corr, _ult in ESTACIONES:
        activa = nombre == "Las Américas"
        fila = QWidget()
        if activa:
            fila.setObjectName("filaActiva")
            fila.setStyleSheet(
                "QWidget#filaActiva {"
                f" background: {p['acento_suave']}; border-radius: 8px;"
                " border: 1px solid #a3b9cf; }"
            )
        h = QHBoxLayout(fila)
        h.setContentsMargins(8, 5, 8, 5)
        h.setSpacing(8)
        h.addWidget(monograma(p, nombre))
        tn = QVBoxLayout()
        tn.setSpacing(0)
        tn.addWidget(_t(p, nombre, px=12, peso=800 if activa else 700,
                        color="texto" if activa else "texto_alt"))
        tn.addWidget(_t(p, codigo, px=10, color="tenue"))
        h.addLayout(tn, 1)
        if activa:
            h.addWidget(_t(p, "›", px=13, peso=800, color="acento_texto"))
        lv.addWidget(fila)
    cuerpo.addWidget(lista_card, 0)

    # ---- panel derecho ---------------------------------------------------
    panel = tarjeta(p)
    pv = QVBoxLayout(panel)
    pv.setContentsMargins(20, 16, 20, 16)
    pv.setSpacing(10)

    fila_h = QHBoxLayout()
    fila_h.addWidget(monograma(p, "Las Américas"))
    fila_h.addSpacing(8)
    fila_h.addWidget(_t(p, "Las Américas · 78485", px=17, peso=800, color="texto_alt"), 1)
    fila_h.addWidget(primario(p, "Continuar auditoría →"), 0,
                     Qt.AlignmentFlag.AlignVCenter)
    pv.addLayout(fila_h)

    resumen = QHBoxLayout()
    resumen.setSpacing(10)
    for titulo, valor, fondo, tinta in (("PENDIENTES", "12", "error_suave", "error_texto"),
                                        ("POR APROBAR", "4", "ok_fondo", "ok_texto"),
                                        ("DÍAS CON DATOS", "30", "panel", "suave"),
                                        ("ÚLTIMO DÍA", "07/12", "acento_suave", "acento_texto")):
        caja = QFrame()
        caja.setObjectName("cuenta")
        caja.setStyleSheet(
            f"QFrame#cuenta {{ background: {p[fondo]}; border-radius: 10px; }}"
        )
        cajav = QVBoxLayout(caja)
        cajav.setContentsMargins(12, 8, 12, 8)
        cajav.setSpacing(0)
        cajav.addWidget(_t(p, titulo, px=9, peso=800, color=tinta))
        cajav.addWidget(_t(p, valor, px=20, peso=800, color=tinta))
        resumen.addWidget(caja, 1)
    pv.addLayout(resumen)

    # ---- calendario cuadrado -------------------------------------------
    fila_mes = QHBoxLayout()
    chev = pastilla(p, "‹", px=13, peso=800)
    chev.setFixedWidth(34)
    fila_mes.addWidget(chev)
    fila_mes.addWidget(_t(p, "Diciembre 2025", px=14, peso=800, color="texto_alt"))
    fila_mes.addSpacing(6)
    chev2 = pastilla(p, "›", px=13, peso=800)
    chev2.setFixedWidth(34)
    fila_mes.addWidget(chev2)
    fila_mes.addStretch(1)
    for color, texto in (("ok", "con observación"), ("error", "con pendientes"),
                         ("borde_input", "sin datos")):
        fila_mes.addWidget(punto(p, color))
        fila_mes.addWidget(_t(p, texto, px=10, color="suave"))
        fila_mes.addSpacing(8)
    pv.addLayout(fila_mes)

    cal = tarjeta(p)
    calv = QGridLayout(cal)
    calv.setContentsMargins(12, 10, 12, 12)
    calv.setHorizontalSpacing(6)
    calv.setVerticalSpacing(6)
    dias_h = ("LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB", "DOM")
    for j, d in enumerate(dias_h):
        c = _t(p, d, px=10, peso=800, color="suave_alt")
        c.setAlignment(Qt.AlignmentFlag.AlignCenter)
        calv.addWidget(c, 0, j)
    # diciembre 2025 arranca en lunes; 31 días; días 2/5/7 con pendientes
    con_pendientes = {2, 5, 7}
    sin_datos = {4, 11, 18, 25}
    for semana in range(5):
        for j in range(7):
            dia = semana * 7 + j + 1
            cel = QFrame()
            cel.setObjectName("diaCell")
            if dia > 31:
                cel.setStyleSheet("QFrame#diaCell { background: transparent; }")
                calv.addWidget(cel, semana + 1, j)
                continue
            if dia in con_pendientes:
                fondo, tinta, extra = "error_suave", "error_texto", "2"
                borde = p["error_texto"]
            elif dia in sin_datos:
                fondo, tinta, extra = "panel_alt", "tenue", "—"
                borde = p["borde"]
            else:
                fondo, tinta, extra = "ok_fondo", "ok_texto", "1"
                borde = p["borde"]
            cel.setStyleSheet(
                f"QFrame#diaCell {{ background: {p[fondo]};"
                f" border: 1px solid {borde}; border-radius: 10px; }}"
            )
            celv = QVBoxLayout(cel)
            celv.setContentsMargins(6, 4, 6, 4)
            celv.setSpacing(0)
            celv.addWidget(_t(p, str(dia), px=11, peso=800,
                              color=tinta if (dia in con_pendientes or dia in sin_datos)
                              else "texto"))
            celv.addStretch(1)
            celv.addWidget(_t(p, extra, px=10, peso=800,
                              color=tinta if extra != "—" else "tenue"))
            calv.addWidget(cel, semana + 1, j)
    pv.addWidget(cal, 1)
    cuerpo.addWidget(panel, 1)
    v.addLayout(cuerpo, 1)
    return raiz


OPCIONES = (
    ("opE-lista-calendario", opcionE_lista_calendario),
    ("opA-tarjetas-actuales", opcionA_tarjetas_actuales),
    ("opB-tarjetas-estado", opcionB_tarjetas_estado),
    ("opC-tabla-densa", opcionC_tabla_densa),
    ("opD-explorador", opcionD_explorador),
)


def main() -> int:
    SALIDA.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication(sys.argv)
    familia = load_fonts()
    if familia:
        f = app.font()
        f.setFamily(familia)
        app.setFont(f)
    for nombre, constructor in OPCIONES:
        for tema, paleta in PALETTES.items():
            w = constructor(paleta)
            w.resize(QSize(ANCHO, ALTO))
            w.show()
            app.processEvents()
            destino = SALIDA / f"estaciones-{nombre}-{tema}.png"
            w.grab().save(str(destino))
            print(f"  {destino}  ({destino.stat().st_size // 1024} KB)")
            w.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
