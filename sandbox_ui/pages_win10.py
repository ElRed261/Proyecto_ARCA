"""Las seis pantallas del sandbox, reconstruidas en el lenguaje de Windows 10.

Base tomada de los kits de Justinmind (K2 charts, K3 tipografía Win10, K4 iconos
de línea, K5 kit Windows 10); K1 Fluent descartado por el dueño.

Reglas que comparten todas:
- cabecera de 48 px con título de 20 semibold
- superficies blancas sobre `#f3f3f3`, radio 4, hairline `#e1dfdd`
- acción primaria en azul `#0078d4`; secundarias blancas con hairline
- escala tipográfica con saltos reales: 20 / 16 / 15 / 12
- iconos de trazo fino, monocromos
"""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QToolButton, QVBoxLayout, QWidget,
)

ACENTO = "#0078d4"
ACENTO_HOVER = "#106ebe"
TEXTO = "#1f1f1f"
MEDIO = "#605e5c"
TENUE = "#8a8886"
BORDE = "#e1dfdd"
SUPERFICIE = "#ffffff"
FONDO = "#f3f3f3"
OK = "#107c10"
OK_SUAVE = "#dff6dd"
MAL = "#a4262c"
MAL_SUAVE = "#fde7e9"
AVISO = "#797673"
AVISO_SUAVE = "#fff4ce"

MODULOS = [
    ("Panel", ACENTO, "Estado global y accesos rápidos"),
    ("Sinóptico", ACENTO, "Captura de observaciones por hora"),
    ("Auditoría", "#d83b01", "Revisión y marcas de calidad"),
    ("Resumen", "#8764b8", "Reportes mensuales y exportación"),
    ("Transformar", "#ca5010", "De planillas Excel a SYNOP"),
    ("Configuración", "#038387", "Preferencias, rutas y usuarios"),
]

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")


# ------------------------------------------------------------------ kit ----
def texto(t: str, size: int = 15, peso: int = 400, color: str = TEXTO,
          wrap: bool = False) -> QLabel:
    lbl = QLabel(t)
    lbl.setWordWrap(wrap)
    lbl.setStyleSheet(
        f"font-size: {size}px; font-weight: {peso}; color: {color};"
        " background: transparent; border: none; padding: 0;"
    )
    return lbl


def boton(t: str, primario: bool = False, color: str = ACENTO) -> QPushButton:
    b = QPushButton(t)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFixedHeight(32)
    if primario:
        b.setStyleSheet(
            f"QPushButton {{ background: {color}; color: #ffffff; border: none;"
            " border-radius: 4px; padding: 0 18px; font-size: 13px;"
            " font-weight: 600; }"
            f"QPushButton:hover {{ background: {ACENTO_HOVER}; }}"
        )
    else:
        b.setStyleSheet(
            f"QPushButton {{ background: {SUPERFICIE}; color: {TEXTO};"
            f" border: 1px solid {BORDE}; border-radius: 4px;"
            " padding: 0 16px; font-size: 13px; }"
            "QPushButton:hover { background: #f7f7f7; }"
        )
    return b


def cabecera(titulo: str, sub: str, acciones: list[tuple[str, bool]],
             color: str = ACENTO) -> QWidget:
    barra = QWidget()
    barra.setObjectName("headerBar")
    barra.setFixedHeight(56)
    barra.setStyleSheet(
        f"QWidget#headerBar {{ background: {SUPERFICIE};"
        f" border-bottom: 1px solid {BORDE}; }}"
    )
    h = QHBoxLayout(barra)
    h.setContentsMargins(24, 8, 16, 8)
    h.setSpacing(10)
    col = QVBoxLayout()
    col.setSpacing(0)
    col.addWidget(texto(titulo, 20, 600))
    if sub:
        col.addWidget(texto(sub, 12, 400, TENUE))
    h.addLayout(col)
    h.addStretch(1)
    for etiqueta, primario in acciones:
        h.addWidget(boton(etiqueta, primario, color))
    return barra


def tarjeta(children: list[QWidget] | None = None, spacing: int = 0,
            margenes: tuple[int, int, int, int] = (0, 0, 0, 0)) -> QFrame:
    caja = QFrame()
    caja.setObjectName("card")
    caja.setStyleSheet(
        f"QFrame#card {{ background: {SUPERFICIE};"
        f" border: 1px solid {BORDE}; border-radius: 4px; }}"
    )
    col = QVBoxLayout(caja)
    col.setContentsMargins(*margenes)
    col.setSpacing(spacing)
    for hijo in children or []:
        col.addWidget(hijo)
    return caja


