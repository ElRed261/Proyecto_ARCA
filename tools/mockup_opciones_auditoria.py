"""Mockups de las cinco opciones de redefinición de Auditoría.

Uno por opción del análisis `docs/ANALISIS_AUDITORIA.md`, más el storyboard de
la 5 (que es una síntesis de recorridos). Los colores salen de `PALETTES` de la
línea gráfica: ningún tono se inventa. No toca la aplicación.

    QT_QPA_PLATFORM=offscreen .venv-gil/bin/python tools/mockup_opciones_auditoria.py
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
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from oms_ui.theme import PALETTES, load_fonts  # noqa: E402

ANCHO, ALTO = 1366, 768
SALIDA = Path("Migración/evidencias/DISENO_NUEVO/audit-opciones")

HORAS = ("06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z")


def ui(px: int = 13, peso: int = 400) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(QFont.Weight(peso))
    return f


def _t(p: dict, txt: str, *, px=13, peso=400, color="texto", extra="") -> QLabel:
    lab = QLabel(txt)
    lab.setFont(ui(px, peso))
    lab.setStyleSheet(f"color: {p.get(color, p['texto'])}; background: transparent; {extra}")
    return lab


def tarjeta(p: dict) -> QFrame:
    t = QFrame()
    t.setStyleSheet(
        f"background: {p['superficie']}; border: 1px solid {p['borde']};"
        "border-radius: 12px;"
    )
    return t


def primario(p: dict, texto: str) -> QFrame:
    b = QFrame()
    b.setStyleSheet(
        f"background: {p['acento']}; color: {p['sobre_acento']}; border-radius: 8px;"
    )
    h = QHBoxLayout(b)
    h.setContentsMargins(16, 9, 16, 9)
    t = _t(p, texto, px=13, peso=800, color="sobre_acento")
    h.addWidget(t)
    return b


def pastilla(p: dict, texto: str, *, fondo="panel_alt", tinta="suave", px=12, peso=700) -> QFrame:
    b = QFrame()
    b.setStyleSheet(
        f"background: {p[fondo]}; border: 1px solid {p['borde_input']};"
        "border-radius: 8px;"
    )
    h = QHBoxLayout(b)
    h.setContentsMargins(12, 7, 12, 7)
    h.addWidget(_t(p, texto, px=px, peso=peso, color=tinta))
    return b


def punto(p: dict, color: str, d=7) -> QLabel:
    lab = QLabel()
    lab.setFixedSize(d, d)
    lab.setStyleSheet(f"background: {p[color]}; border-radius: {d // 2}px;")
    return lab


def encabezado_modulo(p: dict, titulo: str) -> tuple[QWidget, QVBoxLayout]:
    """Barra del módulo: título + subtítulo a la izquierda, acción a la derecha."""
    fila = QHBoxLayout()
    col = QVBoxLayout()
    col.setSpacing(0)
    col.addWidget(_t(p, titulo, px=24, peso=800, color="texto_alt"))
    col.addWidget(
        _t(p, "Control de Calidad, Marcado de Errores y Superposición de Correcciones",
           px=12, color="suave_alt")
    )
    fila.addLayout(col, 1)
    accion = primario(p, "Reporte General de Errores")
    fila.addWidget(accion, 0, Qt.AlignmentFlag.AlignVCenter)

    raiz = QWidget()
    v = QVBoxLayout(raiz)
    v.setContentsMargins(24, 16, 24, 12)
    v.setSpacing(10)
    v.addLayout(fila)
    return raiz, v


# ------------------------------------------------------------------ opción 1

def opcion1_cola(p: dict) -> QWidget:
    """Cola plana de pendientes: estación·día·hora·campo·tipo."""
    raiz, v = encabezado_modulo(p, "Auditoría · Cola de pendientes")

    # filtros
    fila_f = QHBoxLayout()
    fila_f.setSpacing(8)
    for texto in ("TODAS LAS ESTACIONES", "TODO EL PERÍODO", "TODOS LOS TIPOS",
                  "PENDIENTES SOLO (17)"):
        activo = texto.startswith("PENDIENTES")
        fila_f.addWidget(pastilla(
            p, texto,
            fondo="acento_suave" if activo else "panel_alt",
            tinta="acento_texto" if activo else "suave",
        ))
    fila_f.addStretch(1)
    v.addLayout(fila_f)

    card = tarjeta(p)
    col = QVBoxLayout(card)
    col.setContentsMargins(14, 8, 14, 10)
    col.setSpacing(0)

    cab = QHBoxLayout()
    cab.setSpacing(10)
    for nombre, ancho in (("ESTACIÓN", 170), ("DÍA", 120), ("HORA", 80),
                          ("CAMPO", 260), ("TIPO", 170), ("OBS.", 140), ("", 0)):
        c = _t(p, nombre, px=11, peso=800, color="suave_alt")
        if ancho:
            c.setFixedWidth(ancho)
        cab.addWidget(c)
        if nombre == "":
            cab.addStretch(1)
    col.addLayout(cab)
    col.addSpacing(6)

    filas = [
        ("Las Américas", "07/12", "12Z", "2sn Tn Tn Tn", "FALTA DE DATOS", "MENDEZ", "error"),
        ("Las Américas", "07/12", "15Z", "N dd ff", "FUERA DE RANGO", "MENDEZ", "error"),
        ("Central", "05/12", "09Z", "7 ww W1W2", "DUDA ORO", "FELIPE", "error"),
        ("Las Américas", "06/12", "12Z", "1sn Tx Tx Tx", "DUDA ORO", "JUAN R.", "corregido"),
        ("Central", "03/12", "00Z", "8NsChs", "FALTA DE DATOS", "FELIPE", "error"),
        ("Barahona", "02/12", "18Z", "2sn Tn Tn Tn", "INCONSISTENTE", "MENDEZ", "error"),
        ("Las Américas", "02/12", "21Z", "5n Fn Fn Fn", "FALTA DE DATOS", "JUAN R.", "error"),
        ("Central", "01/12", "12Z", "Presión est.", "FUERA DE RANGO", "FELIPE", "corregido"),
    ]
    for i, (est, dia, hora, campo, tipo, obs, estado) in enumerate(filas):
        fila = QWidget()
        if i % 2 == 0:
            fila.setStyleSheet(f"background: {p['panel_alt']}; border-radius: 6px;")
        h = QHBoxLayout(fila)
        h.setContentsMargins(8, 6, 8, 6)
        h.setSpacing(10)
        for valor, ancho, peso in ((est, 170, 600), (dia, 120, 600), (hora, 80, 700),
                                   (campo, 260, 700)):
            celda_t = _t(p, valor, px=12, peso=peso)
            celda_t.setFixedWidth(ancho)
            h.addWidget(celda_t, 0)
        pill = pastilla(p, tipo, fondo="error_suave" if estado == "error" else "ok_fondo",
                        tinta="error_texto" if estado == "error" else "ok_texto", px=10, peso=800)
        pill.setFixedWidth(150)
        h.addWidget(pill, 0)
        obs_lab = _t(p, obs, px=11, color="tenue")
        obs_lab.setFixedWidth(140)
        h.addWidget(obs_lab, 0)
        h.addWidget(_t(p, "→", px=13, color="acento"))
        col.addWidget(fila)

    pie = QHBoxLayout()
    pie.addWidget(_t(p, "231 pendientes en 3 estaciones · orden por día y hora",
                     px=11, color="tenue"))
    pie.addStretch(1)
    pie.addWidget(_t(p, "Click en una fila · Enter abre el campo", px=11, color="tenue"))
    col.addLayout(pie)
    v.addWidget(card, 1)
    return raiz


# ------------------------------------------------------------------ opción 2

def opcion2_mes(p: dict) -> QWidget:
    """El mes completo en una sola tabla: días × horas con conteos."""
    raiz, v = encabezado_modulo(p, "Auditoría · Las Américas · diciembre 2025")

    fila_bc = QHBoxLayout()
    fila_bc.addWidget(_t(p, "Diciembre 2025 · 31 días · 4 con pendientes", px=12, color="suave_alt"))
    fila_bc.addStretch(1)
    barra = QProgressBar()
    barra.setRange(0, 100)
    barra.setValue(84)
    barra.setStyleSheet(
        f"QProgressBar {{ background: {p['panel']}; border: none; border-radius: 3px;"
        f" max-height: 8px; }} QProgressBar::chunk {{ background: {p['acento']};"
        "border-radius: 3px; }"
    )
    fila_bc.addWidget(barra, 0)
    fila_bc.addWidget(_t(p, "84 % revisado", px=11, peso=700, color="acento_texto"))
    v.addLayout(fila_bc)

    card = tarjeta(p)
    col = QGridLayout(card)
    col.setContentsMargins(14, 10, 14, 12)
    col.setHorizontalSpacing(8)
    col.setVerticalSpacing(4)

    cab = ["DÍA", *HORAS, "OBS"]
    for j, titulo in enumerate(cab):
        col.addWidget(_t(p, titulo, px=11, peso=800, color="suave_alt"), 0, j + 1)
        col.itemAt(col.count() - 1).widget().setAlignment(Qt.AlignmentFlag.AlignCenter)

    dias = ((1, "JUAN R."), (2, "MENDEZ"), (3, "FELIPE"), (4, "MENDEZ"),
            (5, "JUAN R."), (6, "FELIPE"), (7, "MENDEZ"), (8, "JUAN R."),
            (25, "MENDEZ"), (30, "FELIPE"), (31, "JUAN R."))
    for i, (dia, obs) in enumerate(dias):
        fila_n = i + 1
        col.addWidget(_t(p, f"Día {dia}", px=12, peso=800, color="texto"), fila_n, 1)
        for j, hora in enumerate(HORAS):
            cel = QFrame()
            # estados verosímiles: la mayoría limpio, tres con pendientes
            estado_seedin = (fila_n, j)
            if estado_seedin in ((2, 4), (5, 1), (8, 6), (9, 2)):
                fondo, tinta, texto = "error_suave", "error_texto", "2"
            elif (fila_n, j) in ((4, 7), (10, 3)):
                fondo, tinta, texto = "ok_fondo", "ok_texto", "1"
            else:
                fondo, tinta, texto = "panel_alt", "tenue", "—"
            cel.setStyleSheet(
                f"background: {p[fondo]}; border: none; border-radius: 6px;"
                f"color: {p[tinta]};"
            )
            h = QHBoxLayout(cel)
            h.setContentsMargins(0, 5, 0, 5)
            t = _t(p, texto, px=11, peso=800, color=tinta)
            t.setAlignment(Qt.AlignmentFlag.AlignCenter)
            h.addWidget(t)
            col.addWidget(cel, fila_n, j + 2)
        col.addWidget(_t(p, obs, px=11, color="tenue"), fila_n, 10)

    leyenda = QHBoxLayout()
    leyenda.setSpacing(14)
    for color, texto in (("error", "con pendientes"), ("ok", "corregido"),
                         ("borde_input", "limpio")):
        leyenda.addWidget(punto(p, "error" if color == "error" else ("ok" if color == "ok" else "borde")))
        leyenda.addWidget(_t(p, texto, px=11, color="suave"))
    leyenda.addStretch(1)
    leyenda.addWidget(_t(p, "Click en la celda → salta al campo", px=11, color="tenue"))
    v.addLayout(leyenda)
    v.addWidget(card, 1)
    return raiz


# ------------------------------------------------------------------ opción 3

def opcion3_revision(p: dict) -> QWidget:
    """La grilla del mockup con modo revisión: filtro, píldoras y teclado."""
    raiz = QWidget()
    v = QVBoxLayout(raiz)
    v.setContentsMargins(24, 16, 24, 12)
    v.setSpacing(10)

    fila_t = QHBoxLayout()
    izq = QVBoxLayout()
    izq.setSpacing(2)
    izq.addWidget(_t(p, "Auditoría · Sinóptico", px=24, peso=800, color="texto_alt"))
    izq.addWidget(_t(p, "3 marcas sin corregir · 1 corrección por aprobar · 12 sin revisar",
                     px=12, color="suave_alt"))
    fila_t.addLayout(izq, 1)
    for texto, activo in (("SÓLO PENDIENTES", True), ("TODOS", False)):
        fila_t.addWidget(pastilla(
            p, texto, fondo="acento_suave" if activo else "panel_alt",
            tinta="acento_texto" if activo else "suave", px=11, peso=800))
        (fila_t.itemAt(fila_t.count() - 1)).widget()
    for texto in ("Guardar correcciones", "Terminar auditoría"):
        fila_t.addWidget(pastilla(p, texto))
    v.addLayout(fila_t)

    # fila de horas compactas con puntos + leyenda
    fila_h = QHBoxLayout()
    fila_h.setSpacing(8)
    for hora in HORAS:
        fila_h.addWidget(pastilla(p, hora, fondo="superficie", tinta="texto"))
        fila_h.addWidget(punto(p, "borde_input", 6))
    fila_h.addStretch(1)
    for color, texto in (("error", "marcado"), ("ok", "corregido"), ("borde_input", "limpio")):
        fila_h.addWidget(punto(p, color))
        fila_h.addWidget(_t(p, texto, px=11, color="suave"))
    v.addLayout(fila_h)

    cuerpo = QHBoxLayout()
    cuerpo.setSpacing(14)

    card = tarjeta(p)
    col = QVBoxLayout(card)
    col.setContentsMargins(14, 12, 14, 12)
    col.setSpacing(10)
    col.addWidget(_t(p, "Observador", px=11, peso=800, color="suave_alt"))
    obs = QLineEdit("JUAN RODRIGUEZ")
    obs.setReadOnly(True)
    obs.setStyleSheet(
        f"background: {p['panel']}; border: none; border-radius: 3px;"
        f"padding: 6px; color: {p['texto']}; font-weight: 800;"
    )
    col.addWidget(obs)

    filas = (
        ("YYGGIw", "08124", "limpio", None),
        ("IrIXHVV", "82412", "limpio", None),
        ("Nddff", "82618", "limpio", None),
        ("2snTdTdTd ●", "26186", "pendiente", "1sn → 2sn"),
        ("8NhCLCMCH", "8", "limpio", None),
        ("5nFnFnFn ●", "", "pendiente", "sin dato"),
        ("8NsChshs", "56", "limpio", None),
    )
    rejilla = QGridLayout()
    rejilla.setHorizontalSpacing(10)
    rejilla.setVerticalSpacing(10)
    for i, (etq, valor, estado, accion) in enumerate(filas):
        r, c = divmod(i, 4)
        celda = QWidget()
        cv = QVBoxLayout(celda)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(3)
        cv.addWidget(_t(p, etq, px=11, peso=800 if "●" in etq else 600,
                        color="suave_alt" if "●" not in etq else "error_texto"))
        campo = QLineEdit(valor)
        campo.setReadOnly(True)
        borde = p["error_texto"] if estado == "pendiente" else p["borde_input"]
        grosor = 2 if estado == "pendiente" else 1
        campo.setStyleSheet(
            f"background: {p['superficie']}; border: {grosor}px solid {borde};"
            f"border-radius: 6px; padding: 6px 8px; color: {p['texto']};"
        )
        cv.addWidget(campo)
        if accion:
            # píldoras en línea (2 pasos, sin popover)
            mini = QHBoxLayout()
            mini.setSpacing(4)
            for texto in ("✎ marcar", "C corregir", "✓ limpiar"):
                mini.addWidget(_t(p, texto, px=10, peso=800,
                                  color="acento_texto" if texto.startswith(("✎", "C")) else "tenue"))
            cv.addLayout(mini)
        rejilla.addWidget(celda, r, c)
    col.addLayout(rejilla)
    col.addStretch(1)
    cuerpo.addWidget(card, 1)

    # riel: cola de la hora + historial del DÍA completo
    riel = QVBoxLayout()
    card_c = tarjeta(p)
    cv = QVBoxLayout(card_c)
    cv.setContentsMargins(14, 10, 14, 10)
    cv.setSpacing(6)
    cv.addWidget(_t(p, "Cola de pendientes", px=14, peso=800, color="texto_alt"))
    cv.addWidget(_t(p, "Enter va al siguiente pendiente", px=10, color="tenue"))
    for texto, fondo, tinta, n in (("Marcas sin corregir", "error_suave", "error_texto", "3"),
                                   ("Correcciones por aprobar", "ok_fondo", "ok_texto", "1"),
                                   ("Campos sin revisar", "panel", "suave", "12")):
        r = QWidget()
        rh = QHBoxLayout(r)
        rh.setContentsMargins(0, 0, 0, 0)
        rh.addWidget(_t(p, texto, px=11, peso=700, color="texto"), 1)
        rh.addWidget(_t(p, n, px=11, peso=800, color=tinta))
        cv.addWidget(r)
    cuerpo.addWidget(card_c, 0)

    card_h = tarjeta(p)
    hv = QVBoxLayout(card_h)
    hv.setContentsMargins(14, 10, 14, 10)
    hv.setSpacing(6)
    hv.addWidget(_t(p, "Historial del día (8 horas)", px=14, peso=800, color="texto_alt"))
    for hora, campo, viejo, nuevo, autor in (
        ("15Z", "2sn Tn Tn Tn", "26186", "26185", "M·10:42"),
        ("12Z", "Nddff", "82506", "82516", "F·11:05"),
        ("21Z", "YYGGIw", "08124", "08125", "J·09:18"),
        ("09Z", "7 ww W1W2", "99", "99202", "F·09:44"),
    ):
        e = QWidget()
        e.setStyleSheet(f"background: {p['panel_alt']}; border-radius: 6px;")
        ev = QVBoxLayout(e)
        ev.setContentsMargins(8, 6, 8, 6)
        ev.setSpacing(1)
        ev.addWidget(_t(p, campo, px=11, peso=800, color="texto"))
        linea = QHBoxLayout()
        linea.addWidget(_t(p, f"{viejo} → ", px=11, color="error_texto"))
        linea.addWidget(_t(p, nuevo, px=11, peso=800, color="ok_texto"))
        linea.addStretch(1)
        linea.addWidget(_t(p, autor, px=10, color="tenue"))
        ev.addLayout(linea)
        hv.addWidget(e)
    cuerpo.addWidget(card_h, 0)
    v.addLayout(cuerpo, 1)

    # pie: teclado real
    pie = QHBoxLayout()
    for teclas in ("N marca", "C corrige", "Enter siguiente", "J/K hora",
                   "A/D día", "Esc cerrar popover"):
        pie.addWidget(_t(p, f"[{teclas.split()[0]}] {teclas.split(None, 1)[1] if len(teclas.split(None, 1)) > 1 else ''}",
                         px=11, peso=700, color="suave_alt"))
        pie.addSpacing(14)
    pie.addStretch(1)
    v.addLayout(pie)
    return raiz


# ------------------------------------------------------------------ opción 4

def opcion4_pila(p: dict) -> QWidget:
    """Una decisión por pantalla: una tarjeta de campo a la vez."""
    raiz = QWidget()
    v = QVBoxLayout(raiz)
    v.setContentsMargins(24, 20, 24, 20)
    v.setSpacing(14)

    fila = QHBoxLayout()
    fila.addWidget(_t(p, "Auditoría · Tarea 146 de 520", px=20, peso=800, color="texto_alt"))
    fila.addStretch(1)
    fila.addWidget(_t(p, "Las Américas · 08/12 · 15Z", px=12, color="suave_alt"))
    v.addLayout(fila)

    barra = QProgressBar()
    barra.setRange(0, 520)
    barra.setValue(146)
    barra.setStyleSheet(
        f"QProgressBar {{ background: {p['panel']}; border: none; border-radius: 3px;"
        "max-height: 8px; }"
        f"QProgressBar::chunk {{ background: {p['acento']}; border-radius: 3px; }}"
    )
    v.addWidget(barra)

    # la tarjeta de decisión
    card = tarjeta(p)
    col = QVBoxLayout(card)
    col.setContentsMargins(28, 24, 28, 24)
    col.setSpacing(10)
    col.addWidget(_t(p, "HORA 15Z · CAMPO", px=11, peso=800, color="suave_alt"))
    col.addWidget(_t(p, "2sn Tn Tn Tn", px=30, peso=800, color="texto_alt"))
    col.addSpacing(4)

    def bloque(titulo, valor, color="texto", fondo="panel_alt", borde=None):
        t = _t(p, titulo, px=10, peso=800, color="suave_alt")
        caja = QFrame();
        caja.setStyleSheet(
            f"background: {p[fondo]}; border: 1px solid {borde or p['borde']};"
            "border-radius: 8px;"
        )
        cvv = QVBoxLayout(caja)
        cvv.setContentsMargins(12, 8, 12, 8)
        cvv.addWidget(t)
        cvv.addWidget(_t(p, valor, px=17, peso=800, color=color))
        return caja

    fila_v = QHBoxLayout()
    fila_v.setSpacing(10)
    fila_v.addWidget(bloque("VALOR DIGITADO", "26186"), 1)
    fila_v.addWidget(bloque("CÁLCULO DE REFERENCIA", "26185", color="acento_texto",
                            fondo="acento_suave", borde=p["acento"]), 1)
    col.addLayout(fila_v)
    col.addWidget(_t(
        p, "La temperatura mínima de 12Z era 26.1: el dígito 6 del final probablemente sea un error de trascripción.",
        px=12, color="suave", extra=""
    ))

    acciones = QHBoxLayout()
    acciones.setSpacing(10)
    acciones.addWidget(primario(p, "1 · Marcar error"), 1)
    acciones.addWidget(pastilla(p, "2 · Corregir (E valor)", fondo="panel", tinta="texto", px=12), 1)
    acciones.addWidget(pastilla(p, "3 · Limpiar", px=12), 0)
    col.addLayout(acciones)
    v.addWidget(card, 1)

    pie = QHBoxLayout()
    for teclas in ("J anterior", "K siguiente", "1/2/3 decidir", "Z deshacer", "Esc salir"):
        pie.addWidget(_t(p, f"[{teclas.split()[0]}] {teclas.split()[1]}", px=11, peso=700, color="suave_alt"))
        pie.addSpacing(10)
    pie.addStretch(1)
    pie.addWidget(_t(p, "146 decisiones · 5 deshechas", px=11, color="tenue"))
    v.addLayout(pie)
    return raiz


# ------------------------------------------------------------------ opción 5

def opcion5_storyboard(p: dict) -> QWidget:
    """Síntesis: tres pantallas en un canvas con rótulos 1/2/3."""
    raiz = QWidget()
    v = QVBoxLayout(raiz)
    v.setContentsMargins(20, 14, 20, 14)
    v.setSpacing(10)
    v.addWidget(_t(p, "Opción 5 · Recorrido redefinido (síntesis)", px=18, peso=800,
                   color="texto_alt"))
    v.addWidget(_t(p, "① pendientes por estación/mes → ② día con modo revisión → ③ cierre con reporte",
                   px=11, color="suave_alt"))

    cuerpo = QHBoxLayout()
    cuerpo.setSpacing(14)

    # ① la entrada: pendientes por estación/mes
    a = tarjeta(p)
    av = QVBoxLayout(a)
    av.setContentsMargins(12, 10, 12, 10)
    av.setSpacing(6)
    av.addWidget(_t(p, "① PRIMERO QUE SE VE", px=10, peso=800, color="error_texto"))
    av.addWidget(_t(p, "Pendientes por estación", px=15, peso=800, color="texto_alt"))
    filas = []
    base = (
        ("Las Américas · diciembre", 12, 4, "rojo"),
        ("Central · diciembre", 7, 2, "rojo"),
        ("Barahona · noviembre", 0, 6, "verde"),
        ("La Romana · noviembre", 2, 1, "rojo"),
    )
    for est, n, c, t in base:
        r = QWidget()
        if t == "rojo":
            r.setStyleSheet(f"background: {p['panel_alt']}; border-radius: 6px;")
        rh = QHBoxLayout(r)
        rh.setContentsMargins(8, 6, 8, 6)
        rh.addWidget(_t(p, est, px=11, peso=700, color="texto"), 1)
        rh.addWidget(pastilla(p, f"{n} err", fondo="error_suave", tinta="error_texto", px=9, peso=800))
        rh.addWidget(pastilla(p, f"{c} corr", fondo="ok_fondo", tinta="ok_texto", px=9, peso=800))
    # (las filas anteriores se agregan en el bucle)
        av.addWidget(r)

    av.addStretch(1)
    av.addWidget(_t(p, "Un día pendiente abre la ② un click", px=10, color="tenue"))
    cuerpo.addWidget(a, 1)

    # ② día con modo revisión (miniatura de la opción 3)
    b = tarjeta(p)
    bv = QVBoxLayout(b)
    bv.setContentsMargins(12, 10, 12, 10)
    bv.setSpacing(6)
    bv.addWidget(_t(p, "② EL DÍA DEL MOCKUP", px=10, peso=800, color="acento_texto"))
    bv.addWidget(_t(p, "Grilla + modo revisión", px=15, peso=800, color="texto_alt"))
    mini = QGridLayout()
    mini.setHorizontalSpacing(6)
    mini.setVerticalSpacing(6)
    mini_campos = (
        ("2sn TnTnTn", "pendiente"), ("Nddff", "pendiente"),
        ("YYGGIw", "limpio"), ("8NsChs", "limpio"),
        ("9Sp SpSpSp", "limpio"), ("7 ww W1W2", "pendiente"),
    )
    for i, (etq, estado) in enumerate(mini_campos):
        r, c = divmod(i, 2)
        caja = QWidget()
        cvv = QVBoxLayout(caja)
        cvv.setContentsMargins(0, 0, 0, 0)
        cvv.setSpacing(2)
        cvv.addWidget(_t(p, etq, px=10, peso=800,
                         color="error_texto" if estado == "pendiente" else "suave_alt"))
        campo = QFrame()
        campo.setStyleSheet(
            f"background: {p['superficie']}; border: {2 if estado == 'pendiente' else 1}px"
            f" solid {p['error_texto'] if estado == 'pendiente' else p['borde']};"
            "border-radius: 6px;"
        )
        campo.setFixedHeight(22)
        cvv.addWidget(campo)
        mini.addWidget(caja, r, c)
    bv.addLayout(mini)
    bv.addWidget(_t(p, "✎ marcar · C corrige en la propia celda · Enter salta",
                    px=9, color="tenue"))
    bv.addStretch(1)
    cuerpo.addWidget(b, 1)

    # ③ cierre del día: reporte a mano
    c = tarjeta(p)
    ccv = QVBoxLayout(c)
    ccv.setContentsMargins(12, 10, 12, 10)
    ccv.setSpacing(6)
    ccv.addWidget(_t(p, "③ AL TERMINAR", px=10, peso=800, color="ok_texto"))
    ccv.addWidget(_t(p, "Cierre con reporte", px=15, peso=800, color="texto_alt"))
    panel = QFrame()
    panel.setStyleSheet(f"background: {p['panel_alt']}; border-radius: 6px;")
    pv = QVBoxLayout(panel)
    pv.setContentsMargins(10, 8, 10, 8)
    pv.addWidget(_t(p, "Día 07/12 auditado por auditor@arca.rd", px=11, peso=700, color="texto"))
    pv.addWidget(_t(p, "7 marcas · 4 correcciones · 54 campos sin revisar", px=11,
                    color="suave_alt"))
    acciones_si = QHBoxLayout()
    acciones_si.addWidget(primario(p, "Terminar"))
    acciones_si.addWidget(pastilla(p, "Reporte del mes →", px=11))
    acciones_si.addStretch(1)
    acciones_si.addSpacing(0)
    pv.addLayout(acciones_si)
    ccv.addWidget(panel)
    ccv.addStretch(1)
    ccv.addWidget(_t(p, "El reporte del mes en el mismo arco, no en otra pantalla",
                     px=10, color="tenue"))
    cuerpo.addWidget(c, 1)

    v.addLayout(cuerpo, 1)

    # flechas del arco
    piso = QHBoxLayout()
    piso.addStretch(1)
    for texto in ("① → ②: click en un día pendiente", "② → ③: guardar correcciones",
                  "③: reporte que cubre todo el mes"):
        piso.addWidget(_t(p, texto, px=10, color="acento_texto"))
        piso.addSpacing(18)
    piso.addStretch(1)
    v.addLayout(piso)
    return raiz


OPCIONES = (
    ("op1-cola", opcion1_cola),
    ("op2-mes-completo", opcion2_mes),
    ("op3-modo-revision", opcion3_revision),
    ("op4-pila-de-tareas", opcion4_pila),
    ("op5-sintesis-storyboard", opcion5_storyboard),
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
            destino = SALIDA / f"mock-{nombre}-{tema}.png"
            w.grab().save(str(destino))
            print(f"  {destino}  ({destino.stat().st_size // 1024} KB)")
            w.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
