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

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QToolButton, QVBoxLayout, QWidget,
)

# Tokens del kit de Windows 10 (LIGHT.jpl): negro puro y grises del kit.
ACENTO = "#1974d5"
ACENTO_HOVER = "#106ebe"
TEXTO = "#000000"
MEDIO = "#666666"
TENUE = "#848484"
BORDE = "#cccccc"
BORDE_CAMPO = "#7a7a7a"
SUPERFICIE = "#ffffff"
FONDO = "#f3f3f3"
BOTON = "#cccccc"
BOTON_HOVER = "#999999"
BORDE_BOTON = "#7a7a7a"   # medido en la Guia 7: el borde es OSCURO
SELECCION = "#f0f6fc"
LIGHT = 300      # Windows 10 escribe con peso Light
NORMAL = 400
SEMIBOLD = 600   # sólo el título de un ListView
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
def texto(t: str, size: int = 15, peso: int = LIGHT, color: str = TEXTO,
          wrap: bool = False) -> QLabel:
    """Texto del kit: peso Light por defecto; Semibold sólo donde el kit lo usa."""
    lbl = QLabel(t)
    lbl.setWordWrap(wrap)
    lbl.setStyleSheet(
        f"font-size: {size}px; font-weight: {peso}; color: {color};"
        " background: transparent; border: none; padding: 0;"
    )
    return lbl


def boton(t: str, primario: bool = False, color: str = ACENTO) -> QPushButton:
    """Botón del kit: 32 px, borde de 2 px, esquina recta, texto 15 px."""
    b = QPushButton(t)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFixedHeight(32)
    if primario:
        b.setObjectName("primario")
        b.setStyleSheet(
            f"QPushButton {{ background: {color}; color: #ffffff;"
            f" border: none; padding: 0 18px; font-size: 15px;"
            f" font-weight: {NORMAL}; }}"
            f"QPushButton:hover {{ background: {ACENTO_HOVER}; }}"
            "QPushButton:pressed { background: #0a457f; }"
        )
    else:
        b.setStyleSheet(
            f"QPushButton {{ background: {BOTON}; color: #020202;"
            f" border: 2px solid {BORDE_BOTON}; padding: 0 18px;"
            f" font-size: 15px; font-weight: {NORMAL}; }}"
            f"QPushButton:hover {{ background: {BOTON_HOVER};"
            " border-color: #666666; }"
            "QPushButton:pressed { background: #cccccc; border-color: #1f1f1f; }"
        )
    return b


def cabecera(titulo: str, sub: str, acciones: list[tuple[str, bool]],
             color: str = ACENTO) -> QWidget:
    barra = QWidget()
    barra.setObjectName("headerBar")
    barra.setFixedHeight(60)
    barra.setStyleSheet(
        f"QWidget#headerBar {{ background: {SUPERFICIE};"
        f" border-bottom: 1px solid {BORDE}; }}"
    )
    h = QHBoxLayout(barra)
    h.setContentsMargins(24, 6, 16, 6)
    h.setSpacing(10)
    col = QVBoxLayout()
    col.setSpacing(0)
    col.addWidget(texto(titulo, 24, SEMIBOLD))     # Title: 24 px Semibold
    if sub:
        col.addWidget(texto(sub, 13, NORMAL, MEDIO))
    h.addLayout(col)
    h.addStretch(1)
    for etiqueta, primario in acciones:
        h.addWidget(boton(etiqueta, primario, color))
    return barra


def tarjeta(children: list[QWidget] | None = None, spacing: int = 0,
            margenes: tuple[int, int, int, int] = (0, 0, 0, 0)) -> QFrame:
    caja = QFrame()
    caja.setObjectName("card")
    caja.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    caja.setStyleSheet(
        f"QFrame#card {{ background: {SUPERFICIE}; border: none; }}"
    )
    col = QVBoxLayout(caja)
    col.setContentsMargins(*margenes)
    col.setSpacing(spacing)
    for hijo in children or []:
        col.addWidget(hijo)
    return caja


