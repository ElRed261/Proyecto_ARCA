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
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QProgressBar, QPushButton, QRadioButton, QScrollArea, QToolButton,
    QVBoxLayout, QWidget,
)

from sandbox_ui import win10
from sandbox_ui.elevacion import elevar

# Tokens del kit: única fuente de verdad en `sandbox_ui/win10.py`.
ACENTO = win10.ACENTO
ACENTO_HOVER = win10.ACENTO_HOVER
_PAL = win10.paleta(False)
TEXTO = _PAL["texto"]
MEDIO = _PAL["medio"]
TENUE = _PAL["tenue"]
BORDE = _PAL["borde"]
BORDE_CAMPO = _PAL["borde_campo"]
SUPERFICIE = _PAL["superficie"]
FONDO = _PAL["fondo"]          # blanco: la página
TILE = _PAL["tile"]            # gris de panel/tile
ESC = _PAL["escritorio"]        # gris de celda no editable
BOTON = _PAL["boton"]
BOTON_HOVER = _PAL["boton_hover"]
BORDE_BOTON = _PAL["borde_boton"]
SELECCION = _PAL["seleccion"]
LIGHT = win10.LIGHT      # Windows 10 escribe con peso Light
NORMAL = win10.NORMAL
SEMIBOLD = win10.SEMIBOLD   # sólo Title y el título de un ListView
OK = win10.OK
MAL = win10.MAL
AVISO = win10.AVISO

# Acento por módulo: viene de la paleta de Windows 10 (ver `win10.MODULOS`).
A_PANEL = win10.acento_de("Panel")
#: Azul oscuro del modulo: todas las superficies azules del Sinóptico (nav,
#: primarios, segmentos, encabezados, CLI 3074) usan este tono.
AZUL_ENCABEZADO = "#004578"
A_SINOP = win10.acento_de("Sinóptico")
A_AUDIT = win10.acento_de("Auditoría")
A_RESUMEN = win10.acento_de("Resumen")
A_TRANSFORM = win10.acento_de("Transformar")
A_CONFIG = win10.acento_de("Configuración")

MODULOS = [
    ("Panel", "panel", "Estado global y accesos rápidos"),
    ("Sinóptico", "lista", "Captura de observaciones por hora"),
    ("Auditoría", "calendario", "Revisión y marcas de calidad"),
    ("Resumen", "documento", "Reportes mensuales y exportación"),
    ("Transformar", "transformar", "De planillas Excel a SYNOP"),
    ("Configuración", "ajustes", "Preferencias, rutas y usuarios"),
]

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")


# ------------------------------------------------------------------ kit ----
def _fondo_nombrado(widget: QWidget, nombre: str, color: str = FONDO) -> QWidget:
    """Pinta el fondo con un selector propio, nunca con un `background:` suelto.

    Un `background:` desnudo en un `QWidget` se hereda a **todos** sus hijos y
    pisa la hoja global: así se caían los botones primarios, que quedaban con
    texto blanco sobre el gris de la página. Con selector propio no se filtra.
    """
    widget.setObjectName(nombre)
    widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    widget.setStyleSheet(f"QWidget#{nombre} {{ background: {color}; }}")
    return widget


class Franja(QWidget):
    """Regla corta y centrada, del 60 % del ancho de su celda.

    La franja de borde a borde hacía que todos los encabezados se leyeran como
    una sola tira. Esta mide 40 % menos que la caja de texto que tiene debajo:
    así queda claro a qué campo pertenece cada rótulo y no choca con el del
    costado.
    """

    PROPORCION = 0.6

    def __init__(self, color: str, alto: int = 2, proporcion: float = 0.6,
                 parent=None) -> None:
        super().__init__(parent)
        self.color = color
        self.proporcion = proporcion
        self.setFixedHeight(alto)

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        pintor = QPainter(self)
        ancho = max(8, int(self.width() * self.proporcion))
        x = (self.width() - ancho) // 2
        pintor.fillRect(x, 0, ancho, self.height(), QColor(self.color))
        pintor.end()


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


def boton(t: str, primario: bool = False,
          acento: dict[str, str] | None = None) -> QPushButton:
    """Botón del kit: 32 px, esquina recta. El secundario se viste con la hoja;
    el primario lleva el acento de su módulo."""
    b = QPushButton(t)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFixedHeight(win10.MEDIDAS["boton_alto"])
    if primario:
        b.setObjectName("primario")
        a = acento or A_SINOP
        b.setStyleSheet(
            f"QPushButton {{ background: {a['base']}; border: none;"
            " color: #ffffff; padding: 0 18px; font-size: 15px;"
            " font-weight: 400; }"
            f"QPushButton:hover {{ background: {a['hover']}; }}"
            f"QPushButton:pressed {{ background: {a['presionado']}; }}"
        )
    return b


def cabecera(titulo: str, sub: str, acciones: list[tuple[str, bool]],
             acento: dict[str, str] | None = None) -> QWidget:
    """Cabecera de vista **integrada**: Subheader 34 px Light sobre el blanco.

    No es una franja: no lleva fondo propio, ni alto fijo, ni borde inferior.
    Así deja de leerse como un cuadro aparte y el título pasa a ser parte de la
    página, como en las Guías 1, 9 y 10.
    """
    barra = QWidget()
    h = QHBoxLayout(barra)
    h.setContentsMargins(32, 24, 32, 12)
    h.setSpacing(12)
    col = QVBoxLayout()
    col.setSpacing(2)
    rotulo = texto(titulo, *win10.TIPOS["subheader"], TEXTO)
    rotulo.setObjectName("titulo")
    col.addWidget(rotulo)
    if sub:
        detalle = texto(sub, *win10.TIPOS["caption_alt"], MEDIO)
        detalle.setObjectName("subtitulo")
        col.addWidget(detalle)
    h.addLayout(col)
    h.addStretch(1)
    for etiqueta, primario in acciones:
        h.addWidget(boton(etiqueta, primario, acento),
                    0, Qt.AlignmentFlag.AlignVCenter)
    return barra