def fila_item(titulo: str, detalle: str, valor: str = "",
              punto: str | None = None) -> QFrame:
    """Fila de 56 px con hairline inferior."""
    f = QFrame()
    f.setFixedHeight(56)
    f.setStyleSheet(
        f"QFrame {{ background: {SUPERFICIE};"
        f" border: none; border-bottom: 1px solid {BORDE}; }}"
        "QFrame:hover { background: #f7f7f7; }"
    )
    h = QHBoxLayout(f)
    h.setContentsMargins(16, 0, 16, 0)
    h.setSpacing(12)
    if punto:
        d = QLabel()
        d.setFixedSize(8, 8)
        d.setStyleSheet(f"background: {punto}; border-radius: 4px;")
        h.addWidget(d)
    col = QVBoxLayout()
    col.setSpacing(1)
    col.addWidget(texto(titulo, 15, 600))
    if detalle:
        col.addWidget(texto(detalle, 12, 400, TENUE))
    h.addLayout(col)
    h.addStretch(1)
    if valor:
        h.addWidget(texto(valor, 13, 400, MEDIO))
    h.addWidget(texto("\u203a", 16, 400, TENUE))
    return f


def etiqueta_seccion(titulo: str, extra: str = "") -> QWidget:
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    h.addWidget(texto(titulo, 16, 600))
    if extra:
        h.addStretch(1)
        h.addWidget(texto(extra, 12, 400, TENUE))
    return w