def fila_item(titulo: str, detalle: str = "", valor: str = "",
              punto: str | None = None) -> QFrame:
    """Fila de ListView del kit: 44 px (una línea) o 63 px (dos líneas),
    fondo blanco, padding izquierdo 15, sin borde entre ítems."""
    f = QFrame()
    f.setObjectName("filaItem")
    f.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    f.setFixedHeight(63 if detalle else 44)
    f.setStyleSheet(
        f"QFrame#filaItem {{ background: {SUPERFICIE}; border: none; }}"
        "QFrame#filaItem:hover { background: #f0f6fc; }"
    )
    h = QHBoxLayout(f)
    h.setContentsMargins(15, 0, 15, 0)
    h.setSpacing(12)
    if punto:
        d = QLabel()
        d.setFixedSize(8, 8)
        d.setStyleSheet(f"background: {punto}; border-radius: 4px;")
        h.addWidget(d)
    col = QVBoxLayout()
    col.setSpacing(1)
    col.addWidget(texto(titulo, 15, SEMIBOLD))      # el kit: Semibold
    if detalle:
        col.addWidget(texto(detalle, 13, NORMAL, MEDIO))  # 9,75 pt #666666
    h.addLayout(col)
    h.addStretch(1)
    if valor:
        h.addWidget(texto(valor, 13, NORMAL, MEDIO))
    h.addWidget(texto("\u203a", 16, LIGHT, TENUE))
    return f


