"""Las tres vistas CLI en lenguaje Windows 10.

La **forma** viene de las páginas reales (`oms_ui/pages/cli3074.py`,
`cli4074.py`, `cli5074.py`): mismo orden de grupos, mismas etiquetas literales,
mismas 24 filas de hora y los mismos campos derivados de sólo lectura.

El vestido es el del sandbox: página blanca, paneles grises, franjas cortas del
acento del módulo y celdas blancas de 1 px.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from sandbox_ui import win10
from sandbox_ui.pages_win10 import (
    A_SINOP, BORDE, BORDE_CAMPO, ESC, FONDO, Franja, LIGHT, MEDIO, SELECCION,
    SUPERFICIE, TEXTO, TILE, _fondo_nombrado, texto,
)

HORAS = ("06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z")
#: Las filas SYNOP caen cada tres: 2, 5, 8, …
FILAS_PRINCIPALES = tuple(r for r in range(1, 25) if (r - 2) % 3 == 0)

#: (grupo, rótulo de columna, ancho mínimo, sólo lectura)
COLUMNAS_3074 = [
    ("PRESIÓN (hPa)", "Esta.", 62, False),
    ("PRESIÓN (hPa)", "NMM", 62, False),
    ("PRESIÓN (hPa)", "Altímetro", 62, False),
    ("3 H. TEND.", "C.A.R", 62, False),
    ("3 H. TEND.", "Dif", 62, False),
    ("TEMPERATURA", "SECO", 62, False),
    ("TEMPERATURA", "HÚMEDO", 62, False),
    ("HUMEDAD", "PTO R (°C)", 62, True),
    ("HUMEDAD", "T VAP (hPa)", 62, True),
    ("HUMEDAD", "HR %", 62, True),
    ("VIENTO", "DIR (16P)", 62, False),
    ("VIENTO", "VEL (m/s)", 62, False),
    ("VISIBILIDAD (km)", "", 62, False),
    ("T. PRES.", "", 62, False),
    ("FENÓMENOS", "GR", 32, False),
    ("FENÓMENOS", "SQ", 32, False),
    ("FENÓMENOS", "FG", 32, False),
    ("FENÓMENOS", "TS", 32, False),
    ("FENÓMENOS", "LT", 32, False),
    ("FENÓMENOS", "RD", 32, False),
    ("FENÓMENOS", "DS", 32, False),
    ("FENÓMENOS", "HZ", 32, False),
    ("FENÓMENOS", "FG", 32, False),
    ("FENÓMENOS", "FC", 32, False),
    ("OBS.", "", 62, False),
]

COLUMNAS_4074 = [
    ("N", "", 46, False),
    ("CÚMULONIMBOS", "Cant", 46, False),
    ("CÚMULONIMBOS", "Tipo", 46, False),
    ("CÚMULONIMBOS", "Altura", 46, False),
    ("NUBES BAJAS (CL)", "Cant", 46, False),
    ("NUBES BAJAS (CL)", "Tipo", 46, False),
    ("NUBES BAJAS (CL)", "Dir", 46, False),
    ("NUBES BAJAS (CL)", "Altura", 46, False),
    ("TOTAL", "", 46, False),
    ("NUBES MEDIAS (CM)", "Cant", 46, False),
    ("NUBES MEDIAS (CM)", "Tipo", 46, False),
    ("NUBES MEDIAS (CM)", "Dir", 46, False),
    ("NUBES MEDIAS (CM)", "Altura", 46, False),
    ("TOTAL", "", 46, False),
    ("NUBES ALTAS (CH)", "Cant", 46, False),
    ("NUBES ALTAS (CH)", "Tipo", 46, False),
    ("NUBES ALTAS (CH)", "Dir", 46, False),
    ("NUBES ALTAS (CH)", "Altura", 46, False),
    ("TOTAL", "", 46, False),
    ("LLUVIA 6H (mm)", "", 46, False),
    ("TEMPS.", "Máx", 46, False),
    ("TEMPS.", "Mín", 46, False),
    ("EST. SUELO", "", 46, False),
    ("OBS.", "", 46, False),
]

TITULOS = {
    "3074": "CLI 3074 · Observaciones de superficie",
    "4074": "CLI 4074 · Nubosidad y temperatura",
    "5074": "CLI 5074 · Observaciones extremas y fenómenos",
}

COLUMNAS_DE = {"3074": COLUMNAS_3074, "4074": COLUMNAS_4074}


def _mezclar(base: str, objetivo: str, t: float) -> str:
    b, o = base.lstrip("#"), objetivo.lstrip("#")
    r = [round(int(b[i:i + 2], 16) + (int(o[i:i + 2], 16) - int(b[i:i + 2], 16)) * t)
         for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(max(0, min(255, c)) for c in r)


#: Color característico de cada CLI, de la paleta de Windows 10:
#: 3074 azul (Default Blue), 4074 verde claro (Mint Light), 5074 rojo (Red).
ACENTOS_CLI = {
    "3074": {"base": "#004578", "hover": "#1f5a86", "presionado": "#003a64"},
    "4074": {"base": "#00b294", "hover": "#29bfa5", "presionado": "#00967c"},
    "5074": {"base": "#e81123", "hover": "#ec3346", "presionado": "#c20e1e"},
}


class CasillaFenomeno(QWidget):
    """Casilla de fenómeno de 20×20 pintada con QPainter.

    Con `QCheckBox` + imagen PNG el indicador marcado se veía más grande y
    desplazado: la imagen no encaja en el hueco y al marcar «saltaba». Acá el
    widget mide siempre 20×20 y al marcar sólo cambia el relleno y la tilde,
    dibujados dentro del mismo rectángulo.
    """

    LADO = 20

    def __init__(self, acento: str, nombre: str = "", parent=None) -> None:
        super().__init__(parent)
        self.acento = acento
        self.marcada = False
        self.setFixedSize(self.LADO, self.LADO)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if nombre:
            self.setAccessibleName(nombre)
            self.setToolTip(nombre)

    def mousePressEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        self.marcada = not self.marcada
        self.update()

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.marcada:
            pintor.setPen(Qt.PenStyle.NoPen)
            pintor.setBrush(QColor(self.acento))
            pintor.drawRect(0, 0, self.LADO, self.LADO)
            pluma = QPen(QColor("#ffffff"))
            pluma.setWidthF(2.0)
            pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
            pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            pintor.setPen(pluma)
            pintor.setBrush(Qt.BrushStyle.NoBrush)
            tilde = QPainterPath(QPointF(4.4, 10.6))
            tilde.lineTo(QPointF(8.4, 14.6))
            tilde.lineTo(QPointF(15.6, 5.8))
            pintor.drawPath(tilde)
        else:
            pluma = QPen(QColor("#7a7a7a"))
            pluma.setWidthF(1.0)
            pintor.setPen(pluma)
            pintor.setBrush(QColor("#ffffff"))
            pintor.drawRect(0.5, 0.5, self.LADO - 1, self.LADO - 1)
        pintor.end()


# ------------------------------------------------------------- piezas ------
def _celda(ancho: int, solo_lectura: bool, principal: bool,
           acento: dict | None = None) -> QLineEdit:
    campo = QLineEdit()
    campo.setFixedHeight(26)
    campo.setReadOnly(solo_lectura)
    if ancho:
        campo.setFixedWidth(ancho)
    a = acento or ACENTOS_CLI["3074"]
    if solo_lectura:
        fondo = ESC
    elif principal:
        fondo = _mezclar(a["base"], "#ffffff", 0.88)
    else:
        fondo = SUPERFICIE
    campo.setStyleSheet(
        f"QLineEdit {{ background: {fondo}; border: 1px solid {BORDE_CAMPO};"
        " padding: 0 4px; font-size: 12px; }"
        f"QLineEdit:focus {{ border: 1px solid {a['base']}; }}"
    )
    return campo


def _rotulo_columna(etiqueta: str, acento: str) -> QWidget:
    caja = QWidget()
    _fondo_nombrado(caja, "rotuloCli", "transparent")
    v = QVBoxLayout(caja)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(2)
    lbl = QLabel(etiqueta)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setStyleSheet(
        "font-size: 11px; font-weight: 600; color: #3a3a3a;"
        " background: transparent; border: none;"
    )
    v.addWidget(lbl)
    v.addWidget(Franja(acento, alto=2))
    return caja


def _grupo(etiqueta: str) -> QLabel:
    lbl = QLabel(etiqueta)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setStyleSheet(
        "font-size: 10px; font-weight: 600; color: #848484;"
        " background: transparent; border: none; letter-spacing: 0.5px;"
    )
    return lbl


# --------------------------------------------------------------- página ----
class CliWin10(QWidget):
    """Una vista CLI: cabecera, metadatos y la grilla de 24 horas."""

    volver = Signal()
    cambiar_cli = Signal(str)

    def __init__(self, numero: str = "3074", conn=None, parent=None,
                 **_) -> None:
        super().__init__(parent)
        self.numero = numero
        self.acento = ACENTOS_CLI[numero]
        self.hora_activa = "12Z"
        self._botones_hora: dict[str, QPushButton] = {}

        pagina = QWidget()
        _fondo_nombrado(pagina, "paginaCli", FONDO)
        col = QVBoxLayout(pagina)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        col.addWidget(self._cabecera())
        cuerpo = QWidget()
        _fondo_nombrado(cuerpo, "cuerpoCli", FONDO)
        cv = QVBoxLayout(cuerpo)
        cv.setContentsMargins(32, 4, 32, 24)
        cv.setSpacing(16)
        cv.addWidget(self._meta())
        cv.addWidget(self._grilla(), 1)
        col.addWidget(cuerpo, 1)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)

    # ------------------------------------------------------ cabecera ----
    def _cabecera(self) -> QWidget:
        barra = QWidget()
        _fondo_nombrado(barra, "cabeceraCli", FONDO)
        h = QHBoxLayout(barra)
        h.setContentsMargins(32, 16, 32, 8)
        h.setSpacing(10)

        atras = QPushButton("\u2039")
        atras.setFixedSize(32, 32)
        atras.setCursor(Qt.CursorShape.PointingHandCursor)
        atras.setToolTip("Volver al Sinóptico")
        atras.setStyleSheet(
            "QPushButton { background: transparent; border: none;"
            " font-size: 18px; color: #3a3a3a; padding: 0; }"
            "QPushButton:hover { background: #e6e6e6; }"
        )
        atras.clicked.connect(self.volver.emit)
        h.addWidget(atras, 0, Qt.AlignmentFlag.AlignVCenter)

        titulo = texto(TITULOS[self.numero], 18, LIGHT, TEXTO)
        h.addWidget(titulo, 0, Qt.AlignmentFlag.AlignVCenter)
        h.addStretch(1)

        # Pestañas de CLI y horas: el mismo control de segmento que el Sinóptico.
        for clave in ("3074", "4074", "5074"):
            b = QPushButton(clave)
            b.setFixedHeight(win10.MEDIDAS["segmento_alto"])
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            activa = clave == self.numero
            b.setStyleSheet(self._segmento_qss(activa))
            b.clicked.connect(lambda _=False, c=clave: self.cambiar_cli.emit(c))
            h.addWidget(b)

        ver = QLabel("VER HORA SYNOP:")
        ver.setStyleSheet(
            "font-size: 10px; font-weight: 600; color: #848484;"
            " background: transparent; letter-spacing: 0.5px;"
        )
        h.addWidget(ver, 0, Qt.AlignmentFlag.AlignVCenter)

        fila_h = QHBoxLayout()
        fila_h.setSpacing(4)
        for hora in HORAS:
            b = QPushButton(hora)
            b.setFixedHeight(win10.MEDIDAS["segmento_alto"])
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, x=hora: self._elegir_hora(x))
            self._botones_hora[hora] = b
            fila_h.addWidget(b)
        h.addLayout(fila_h)

        self._pintar_horas()
        return barra

    def _segmento_qss(self, activa: bool) -> str:
        if activa:
            return (
                "QPushButton { font-size: 11px; font-weight: 600;"
                f" background: {self.acento['base']}; color: #ffffff;"
                " border: none; padding: 0 8px; }"
            )
        return (
            "QPushButton { font-size: 11px; font-weight: 300;"
            f" background: #ffffff; color: {TEXTO};"
            f" border: 1px solid {BORDE_CAMPO}; padding: 0 7px; }}"
            f"QPushButton:hover {{ background: {SELECCION}; }}"
        )

    def _pintar_horas(self) -> None:
        for hora, b in self._botones_hora.items():
            b.setStyleSheet(self._segmento_qss(hora == self.hora_activa))

    def _elegir_hora(self, hora: str) -> None:
        self.hora_activa = hora
        self._pintar_horas()

    # --------------------------------------------------- metadatos ----
    def _meta(self) -> QFrame:
        """Tarjeta de estación: rótulo a la izquierda de su valor, en una fila.

        Disposición del main: `ESTACIÓN:` + combo bloqueado, y LATITUD /
        LONGITUD / ALTURA / FECHA con su valor al lado, todo en un renglón.
        """
        caja = QFrame()
        caja.setObjectName("metaCli")
        caja.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        caja.setStyleSheet(
            f"QFrame#metaCli {{ background: {TILE}; border: none; }}"
        )
        h = QHBoxLayout(caja)
        h.setContentsMargins(14, 10, 14, 10)
        h.setSpacing(10)

        def rotulo(texto_: str) -> QLabel:
            lbl = QLabel(texto_)
            lbl.setStyleSheet(
                "font-size: 11px; font-weight: 600; color: #3a3a3a;"
                " background: transparent; border: none;"
            )
            return lbl

        def valor(texto_: str, ancho: int) -> QLineEdit:
            entrada = QLineEdit(texto_)
            entrada.setReadOnly(True)
            entrada.setFixedWidth(ancho)
            entrada.setFixedHeight(28)
            entrada.setStyleSheet(
                f"QLineEdit {{ background: {SUPERFICIE};"
                f" border: 1px solid {BORDE_CAMPO}; padding: 0 6px;"
                " font-size: 12px; }"
            )
            return entrada

        h.addWidget(rotulo("ESTACIÓN:"))
        combo = QComboBox()
        combo.addItem("Las Américas (78485)")
        combo.setEnabled(False)
        combo.setFixedWidth(190)
        combo.setFixedHeight(28)
        h.addWidget(combo)
        for etiqueta, texto_, ancho in (
                ("LATITUD:", "18.4331", 84),
                ("LONGITUD:", "-69.6796", 84),
                ("ALTURA:", "2.0", 62),
                ("FECHA:", "08/12/2025", 100)):
            h.addWidget(rotulo(etiqueta))
            h.addWidget(valor(texto_, ancho))
        h.addStretch(1)
        return caja

    # ------------------------------------------------------ grilla ----
    def _grilla(self) -> QWidget:
        if self.numero == "5074":
            return self._cuerpo_5074()
        return self._grilla_24(self.numero)

    def _grilla_24(self, clave: str) -> QWidget:
        columnas = COLUMNAS_DE[clave]
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        _fondo_nombrado(area.viewport(), "viewportCli", "transparent")

        hoja = QFrame()
        hoja.setObjectName("hojaCli")
        hoja.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        hoja.setStyleSheet(
            f"QFrame#hojaCli {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE}; }}")
        g = QGridLayout(hoja)
        g.setContentsMargins(10, 10, 10, 12)
        g.setHorizontalSpacing(3)
        g.setVerticalSpacing(4)

        # Ancho por columna como el main: mínimo según caracteres + stretch 1.
        # Sin setFixedWidth en las celdas: la columna manda y la hoja scrollea
        # de costado si no entra (3074:486-490, 4074:297-301 del main).
        for ci, (_g, _e, ancho_c, _r) in enumerate(columnas):
            g.setColumnStretch(ci + 1, 1)
            g.setColumnMinimumWidth(ci + 1, ancho_c)

        def fusionada(grupo: str, etiqueta: str) -> bool:
            # Columnas de un solo rótulo que en el main ocupan las dos filas.
            return etiqueta == "" or grupo == "TOTAL"

        # fila 0: grupos; fila 1: rótulos; las fusionadas cruzan ambas filas
        grupo_ini = 0
        for i, (grupo, *_resto) in enumerate(columnas + [("", "", 0, False)]):
            if i and (grupo != columnas[i - 1][0] or i == len(columnas)):
                if not fusionada(columnas[grupo_ini][0],
                                   columnas[grupo_ini][1]):
                    g.addWidget(_grupo(columnas[grupo_ini][0]), 0,
                                grupo_ini + 1, 1, i - grupo_ini)
            if i and grupo != columnas[i - 1][0]:
                grupo_ini = i

        for i, (grupo, etiqueta, ancho, _ro) in enumerate(columnas):
            if fusionada(grupo, etiqueta):
                lbl = QLabel(grupo)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter
                                 | Qt.AlignmentFlag.AlignTop)
                lbl.setWordWrap(True)
                lbl.setFixedWidth(ancho)
                lbl.setStyleSheet(
                    "font-size: 10px; font-weight: 600; color: #3a3a3a;"
                    " background: transparent; border: none; padding-top: 4px;"
                )
                g.addWidget(lbl, 0, i + 1, 2, 1)
            else:
                g.addWidget(_rotulo_columna(etiqueta, self.acento["base"]),
                            1, i + 1)

        for fila in range(1, 25):
            principal = fila in FILAS_PRINCIPALES
            num = QLabel(str(fila))
            num.setFixedWidth(26)
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num.setStyleSheet(
                "font-size: 11px; font-weight: 600;"
                f" color: {'#3a3a3a' if principal else '#848484'};"
                " background: transparent; border: none;"
            )
            g.addWidget(num, fila + 1, 0)
            for i, (grupo, _e, ancho, solo_lectura) in enumerate(columnas):
                if grupo == "FENÓMENOS":
                    # En el main son casillas; acá, la casilla pintada del kit.
                    casilla = CasillaFenomeno(self.acento["base"], _e)
                    g.addWidget(casilla, fila + 1, i + 1,
                                Qt.AlignmentFlag.AlignCenter)
                    continue
                celda = _celda(0, solo_lectura, principal, self.acento)
                if clave == "4074" and principal and grupo != "OBS.":
                    # Las filas SYNOP del 4074 muestran el cero de relleno.
                    celda.setPlaceholderText("0")
                    celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
                g.addWidget(celda, fila + 1, i + 1)

        area.setWidget(hoja)
        return area

    def _cuerpo_5074(self) -> QWidget:
        """CLI 5074 con la disposición exacta del main (`cli5074.py`).

        Arriba la tarjeta de estación; en el medio, HORARIO a la izquierda y a
        la derecha TEMPERATURA SUBSUELO sobre EVAP. + INICIALES lado a lado;
        abajo, FENÓMENOS a todo ancho: el texto libre a la izquierda (1 parte)
        y la tabla de 8 grupos x 12 filas a la derecha (3 partes).
        """
        rojo = self.acento["base"]
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        _fondo_nombrado(area.viewport(), "viewportCli5074", "transparent")

        hoja = QWidget()
        _fondo_nombrado(hoja, "hojaCli5074", FONDO)
        v = QVBoxLayout(hoja)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(16)

        def tarjeta5074(titulo: str | None) -> tuple[QFrame, QVBoxLayout]:
            card = QFrame()
            card.setObjectName("card5074x")
            card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            card.setStyleSheet(
                f"QFrame#card5074x {{ background: {SUPERFICIE};"
                f" border: 1px solid {BORDE}; }}"
            )
            lv = QVBoxLayout(card)
            lv.setContentsMargins(14, 12, 14, 14)
            lv.setSpacing(8)
            if titulo:
                lv.addWidget(_rotulo_seccion(titulo, rojo))
            return card, lv

        def chip(texto_: str) -> QLineEdit:
            # Chip de unidad de la 5074: rojo sólido, texto blanco (del main).
            c = QLineEdit(texto_)
            c.setReadOnly(True)
            c.setFixedHeight(26)
            c.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c.setStyleSheet(
                f"QLineEdit {{ background: {rojo}; color: #ffffff;"
                " border: none; font-size: 10px; font-weight: 600; }"
            )
            return c

        medio = QHBoxLayout()
        medio.setSpacing(16)

        # --- HORARIO: campos en filas, horas 2/8/14/20 en columnas ---
        horario, hv = tarjeta5074("HORARIO")
        gh = QGridLayout()
        gh.setHorizontalSpacing(6)
        gh.setVerticalSpacing(6)
        gh.setColumnStretch(0, 2)
        for c in range(1, 5):
            gh.setColumnStretch(c, 1)
        gh.addWidget(_rotulo_columna("HORA LOCAL", rojo), 0, 0)
        for j, hora in enumerate(("2", "8", "14", "20")):
            gh.addWidget(_rotulo_columna(hora, rojo), 0, j + 1)
        for i, etiqueta in enumerate((
                "LECT. BAR (mmHg)", "TERM. ANEXO (°C)", "CORREC. TEMP.",
                "PRES. EST. (hPa)", "CORREC. ALT.", "PRES. NMM (hPa)")):
            rot = QLabel(etiqueta)
            rot.setStyleSheet(
                "font-size: 12px; color: #3a3a3a; background: transparent;"
                " border: none;"
            )
            gh.addWidget(rot, i + 1, 0)
            for j in range(4):
                gh.addWidget(_celda(0, False, False, self.acento), i + 1, j + 1)
        hv.addLayout(gh)
        medio.addWidget(horario, 2)

        # --- Columna derecha: SUBSUELO + (EVAP | INICIALES) ---
        derecha = QVBoxLayout()
        derecha.setSpacing(16)

        sub, sv = tarjeta5074("TEMPERATURA SUBSUELO")
        gs = QGridLayout()
        gs.setHorizontalSpacing(6)
        gs.setVerticalSpacing(6)
        for c in range(8):
            gs.setColumnStretch(c, 1)
        gs.addWidget(_rotulo_columna("(cm)", rojo), 0, 0)
        for j, prof in enumerate(("5", "10", "15", "20", "25", "50", "100")):
            gs.addWidget(_rotulo_columna(prof, rojo), 0, j + 1)
        gs.addWidget(chip("(°C)"), 1, 0)
        for j in range(7):
            gs.addWidget(_celda(0, False, False, self.acento), 1, j + 1)
        sv.addLayout(gs)
        derecha.addWidget(sub)

        abajo = QHBoxLayout()
        abajo.setSpacing(16)

        ev, evv = tarjeta5074("EVAP. 0.00 A 0.00 HL")
        ge = QGridLayout()
        ge.setHorizontalSpacing(6)
        ge.setVerticalSpacing(6)
        for c in range(3):
            ge.setColumnStretch(c, 1)
        for j, nombre in enumerate(("PICHE", "TANQUE C.", "EVAPORÍGRAFO")):
            ge.addWidget(_rotulo_columna(nombre, rojo), 0, j)
            ge.addWidget(chip("(mm)"), 1, j)
            ge.addWidget(_celda(0, False, False, self.acento), 2, j)
        evv.addLayout(ge)
        abajo.addWidget(ev, 2)

        inic, iv = tarjeta5074(None)
        lbl_ini = QLabel("INICIALES OBS.")
        lbl_ini.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #3a3a3a;"
            " background: transparent; letter-spacing: 0.6px;"
            f" border-bottom: 2px solid {rojo}; padding: 0 0 5px 0;"
        )
        iv.addWidget(lbl_ini)
        iniciales = QLineEdit()
        iniciales.setFixedHeight(64)
        iniciales.setAlignment(Qt.AlignmentFlag.AlignCenter)
        iniciales.setStyleSheet(
            f"QLineEdit {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE_CAMPO}; padding: 4px 6px;"
            " font-size: 12px; }"
        )
        iv.addWidget(iniciales)
        abajo.addWidget(inic, 1)
        derecha.addLayout(abajo)
        medio.addLayout(derecha, 3)
        v.addLayout(medio)

        # --- FENOMENOS: texto libre (1) + tabla de grupos (3) ---
        fen, _fv = tarjeta5074(None)
        fh = QHBoxLayout()
        fh.setContentsMargins(0, 0, 0, 0)
        _fv.addLayout(fh)
        fh.setSpacing(20)

        obs_v = QVBoxLayout()
        obs_v.setSpacing(8)
        obs_v.addWidget(_rotulo_seccion(
            "OBSERVACIONES Y DETALLES DEL FENÓMENO", rojo))
        area_txt = QPlainTextEdit()
        area_txt.setPlaceholderText(
            "Espacio destinado a detallar más información de forma manual…")
        area_txt.setMinimumHeight(180)
        area_txt.setStyleSheet(
            f"QPlainTextEdit {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE_CAMPO}; font-size: 12px; }}"
        )
        obs_v.addWidget(area_txt)
        fh.addLayout(obs_v, 1)

        grupos = [
            ("HORA LOCAL", 2, (("HORAS", ""), ("MINUTOS", ""))),
            ("RÁFAGAS DE VIENTO", 2, (("dd 16-P", ""), ("ff (m/s)", ""))),
            ("INTENSIDAD", 1, (("", "int"),)),
            ("FENÓMENOS METEOROLÓGICOS", 1, (("", "fen"),)),
            ("INICIO (HH:MM)", 1, (("", "ini"),)),
            ("FINAL (HH:MM)", 1, (("", "fin"),)),
            ("DURACIÓN", 1, (("", "dur"),)),
            ("INICIALES OBSERV.", 1, (("", "inso"),)),
        ]
        fg = QGridLayout()
        fg.setHorizontalSpacing(4)
        fg.setVerticalSpacing(4)
        col = 0
        for texto_g, span, subs in grupos:
            sin_sub = all(not sub for sub, _k in subs)
            if sin_sub:
                lbl = QLabel(texto_g)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter
                                 | Qt.AlignmentFlag.AlignTop)
                lbl.setWordWrap(True)
                lbl.setStyleSheet(
                    "font-size: 10px; font-weight: 600;"
                    f" color: {self.acento['presionado']};"
                    " background: transparent; border: none; padding-top: 4px;"
                )
                fg.addWidget(lbl, 0, col, 2, span)
            else:
                ghdr = QWidget()
                _fondo_nombrado(ghdr, "grupoFen", "transparent")
                gv = QVBoxLayout(ghdr)
                gv.setContentsMargins(0, 0, 0, 0)
                gv.setSpacing(2)
                glbl = QLabel(texto_g)
                glbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                glbl.setStyleSheet(
                    "font-size: 10px; font-weight: 600; color: #3a3a3a;"
                    " background: transparent; border: none;"
                )
                gv.addWidget(glbl)
                gv.addWidget(Franja(rojo))
                fg.addWidget(ghdr, 0, col, 1, span)
                for offset, (sub, _k) in enumerate(subs):
                    fg.addWidget(_rotulo_columna(sub, rojo), 1, col + offset)
            for offset in range(span):
                for fila_i in range(12):
                    celda = _celda(0, False, False, self.acento)
                    if offset == 0 and span == 1 and texto_g.startswith("FEN"):
                        celda.setPlaceholderText("Ej: Tormenta, Gr")
                    fg.addWidget(celda, 2 + fila_i, col + offset)
            col += span
        for c in range(col):
            fg.setColumnStretch(c, 1)
        fh.addLayout(fg, 3)
        v.addWidget(fen, 1)
        v.addStretch(1)

        area.setWidget(hoja)
        return area


def _rotulo_seccion(titulo: str, acento: str) -> QLabel:
    lbl = QLabel(titulo)
    lbl.setStyleSheet(
        "font-size: 11px; font-weight: 600; color: #3a3a3a;"
        " background: transparent; letter-spacing: 0.6px;"
        f" border-bottom: 2px solid {acento}; padding: 0 0 5px 0;"
    )
    return lbl