def con_scroll(contenido: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
    area.viewport().setStyleSheet("background: transparent;")
    area.setWidget(contenido)
    return area


def _base(nombre_modulo: str) -> tuple[QWidget, QVBoxLayout]:
    pagina = QWidget()
    pagina.setStyleSheet(f"background: {FONDO};")
    col = QVBoxLayout(pagina)
    col.setContentsMargins(0, 0, 0, 0)
    col.setSpacing(0)
    return pagina, col


# --------------------------------------------------------------- 01 Panel --
class PanelWin10(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None) -> None:
        super().__init__(parent)
        pagina, col = _base("Panel")
        col.addWidget(cabecera("Panel principal", "Estado del sistema",
                               [("Generar", False), ("Nueva observación", True)]))

        cuerpo = QWidget()
        cuerpo.setStyleSheet(f"background: {FONDO};")
        cv = QVBoxLayout(cuerpo)
        cv.setContentsMargins(24, 20, 24, 20)
        cv.setSpacing(20)

        # KPI: número 30 semibold sobre etiqueta 12
        kpis = QHBoxLayout()
        kpis.setSpacing(16)
        for valor, rotulo, delta, color, suave in self._kpis(conn):
            caja = tarjeta(margenes=(16, 14, 16, 14))
            c = caja.layout()
            c.addWidget(texto(rotulo, 12, 400, MEDIO))
            c.addWidget(texto(valor, 30, 600))
            pastilla = QLabel(delta)
            pastilla.setStyleSheet(
                f"background: {suave}; color: {color}; font-size: 12px;"
                " font-weight: 600; border-radius: 4px; padding: 3px 8px;"
            )
            pastilla.setFixedHeight(22)
            c.addWidget(pastilla, alignment=Qt.AlignmentFlag.AlignLeft)
            kpis.addWidget(caja, 1)
        cv.addLayout(kpis)

        cv.addWidget(etiqueta_seccion("Módulos"))
        grilla = QGridLayout()
        grilla.setSpacing(16)
        for i, (nombre, color, desc) in enumerate(MODULOS):
            caja = tarjeta(margenes=(16, 14, 16, 14))
            c = caja.layout()
            fila = QHBoxLayout()
            fila.setSpacing(12)
            cuadro = QLabel(nombre[0])
            cuadro.setFixedSize(36, 36)
            cuadro.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cuadro.setStyleSheet(
                f"background: {color}; color: #ffffff; font-size: 16px;"
                " font-weight: 600; border-radius: 4px;"
            )
            fila.addWidget(cuadro)
            col_t = QVBoxLayout()
            col_t.setSpacing(1)
            col_t.addWidget(texto(nombre, 15, 600))
            col_t.addWidget(texto(desc, 12, 400, TENUE))
            fila.addLayout(col_t)
            fila.addStretch(1)
            c.addLayout(fila)
            grilla.addWidget(caja, i // 3, i % 3)
        cv.addLayout(grilla)

        cv.addWidget(etiqueta_seccion("Actividad reciente", "Ver todo"))
        lista = tarjeta()
        for titulo, detalle, hora, color in (
                ("Observación guardada", "Central · 06Z de ayer", "08:41", OK),
                ("Resumen generado", "78486 · Agosto 2025", "09:12", "#8764b8"),
                ("Planillas convertidas", "Higüero · 27 días", "Ayer 18:40", "#ca5010"),
                ("Auditoría marcada", "Punta Cana · 3 grupos", "Ayer 16:02", "#d83b01")):
            lista.layout().addWidget(fila_item(titulo, detalle, hora, color))
        cv.addWidget(lista)
        cv.addStretch(1)
        col.addWidget(con_scroll(cuerpo), 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)

    @staticmethod
    def _kpis(conn):
        estaciones, resumenes = 15, 0
        if conn is not None:
            try:
                estaciones = conn.execute(
                    "SELECT COUNT(*) FROM stations").fetchone()[0] or 15
                resumenes = conn.execute(
                    "SELECT COUNT(*) FROM summary_logs WHERE kind='mensual'"
                ).fetchone()[0]
            except Exception:  # noqa: BLE001
                pass
        return [
            (str(estaciones), "Estaciones activas", "3 nuevas", OK, OK_SUAVE),
            (str(resumenes), "Resúmenes generados", "este mes", OK, OK_SUAVE),
            ("98,2 %", "Completitud de datos", "-0,4 pts", MAL, MAL_SUAVE),
        ]


# ----------------------------------------------------------- 02 Sinóptico --
class SinopticoWin10(QWidget):
    """Misma forma y disposición que el original (oms_ui/pages/synoptic.py):

    izquierda: formulario SYNOP 16x7 con el rótulo encima de cada fila de
    campos, y debajo la tabla Cálculos de Estación con su orden exacto.
    derecha: tarjeta HORAS DE OBSERVACIÓN (grilla de 2 columnas) y tarjeta
    MÓDULOS CLI. Vestido con el lenguaje de Windows 10.
    """

    ENCABEZADOS = [
        (0, [("MiMiMjMj", 1), ("YYGGIw", 1), ("IIiii", 1), ("Fecha", 4)]),
        (2, [("IrIXHVV", 1), ("Nddff", 1), ("1snTTT", 1), ("2snTdTdTd", 1),
             ("4PPPP", 1), ("5aPPP", 1), ("7wwW1W2", 1)]),
        (4, [("8NhCLCMCH", 1), ("333", 1), ("0CSDLDMDH", 1),
             ("1snTxTxTx", 1), ("2snTnTnTn", 1), ("3Ejjj", 1), ("5EEEjE", 1)]),
        (6, [("5nFnFnFn", 1), ("56DLDMDH", 1), ("58/59P24P24P24", 1),
             ("6RRRtr", 1), ("7R24R24R24R24", 1), ("8NsChshs", 1),
             ("8NsChshs", 1)]),
        (8, [("8NsChshs", 1), ("8NsChshs", 1)] + [("9SpSpSpSp", 1)] * 5),
        (10, [("9SpSpSpSp", 1)] * 7),
        (12, [("9SpSpSpSp", 1)] * 7),
        (14, [("9SpSpSpSp", 1)] * 5 + [("555", 1), ("29UUU", 1)]),
    ]
    FIJOS = {(1, 0): "AAXX", (5, 1): "333", (15, 5): "555"}
    HORAS = ("00Z", "03Z", "06Z", "09Z", "12Z", "15Z", "18Z", "21Z")

    # Cálculos de Estación: (fila, columna) -> rótulo, en el orden del original
    CALC_CABECERAS = [(0, 0, 2, "Cálculos de Estación"),
                      (0, 2, 1, "Presión de la Estación"),
                      (0, 3, 1, "P 3 Horas"), (0, 4, 1, "P 24 Horas"),
                      (0, 5, 1, "Máx. / Mín."), (0, 6, 1, "Máx. / Mín. 24 H")]
    CALC_IZQ = [(1, "Ts."), (2, "Pr."), (3, "Th."), (4, "Tv."), (5, "Dif."),
                (6, "Hr.")]
    CALC_COL2 = [(1, "Let. Barom."), (3, "Correc. Temp."), (5, "Pres. Est."),
                 (7, "Correc. Alt."), (9, "Pres. NMM")]
    CALC_COL34 = [(1, "%s"), (3, "Let."), (5, "Dif.")]
    CALC_COL56 = [(1, "T Máx.%s"), (3, "T Mín.%s"), (5, "LL%s")]

    def __init__(self, conn: sqlite3.Connection | None = None, station=None,
                 fecha=None, parent=None, **_) -> None:
        super().__init__(parent)
        self.hora_activa = "12Z"
        self.valores: dict[str, dict[tuple[int, int], str]] = {}
        self._campos: dict[tuple[int, int], QLineEdit] = {}
        self._botones_hora: dict[str, QPushButton] = {}

        pagina, col = _base("Sinóptico")
        self._cab = cabecera("Sinóptico",
                             f"78486 · Central — 27 de marzo de 2026 — {self.hora_activa}",
                             [("Guardar", True)])
        col.addWidget(self._cab)

        cuerpo = QWidget()
        cuerpo.setStyleSheet(f"background: {FONDO};")
        fila = QHBoxLayout(cuerpo)
        fila.setContentsMargins(24, 16, 16, 16)
        fila.setSpacing(16)

        # ---------------- columna izquierda: formulario + cálculos ----------
        izq = QWidget()
        izq.setStyleSheet("background: transparent;")
        izq_l = QVBoxLayout(izq)
        izq_l.setContentsMargins(0, 0, 0, 0)
        izq_l.setSpacing(12)
        izq_l.addWidget(self._tarjeta_formulario())
        izq_l.addWidget(self._tarjeta_calculos())
        izq_l.addStretch(1)

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        area.viewport().setStyleSheet("background: transparent;")
        area.setWidget(izq)
        fila.addWidget(area, 1)

        # ---------------- columna derecha: horas + CLI ----------------------
        der = QWidget()
        der.setFixedWidth(212)
        der.setStyleSheet("background: transparent;")
        der_l = QVBoxLayout(der)
        der_l.setContentsMargins(0, 0, 0, 0)
        der_l.setSpacing(12)
        der_l.addWidget(self._tarjeta_horas())
        der_l.addWidget(self._tarjeta_cli())
        der_l.addStretch(1)
        fila.addWidget(der)

        col.addWidget(cuerpo, 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)

    # ---------------------------------------------------------- tarjetas --
    def _tarjeta_formulario(self) -> QFrame:
        obs = tarjeta(margenes=(16, 14, 16, 16))
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        for c in range(7):
            g.setColumnStretch(c, 1)
        obs.layout().addLayout(g)

        for fila, celdas in self.ENCABEZADOS:
            columna = 0
            for rotulo, span in celdas:
                lbl = QLabel(rotulo)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl.setStyleSheet(
                    f"font-size: 11px; font-weight: 600; color: {TENUE};"
                    " background: transparent; border: none;"
                )
                g.addWidget(lbl, fila, columna, 1, span)
                columna += span

        for fila in range(1, 16, 2):
            for c in range(7):
                if (fila, c) in ((1, 4), (1, 5), (1, 6)):
                    continue  # los cubre la celda Fecha, de 4 columnas
                fijo = self.FIJOS.get((fila, c))
                if fijo:
                    celda = QLabel(fijo)
                    celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    celda.setFixedHeight(32)
                    celda.setStyleSheet(
                        f"font-size: 13px; font-weight: 600; color: {MEDIO};"
                        f" background: {FONDO}; border: 1px solid {BORDE};"
                        " border-radius: 4px;"
                    )
                elif (fila, c) in ((1, 2), (1, 3)):
                    celda = QLabel("Central" if c == 2 else "27/03/2026")
                    celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    celda.setFixedHeight(32)
                    celda.setStyleSheet(
                        f"font-size: 13px; color: {TEXTO};"
                        f" background: {SUPERFICIE}; border: 1px solid {BORDE};"
                        " border-radius: 4px;"
                    )
                else:
                    celda = QLineEdit()
                    celda.setFixedHeight(32)
                    celda.setStyleSheet(
                        f"QLineEdit {{ background: {SUPERFICIE};"
                        f" border: 1px solid {BORDE}; border-radius: 4px;"
                        " padding: 4px 6px; font-size: 13px; }"
                        f"QLineEdit:focus {{ border: 1px solid {ACENTO}; }}"
                    )
                    celda.textEdited.connect(self._al_editar)
                    self._campos[(fila, c)] = celda
                g.addWidget(celda, fila, c, 1, 4 if (fila, c) == (1, 3) else 1)
        return obs

    def _tarjeta_calculos(self) -> QFrame:
        """Orden exacto del original: izquierda Ts./Pr./Th./Tv./Dif./Hr.,
        columna de presión, P 3, P 24 y los dos pares Máx./Mín."""
        calc = tarjeta(margenes=(16, 14, 16, 16))
        cg = QGridLayout()
        cg.setHorizontalSpacing(6)
        cg.setVerticalSpacing(6)
        for c in range(7):
            cg.setColumnStretch(c, 1)
        calc.layout().addLayout(cg)

        for fila, columna, span, titulo in self.CALC_CABECERAS:
            lbl = QLabel(titulo)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                f"font-size: 11px; font-weight: 600; color: {TENUE};"
                " background: transparent; border: none;"
            )
            cg.addWidget(lbl, fila, columna, 1, span)

        def rotulo(fila: int, columna: int, texto_: str) -> None:
            lbl = QLabel(texto_)
            lbl.setStyleSheet(
                f"font-size: 12px; color: {MEDIO};"
                " background: transparent; border: none;"
            )
            cg.addWidget(lbl, fila, columna)

        def campo(fila: int, columna: int, editable: bool = False) -> None:
            celda = QLineEdit()
            celda.setFixedHeight(28)
            celda.setReadOnly(not editable)
            celda.setStyleSheet(
                f"QLineEdit {{ background: {SUPERFICIE if editable else FONDO};"
                f" border: 1px solid {BORDE}; border-radius: 4px;"
                " font-size: 13px; padding: 2px 6px; }"
                f"QLineEdit:focus {{ border: 1px solid {ACENTO}; }}"
            )
            cg.addWidget(celda, fila, columna)

        for fila, texto_ in self.CALC_IZQ:
            rotulo(fila, 0, texto_)
            campo(fila, 1, editable=texto_ in ("Ts.", "Th."))
        for fila, texto_ in self.CALC_COL2:
            rotulo(fila, 2, texto_)
            campo(fila + 1, 2, editable=texto_ != "Pres. NMM")
        for columna, etiqueta in ((3, "P 3"), (4, "P 24")):
            for fila, texto_ in self.CALC_COL34:
                if "%s" in texto_:
                    rotulo(fila, columna, etiqueta)
                    campo(fila + 1, columna, editable=True)
                else:
                    rotulo(fila, columna, texto_)
                    campo(fila + 1, columna)
        for columna, sufijo in ((5, ""), (6, " 24 H")):
            for fila, texto_ in self.CALC_COL56:
                rotulo(fila, columna, texto_ % sufijo)
                campo(fila + 1, columna, editable=True)
        return calc

    def _tarjeta_horas(self) -> QFrame:
        card = tarjeta(margenes=(10, 8, 10, 10))
        c = card.layout()
        c.setSpacing(8)
        cab = QHBoxLayout()
        cab.setSpacing(6)
        punto = QLabel()
        punto.setFixedSize(8, 8)
        punto.setStyleSheet(f"background: {TENUE}; border-radius: 4px;")
        cab.addWidget(punto)
        cab.addWidget(texto("HORAS DE OBSERVACIÓN", 11, 600, MEDIO))
        cab.addStretch(1)
        c.addLayout(cab)

        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        for indice, hora in enumerate(self.HORAS):
            fila, columna = divmod(indice, 2)
            b = QPushButton(hora)
            b.setFixedHeight(30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, h=hora: self.select_hour(h))
            self._botones_hora[hora] = b
            g.addWidget(b, fila, columna)
        c.addLayout(g)
        self._pintar_horas()
        return card

    def _tarjeta_cli(self) -> QFrame:
        card = tarjeta(margenes=(10, 8, 10, 10))
        c = card.layout()
        c.setSpacing(8)
        cab = QHBoxLayout()
        cab.setSpacing(6)
        punto = QLabel()
        punto.setFixedSize(8, 8)
        punto.setStyleSheet(f"background: {TENUE}; border-radius: 4px;")
        cab.addWidget(punto)
        cab.addWidget(texto("MÓDULOS CLI", 11, 600, MEDIO))
        cab.addStretch(1)
        c.addLayout(cab)

        fila = QHBoxLayout()
        fila.setSpacing(8)
        from sandbox_ui.iconos_win10 import icono

        for numero in ("3074", "4074", "5074"):
            b = QToolButton()
            b.setText(numero)
            b.setIcon(icono("documento", TENUE, 18))
            b.setIconSize(QSize(18, 18))
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setFixedHeight(58)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QToolButton {{ background: {SUPERFICIE};"
                f" border: 1px solid {BORDE}; border-radius: 4px;"
                " font-size: 11px; color: #1f1f1f; padding: 4px 2px; }"
                "QToolButton:hover { background: #f7f7f7; }"
            )
            b.clicked.connect(lambda _=False, n=numero: self._abrir_cli(n))
            fila.addWidget(b, 1)
        c.addLayout(fila)
        return card

    # ------------------------------------------------------------ acciones --
    def _pintar_horas(self) -> None:
        for hora, b in getattr(self, "_botones_hora", {}).items():
            activa = hora == self.hora_activa
            lleno = bool(self.valores.get(hora))
            b.setText(hora + (" ·" if lleno else ""))
            b.setStyleSheet(
                "QPushButton { border-radius: 4px; font-size: 13px;"
                + (f" background: {ACENTO}; color: #ffffff; border: none;"
                   " font-weight: 600;"
                   if activa else
                   f" background: {SUPERFICIE}; color: {TEXTO};"
                   f" border: 1px solid {BORDE};")
                + " }"
                "QPushButton:hover { background: #f0f6fc; }"
            )

    def _al_editar(self, texto_: str) -> None:
        """Cada edición se guarda en la hora activa: cambiar de hora la conserva."""
        datos = self.valores.setdefault(self.hora_activa, {})
        for clave, campo in self._campos.items():
            datos[clave] = campo.text()
        self._pintar_horas()

    def select_hour(self, hora: str) -> None:
        """Cambia la hora de trabajo: guarda lo escrito y carga lo de la otra."""
        for clave, campo in self._campos.items():
            self.valores.setdefault(self.hora_activa, {})[clave] = campo.text()
        self.hora_activa = hora
        guardado = self.valores.get(hora, {})
        for clave, campo in self._campos.items():
            campo.setText(guardado.get(clave, ""))
        self._pintar_horas()
        subtitulo = self._cab.findChildren(QLabel)[1]
        subtitulo.setText(f"78486 · Central — 27 de marzo de 2026 — {hora}")

    def _abrir_cli(self, numero: str) -> None:
        from PySide6.QtWidgets import QMessageBox

        caja = QMessageBox(self)
        caja.setWindowTitle(f"CLI {numero}")
        caja.setText(f"Módulo CLI {numero}\n24 horas · viento, visibilidad y nubosidad")
        caja.exec()


# ----------------------------------------------------------- 03 Auditoría --
class AuditoriaWin10(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None,
                 **_) -> None:
        super().__init__(parent)
        pagina, col = _base("Auditoría")
        col.addWidget(cabecera("Auditoría", "Central — Septiembre 2026",
                               [("Exportar", False), ("Auditar día", True)],
                               "#d83b01"))

        cuerpo = QWidget()
        cuerpo.setStyleSheet(f"background: {FONDO};")
        cv = QHBoxLayout(cuerpo)
        cv.setContentsMargins(24, 16, 24, 16)
        cv.setSpacing(20)

        # calendario
        izq = QVBoxLayout()
        izq.setSpacing(10)
        titulo = QHBoxLayout()
        titulo.addWidget(texto("Septiembre 2026", 16, 600))
        titulo.addStretch(1)
        for flecha in ("<", ">"):
            b = QPushButton(flecha)
            b.setFixedSize(28, 28)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton {{ background: {SUPERFICIE}; border: 1px solid {BORDE};"
                " border-radius: 4px; font-size: 14px; color: #605e5c; }"
                "QPushButton:hover { background: #f7f7f7; }"
            )
            titulo.addWidget(b)
        izq.addLayout(titulo)

        cal = tarjeta(margenes=(12, 12, 12, 12))
        g = QGridLayout()
        cal.layout().addLayout(g)
        g.setSpacing(4)
        for d, dia in enumerate(("L", "M", "M", "J", "V", "S", "D")):
            rotulo = texto(dia, 12, 600, TENUE)
            rotulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            g.addWidget(rotulo, 0, d)
        for n in range(30):
            fila, columna = 1 + n // 7, n % 7
            marcado = n + 1 in (7, 11, 19)
            seleccionado = n + 1 == 27
            celda = QLabel(str(n + 1))
            celda.setFixedSize(36, 36)
            celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if seleccionado:
                estilo = f"background: {ACENTO}; color: #ffffff;"
            elif marcado:
                estilo = f"background: {MAL_SUAVE}; color: {MAL};"
            elif n + 1 >= 26:
                estilo = f"background: {FONDO}; color: {TENUE};"
            else:
                estilo = f"background: {SUPERFICIE}; color: {TEXTO};"
            celda.setStyleSheet(
                f"QLabel {{ {estilo} font-size: 13px; border-radius: 4px;"
                f" border: 1px solid {BORDE}; }}"
            )
            g.addWidget(celda, fila, columna)
        izq.addWidget(cal)

        leyenda = QHBoxLayout()
        leyenda.setSpacing(12)
        for nombre, color in (("con observación", OK), ("con marcas", MAL),
                              ("sin datos", TENUE)):
            punto = QLabel()
            punto.setFixedSize(8, 8)
            punto.setStyleSheet(f"background: {color}; border-radius: 4px;")
            leyenda.addWidget(punto)
            leyenda.addWidget(texto(nombre, 12, 400, MEDIO))
        leyenda.addStretch(1)
        izq.addLayout(leyenda)
        izq.addStretch(1)
        cv.addLayout(izq)

        # hallazgos
        der = QVBoxLayout()
        der.setSpacing(10)
        der.addWidget(texto("27 de septiembre — 12Z", 16, 600))
        tarjeta_h = tarjeta()
        for campo, valor, nota, color in (
                ("Presión estación", "1017,5 hPa", "coherente con 4PPPP", OK),
                ("Temperatura seca", "31,8 °C", "duplicada en 1snTTT", OK),
                ("Visibilidad", "9999", "sin tiempo presente", MAL),
                ("Nubosidad media", "7/8", "menor a la del grupo N", MAL)):
            tarjeta_h.layout().addWidget(fila_item(campo, nota, valor, color))
        der.addWidget(tarjeta_h)
        der.addStretch(1)
        cv.addLayout(der, 1)
        col.addWidget(con_scroll(cuerpo), 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)


# --------------------------------------------------------- 05 Transformar --
class TransformarWin10(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None,
                 **_) -> None:
        super().__init__(parent)
        pagina, col = _base("Transformar")
        col.addWidget(cabecera("Transformar", "De planillas Excel a SYNOP",
                               [("Analizar", True)], "#ca5010"))
        cuerpo = QWidget()
        cuerpo.setStyleSheet(f"background: {FONDO};")
        cv = QVBoxLayout(cuerpo)
        cv.setContentsMargins(24, 20, 24, 20)
        cv.setSpacing(20)

        zona = QFrame()
        zona.setFixedHeight(140)
        zona.setStyleSheet(
            f"QFrame {{ background: {SUPERFICIE};"
            f" border: 1px dashed {BORDE}; border-radius: 4px; }}"
        )
        z = QVBoxLayout(zona)
        z.setAlignment(Qt.AlignmentFlag.AlignCenter)
        z.setSpacing(4)
        z.addWidget(texto("Arrastrá acá la carpeta del mes", 16, 600),
                    alignment=Qt.AlignmentFlag.AlignCenter)
        z.addWidget(texto("Se detecta estación y período desde los archivos",
                          12, 400, TENUE), alignment=Qt.AlignmentFlag.AlignCenter)
        elegir = boton("Elegir carpeta", True, "#ca5010")
        z.addWidget(elegir, alignment=Qt.AlignmentFlag.AlignCenter)
        cv.addWidget(zona)

        cv.addWidget(etiqueta_seccion("Resultado del análisis", "3 libros"))
        lista = tarjeta()
        for archivo, detalle, resumen, color in (
                ("INDOMET_Estacion_Central_Jun-2025.xlsx", "Central · Junio 2025",
                 "30 días · 17 series", OK),
                ("ONOM_Estacion_Central_ago-2025.xlsx", "Central · Agosto 2025",
                 "31 días · 17 series", OK),
                ("INDOMET_sep-2026_3_estaciones.xlsx",
                 "3 estaciones · Septiembre 2026", "87 días · 17 series", "#ca5010")):
            lista.layout().addWidget(fila_item(archivo, detalle, resumen, color))
        cv.addWidget(lista)

        cv.addWidget(etiqueta_seccion("Registro"))
        consola = QFrame()
        consola.setStyleSheet(
            f"QFrame {{ background: #fafafa; border: 1px solid {BORDE};"
            " border-radius: 4px; }"
        )
        c = QVBoxLayout(consola)
        c.setContentsMargins(12, 10, 12, 10)
        c.setSpacing(3)
        for linea, color in (
                ("› leer carpeta: 3 libros, 118 hojas", TENUE),
                ("› decodificar grupos: 1.884 filas", TENUE),
                ("› validar períodos: la carpeta manda", OK),
                ("› escribir JSON: 3.215 documentos", TENUE),
                ("› listo: 12 s", "#ca5010")):
            lbl = QLabel(linea)
            lbl.setStyleSheet(
                f"font-family: 'Cascadia Mono', 'DejaVu Sans Mono', monospace;"
                f" font-size: 12px; color: {color}; background: transparent;"
                " border: none;"
            )
            c.addWidget(lbl)
        cv.addWidget(consola)
        cv.addStretch(1)
        col.addWidget(con_scroll(cuerpo), 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)


# ------------------------------------------------------- 06 Configuración --
class ConfiguracionWin10(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None,
                 **_) -> None:
        super().__init__(parent)
        pagina, col = _base("Configuración")
        col.addWidget(cabecera("Configuración", "Preferencias y rutas de datos",
                               [("Guardar", True)], "#038387"))
        cuerpo = QWidget()
        cuerpo.setStyleSheet(f"background: {FONDO};")
        cv = QHBoxLayout(cuerpo)
        cv.setContentsMargins(24, 20, 24, 20)
        cv.setSpacing(24)

        # sub-navegación de ajustes (Win10: lista plana, activo en negrita)
        sub = QVBoxLayout()
        sub.setSpacing(2)
        for nombre, activo in (("General", True), ("Datos", False),
                               ("Usuarios", False), ("Acerca de", False)):
            b = QPushButton(nombre)
            b.setFixedHeight(36)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                "QPushButton { text-align: left; border: none; border-radius: 4px;"
                f" padding: 0 12px; font-size: 14px;"
                f" font-weight: {'600' if activo else '400'};"
                f" color: {TEXTO if activo else MEDIO};"
                f" background: {'#ededed' if activo else 'transparent'}; }}"
                "QPushButton:hover {{ background: #f3f3f3; }}"
            )
            sub.addWidget(b)
        sub.addStretch(1)
        cv.addLayout(sub)

        der = QVBoxLayout()
        der.setSpacing(16)
        for seccion, filas in (
                ("General", [("Idioma", "Español (Latinoamérica)", None),
                             ("Tema", "Claro · oscuro según el sistema", None)]),
                ("Datos", [("Carpeta de observaciones", "~/Documentos/OMS/synop", "campo"),
                           ("Carpeta de planillas", "~/Documentos/OMS/RAW", "campo"),
                           ("Sobrescribir al reconvertir", "Reemplaza los JSON", True),
                           ("Mantener respaldo", "Copia antes de escribir", True)]),
                ("Usuarios", [("Sesión activa", "admin@arca.rd — auditor", None)])):
            der.addWidget(texto(seccion, 16, 600))
            caja = tarjeta()
            for rotulo, detalle, estado in filas:
                f = QFrame()
                f.setFixedHeight(60)
                f.setStyleSheet(
                    f"QFrame {{ background: {SUPERFICIE};"
                    f" border-bottom: 1px solid {BORDE}; }}"
                )
                h = QHBoxLayout(f)
                h.setContentsMargins(16, 0, 16, 0)
                c = QVBoxLayout()
                c.setSpacing(1)
                c.addWidget(texto(rotulo, 15, 600))
                c.addWidget(texto(detalle, 12, 400, TENUE))
                h.addLayout(c)
                h.addStretch(1)
                if estado is True:
                    h.addWidget(_toggle(True))
                elif estado == "campo":
                    h.addWidget(texto("Editar", 13, 600, ACENTO))
                caja.layout().addWidget(f)
            der.addWidget(caja)
        der.addStretch(1)
        cv.addLayout(der, 1)
        col.addWidget(con_scroll(cuerpo), 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)


def _toggle(on: bool) -> QCheckBox:
    caja = QCheckBox()
    caja.setChecked(on)
    caja.setFixedSize(40, 20)
    caja.setStyleSheet(
        "QCheckBox::indicator { width: 40px; height: 20px;"
        f" border-radius: 10px; background: {'#0078d4' if on else '#8a8886'};"
        " border: none; }"
    )
    return caja


PANTALLAS = {
    "Panel": PanelWin10,
    "Sinóptico": SinopticoWin10,
    "Auditoría": AuditoriaWin10,
    "Transformar": TransformarWin10,
    "Configuración": ConfiguracionWin10,
}