def tarjeta(children: list[QWidget] | None = None, spacing: int = 0,
            margenes: tuple[int, int, int, int] = (0, 0, 0, 0),
            fondo: str | None = None) -> QFrame:
    """Panel de la página. `fondo=TILE` lo convierte en tile gris."""
    caja = QFrame()
    caja.setObjectName("card")
    caja.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    caja.setStyleSheet(
        f"QFrame#card {{ background: {fondo or SUPERFICIE}; border: none; }}"
    )
    col = QVBoxLayout(caja)
    col.setContentsMargins(*margenes)
    col.setSpacing(spacing)
    for hijo in children or []:
        col.addWidget(hijo)
    return caja


def fila_item(titulo: str, detalle: str = "", valor: str = "",
              punto: str | None = None) -> QFrame:
    """Fila de ListView del kit: 44 px (una línea) o 63 px (dos líneas).

    Fondo blanco, padding izquierdo 15, **sin** divisoria: la separación la hace
    el hueco de 4 px (Guía 10). Sin chevron: el kit no lo usa.
    """
    f = QFrame()
    f.setObjectName("filaItem")
    f.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    f.setFixedHeight(win10.MEDIDAS["lista_dos_lineas"] if detalle
                     else win10.MEDIDAS["lista_una_linea"])
    f.setStyleSheet(
        f"QFrame#filaItem {{ background: {SUPERFICIE}; border: none; }}"
        f"QFrame#filaItem:hover {{ background: {SELECCION}; }}"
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
    col.addWidget(texto(titulo, *win10.TIPOS["lista_titulo"], TEXTO))
    if detalle:
        col.addWidget(texto(detalle, *win10.TIPOS["lista_detalle"], MEDIO))
    h.addLayout(col)
    h.addStretch(1)
    if valor:
        h.addWidget(texto(valor, *win10.TIPOS["lista_detalle"], MEDIO))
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


def lista_suelta(spacing: int = 4) -> tuple[QWidget, QVBoxLayout]:
    """Contenedor transparente para filas blancas.

    Guía 10: cada fila es una tarjeta blanca separada por un **hueco**, y ese
    hueco tiene que mostrar el gris de la página. Dentro de una `tarjeta()` el
    hueco se ve blanco y las filas vuelven a leerse como una sola tabla.
    """
    caja = QWidget()
    # La página es blanca: el panel que aloja las filas va en gris, así el hueco
    # de 4 px se ve y las filas blancas se leen como tarjetas separadas.
    _fondo_nombrado(caja, "listaSuelta", TILE)
    columna = QVBoxLayout(caja)
    columna.setContentsMargins(0, 0, 0, 0)
    columna.setSpacing(spacing)
    return caja, columna


def con_scroll(contenido: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
    _fondo_nombrado(area.viewport(), "viewportModulo", "transparent")
    area.setWidget(contenido)
    return area


def _base(nombre_modulo: str) -> tuple[QWidget, QVBoxLayout]:
    pagina = QWidget()
    _fondo_nombrado(pagina, "paginaModulo")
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
        col.addWidget(cabecera("Panel principal", "Estado del sistema", [],
                               A_PANEL))

        cuerpo = QWidget()
        _fondo_nombrado(cuerpo, "cuerpoModulo")
        cv = QVBoxLayout(cuerpo)
        cv.setContentsMargins(24, 20, 24, 20)
        cv.setSpacing(20)

        # KPI: cifra en Subheader 34 Light sobre rótulo Caption; el delta es
        # texto de estado, no una pastilla (Windows 10 no usa badges).
        kpis = QHBoxLayout()
        kpis.setSpacing(16)
        for valor, rotulo, delta, color in self._kpis(conn):
            # Tile gris sobre la página blanca: destaca por relleno, no por
            # contraste de fondo.
            caja = tarjeta(margenes=(16, 14, 16, 14), fondo=TILE)
            c = caja.layout()
            c.addWidget(texto(rotulo, *win10.TIPOS["caption"], MEDIO))
            c.addWidget(texto(valor, *win10.TIPOS["subheader"], TEXTO))
            c.addWidget(texto(delta, *win10.TIPOS["caption_alt"], color))
            kpis.addWidget(caja, 1)
        cv.addLayout(kpis)

        cv.addWidget(etiqueta_seccion("Módulos"))
        grilla = QGridLayout()
        grilla.setSpacing(16)
        from sandbox_ui.iconos_win10 import glifo, icono

        for i, (nombre, clave, desc) in enumerate(MODULOS):
            caja = tarjeta(margenes=(16, 14, 16, 14), fondo=TILE)
            caja.setCursor(Qt.CursorShape.PointingHandCursor)
            caja.mousePressEvent = lambda _e, n=nombre: self.navegar.emit(n)
            # Mosaico del kit (Guía 1/9): elevación Depth 4 y glifo MDL2.
            elevar(caja, 4)
            c = caja.layout()
            fila = QHBoxLayout()
            fila.setSpacing(14)
            icono_ql = QLabel()
            icono_ql.setFixedSize(32, 32)
            icono_ql.setAlignment(Qt.AlignmentFlag.AlignCenter)
            glifo_icon = glifo(clave, win10.acento_de(nombre)["base"], 28)
            if glifo_icon is not None:
                icono_ql.setPixmap(glifo_icon.pixmap(28, 28))
            else:
                icono_ql.setPixmap(
                    icono(clave, win10.acento_de(nombre)["base"], 24).pixmap(24, 24))
            fila.addWidget(icono_ql)
            col_t = QVBoxLayout()
            col_t.setSpacing(1)
            col_t.addWidget(texto(nombre, *win10.TIPOS["lista_titulo"], TEXTO))
            col_t.addWidget(texto(desc, *win10.TIPOS["caption"], TENUE))
            fila.addLayout(col_t)
            fila.addStretch(1)
            c.addLayout(fila)
            grilla.addWidget(caja, i // 3, i % 3)
        cv.addLayout(grilla)

        cv.addWidget(etiqueta_seccion("Actividad reciente", "Ver todo"))
        lista = QWidget()
        _fondo_nombrado(lista, "listaTransparente", "transparent")
        lista_l = QVBoxLayout(lista)
        lista_l.setContentsMargins(0, 0, 0, 0)
        lista_l.setSpacing(4)     # Guia 10: las filas se separan por espacio
        for titulo, detalle, hora, color in (
                ("Observación guardada", "Central · 06Z de ayer", "08:41", OK),
                ("Resumen generado", "78486 · Agosto 2025", "09:12", MEDIO),
                ("Planillas convertidas", "Higüero · 27 días", "Ayer 18:40", OK),
                ("Auditoría marcada", "Punta Cana · 3 grupos", "Ayer 16:02", AVISO)):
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
            (str(estaciones), "Estaciones activas", "3 nuevas", OK),
            (str(resumenes), "Resúmenes generados", "este mes", MEDIO),
        ]


# ----------------------------------------------------------- 02 Sinóptico --
class SinopticoWin10(QWidget):
    """Forma y disposición del original (oms_ui/pages/synoptic.py), con el
    vestido de Windows 10.

    izquierda: chip del observador + formulario 16x7 + Cálculos de Estación.
    derecha: Guardar (icono), HORAS DE OBSERVACIÓN, MÓDULOS CLI y NUBOSIDAD
    EXTRA con sus dos grupos 8Ns.
    """

    abrir_cli = Signal(str)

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
            f"78486 · Central — 27 de marzo de 2026 — {self.hora_activa}", [],
            A_SINOP)
        col.addWidget(self._cab)

        cuerpo = QWidget()
        _fondo_nombrado(cuerpo, "cuerpoModulo")
        fila = QHBoxLayout(cuerpo)
        fila.setContentsMargins(24, 16, 16, 16)
        fila.setSpacing(16)

        izq = QWidget()
        _fondo_nombrado(izq, "columnaIzq", "transparent")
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
        _fondo_nombrado(area.viewport(), "viewportModulo", "transparent")
        area.setWidget(izq)
        fila.addWidget(area, 1)

        der = QWidget()
        der.setFixedWidth(232)
        _fondo_nombrado(der, "columnaDer", "transparent")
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
        """Guardar como icono, centrado sobre el riel derecho."""
        from sandbox_ui.iconos_win10 import glifo, icono

        fila = QHBoxLayout()
        fila.setContentsMargins(0, 0, 0, 0)
        b = QPushButton()
        b.setFixedSize(46, 46)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setToolTip("Guardar observación · Ctrl+S")
        b.setIcon(glifo("guardar", A_SINOP["base"], 26)
                  or icono("documento", A_SINOP["base"], 24))
        b.setIconSize(QSize(26, 26))
        b.setStyleSheet(
            "QPushButton { background: #ffffff; border: none; }"
            "QPushButton:hover { background: #f0f6fc; }"
        )
        b.clicked.connect(self.guardar)
        fila.addStretch(1)
        fila.addWidget(b)
        fila.addStretch(1)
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
        # Tarjeta BLANCA con hairline, como la card del Sinóptico real: el fondo
        # de los encabezados NO lleva color; lo único que los resalta es la
        # franja corta del acento debajo de cada rótulo.
        obs = tarjeta(margenes=(16, 14, 16, 16), fondo=SUPERFICIE)
        obs.setStyleSheet(
            f"QFrame#card {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE}; }}"
        )
        caja = obs.layout()

        # Observador: rótulo en versalitas y campo blanco con presencia propia.
        meta = QHBoxLayout()
        meta.setSpacing(12)
        rotulo = QLabel("OBSERVADOR")
        rotulo.setStyleSheet(
            f"background: {AZUL_ENCABEZADO}; color: #ffffff;"
            " font-size: 11px; font-weight: 600; border: none;"
            " letter-spacing: 0.5px; padding: 5px 10px;"
        )
        self.observador = QLineEdit()
        self.observador.setPlaceholderText("Nombre del observador…")
        self.observador.setFixedHeight(win10.MEDIDAS["campo_alto"])
        self.observador.setFixedWidth(260)
        self.observador.setStyleSheet("QLineEdit { font-size: 15px; }")
        self.observador.textEdited.connect(self._al_editar)
        meta.addWidget(rotulo, 0, Qt.AlignmentFlag.AlignVCenter)
        meta.addWidget(self.observador, 0, Qt.AlignmentFlag.AlignVCenter)
        meta.addStretch(1)
        caja.addLayout(meta)
        caja.addSpacing(10)

        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        for c in range(7):
            g.setColumnStretch(c, 1)
        caja.addLayout(g)

        for fila, celdas in self.ENCABEZADOS:
            # Encabezado relleno del acento con letra blanca, como el botón de
            # hora activo: sólido de borde a borde de su celda, sin franja.
            banda = QWidget()
            banda.setObjectName("bandaEncabezado")
            banda.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            banda.setStyleSheet(
                "QWidget#bandaEncabezado { background: transparent; }"
            )
            hb = QHBoxLayout(banda)
            hb.setContentsMargins(0, 0, 0, 0)
            hb.setSpacing(8)
            for rotulo_, span in celdas:
                lbl = QLabel(rotulo_)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl.setWordWrap(True)
                lbl.setStyleSheet(
                    f"background: {AZUL_ENCABEZADO}; color: #ffffff;"
                    " font-size: 12px; font-weight: 600; border: none;"
                    " padding: 5px 2px;"
                )
                hb.addWidget(lbl, span)
            g.addWidget(banda, fila, 0, 1, 7)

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
                        f" background: {ESC}; border: 1px solid #ababab;"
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
                    celda.setStyleSheet("QLineEdit { font-size: 13px; }")
                    celda.textEdited.connect(self._al_editar)
                    self._campos[(fila, c)] = celda
                g.addWidget(celda, fila, c, 1, 4 if (fila, c) == (1, 3) else 1)
        return obs

    def _tarjeta_calculos(self) -> QFrame:
        """Cálculos de Estación con la disposición exacta del Sinóptico real.

        Encabezado de grupos en la fila 0 (sin fondo: sólo la franja corta del
        acento), y debajo pares rótulo/campo en 11 filas como el original:
        columna izquierda Ts/Pr/Th/Tv/Dif/Hr, Presión de la Estación con sus
        cinco pares, P3/P24 con Let./Dif. derivados, y Máx/Mín/LL con su gemela
        de 24 h. Las celdas derivadas llevan la unidad como placeholder.
        """
        calc = tarjeta(margenes=(16, 14, 16, 16), fondo=SUPERFICIE)
        calc.setStyleSheet(
            f"QFrame#card {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE}; }}"
        )
        cg = QGridLayout()
        cg.setHorizontalSpacing(8)
        cg.setVerticalSpacing(6)
        cg.setColumnMinimumWidth(0, 52)
        cg.setColumnMinimumWidth(1, 98)
        cg.setColumnMinimumWidth(2, 112)
        for c in range(3, 7):
            cg.setColumnMinimumWidth(c, 88)
        calc.layout().addLayout(cg)

        def encabezado(columna: int, span: int, titulo: str) -> None:
            caja = QWidget()
            _fondo_nombrado(caja, "encCalc", "transparent")
            v = QVBoxLayout(caja)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(3)
            lbl = QLabel(titulo)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(
                "font-size: 12px; font-weight: 600; color: #3a3a3a;"
                " background: transparent; border: none;"
            )
            v.addWidget(lbl)
            # La franja mide lo que el texto y comparte su centro exacto: el
            # par rótulo/franja queda centrado sobre su columna (o su tramo).
            ancho_texto = QFontMetrics(lbl.font()).horizontalAdvance(titulo)
            regla = Franja(AZUL_ENCABEZADO, proporcion=1.0)
            regla.setFixedWidth(max(8, ancho_texto))
            v.addWidget(regla, 0, Qt.AlignmentFlag.AlignHCenter)
            cg.addWidget(caja, 0, columna, 1, span)

        def rotulo(fila: int, columna: int, texto_: str) -> None:
            # Centrado sobre su columna, como el clabel del main: Dif, Let,
            # LL y demas rotulos viven arriba de su campo, no a la izquierda.
            lbl = QLabel(texto_)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                f"background: {AZUL_ENCABEZADO}; color: #ffffff;"
                " font-size: 12px; font-weight: 600; border: none;"
                " padding: 6px 0;"
            )
            cg.addWidget(lbl, fila, columna)

        def campo(fila: int, columna: int, editable: bool = False,
                  unidad: str = "") -> None:
            celda = QLineEdit()
            celda.setFixedHeight(28)
            celda.setReadOnly(not editable)
            if unidad:
                celda.setPlaceholderText(unidad)
                celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if editable:
                celda.setStyleSheet("QLineEdit { font-size: 13px; }")
            else:
                celda.setStyleSheet(
                    f"QLineEdit {{ background: {ESC}; color: {MEDIO};"
                    " font-size: 12px; }"
                )
            cg.addWidget(celda, fila, columna)

        encabezado(0, 2, "Cálculos de Estación")
        encabezado(2, 1, "Presión de la Estación")
        encabezado(3, 1, "P 3 Horas")
        encabezado(4, 1, "P 24 Horas")
        encabezado(5, 1, "Máx. / Mín.")
        encabezado(6, 1, "Máx. / Mín. 24 H")

        # Columna izquierda: rótulo a la izquierda, campo a la derecha.
        for fila, texto_, editable, unidad in (
                (1, "Ts.", True, ""), (2, "Pr.", False, "°C"),
                (3, "Th.", True, ""), (4, "Tv.", False, "hPa"),
                (5, "Dif.", False, "°C"), (6, "Hr.", False, "%")):
            rotulo(fila, 0, texto_)
            campo(fila, 1, editable, unidad)

        # Presión de la Estación: rótulo arriba, campo debajo (misma columna).
        for fr, fc, texto_, editable, unidad in (
                (1, 2, "Let. Barom.", True, ""), (3, 2, "Correc. Temp.", True, ""),
                (5, 2, "Pres. Est.", True, ""), (7, 2, "Correc. Alt.", True, ""),
                (9, 2, "Pres. NMM", False, "hPa")):
            rotulo(fr, fc, texto_)
            campo(fr + 1, fc, editable, unidad)

        # P 3 Horas y P 24 Horas: el campo va; Let./Dif. se derivan.
        for columna, etiqueta in ((3, "P 3"), (4, "P 24")):
            rotulo(1, columna, etiqueta)
            campo(2, columna, True)
            rotulo(3, columna, "Let.")
            campo(4, columna, False, "hPa")
            rotulo(5, columna, "Dif.")
            campo(6, columna, False, "hPa")

        # Máx./Mín. y su gemela de 24 h.
        for columna, sufijo in ((5, ""), (6, " 24 H")):
            rotulo(1, columna, f"T Máx.{sufijo}")
            campo(2, columna, True)
            rotulo(3, columna, f"T Mín.{sufijo}")
            campo(4, columna, True)
            rotulo(5, columna, f"LL{sufijo}")
            campo(6, columna, True)
        return calc

    def _tarjeta_horas(self) -> QFrame:
        card = tarjeta(margenes=(10, 10, 10, 12), fondo=TILE)
        c = card.layout()
        c.setSpacing(8)
        c.addWidget(self._cabecera_tarjeta("HORAS DE OBSERVACIÓN"))

        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        for indice, hora in enumerate(self.HORAS):
            fila, columna = divmod(indice, 2)
            b = QPushButton(hora)
            b.setFixedHeight(win10.MEDIDAS["segmento_alto"])
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, h=hora: self.select_hour(h))
            self._botones_hora[hora] = b
            g.addWidget(b, fila, columna)
        c.addLayout(g)
        self._pintar_horas()
        return card

    def _tarjeta_cli(self) -> QFrame:
        from sandbox_ui.iconos_win10 import glifo, icono

        card = tarjeta(margenes=(10, 10, 10, 12), fondo=TILE)
        c = card.layout()
        c.setSpacing(8)
        c.addWidget(self._cabecera_tarjeta("MÓDULOS CLI"))

        # Mosaicos del kit: 68x68, icono en el acento del módulo y número
        # debajo. Blancos porque el panel que los aloja es gris.
        fila = QHBoxLayout()
        fila.setSpacing(8)
        for numero in ("3074", "4074", "5074"):
            b = QToolButton()
            b.setText(numero)
            b.setIcon(glifo("pagina", A_SINOP["base"], 24)
                      or icono("documento", A_SINOP["base"], 20))
            b.setIconSize(QSize(24, 24))
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setFixedSize(win10.MEDIDAS["tile_cli"],
                           win10.MEDIDAS["tile_cli"])
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                "QToolButton { background: #ffffff; border: none;"
                " font-size: 11px; color: #000000; padding: 6px 2px; }"
                "QToolButton:hover { background: #e6e6e6; }"
            )
            b.clicked.connect(lambda _=False, n=numero: self._abrir_cli(n))
            fila.addWidget(b, 1)
        c.addLayout(fila)
        return card

    def _tarjeta_extra(self) -> QFrame:
        """NUBOSIDAD EXTRA: los dos grupos 8Ns sueltos del original."""
        card = tarjeta(margenes=(10, 10, 10, 12), fondo=TILE)
        c = card.layout()
        c.setSpacing(6)
        c.addWidget(self._cabecera_tarjeta("NUBOSIDAD EXTRA"))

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
            entrada.setStyleSheet("QLineEdit { font-size: 13px; }")
            entrada.textEdited.connect(self._al_editar)
            self.campos_extra[clave] = entrada
            c.addWidget(entrada)

        # Los dos grupos van siempre activos: no dependen de la fila 10.
        return card

    def _cabecera_tarjeta(self, titulo: str) -> QLabel:
        """Rótulo de sección con la franja de 2 px del acento del módulo.

        Sin fondo propio: el panel ya es gris. La franja es lo que agrupa y lo
        que hace que el rótulo se lea como encabezado y no como un texto suelto.
        """
        banda = QLabel(titulo)
        banda.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #3a3a3a;"
            " background: transparent; letter-spacing: 0.6px;"
            f" border-bottom: 2px solid {A_SINOP['base']};"
            " padding: 0 0 5px 0;"
        )
        return banda

    # ------------------------------------------------------------ acciones --
    def _pintar_horas(self) -> None:
        """Botón de segmento: borde de 1 px y texto de 13 px.

        El borde de 2 px del botón estándar en una caja de 30 px se ve grueso y
        pesado; acá el activo se lee por color, no por grosor de borde.
        """
        for hora, b in getattr(self, "_botones_hora", {}).items():
            activa = hora == self.hora_activa
            lleno = bool(self.valores.get(hora))
            b.setText(hora + (" ·" if lleno else ""))
            if activa:
                b.setStyleSheet(
                    "QPushButton { font-size: 13px; font-weight: 600;"
                    f" background: {A_SINOP['base']}; color: #ffffff;"
                    " border: none; }"
                    f"QPushButton:hover {{ background: {A_SINOP['hover']}; }}"
                )
            else:
                b.setStyleSheet(
                    "QPushButton { font-size: 13px; font-weight: 300;"
                    f" background: {SUPERFICIE}; color: {TEXTO};"
                    f" border: 1px solid {BORDE_CAMPO}; }}"
                    f"QPushButton:hover {{ background: {SELECCION};"
                    " border-color: #999999; }"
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
        """Abre la vista CLI del módulo (3074 / 4074 / 5074)."""
        self.abrir_cli.emit(numero)


# ----------------------------------------------------------- 03 Auditoría --
class AuditoriaWin10(QWidget):
    """Calendario del mes como elemento principal y estaciones a la derecha.

    Sigue el `CalendarView` de Windows 10: grilla **sin bordes**, números
    centrados, anillo del acento en hoy y relleno del acento en el día elegido.
    El punto debajo del número es el estado del día, y su leyenda va al pie.
    """

    DIAS = ("L", "M", "X", "J", "V", "S", "D")
    HOY = 27
    abrir_correccion = Signal()
    ESTACIONES = (
        ("Central", "78486", "ok"),
        ("Higüero", "78482", "ok"),
        ("Punta Cana", "78478", "marca"),
        ("Santiago", "78460", "ok"),
        ("Barahona", "78474", "sin"),
    )

    def __init__(self, conn: sqlite3.Connection | None = None, parent=None,
                 **_) -> None:
        super().__init__(parent)
        self.dia = self.HOY
        self.celdas: dict[int, QLabel] = {}
        self.puntos: dict[int, QLabel] = {}

        pagina, col = _base("Auditoría")
        cab = cabecera(
            "Auditoría", "Central — Septiembre 2026",
            [("Exportar", False), ("Corregir observaciones", True)], A_AUDIT)
        # La acción primaria abre la hoja de corrección.
        cab.findChildren(QPushButton)[-1].clicked.connect(
            self.abrir_correccion.emit)
        col.addWidget(cab)

        cuerpo = QWidget()
        _fondo_nombrado(cuerpo, "cuerpoModulo")
        cv = QVBoxLayout(cuerpo)
        cv.setContentsMargins(32, 4, 32, 24)
        cv.setSpacing(20)

        fila = QHBoxLayout()
        fila.setSpacing(20)
        fila.addWidget(self._calendario(), 1)
        fila.addWidget(self._estaciones())
        cv.addLayout(fila)
        cv.addWidget(self._panel_hallazgos())
        cv.addStretch(1)

        col.addWidget(con_scroll(cuerpo), 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)
        self._elegir_dia(self.dia)

    # ------------------------------------------------------- estructura --
    def _cabecera_seccion(self, titulo: str) -> QLabel:
        lbl = QLabel(titulo)
        lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #3a3a3a;"
            " background: transparent; letter-spacing: 0.6px;"
            f" border-bottom: 2px solid {A_AUDIT['base']};"
            " padding: 0 0 5px 0;"
        )
        return lbl

    def _calendario(self) -> QFrame:
        card = tarjeta(margenes=(20, 16, 20, 16), fondo=TILE)
        c = card.layout()
        c.setSpacing(12)

        fila_titulo = QHBoxLayout()
        fila_titulo.setSpacing(8)
        fila_titulo.addWidget(
            texto("Septiembre 2026", *win10.TIPOS["subheader"], TEXTO))
        fila_titulo.addStretch(1)
        for flecha, delta in (("\u2039", -1), ("\u203a", 1)):
            b = QPushButton(flecha)
            b.setFixedSize(32, 32)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                "QPushButton { background: transparent; border: none;"
                " font-size: 18px; color: #3a3a3a; padding: 0; }"
                "QPushButton:hover { background: #e6e6e6; }"
            )
            b.clicked.connect(lambda _=False, d=delta: self._cambiar_dia(d))
            fila_titulo.addWidget(b)
        c.addLayout(fila_titulo)

        letras = QGridLayout()
        letras.setSpacing(0)
        for i, dia in enumerate(self.DIAS):
            lbl = QLabel(dia)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(
                "font-size: 12px; font-weight: 400; color: #767676;"
                " background: transparent; border: none;"
            )
            letras.addWidget(lbl, 0, i)
        c.addLayout(letras)

        grilla = QGridLayout()
        grilla.setSpacing(0)
        for n in range(30):
            fila, columna = divmod(n, 7)
            grilla.addWidget(self._celda(n + 1), fila, columna)
        c.addLayout(grilla)

        leyenda = QHBoxLayout()
        leyenda.setSpacing(16)
        leyenda.addStretch(1)
        for nombre, color in (("con observación", OK), ("con marcas", MAL),
                              ("sin datos", TENUE)):
            punto = QLabel()
            punto.setFixedSize(6, 6)
            punto.setStyleSheet(f"background: {color}; border-radius: 3px;")
            leyenda.addWidget(punto)
            leyenda.addWidget(
                texto(nombre, *win10.TIPOS["caption"], MEDIO))
        leyenda.addStretch(1)
        c.addSpacing(4)
        c.addLayout(leyenda)
        return card

    def _celda(self, dia: int) -> QWidget:
        # Sin cajas: el círculo es del número, no de la celda (Windows 10).
        caja = QWidget()
        _fondo_nombrado(caja, "celdaDia", "transparent")
        v = QVBoxLayout(caja)
        v.setContentsMargins(0, 8, 0, 8)
        v.setSpacing(3)
        numero = QLabel(str(dia))
        numero.setFixedSize(34, 34)
        numero.setAlignment(Qt.AlignmentFlag.AlignCenter)
        numero.setCursor(Qt.CursorShape.PointingHandCursor)
        numero.mousePressEvent = lambda _e, d=dia: self._elegir_dia(d)
        v.addWidget(numero, 0, Qt.AlignmentFlag.AlignHCenter)
        punto = QLabel()
        punto.setFixedSize(5, 5)
        v.addWidget(punto, 0, Qt.AlignmentFlag.AlignHCenter)
        self.celdas[dia] = numero
        self.puntos[dia] = punto
        return caja

    def _estaciones(self) -> QFrame:
        card = tarjeta(margenes=(14, 12, 14, 14), fondo=TILE)
        card.setFixedWidth(272)
        c = card.layout()
        c.setSpacing(8)
        c.addWidget(self._cabecera_seccion("ESTACIONES"))
        colores = {"ok": OK, "marca": MAL, "sin": TENUE}
        for nombre, codigo, estado in self.ESTACIONES:
            f = QFrame()
            f.setObjectName("filaEstacion")
            f.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            f.setFixedHeight(win10.MEDIDAS["lista_dos_lineas"])
            f.setStyleSheet(
                "QFrame#filaEstacion { background: #ffffff; border: none; }"
                "QFrame#filaEstacion:hover { background: #f0f6fc; }"
            )
            h = QHBoxLayout(f)
            h.setContentsMargins(12, 0, 12, 0)
            h.setSpacing(10)
            punto = QLabel()
            punto.setFixedSize(8, 8)
            punto.setStyleSheet(
                f"background: {colores[estado]}; border-radius: 4px;")
            h.addWidget(punto, 0, Qt.AlignmentFlag.AlignVCenter)
            col = QVBoxLayout()
            col.setSpacing(1)
            col.addWidget(texto(nombre, *win10.TIPOS["lista_titulo"], TEXTO))
            col.addWidget(texto(codigo, *win10.TIPOS["lista_detalle"], MEDIO))
            h.addLayout(col)
            h.addStretch(1)
            c.addWidget(f)
        c.addStretch(1)
        return card

    def _panel_hallazgos(self) -> QFrame:
        card = tarjeta(margenes=(14, 12, 14, 14), fondo=TILE)
        c = card.layout()
        c.setSpacing(8)
        self.titulo_hallazgos = self._cabecera_seccion("HALLAZGOS DEL DÍA")
        c.addWidget(self.titulo_hallazgos)
        self.hallazgos = QWidget()
        _fondo_nombrado(self.hallazgos, "hallazgosTransparente", "transparent")
        self._cuerpo_hallazgos = QVBoxLayout(self.hallazgos)
        self._cuerpo_hallazgos.setContentsMargins(0, 0, 0, 0)
        self._cuerpo_hallazgos.setSpacing(4)
        c.addWidget(self.hallazgos)
        return card

    # ------------------------------------------------------------ datos --
    def _estado_del_dia(self, dia: int) -> tuple[str, str]:
        """Estado de muestra por día: observado, con marcas o sin datos."""
        if dia > 26:
            return "sin datos", TENUE
        if dia in (7, 11, 19):
            return "con marcas", MAL
        return "con observación", OK

    def _hallazgos_del_dia(self, dia: int) -> list[tuple[str, str, str, str]]:
        conforme = self._estado_del_dia(dia)[0] != "con marcas"
        lista = [
            ("Presión estación", "1017,5 hPa", "coherente con el grupo 4PPPP", conforme),
            ("Temperatura seca", "31,8 °C", "duplicada en 1snTTT", conforme),
            ("Visibilidad", "9999", "sin tiempo presente asociado", not conforme),
            ("Nubosidad media", "7/8", "menor a la del grupo N", not conforme),
        ]
        return [(campo, valor, nota, OK if bien else MAL)
                for campo, valor, nota, bien in lista]

    # ---------------------------------------------------------- acciones --
    def _elegir_dia(self, dia: int) -> None:
        self.dia = min(30, max(1, dia))
        for d, numero in self.celdas.items():
            _, color_estado = self._estado_del_dia(d)
            self.puntos[d].setStyleSheet(
                f"background: {color_estado}; border-radius: 2px;")
            elegido = d == self.dia
            fuera = d > 26
            if elegido and d == self.HOY:
                # Hoy y elegido a la vez: relleno del acento con anillo blanco
                # adentro, para que se lean las dos cosas.
                numero.setStyleSheet(
                    f"QLabel {{ background: {A_AUDIT['base']}; color: #ffffff;"
                    " border: 2px solid #ffffff; border-radius: 17px;"
                    " font-size: 15px; font-weight: 600; }"
                )
            elif elegido:
                numero.setStyleSheet(
                    f"QLabel {{ background: {A_AUDIT['base']}; color: #ffffff;"
                    " border: none; border-radius: 17px;"
                    " font-size: 15px; font-weight: 600; }"
                )
            elif d == self.HOY:
                numero.setStyleSheet(
                    "QLabel { background: transparent; color: #000000;"
                    f" border: 2px solid {A_AUDIT['base']}; border-radius: 17px;"
                    " font-size: 15px; font-weight: 600; }"
                )
            else:
                color = "#767676" if fuera else "#000000"
                numero.setStyleSheet(
                    f"QLabel {{ background: transparent; color: {color};"
                    " border: none; border-radius: 17px; font-size: 15px;"
                    " font-weight: 300; }"
                    "QLabel:hover { background: #e6e6e6; }"
                )
        self.titulo_hallazgos.setText(f"HALLAZGOS DEL DÍA {self.dia}")
        while self._cuerpo_hallazgos.count():
            item = self._cuerpo_hallazgos.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for campo, valor, nota, color in self._hallazgos_del_dia(self.dia):
            self._cuerpo_hallazgos.addWidget(fila_item(campo, nota, valor, color))

    def _cambiar_dia(self, delta: int) -> None:
        self._elegir_dia(self.dia + delta)


