"""Hoja de auditoría para corregir observaciones, en lenguaje Windows 10.

La **forma** viene de `oms_ui/pages/audit_observation.py`: pills de estación y
fecha, título con el conteo de pendientes, fila de horas con punto de estado,
grilla del Sinóptico con cada campo en su estado, y a la derecha la cola de
pendientes y el historial del campo.

Estados de campo (los mismos tres del original):
- **limpio**: fondo blanco, borde de 1 px.
- **marcado**: fondo rosado, borde de 2 px `#a4262c`, texto en rojo.
- **corregido**: fondo verde claro, borde de 2 px `#107c10`, texto en verde.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from sandbox_ui import win10
from sandbox_ui.pages_win10 import (
    A_AUDIT, BORDE, BORDE_CAMPO, ESC, FONDO, MEDIO, OK, MAL, SELECCION,
    SUPERFICIE, TEXTO, TILE, Franja, _fondo_nombrado, boton, texto,
)
from sandbox_ui.pages_win10 import SinopticoWin10

HORAS = ("06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z")
#: Estado de muestra por hora: marcado, corregido o limpio.
ESTADO_HORA = {"06Z": "corregido", "09Z": "marcado", "12Z": "marcado",
               "15Z": "marcado", "18Z": "limpio", "21Z": "limpio",
               "00Z": "limpio", "03Z": "limpio"}
COLOR_ESTADO = {"marcado": MAL, "corregido": OK, "limpio": None}

#: Celdas de muestra con estado: (fila, columna) -> estado.
CELDAS_MARCADAS = {(1, 2): "corregido", (2, 3): "marcado", (4, 0): "corregido",
                   (7, 5): "marcado", (10, 2): "marcado", (13, 1): "corregido"}


class AuditCorreccionWin10(QWidget):
    """Mismo Sinóptico con la lente de problemas: marcar, corregir, aprobar."""

    volver = Signal()

    def __init__(self, conn=None, parent=None, **_) -> None:
        super().__init__(parent)
        self.hora_activa = "12Z"
        self._botones_hora: dict[str, QPushButton] = {}

        pagina = QWidget()
        _fondo_nombrado(pagina, "paginaAuditCorr", FONDO)
        col = QVBoxLayout(pagina)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.addWidget(self._cabecera())
        col.addWidget(self._fila_horas())

        cuerpo = QWidget()
        _fondo_nombrado(cuerpo, "cuerpoAuditCorr", FONDO)
        cv = QHBoxLayout(cuerpo)
        cv.setContentsMargins(32, 4, 32, 24)
        cv.setSpacing(20)
        cv.addWidget(self._hoja(), 1)
        cv.addWidget(self._panel_derecho())
        col.addWidget(cuerpo, 1)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(pagina)

    # ------------------------------------------------------ cabecera ----
    def _cabecera(self) -> QWidget:
        barra = QWidget()
        _fondo_nombrado(barra, "cabeceraAuditCorr", FONDO)
        h = QHBoxLayout(barra)
        h.setContentsMargins(32, 20, 32, 8)
        h.setSpacing(12)

        atras = QPushButton("\u2039")
        atras.setFixedSize(32, 32)
        atras.setCursor(Qt.CursorShape.PointingHandCursor)
        atras.setToolTip("Volver al calendario")
        atras.setStyleSheet(
            "QPushButton { background: transparent; border: none;"
            " font-size: 18px; color: #3a3a3a; padding: 0; }"
            "QPushButton:hover { background: #e6e6e6; }"
        )
        atras.clicked.connect(self.volver.emit)
        h.addWidget(atras, 0, Qt.AlignmentFlag.AlignVCenter)

        col = QVBoxLayout()
        col.setSpacing(2)
        fila_pills = QHBoxLayout()
        fila_pills.setSpacing(8)
        for etiqueta, fondo, color in (
                ("ESTACIÓN 78485", win10.MAL_SUAVE, MAL),
                ("08/12/2025 · 15Z", TILE, MEDIO)):
            pill = QLabel(etiqueta)
            # QLabel no cuenta el padding del QSS en su sizeHint: sin mínimo,
            # el texto se recorta.
            pill.setMinimumWidth(
                pill.fontMetrics().horizontalAdvance(etiqueta) + 26)
            pill.setStyleSheet(
                f"background: {fondo}; color: {color}; font-size: 11px;"
                " font-weight: 600; padding: 4px 10px; border: none;"
            )
            fila_pills.addWidget(pill)
        fila_pills.addStretch(1)
        col.addLayout(fila_pills)

        titulo = texto("Auditoría · Sinóptico", *win10.TIPOS["subheader"], TEXTO)
        col.addWidget(titulo)
        detalle = texto(
            "3 marcas sin corregir · 1 corrección por aprobar · 12 campos "
            "por revisar", *win10.TIPOS["caption_alt"], MEDIO)
        col.addWidget(detalle)
        h.addLayout(col)
        h.addStretch(1)

        for etiqueta, primario in (("Siguiente pendiente · 3", True),
                                   ("Guardar correcciones", True),
                                   ("Terminar auditoría", False)):
            h.addWidget(boton(etiqueta, primario, A_AUDIT),
                        0, Qt.AlignmentFlag.AlignTop)
        return barra

    # --------------------------------------------------------- horas ----
    def _fila_horas(self) -> QWidget:
        barra = QWidget()
        _fondo_nombrado(barra, "horasAuditCorr", FONDO)
        h = QHBoxLayout(barra)
        h.setContentsMargins(32, 4, 32, 12)
        h.setSpacing(6)

        for hora in HORAS:
            caja = QWidget()
            _fondo_nombrado(caja, "horaAudit", "transparent")
            v = QVBoxLayout(caja)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(3)
            b = QPushButton(hora)
            b.setFixedHeight(win10.MEDIDAS["segmento_alto"])
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, x=hora: self._elegir_hora(x))
            self._botones_hora[hora] = b
            v.addWidget(b)
            punto = QLabel()
            punto.setFixedSize(6, 6)
            color = COLOR_ESTADO[ESTADO_HORA[hora]]
            punto.setStyleSheet(
                f"background: {color}; border-radius: 3px;"
                if color else "background: transparent;"
            )
            v.addWidget(punto, 0, Qt.AlignmentFlag.AlignHCenter)
            h.addWidget(caja)

        h.addStretch(1)
        for nombre, color in (("marcado", MAL), ("corregido", OK),
                              ("limpio", None)):
            punto = QLabel()
            punto.setFixedSize(6, 6)
            punto.setStyleSheet(
                f"background: {color}; border-radius: 3px;"
                if color else f"background: {BORDE}; border-radius: 3px;"
            )
            h.addWidget(punto)
            h.addWidget(texto(nombre, *win10.TIPOS["caption"], MEDIO))
        self._pintar_horas()
        return barra

    def _pintar_horas(self) -> None:
        for hora, b in self._botones_hora.items():
            activa = hora == self.hora_activa
            if activa:
                b.setStyleSheet(
                    "QPushButton { font-size: 13px; font-weight: 600;"
                    f" background: {A_AUDIT['base']}; color: #ffffff;"
                    " border: none; padding: 0 14px; }"
                )
            else:
                b.setStyleSheet(
                    "QPushButton { font-size: 13px; font-weight: 300;"
                    f" background: {SUPERFICIE}; color: {TEXTO};"
                    f" border: 1px solid {BORDE_CAMPO}; padding: 0 12px; }}"
                    f"QPushButton:hover {{ background: {SELECCION}; }}"
                )

    def _elegir_hora(self, hora: str) -> None:
        self.hora_activa = hora
        self._pintar_horas()

    # ---------------------------------------------------------- hoja ----
    def _hoja(self) -> QWidget:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        _fondo_nombrado(area.viewport(), "viewportAuditCorr", "transparent")

        hoja = QFrame()
        hoja.setObjectName("hojaAudit")
        hoja.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # Hoja blanca como la del Sinóptico: fondo de encabezados sin color;
        # lo único que los resalta es la franja corta rust.
        hoja.setStyleSheet(
            f"QFrame#hojaAudit {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE}; }}"
        )
        v = QVBoxLayout(hoja)
        v.setContentsMargins(14, 12, 14, 14)
        v.setSpacing(8)
        v.addWidget(self._rotulo("SECCIONES SYNOP OMM"))

        meta = QHBoxLayout()
        meta.setSpacing(10)
        rot = QLabel("Observador")
        rot.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #605e5c;"
            " background: transparent; border: none;"
        )
        meta.addWidget(rot)
        campo = QLineEdit("JUAN RODRIGUEZ")
        campo.setFixedWidth(240)
        campo.setFixedHeight(28)
        campo.setStyleSheet(
            f"QLineEdit {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE_CAMPO}; padding: 0 6px;"
            " font-size: 13px; }"
        )
        meta.addWidget(campo)
        meta.addStretch(1)
        v.addLayout(meta)

        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        for c in range(7):
            g.setColumnStretch(c, 1)
        v.addLayout(g)

        for fila, celdas in SinopticoWin10.ENCABEZADOS:
            banda = QWidget()
            _fondo_nombrado(banda, "bandaAudit", "transparent")
            hb = QHBoxLayout(banda)
            hb.setContentsMargins(0, 0, 0, 0)
            hb.setSpacing(8)
            for etiqueta, span in celdas:
                celda = QWidget()
                vc = QVBoxLayout(celda)
                vc.setContentsMargins(0, 0, 0, 0)
                vc.setSpacing(3)
                lbl = QLabel(etiqueta)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl.setStyleSheet(
                    "font-size: 13px; font-weight: 600; color: #3a3a3a;"
                    " background: transparent; border: none;"
                )
                vc.addWidget(lbl)
                vc.addWidget(Franja(A_AUDIT["base"]))
                hb.addWidget(celda, span)
            g.addWidget(banda, fila, 0, 1, 7)

        for fila in range(1, 16, 2):
            for c in range(7):
                if (fila, c) in ((1, 4), (1, 5), (1, 6)):
                    continue
                fijo = SinopticoWin10.FIJOS.get((fila, c))
                estado = CELDAS_MARCADAS.get((fila, c), "limpio")
                if fijo:
                    celda = QLineEdit(fijo)
                    celda.setReadOnly(True)
                    celda.setFixedHeight(30)
                    celda.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    celda.setStyleSheet(
                        f"QLineEdit {{ background: {ESC};"
                        f" border: 1px solid {BORDE_CAMPO};"
                        " font-size: 12px; font-weight: 600;"
                        f" color: {MEDIO}; }}"
                    )
                    g.addWidget(celda, fila, c)
                    continue
                celda = QLineEdit()
                celda.setFixedHeight(30)
                celda.setStyleSheet(self._estilo_campo(estado))
                g.addWidget(celda, fila, c, 1, 4 if (fila, c) == (1, 3) else 1)
        area.setWidget(hoja)
        return area

    @staticmethod
    def _estilo_campo(estado: str) -> str:
        if estado == "marcado":
            return (
                f"QLineEdit {{ background: {win10.MAL_SUAVE};"
                f" border: 2px solid {MAL}; color: {MAL};"
                " font-size: 12px; font-weight: 700; padding: 0 4px; }"
            )
        if estado == "corregido":
            return (
                f"QLineEdit {{ background: {win10.OK_SUAVE};"
                f" border: 2px solid {OK}; color: {OK};"
                " font-size: 12px; font-weight: 600; padding: 0 4px; }"
            )
        return (
            f"QLineEdit {{ background: {SUPERFICIE};"
            f" border: 1px solid {BORDE_CAMPO};"
            " font-size: 12px; padding: 0 4px; }"
            f"QLineEdit:focus {{ border: 1px solid {A_AUDIT['base']}; }}"
        )

    def _rotulo(self, titulo: str) -> QLabel:
        lbl = QLabel(titulo)
        lbl.setStyleSheet(
            "font-size: 11px; font-weight: 600; color: #3a3a3a;"
            " background: transparent; letter-spacing: 0.6px;"
            f" border-bottom: 2px solid {A_AUDIT['base']};"
            " padding: 0 0 5px 0;"
        )
        return lbl

    # ------------------------------------------------ panel derecho ----
    def _panel_derecho(self) -> QWidget:
        caja = QWidget()
        _fondo_nombrado(caja, "panelAudit", "transparent")
        caja.setFixedWidth(320)
        v = QVBoxLayout(caja)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(16)

        # Cola de pendientes
        cola = QFrame()
        cola.setObjectName("colaAudit")
        cola.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        cola.setStyleSheet(
            f"QFrame#colaAudit {{ background: {TILE}; border: none; }}")
        cv = QVBoxLayout(cola)
        cv.setContentsMargins(14, 12, 14, 14)
        cv.setSpacing(10)
        cv.addWidget(self._rotulo("COLA DE PENDIENTES"))
        for etiqueta, valor, fondo, color in (
                ("Marcas sin corregir", "3", win10.MAL_SUAVE, MAL),
                ("Correcciones por aprobar", "1", win10.OK_SUAVE, OK),
                ("Campos sin revisar", "12", "#ededed", MEDIO)):
            f = QHBoxLayout()
            f.setSpacing(8)
            f.addWidget(texto(etiqueta, *win10.TIPOS["caption_alt"], TEXTO))
            f.addStretch(1)
            pill = QLabel(valor)
            pill.setFixedSize(24, 20)
            pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pill.setStyleSheet(
                f"background: {fondo}; color: {color}; font-size: 11px;"
                " font-weight: 600; border: none;"
            )
            f.addWidget(pill)
            cv.addLayout(f)
        cv.addWidget(texto("Enter va al siguiente pendiente; N marca, C corrige",
                           *win10.TIPOS["caption"], MEDIO))
        v.addWidget(cola)

        # Historial del campo
        hist = QFrame()
        hist.setObjectName("histAudit")
        hist.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        hist.setStyleSheet(
            f"QFrame#histAudit {{ background: {TILE}; border: none; }}")
        hv = QVBoxLayout(hist)
        hv.setContentsMargins(14, 12, 14, 14)
        hv.setSpacing(10)
        hv.addWidget(self._rotulo("HISTORIAL DEL CAMPO"))

        combo = QComboBox()
        combo.addItems(["2snTdTdTd", "Nddff", "YYGGIw"])
        combo.setFixedHeight(28)
        hv.addWidget(combo)
        hv.addWidget(texto("2 inconsistencias · 1 corrección",
                           *win10.TIPOS["caption"], MEDIO))

        for campo, cambio, quien in (
                ("2snTdTdTd", "20186 → 20185", "MENDEZ · 10:42"),
                ("Nddff", "82506 → 82516", "FELIPE · 11:05"),
                ("YYGGIw", "08124 → 08125", "JUAN R. · 09:18")):
            f = QFrame()
            f.setObjectName("bloqueHist")
            f.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            f.setStyleSheet(
                f"QFrame#bloqueHist {{ background: {SUPERFICIE};"
                " border: none; }")
            bv = QVBoxLayout(f)
            bv.setContentsMargins(10, 8, 10, 8)
            bv.setSpacing(2)
            bv.addWidget(texto(campo, *win10.TIPOS["lista_titulo"], TEXTO))
            bv.addWidget(texto(cambio, *win10.TIPOS["caption_alt"], MEDIO))
            bv.addWidget(texto(quien, *win10.TIPOS["caption"], "#848484"))
            hv.addWidget(f)
        hv.addStretch(1)
        v.addWidget(hist, 1)
        return caja