def etiqueta_seccion(titulo: str, extra: str = "") -> QWidget:
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    h.addWidget(texto(titulo, 20, SEMIBOLD))  # Subtitle: Semibold
    if extra:
        h.addStretch(1)
        h.addWidget(texto(extra, 12, NORMAL, TENUE))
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
    navegar = Signal(str)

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
                " font-weight: 600; border-radius: 0; padding: 3px 8px;"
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
            caja.setCursor(Qt.CursorShape.PointingHandCursor)
            caja.mousePressEvent = lambda _e, n=nombre: self.navegar.emit(n)
            c = caja.layout()
            fila = QHBoxLayout()
            fila.setSpacing(12)
            cuadro = QLabel(nombre[0])
            cuadro.setFixedSize(36, 36)
            cuadro.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cuadro.setStyleSheet(
                f"background: {color}; color: #ffffff; font-size: 16px;"
                " font-weight: 600; border-radius: 0;"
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
        lista = QWidget()
        lista.setStyleSheet("background: transparent;")
        lista_l = QVBoxLayout(lista)
        lista_l.setContentsMargins(0, 0, 0, 0)
        lista_l.setSpacing(4)     # Guia 10: las filas se separan por espacio
        for titulo, detalle, hora, color in (
                ("Observación guardada", "Central · 06Z de ayer", "08:41", OK),
                ("Resumen generado", "78486 · Agosto 2025", "09:12", "#8764b8"),
                ("Planillas convertidas", "Higüero · 27 días", "Ayer 18:40", "#ca5010"),
                ("Auditoría marcada", "Punta Cana · 3 grupos", "Ayer 16:02", "#d83b01")):
            lista_l.addWidget(fila_item(titulo, detalle, hora, color))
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
    """Forma y disposición del original (oms_ui/pages/synoptic.py), con el
    vestido de Windows 10.

    izquierda: chip del observador + formulario 16x7 + Cálculos de Estación.
    derecha: Guardar (icono), HORAS DE OBSERVACIÓN, MÓDULOS CLI y NUBOSIDAD
    EXTRA con sus dos grupos 8Ns.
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
        self.observadores: dict[str, str] = {}
        self.extras: dict[str, dict[str, str]] = {}
        self._campos: dict[tuple[int, int], QLineEdit] = {}
        self._botones_hora: dict[str, QPushButton] = {}

        pagina, col = _base("Sinóptico")
        # Sin botón Guardar en la cabecera: la acción vive sobre las horas.
        self._cab = cabecera(
            "Sinóptico",
            f"78486 · Central — 27 de marzo de 2026 — {self.hora_activa}", [])
        col.addWidget(self._cab)

        cuerpo = QWidget()
        cuerpo.setStyleSheet(f"background: {FONDO};")
        fila = QHBoxLayout(cuerpo)
        fila.setContentsMargins(24, 16, 16, 16)
        fila.setSpacing(16)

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

        der = QWidget()
        der.setFixedWidth(216)
        der.setStyleSheet("background: transparent;")
        der_l = QVBoxLayout(der)
        der_l.setContentsMargins(0, 0, 0, 0)
        der_l.setSpacing(12)
        der_l.addLayout(self._fila_guardar())
        der_l.addWidget(self._tarjeta_horas())
        der_l.addWidget(self._tarjeta_cli())
        der_l.addWidget(self._tarjeta_extra())
        der_l.addStretch(1)
        fila.addWidget(der)

        col.addWidget(cuerpo, 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)

        self._prefill_observador(conn, station)

    # ------------------------------------------------------------ guardar --
    def _fila_guardar(self) -> QHBoxLayout:
        """El Guardar como icono, arriba de las horas (lenguaje de Windows)."""
        from sandbox_ui.iconos_win10 import glifo, icono

        fila = QHBoxLayout()
        fila.setContentsMargins(0, 0, 0, 0)
        b = QPushButton()
        b.setFixedSize(32, 32)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setToolTip("Guardar observación · Ctrl+S")
        b.setIcon(glifo("guardar", TEXTO, 22) or icono("documento", TEXTO, 20))
        b.setIconSize(QSize(20, 20))
        b.setStyleSheet(
            f"QPushButton {{ background: {SUPERFICIE};"
            f" border: 1px solid #ababab; }}"
            "QPushButton:hover { background: #f0f6fc; border-color: #1974d5; }"
        )
        b.clicked.connect(self.guardar)
        fila.addStretch(1)
        fila.addWidget(b)
        self.boton_guardar = b
        return fila

    def guardar(self) -> None:
        """Guarda lo escrito en la hora activa y lo marca en el selector."""
        self._al_editar("")
        subtitulo = self._cab.findChildren(QLabel)[1]
        subtitulo.setText(
            f"78486 · Central — 27 de marzo de 2026 — {self.hora_activa}"
            " · guardado")
        self.boton_guardar.setStyleSheet(
            f"QPushButton {{ background: {SUPERFICIE};"
            f" border: 1px solid #107c10; }}"
        )

    # ---------------------------------------------------------- tarjetas --
    def _tarjeta_formulario(self) -> QFrame:
        obs = tarjeta(margenes=(16, 14, 16, 16))
        caja = obs.layout()

        # chip del observador: rótulo + campo, como el original
        meta = QHBoxLayout()
        meta.setSpacing(10)
        rotulo = QLabel("Observador")
        rotulo.setFixedWidth(96)
        rotulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rotulo.setStyleSheet(
            f"font-size: 15px; font-weight: {NORMAL}; color: {TEXTO};"
            " background: transparent; border: none;"
        )
        self.observador = QLineEdit()
        self.observador.setPlaceholderText("Nombre del Observador…")
        self.observador.setFixedHeight(32)
        self.observador.setStyleSheet(
            f"QLineEdit {{ background: {SUPERFICIE}; border: 1px solid #ababab;"
            " padding: 0 8px; font-size: 15px; }"
            f"QLineEdit:focus {{ border: 1px solid #ababab; border-bottom: 2px solid #0078d7; }}"
        )
        self.observador.textEdited.connect(self._al_editar)
        meta.addWidget(rotulo)
        meta.addWidget(self.observador, 1)
        caja.addLayout(meta)

        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        for c in range(7):
            g.setColumnStretch(c, 1)
        caja.addLayout(g)

        for fila, celdas in self.ENCABEZADOS:
            columna = 0
            for rotulo_, span in celdas:
                lbl = QLabel(rotulo_)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl.setStyleSheet(
                    f"font-size: 12px; font-weight: 600; color: {MEDIO};"
                    " background: transparent; border: none; padding-bottom: 1px;"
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
                        f" background: {FONDO}; border: 1px solid #ababab;"
                    )
                elif (fila, c) in ((1, 2), (1, 3)):
                    celda = QLabel("Central" if c == 2 else "27/03/2026")
                    celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    celda.setFixedHeight(32)
                    celda.setStyleSheet(
                        f"font-size: 13px; color: {TEXTO};"
                        f" background: {SUPERFICIE}; border: 1px solid #ababab;"
                    )
                else:
                    celda = QLineEdit()
                    celda.setFixedHeight(32)
                    celda.setStyleSheet(
                        f"QLineEdit {{ background: {SUPERFICIE};"
                        f" border: 1px solid #ababab; padding: 4px 6px;"
                        " font-size: 13px; }"
                        f"QLineEdit:focus {{ border: 1px solid #ababab; border-bottom: 2px solid #0078d7; }}"
                    )
                    celda.textEdited.connect(self._al_editar)
                    self._campos[(fila, c)] = celda
                g.addWidget(celda, fila, c, 1, 4 if (fila, c) == (1, 3) else 1)
        return obs

    def _tarjeta_calculos(self) -> QFrame:
        """Sin abismos: las columnas de rótulo y valor van pegadas y con ancho
        fijo; el resto del ancho se reparte entre presión, P3, P24 y máximos."""
        calc = tarjeta(margenes=(16, 14, 16, 16))
        cg = QGridLayout()
        cg.setHorizontalSpacing(6)
        cg.setVerticalSpacing(6)
        cg.setColumnStretch(0, 0)
        cg.setColumnStretch(1, 0)
        cg.setColumnMinimumWidth(0, 92)
        cg.setColumnMinimumWidth(1, 104)
        cg.setColumnMinimumWidth(2, 136)
        for c in range(2, 7):
            cg.setColumnStretch(c, 1)
        calc.layout().addLayout(cg)

        for fila, columna, span, titulo in self.CALC_CABECERAS:
            lbl = QLabel(titulo)
            lbl.setAlignment(Qt.AlignmentFlag.AlignLeft
                             | Qt.AlignmentFlag.AlignVCenter
                             if titulo == "Cálculos de Estación"
                             else Qt.AlignmentFlag.AlignCenter)
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                f"font-size: 12px; font-weight: 600; color: {MEDIO};"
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
                f" border: 1px solid #ababab; font-size: 13px;"
                " padding: 2px 6px; }"
                f"QLineEdit:focus {{ border: 1px solid #ababab; border-bottom: 2px solid #0078d7; }}"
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
        card = tarjeta(margenes=(8, 0, 8, 8))
        c = card.layout()
        c.setSpacing(6)
        c.addLayout(self._cabecera_tarjeta("HORAS DE OBSERVACIÓN"))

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
        from sandbox_ui.iconos_win10 import glifo, icono

        card = tarjeta(margenes=(8, 0, 8, 8))
        c = card.layout()
        c.setSpacing(6)
        c.addLayout(self._cabecera_tarjeta("MÓDULOS CLI"))

        fila = QHBoxLayout()
        fila.setSpacing(8)
        for numero in ("3074", "4074", "5074"):
            b = QToolButton()
            b.setText(numero)
            b.setIcon(glifo("pagina", MEDIO, 24)
                      or icono("documento", MEDIO, 20))
            b.setIconSize(QSize(20, 20))
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setFixedHeight(58)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QToolButton {{ background: {SUPERFICIE};"
                f" border: 1px solid #ababab; font-size: 11px;"
                " color: #1f1f1f; padding: 4px 2px; }"
                "QToolButton:hover { background: #f0f6fc; border-color: #1974d5; }"
            )
            b.clicked.connect(lambda _=False, n=numero: self._abrir_cli(n))
            fila.addWidget(b, 1)
        c.addLayout(fila)
        return card

    def _tarjeta_extra(self) -> QFrame:
        """NUBOSIDAD EXTRA: los dos grupos 8Ns sueltos del original."""
        card = tarjeta(margenes=(8, 0, 8, 8))
        c = card.layout()
        c.setSpacing(4)
        c.addLayout(self._cabecera_tarjeta("NUBOSIDAD EXTRA"))

        self.campos_extra: dict[str, QLineEdit] = {}
        for clave, etiqueta in (("extra_8ns_1", "8NsChshs"),
                                ("extra_8ns_2", "8NsChshs")):
            lbl = QLabel(etiqueta)
            lbl.setStyleSheet(
                f"font-size: 11px; font-weight: 600; color: {TENUE};"
                " background: transparent; border: none;"
            )
            c.addWidget(lbl)
            entrada = QLineEdit()
            entrada.setFixedHeight(28)
            entrada.setPlaceholderText("8NsChshs")
            entrada.setStyleSheet(
                f"QLineEdit {{ background: {SUPERFICIE};"
                f" border: 1px solid #ababab; font-size: 13px;"
                " padding: 2px 6px; }"
                f"QLineEdit:focus {{ border: 1px solid #ababab; border-bottom: 2px solid #0078d7; }}"
            )
            entrada.textEdited.connect(self._al_editar)
            self.campos_extra[clave] = entrada
            c.addWidget(entrada)

        # Los dos grupos van siempre activos: no dependen de la fila 10.
        return card

    def _cabecera_tarjeta(self, titulo: str) -> QHBoxLayout:
        """Banda de sección de Windows: fondo gris, mayúsculas espaciadas.

        Antes era un punto de color + texto: eso es lenguaje web. Windows usa
        una banda con hairline arriba y abajo.
        """
        banda = QLabel(titulo)
        banda.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #605e5c;"
            " background: #f2f2f2; border-top: 1px solid #e6e6e6;"
            " border-bottom: 1px solid #e6e6e6; padding: 4px 6px;"
        )
        fila = QHBoxLayout()
        fila.setContentsMargins(-10, -8, -10, 0)
        fila.addWidget(banda)
        return fila

    # ------------------------------------------------------------ acciones --
    def _pintar_horas(self) -> None:
        for hora, b in getattr(self, "_botones_hora", {}).items():
            activa = hora == self.hora_activa
            lleno = bool(self.valores.get(hora))
            b.setText(hora + (" ·" if lleno else ""))
            b.setStyleSheet(
                f"QPushButton {{ font-size: 15px; font-weight: {NORMAL};"
                + (f" background: {ACENTO}; color: #ffffff; border: none;"
                   if activa else
                   f" background: {BOTON}; color: #020202;"
                   f" border: 2px solid {BORDE_BOTON};")
                + " }"
                f"QPushButton:hover {{ background: {BOTON_HOVER};"
                " border-color: #666666; }}"
            )

    def _al_editar(self, _texto: str = "") -> None:
        datos = self.valores.setdefault(self.hora_activa, {})
        for clave, campo in self._campos.items():
            datos[clave] = campo.text()
        self.extras[self.hora_activa] = {
            k: c.text() for k, c in getattr(self, "campos_extra", {}).items()}
        self.observadores[self.hora_activa] = self.observador.text()
        self._pintar_horas()

    def _prefill_observador(self, conn, station) -> None:
        """Prefill del nombre recordado para la estación; si no hay, vacío."""
        nombre = ""
        try:
            from oms_core.services import synoptic as servicio

            if conn is not None and station:
                nombre = servicio.observer_for(conn, str(station)) or ""
        except Exception:  # noqa: BLE001 - el sandbox no se rompe por el prefill
            nombre = ""
        self.observador.setText(nombre)
        self.observadores[self.hora_activa] = nombre

    def select_hour(self, hora: str) -> None:
        """Cambia de hora: guarda lo escrito y carga lo de la otra."""
        self._al_editar()
        self.hora_activa = hora
        guardado = self.valores.get(hora, {})
        for clave, campo in self._campos.items():
            campo.setText(guardado.get(clave, ""))
        extra = self.extras.get(hora, {})
        for clave, campo in getattr(self, "campos_extra", {}).items():
            campo.setText(extra.get(clave, ""))
        self.observador.setText(self.observadores.get(hora, ""))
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
    """Calendario y hallazgos reactivos: se cambia de día con las flechas o
    haciendo clic en una celda, y el panel de hallazgos responde."""

    def __init__(self, conn: sqlite3.Connection | None = None, parent=None,
                 **_) -> None:
        super().__init__(parent)
        self.dia = 27
        self.celdas: dict[int, QLabel] = {}
        self.titulos_hallazgo: QLabel | None = None
        pagina, col = _base("Auditoría")
        col.addWidget(cabecera("Auditoría", "Central — Septiembre 2026",
                               [("Exportar", False), ("Auditar día", True)],
                               "#d83b01"))

        cuerpo = QWidget()
        cuerpo.setStyleSheet(f"background: {FONDO};")
        cv = QHBoxLayout(cuerpo)
        cv.setContentsMargins(24, 16, 24, 16)
        cv.setSpacing(20)

        izq = QVBoxLayout()
        izq.setSpacing(10)
        titulo = QHBoxLayout()
        titulo.addWidget(texto("Septiembre 2026", 16, 600))
        titulo.addStretch(1)
        for texto_flecha, delta in (("<", -1), (">", 1)):
            b = QPushButton(texto_flecha)
            b.setFixedSize(28, 28)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton {{ background: #e1e1e1; border: 1px solid #ababab;"
                " padding: 0; font-size: 14px; color: #1f1f1f; }"
                "QPushButton:hover { background: #e5f1fb; border-color: #0078d7; }"
            )
            b.clicked.connect(lambda _=False, d=delta: self._cambiar_dia(d))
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
            celda = QLabel(str(n + 1))
            celda.setFixedSize(36, 36)
            celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
            celda.setCursor(Qt.CursorShape.PointingHandCursor)
            celda.mousePressEvent = lambda _e, d=n + 1: self._elegir_dia(d)
            self.celdas[n + 1] = celda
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

        der = QVBoxLayout()
        der.setSpacing(10)
        self.titulo_dia = texto("", 16, 600)
        der.addWidget(self.titulo_dia)
        self.hallazgos = QWidget()
        self.hallazgos.setStyleSheet("background: transparent;")
        self._cuerpo_hallazgos = QVBoxLayout(self.hallazgos)
        self._cuerpo_hallazgos.setContentsMargins(0, 0, 0, 0)
        self._cuerpo_hallazgos.setSpacing(4)
        der.addWidget(self.hallazgos)
        der.addStretch(1)
        cv.addLayout(der, 1)
        col.addWidget(con_scroll(cuerpo), 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)
        self._elegir_dia(self.dia)

    def _estado_del_dia(self, dia: int) -> tuple[str, str]:
        """Estado de muestra por día: observado, con marcas o sin datos."""
        if dia > 26:
            return "sin datos", TENUE
        if dia in (7, 11, 19):
            return "con marcas", MAL
        return "con observación", OK

    def _hallazgos_del_dia(self, dia: int) -> list[tuple[str, str, str, str]]:
        ok = self._estado_del_dia(dia)[0] != "con marcas"
        base_ok = (OK, "coherente", True)
        lista = [
            ("Presión estación", "1017,5 hPa", "coherente con el grupo 4PPPP", ok),
            ("Temperatura seca", "31,8 °C", "duplicada en 1snTTT", ok),
            ("Visibilidad", "9999", "sin tiempo presente asociado", not ok),
            ("Nubosidad media", "7/8", "menor a la del grupo N", not ok),
        ]
        salida = []
        for campo, valor, nota, bien in lista:
            color = OK if bien else MAL
            salida.append((campo, valor, nota, color))
        return salida

    def _elegir_dia(self, dia: int) -> None:
        self.dia = dia
        for d, celda in self.celdas.items():
            marcado = d in (7, 11, 19)
            if d == self.dia:
                estilo = f"background: {ACENTO}; color: #ffffff;"
            elif marcado:
                estilo = f"background: {MAL_SUAVE}; color: {MAL};"
            elif d > 26:
                estilo = f"background: {FONDO}; color: {TENUE};"
            else:
                estilo = f"background: {SUPERFICIE}; color: {TEXTO};"
            celda.setStyleSheet(
                f"QLabel {{ {estilo} font-size: 13px;"
                f" border: 1px solid #ababab; }}"
            )
        self.titulo_dia.setText(f"{self.dia} de septiembre — 12Z")
        while self._cuerpo_hallazgos.count():
            item = self._cuerpo_hallazgos.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for campo, valor, nota, color in self._hallazgos_del_dia(self.dia):
            self._cuerpo_hallazgos.addWidget(
                fila_item(campo, nota, valor, color))

    def _cambiar_dia(self, delta: int) -> None:
        nuevo = min(30, max(1, self.dia + delta))
        self._elegir_dia(nuevo)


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
            f" border: 1px dashed {BORDE}; border-radius: 0; }}"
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
            f"QFrame {{ background: #fafafa; border: 1px solid #ababab;"
            " border-radius: 0; }"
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
                "QPushButton { text-align: left; border: none; border-radius: 0;"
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
                    h.addWidget(Toggle(True))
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


class Toggle(QWidget):
    """Interruptor de Windows 10 dibujado con QPainter.

    QCheckBox::indicator no pinta la bola: era una pastilla pelada. La pista
    azul/gris y la bola blanca salen del kit.
    """

    def __init__(self, on: bool = False, color: str = ACENTO,
                 parent=None) -> None:
        super().__init__(parent)
        self.on = on
        self.color = color
        self.setFixedSize(40, 20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, _e) -> None:  # noqa: N802 - API de Qt
        self.on = not self.on
        self.update()

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.setPen(Qt.PenStyle.NoPen)
        pintor.setBrush(QColor(self.color if self.on else "#8a8886"))
        pintor.drawRoundedRect(0, 0, 40, 20, 10, 10)
        pintor.setBrush(QColor("#ffffff"))
        pintor.drawEllipse(22 if self.on else 2, 2, 16, 16)
        pintor.end()


PANTALLAS = {
    "Panel": PanelWin10,
    "Sinóptico": SinopticoWin10,
    "Auditoría": AuditoriaWin10,
    "Transformar": TransformarWin10,
    "Configuración": ConfiguracionWin10,
}