# --------------------------------------------------------- 05 Transformar --
class TransformarWin10(QWidget):
    def __init__(self, conn: sqlite3.Connection | None = None, parent=None,
                 **_) -> None:
        super().__init__(parent)
        pagina, col = _base("Transformar")
        col.addWidget(cabecera("Transformar", "De planillas Excel a SYNOP",
                               [("Analizar", True)], A_TRANSFORM))
        cuerpo = QWidget()
        _fondo_nombrado(cuerpo, "cuerpoModulo")
        cv = QVBoxLayout(cuerpo)
        cv.setContentsMargins(24, 20, 24, 20)
        cv.setSpacing(20)

        zona = QFrame()
        zona.setFixedHeight(140)
        zona.setObjectName("zonaArrastre")
        zona.setStyleSheet(
            "QFrame#zonaArrastre {"
            f" background: {TILE}; border: 1px dashed {BORDE_CAMPO}; }}"
        )
        z = QVBoxLayout(zona)
        z.setAlignment(Qt.AlignmentFlag.AlignCenter)
        z.setSpacing(4)
        z.addWidget(texto("Arrastrá acá la carpeta del mes", 16, 600),
                    alignment=Qt.AlignmentFlag.AlignCenter)
        z.addWidget(texto("Se detecta estación y período desde los archivos",
                          12, 400, TENUE), alignment=Qt.AlignmentFlag.AlignCenter)
        elegir = boton("Elegir carpeta", True, A_TRANSFORM)
        z.addWidget(elegir, alignment=Qt.AlignmentFlag.AlignCenter)
        cv.addWidget(zona)

        cv.addWidget(etiqueta_seccion("Resultado del análisis", "3 libros"))
        lista, lista_c = lista_suelta()
        for archivo, detalle, resumen, color in (
                ("INDOMET_Estacion_Central_Jun-2025.xlsx", "Central · Junio 2025",
                 "30 días · 17 series", OK),
                ("ONOM_Estacion_Central_ago-2025.xlsx", "Central · Agosto 2025",
                 "31 días · 17 series", OK),
                ("INDOMET_sep-2026_3_estaciones.xlsx",
                 "3 estaciones · Septiembre 2026", "87 días · 17 series", AVISO)):
            lista_c.addWidget(fila_item(archivo, detalle, resumen, color))
        cv.addWidget(lista)

        cv.addWidget(etiqueta_seccion("Registro"))
        consola = QFrame()
        consola.setObjectName("consola")
        consola.setStyleSheet(
            "QFrame#consola {"
            f" background: {TILE}; border: 1px solid {BORDE}; }}"
        )
        c = QVBoxLayout(consola)
        c.setContentsMargins(12, 10, 12, 10)
        c.setSpacing(3)
        for linea, color in (
                ("› leer carpeta: 3 libros, 118 hojas", TENUE),
                ("› decodificar grupos: 1.884 filas", TENUE),
                ("› validar períodos: la carpeta manda", OK),
                ("› escribir JSON: 3.215 documentos", TENUE),
                ("› listo: 12 s", OK)):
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
                               [("Guardar", True)], A_SINOP))  # Guardar: azul (pedido del dueño)
        cuerpo = QWidget()
        _fondo_nombrado(cuerpo, "cuerpoModulo")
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
                "QPushButton:hover { background: #f3f3f3; }"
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
            der.addWidget(texto(seccion, *win10.TIPOS["subtitulo"], TEXTO))
            caja, caja_l = lista_suelta()
            for rotulo, detalle, estado in filas:
                f = QFrame()
                f.setObjectName("filaAjuste")
                f.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                f.setFixedHeight(win10.MEDIDAS["lista_dos_lineas"])
                f.setStyleSheet(
                    f"QFrame#filaAjuste {{ background: {SUPERFICIE};"
                    " border: none; }"
                    f"QFrame#filaAjuste:hover {{ background: {SELECCION}; }}"
                )
                h = QHBoxLayout(f)
                h.setContentsMargins(15, 0, 15, 0)
                c = QVBoxLayout()
                c.setSpacing(1)
                c.addWidget(texto(rotulo, *win10.TIPOS["lista_titulo"], TEXTO))
                c.addWidget(texto(detalle, *win10.TIPOS["lista_detalle"], TENUE))
                h.addLayout(c)
                h.addStretch(1)
                if estado is True:
                    h.addWidget(Toggle(True))
                elif estado == "campo":
                    enlace = texto("Editar", *win10.TIPOS["base"], ACENTO)
                    enlace.setObjectName("hipervinculo")
                    h.addWidget(enlace)
                caja_l.addWidget(f)
            der.addWidget(caja)
        der.addStretch(1)
        cv.addLayout(der, 1)
        col.addWidget(con_scroll(cuerpo), 1)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)


