"""Las tres vistas CLI en lenguaje Windows 10.

La **forma** viene de las páginas reales (`oms_ui/pages/cli3074.py`,
`cli4074.py`, `cli5074.py`): mismo orden de grupos, mismas etiquetas literales,
mismas 24 filas de hora y los mismos campos derivados de sólo lectura.

El vestido es el del sandbox: página blanca, paneles grises, franjas cortas del
acento del módulo y celdas blancas de 1 px.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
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
    ("PRESIÓN (hPa)", "Esta.", 40, False),
    ("PRESIÓN (hPa)", "NMM", 40, False),
    ("PRESIÓN (hPa)", "Altímetro", 54, False),
    ("3 H. TEND.", "C.A.R", 40, False),
    ("3 H. TEND.", "Dif", 40, False),
    ("TEMPERATURA", "Seco", 40, False),
    ("TEMPERATURA", "Húmedo", 40, False),
    ("HUMEDAD", "Pto R (°C)", 58, True),
    ("HUMEDAD", "T Vap (hPa)", 58, True),
    ("HUMEDAD", "HR %", 40, True),
    ("VIENTO", "Dir (16P)", 54, False),
    ("VIENTO", "Vel (m/s)", 54, False),
    ("VISIBILIDAD", "(km)", 40, False),
    ("T. PRES.", "", 40, False),
    ("FENÓMENOS", "GR", 28, False),
    ("FENÓMENOS", "SQ", 28, False),
    ("FENÓMENOS", "FC", 28, False),
    ("FENÓMENOS", "TS", 28, False),
    ("FENÓMENOS", "LT", 28, False),
    ("FENÓMENOS", "RD", 28, False),
    ("FENÓMENOS", "DS", 28, False),
    ("FENÓMENOS", "HZ", 28, False),
    ("FENÓMENOS", "FG", 28, False),
    ("FENÓMENOS", "EC", 28, False),
    ("OBS.", "", 40, False),
]

COLUMNAS_4074 = [
    ("N", "", 40, False),
    ("CÚMULONIMBOS", "Cant", 40, False),
    ("CÚMULONIMBOS", "Tipo", 40, False),
    ("CÚMULONIMBOS", "Altura", 40, False),
    ("NUBES BAJAS (CL)", "Cant", 40, False),
    ("NUBES BAJAS (CL)", "Tipo", 40, False),
    ("NUBES BAJAS (CL)", "Dir", 40, False),
    ("NUBES BAJAS (CL)", "Altura", 40, False),
    ("NUBES BAJAS (CL)", "Total", 40, False),
    ("NUBES MEDIAS (CM)", "Cant", 40, False),
    ("NUBES MEDIAS (CM)", "Tipo", 40, False),
    ("NUBES MEDIAS (CM)", "Dir", 40, False),
    ("NUBES MEDIAS (CM)", "Altura", 40, False),
    ("NUBES MEDIAS (CM)", "Total", 40, False),
    ("NUBES ALTAS (CH)", "Cant", 40, False),
    ("NUBES ALTAS (CH)", "Tipo", 40, False),
    ("NUBES ALTAS (CH)", "Dir", 40, False),
    ("NUBES ALTAS (CH)", "Altura", 40, False),
    ("NUBES ALTAS (CH)", "Total", 40, False),
    ("LLUVIA 6H", "mm", 40, False),
    ("TEMPS.", "Máx", 40, False),
    ("TEMPS.", "Mín", 40, False),
    ("EST. SUELO", "", 40, False),
    ("OBS.", "", 40, False),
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
    "3074": {"base": "#0078d7", "hover": "#1f88dc", "presionado": "#0062b0"},
    "4074": {"base": "#00b294", "hover": "#29bfa5", "presionado": "#00967c"},
    "5074": {"base": "#e81123", "hover": "#ec3346", "presionado": "#c20e1e"},
}


# ------------------------------------------------------------- piezas ------
def _celda(ancho: int, solo_lectura: bool, principal: bool,
           acento: dict | None = None) -> QLineEdit:
    campo = QLineEdit()
    campo.setFixedHeight(28)
    campo.setReadOnly(solo_lectura)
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

        guardar = QPushButton("Guardar")
        guardar.setCursor(Qt.CursorShape.PointingHandCursor)
        guardar.setFixedHeight(32)
        guardar.setStyleSheet(
            f"QPushButton {{ background: {self.acento['base']};"
            " color: #ffffff; border: none; padding: 0 14px;"
            " font-size: 13px; font-weight: 400; }"
            f"QPushButton:hover {{ background: {self.acento['hover']}; }}"
            f"QPushButton:pressed {{ background: {self.acento['presionado']}; }}"
        )
        h.addWidget(guardar, 0, Qt.AlignmentFlag.AlignVCenter)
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
        caja = tarjeta_meta = QFrame()
        caja.setObjectName("metaCli")
        caja.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        caja.setStyleSheet(
            f"QFrame#metaCli {{ background: {TILE}; border: none; }}"
        )
        h = QHBoxLayout(caja)
        h.setContentsMargins(14, 10, 14, 10)
        h.setSpacing(20)
        for rotulo, valor, ancho in (
                ("ESTACIÓN", "Las Américas (78485)", 150),
                ("LATITUD", "18,4331", 90),
                ("LONGITUD", "-69,6796", 90),
                ("ALTURA", "2,0", 74),
                ("FECHA", "08/12/2025", 110)):
            campo_v = QVBoxLayout()
            campo_v.setSpacing(3)
            lbl = QLabel(rotulo)
            lbl.setStyleSheet(
                "font-size: 10px; font-weight: 600; color: #848484;"
                " background: transparent; letter-spacing: 0.5px;"
            )
            campo_v.addWidget(lbl)
            entrada = QLineEdit(valor)
            entrada.setReadOnly(True)
            entrada.setFixedWidth(ancho)
            entrada.setFixedHeight(28)
            entrada.setStyleSheet(
                f"QLineEdit {{ background: {SUPERFICIE};"
                f" border: 1px solid {BORDE_CAMPO}; padding: 0 6px;"
                " font-size: 12px; }"
            )
            campo_v.addWidget(entrada)
            h.addLayout(campo_v)
        h.addStretch(1)
        return tarjeta_meta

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

        # fila 0: grupos; fila 1: rótulos de columna; después, las 24 horas
        grupo_ini = 0
        for i, (grupo, *_resto) in enumerate(columnas + [("", "", 0, False)]):
            if i and (grupo != columnas[i - 1][0] or i == len(columnas)):
                g.addWidget(_grupo(columnas[grupo_ini][0]), 0,
                            grupo_ini + 1, 1, i - grupo_ini)
            if i and grupo != columnas[i - 1][0]:
                grupo_ini = i

        for i, (_grupo_nombre, etiqueta, ancho, _ro) in enumerate(columnas):
            g.addWidget(_rotulo_columna(etiqueta, self.acento["base"]), 1, i + 1)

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
            for i, (_g, _e, ancho, solo_lectura) in enumerate(columnas):
                g.addWidget(_celda(ancho, solo_lectura, principal, self.acento), fila + 1, i + 1)

        area.setWidget(hoja)
        return area

    def _cuerpo_5074(self) -> QWidget:
        """CLI 5074 no es una grilla única: son cuatro tarjetas."""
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

        # HORARIO: campos en filas, horas en columnas 2 / 8 / 14 / 20
        horario = QFrame()
        horario.setObjectName("card5074")
        horario.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        horario.setStyleSheet(
            f"QFrame#card5074 {{ background: {SUPERFICIE}; border: 1px solid {BORDE}; }}")
        hv = QVBoxLayout(horario)
        hv.setContentsMargins(14, 12, 14, 14)
        hv.setSpacing(8)
        hv.addWidget(_rotulo_seccion("HORARIO", self.acento["base"]))
        gh = QGridLayout()
        gh.setHorizontalSpacing(6)
        gh.setVerticalSpacing(6)
        gh.setColumnStretch(0, 0)
        gh.setColumnStretch(5, 1)   # el aire va a la derecha, no entre rótulo y campo
        gh.addWidget(_grupo("HORA LOCAL"), 0, 0)
        for j, hora in enumerate(("2", "8", "14", "20")):
            gh.addWidget(_rotulo_columna(hora, self.acento["base"]), 0, j + 1)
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
                gh.addWidget(_celda(90, i == 5, False, self.acento), i + 1, j + 1)
        hv.addLayout(gh)
        v.addWidget(horario)

        # TEMPERATURA SUBSUELO
        sub = QFrame()
        sub.setObjectName("card5074b")
        sub.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sub.setStyleSheet(
            f"QFrame#card5074b {{ background: {SUPERFICIE}; border: 1px solid {BORDE}; }}")
        sv = QVBoxLayout(sub)
        sv.setContentsMargins(14, 12, 14, 14)
        sv.setSpacing(8)
        sv.addWidget(_rotulo_seccion("TEMPERATURA SUBSUELO",
                                     self.acento["base"]))
        gs = QHBoxLayout()
        gs.setSpacing(6)
        for profundidad in ("(cm)", "5", "10", "15", "20", "25", "50", "100"):
            gs.addWidget(_rotulo_columna(profundidad, self.acento["base"]))
        sv.addLayout(gs)
        gs2 = QHBoxLayout()
        gs2.setSpacing(6)
        chip = _celda(90, True, False, self.acento)
        chip.setText("(°C)")
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gs2.addWidget(chip)
        for _i in range(7):
            gs2.addWidget(_celda(90, False, False, self.acento))
        sv.addLayout(gs2)
        v.addWidget(sub)

        # EVAPORACIÓN + INICIALES
        ev = QFrame()
        ev.setObjectName("card5074c")
        ev.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        ev.setStyleSheet(
            f"QFrame#card5074c {{ background: {SUPERFICIE}; border: 1px solid {BORDE}; }}")
        evv = QHBoxLayout(ev)
        evv.setContentsMargins(14, 12, 14, 14)
        evv.setSpacing(24)
        izq = QVBoxLayout()
        izq.setSpacing(8)
        izq.addWidget(_rotulo_seccion("EVAP. 0.00 A 0.00 HL", self.acento["base"]))
        ge = QHBoxLayout()
        ge.setSpacing(6)
        for nombre in ("PICHE", "TANQUE C.", "EVAPORÍGRAFO", "(mm)"):
            ge.addWidget(_rotulo_columna(nombre, self.acento["base"]))
        izq.addLayout(ge)
        ge2 = QHBoxLayout()
        ge2.setSpacing(6)
        for _ in range(4):
            ge2.addWidget(_celda(90, False, False))
        izq.addLayout(ge2)
        evv.addLayout(izq)
        der = QVBoxLayout()
        der.setSpacing(8)
        der.addWidget(_rotulo_seccion("INICIALES OBS.", self.acento["base"]))
        iniciales = QLineEdit()
        iniciales.setFixedHeight(64)
        iniciales.setFixedWidth(140)
        iniciales.setStyleSheet(
            f"QLineEdit {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE_CAMPO}; padding: 4px 6px;"
            " font-size: 12px; }"
        )
        der.addWidget(iniciales)
        der.addStretch(1)
        evv.addLayout(der)
        evv.addStretch(1)
        v.addWidget(ev)

        # FENÓMENOS: observaciones a la izquierda, tabla a la derecha
        fen = QFrame()
        fen.setObjectName("card5074d")
        fen.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        fen.setStyleSheet(
            f"QFrame#card5074d {{ background: {SUPERFICIE}; border: 1px solid {BORDE}; }}")
        fv = QHBoxLayout(fen)
        fv.setContentsMargins(14, 12, 14, 14)
        fv.setSpacing(24)
        obs_v = QVBoxLayout()
        obs_v.setSpacing(8)
        obs_v.addWidget(_rotulo_seccion(
            "OBSERVACIONES Y DETALLES DEL FENÓMENO", self.acento["base"]))
        area_txt = QPlainTextEdit()
        area_txt.setPlaceholderText(
            "Espacio destinado a detallar más información de forma manual…")
        area_txt.setMinimumHeight(180)
        area_txt.setStyleSheet(
            f"QPlainTextEdit {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE_CAMPO}; font-size: 12px; }}"
        )
        obs_v.addWidget(area_txt)
        fv.addLayout(obs_v, 1)

        tabla_v = QVBoxLayout()
        tabla_v.setSpacing(4)
        for fila in ("HORA LOCAL", "RÁFAGAS DE VIENTO", "INTENSIDAD",
                     "FENÓMENOS METEOROLÓGICOS", "INICIO", "FINAL",
                     "DURACIÓN", "INICIALES OBSERV."):
            f = QHBoxLayout()
            f.setSpacing(6)
            rot = QLabel(fila)
            rot.setFixedWidth(190)
            rot.setStyleSheet(
                "font-size: 11px; font-weight: 600; color: #3a3a3a;"
                " background: transparent; border: none;"
            )
            f.addWidget(rot)
            ancho = 220 if "FENÓMENOS" in fila else 90
            f.addWidget(_celda(ancho, False, False, self.acento))
            f.addStretch(1)
            tabla_v.addLayout(f)
        tabla_v.addStretch(1)
        fv.addLayout(tabla_v, 2)
        v.addWidget(fen)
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