class Toggle(QWidget):
    """Interruptor del kit: 42×21, pastilla completa, bola blanca.

    QCheckBox::indicator no pinta la bola, así que se dibuja con QPainter.
    Encendido: pista en el acento. Apagado: fondo blanco y borde negro de 2 px
    (medido del kit), con la bola a la izquierda.
    """

    ANCHO = win10.MEDIDAS["toggle_ancho"]
    ALTO = win10.MEDIDAS["toggle_alto"]

    def __init__(self, on: bool = False, color: str = ACENTO,
                 parent=None) -> None:
        super().__init__(parent)
        self.on = on
        self.color = color
        self.setFixedSize(self.ANCHO, self.ALTO)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, _e) -> None:  # noqa: N802 - API de Qt
        self.on = not self.on
        self.update()

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        ancho, alto = self.ANCHO, self.ALTO
        radio = alto / 2
        bola = alto - 7
        if self.on:
            pintor.setPen(Qt.PenStyle.NoPen)
            pintor.setBrush(QColor(self.color))
            pintor.drawRoundedRect(0, 0, ancho, alto, radio, radio)
            pintor.setBrush(QColor("#ffffff"))
            pintor.drawEllipse(ancho - bola - 4, 3.5, bola, bola)
        else:
            pintor.setBrush(QColor("#ffffff"))
            pintor.setPen(QColor("#000000"))
            pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
            pluma = pintor.pen()
            pluma.setWidthF(2.0)
            pintor.setPen(pluma)
            pintor.drawRoundedRect(1, 1, ancho - 2, alto - 2, radio - 1, radio - 1)
            pintor.setPen(Qt.PenStyle.NoPen)
            pintor.setBrush(QColor("#000000"))
            pintor.drawEllipse(4, 4, bola, bola)
        pintor.end()


PANTALLAS = {
    "Panel": PanelWin10,
    "Sinóptico": SinopticoWin10,
    "Auditoría": AuditoriaWin10,
    "Transformar": TransformarWin10,
    "Configuración": ConfiguracionWin10,
}
