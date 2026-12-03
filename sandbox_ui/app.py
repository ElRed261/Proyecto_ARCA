"""Sandbox completo de UI/UX — todas las pantallas, sin tocar `oms_ui/`."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from sandbox_ui import theme2 as T

B = T.BASE


def q(texto: str, px: int = T.TIPO["cuerpo"], peso: int = 500,
      color: str | None = None) -> QLabel:
    etiqueta = QLabel(texto)
    etiqueta.setStyleSheet(
        f"color: {color or B['texto']}; font-size: {px}px; font-weight: {peso};"
        " background: transparent;"
    )
    return etiqueta


class Panel(QFrame):
    """Contenedor v2: fondo y radio, sin borde."""

    def __init__(self, fondo: str | None = None, radio: int | None = None, parent=None):
        super().__init__(parent)
        color = fondo or B["superficie"]
        r = T.RADIO["tarjeta"] if radio is None else radio
        self.setStyleSheet(
            f"QFrame {{ background: {color}; border: none; border-radius: {r}px; }}"
        )


class Cifra(Panel):
    def __init__(self, rotulo: str, valor: str, unidad: str = "", parent=None):
        super().__init__(parent=parent)
        caja = QVBoxLayout(self)
        caja.setContentsMargins(20, 16, 20, 18)
        caja.setSpacing(8)
        caja.addWidget(q(rotulo.upper(), T.TIPO["rotulo"], 700, B["tenue"]))
        fila = QHBoxLayout()
        fila.setSpacing(4)
        fila.addWidget(q(valor, T.TIPO["dato"], 800))
        if unidad:
            fila.addWidget(q(unidad, T.TIPO["cuerpo"], 600, B["tenue"]), 0,
                           Qt.AlignmentFlag.AlignBottom)
        fila.addStretch(1)
        caja.addLayout(fila)


class Titulo(QWidget):
    def __init__(self, titulo: str, subtitulo: str = "", accion: str = "", parent=None):
        super().__init__(parent)
        caja = QHBoxLayout(self)
        caja.setContentsMargins(0, 0, 0, 0)
        col = QVBoxLayout()
        col.setSpacing(6)
        col.addWidget(q(titulo, T.TIPO["hero"], 800))
        if subtitulo:
            col.addWidget(q(subtitulo, T.TIPO["cuerpo"], 500, B["texto_medio"]))
        caja.addLayout(col)
        caja.addStretch(1)
        if accion:
            caja.addWidget(Boton(accion), 0, Qt.AlignmentFlag.AlignBottom)


class Boton(QPushButton):
    def __init__(self, texto: str, secundario: bool = False, parent=None):
        super().__init__(texto, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if secundario:
            self.setStyleSheet(
                f"QPushButton {{ background: transparent; color: {B['acento_texto']};"
                f" border: none; border-radius: 10px; padding: 12px 20px;"
                f" font-size: {T.TIPO['cuerpo']}px; font-weight: 700; }}"
                f"QPushButton:hover {{ background: {B['acento_suave']}; }}"
            )
        else:
            self.setStyleSheet(
                f"QPushButton {{ background: {B['acento']}; color: white; border: none;"
                f" border-radius: 10px; padding: 12px 22px;"
                f" font-size: {T.TIPO['cuerpo']}px; font-weight: 700; }}"
                f"QPushButton:hover {{ background: {B['acento_hover']}; }}"
            )


class Campo(QWidget):
    """Campo v2: rótulo arriba, valor en una superficie limpia sin borde."""

    def __init__(self, rotulo: str, valor: str = "", ancho: int | None = None, parent=None):
        super().__init__(parent)
        caja = QVBoxLayout(self)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(4)
        caja.addWidget(q(rotulo.upper(), 9, 700, B["tenue"]))
        entrada = QLineEdit(valor)
        if ancho:
            entrada.setFixedWidth(ancho)
        entrada.setStyleSheet(
            f"QLineEdit {{ background: {B['superficie_alt']}; border: none;"
            f" border-radius: {T.RADIO['campo']}px; padding: 8px 10px;"
            f" font-size: {T.TIPO['cuerpo']}px; font-weight: 600; color: {B['texto']};"
            f" selection-background-color: {B['acento_suave']}; }}"
            f"QLineEdit:focus {{ background: {B['superficie']};"
            f" border: 1px solid {B['acento']}; }}"
        )
        caja.addWidget(entrada)


class Grafico(QWidget):
    def __init__(self, datos: list[float], parent=None):
        super().__init__(parent)
        self.datos = datos
        self.setMinimumHeight(220)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(B["superficie"]))
        if len(self.datos) < 2:
            return
        izq, der, arr, aba = 44, 14, 16, 30
        caja = QRectF(izq, arr, self.width() - izq - der, self.height() - arr - aba)
        menor, mayor = min(self.datos), max(self.datos)
        rango = (mayor - menor) or 1.0
        for paso in range(4):
            y = caja.top() + caja.height() * paso / 3
            p.setPen(QPen(QColor(B["borde_fino"]), 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(caja.left(), y), QPointF(caja.right(), y))
            p.setPen(QColor(B["tenue"]))
            p.setFont(QFont("", 9))
            valor = mayor - rango * paso / 3
            p.drawText(QRectF(0, y - 8, izq - 8, 16),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       f"{valor:.1f}" if rango < 3 else f"{valor:.0f}")
        puntos = [QPointF(caja.left() + caja.width() * i / (len(self.datos) - 1),
                          caja.bottom() - (v - menor) / rango * caja.height())
                  for i, v in enumerate(self.datos)]
        area = QPainterPath()
        area.moveTo(puntos[0])
        for punto in puntos[1:]:
            area.lineTo(punto)
        area.lineTo(QPointF(puntos[-1].x(), caja.bottom()))
        area.lineTo(QPointF(puntos[0].x(), caja.bottom()))
        relleno = QColor(B["acento"])
        relleno.setAlpha(28)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(relleno)
        p.drawPath(area)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(B["acento"]), 2))
        camino = QPainterPath()
        camino.moveTo(puntos[0])
        for punto in puntos[1:]:
            camino.lineTo(punto)
        p.drawPath(camino)
        p.setPen(QPen(QColor(B["superficie"]), 2))
        p.setBrush(QColor(B["acento"]))
        p.drawEllipse(puntos[-1], 4, 4)
        p.setPen(QColor(B["tenue"]))
        p.setFont(QFont("", 9))
        for i in range(len(self.datos)):
            x = caja.left() + caja.width() * i / (len(self.datos) - 1)
            p.drawText(QRectF(x - 9, caja.bottom() + 5, 18, 14),
                       Qt.AlignmentFlag.AlignCenter, str(i + 1))


class Pagina(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.caja = QVBoxLayout(self)
        self.caja.setContentsMargins(34, 26, 34, 26)
        self.caja.setSpacing(T.ESPACIO[3])


# --------------------------------------------------------------- pantallas


class PanelPrincipal(Pagina):
    def __init__(self):
        super().__init__()
        self.caja.addWidget(Titulo("Hola, Administrador",
                                   "Panel principal · jueves 3 de diciembre"))
        fila = QHBoxLayout()
        fila.setSpacing(T.ESPACIO[2])
        for rotulo, valor, unidad in (("Estaciones activas", "15", ""),
                                      ("Días observados", "2 554", ""),
                                      ("Pendientes de auditoría", "37", ""),
                                      ("Última sincronización", "hoy", "09:12")):
            fila.addWidget(Cifra(rotulo, valor, unidad))
        self.caja.addLayout(fila)
        modulos = QHBoxLayout()
        modulos.setSpacing(T.ESPACIO[2])
        for clave, titulo, detalle in (
            ("sinoptico", "Observación Sinóptica", "Captura y validación del día"),
            ("auditoria", "Auditoría", "Marcado de errores y correcciones"),
            ("resumen", "Resumen Mensual", "Cálculo y gráficas del mes"),
            ("transformar", "Transformar", "Excel de estaciones a JSON"),
        ):
            tarjeta = Panel()
            tarjeta.setFixedHeight(168)
            col = QVBoxLayout(tarjeta)
            col.setContentsMargins(22, 20, 22, 22)
            col.setSpacing(10)
            marca = q("●", 16, 800, T.MODULOS[clave])
            col.addWidget(marca)
            col.addWidget(q(titulo, T.TIPO["seccion"], 700))
            col.addWidget(q(detalle, T.TIPO["cuerpo"], 500, B["texto_medio"]))
            col.addStretch(1)
            modulos.addWidget(tarjeta)
        self.caja.addLayout(modulos)
        self.caja.addStretch(1)


class Sinoptico(Pagina):
    GRUPOS = (
        ("Observación principal", ("MiMiMjMj", "YYGGIw", "IIiii", "Fecha")),
        ("Ir iX H VV", ("N dd ff", "1sn TTT", "2sn TdTdTd", "4PPPP", "5aPPP",
                        "7wwW1W2", "8Nh CL CM CH")),
        ("Grupos especiales", ("0CS DL DM DH", "1snTxTxTx", "2snTnTnTn", "3Ejjj",
                               "5EEEjE", "6RRRtr", "7R24R24R24")),
        ("Nubosidad y 9Sp", ("8NsChshs 1", "8NsChshs 2", "9SpSpSpSp 1",
                             "9SpSpSpSp 2", "9SpSpSpSp 3", "555", "29UUU")),
    )

    def __init__(self):
        super().__init__()
        self.caja.addWidget(Titulo("Observación Sinóptica · 12Z",
                                   "Estación 78485 · 8 de diciembre de 2025"))
        horas = QHBoxLayout()
        horas.setSpacing(6)
        for hora in ("06Z", "09Z", "12Z", "15Z", "18Z", "21Z", "00Z", "03Z"):
            activa = hora == "12Z"
            pill = QPushButton(hora)
            pill.setCursor(Qt.CursorShape.PointingHandCursor)
            pill.setStyleSheet(
                f"QPushButton {{ background: {B['acento_suave'] if activa else B['superficie']};"
                f" color: {B['acento_texto'] if activa else B['texto_medio']};"
                f" border: none; border-radius: 9px; padding: 9px 16px;"
                f" font-size: 12px; font-weight: {800 if activa else 600}; }}"
            )
            horas.addWidget(pill)
        horas.addStretch(1)
        self.caja.addLayout(horas)

        for titulo, etiquetas in self.GRUPOS:
            self.caja.addWidget(q(titulo.upper(), T.TIPO["rotulo"], 800, B["tenue"]))
            grilla = QGridLayout()
            grilla.setHorizontalSpacing(10)
            grilla.setVerticalSpacing(10)
            for indice, etiqueta in enumerate(etiquetas):
                grilla.addWidget(Campo(etiqueta, ancho=112), 0, indice,
                                 Qt.AlignmentFlag.AlignLeft)
            grilla.setColumnStretch(len(etiquetas), 1)
            self.caja.addLayout(grilla)
        self.caja.addStretch(1)


class Cli3074(Pagina):
    def __init__(self):
        super().__init__()
        self.caja.addWidget(Titulo("CLI 3074 · Central 78486",
                                   "Hoja de 24 horas · 8 de diciembre de 2025",
                                   "Guardar"))
        tabla = Panel()
        col = QVBoxLayout(tabla)
        col.setContentsMargins(22, 18, 22, 18)
        col.setSpacing(0)
        cabecera = QHBoxLayout()
        for ancho, texto in ((46, "HORA"), (120, "PRES. EST."), (110, "PRES. NMM"),
                             (110, "T. SECO"), (110, "T. HÚMEDO"), (110, "VIENTO")):
            etiqueta = q(texto, 9, 800, B["tenue"])
            etiqueta.setFixedWidth(ancho)
            cabecera.addWidget(etiqueta)
        cabecera.addStretch(1)
        col.addLayout(cabecera)
        for hora in range(1, 13):
            fila = QHBoxLayout()
            activa = hora == 12
            color = B["acento_suave"] if activa else "transparent"
            for ancho, valor in ((46, f"{hora:02d}"), (120, "1012.4"), (110, "1014.8"),
                                 (110, "28.4"), (110, "24.1"), (110, "5.1 SSE")):
                celda = q(valor, 12, 700 if activa else 500,
                          B["acento_texto"] if activa else B["texto"])
                celda.setFixedWidth(ancho)
                celda.setStyleSheet(
                    celda.styleSheet() + f" padding: 8px 0; background: {color};"
                )
                fila.addWidget(celda)
            fila.addStretch(1)
            col.addLayout(fila)
        self.caja.addWidget(tabla, 1)


class Auditoria(Pagina):
    def __init__(self):
        super().__init__()
        self.caja.addWidget(Titulo("Auditoría · Central 78486",
                                   "Diciembre 2025 · 2 días con marcas",
                                   "Reporte general"))
        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(T.ESPACIO[2])

        lista = Panel()
        col = QVBoxLayout(lista)
        col.setContentsMargins(18, 18, 18, 18)
        col.setSpacing(6)
        col.addWidget(q("ESTACIONES", T.TIPO["rotulo"], 800, B["tenue"]))
        for nombre, codigo, dias in (("Barahona", "78482", "12"),
                                     ("Las Américas", "78485", "9"),
                                     ("Central", "78486", "2")):
            activo = codigo == "78486"
            fila = QHBoxLayout()
            marca = q("●", 10, 800, T.MODULOS["auditoria"] if activo else B["borde_fino"])
            fila.addWidget(marca)
            texto = QVBoxLayout()
            texto.setSpacing(2)
            texto.addWidget(q(nombre, 13, 700))
            texto.addWidget(q(f"Estación {codigo}", 11, 500, B["tenue"]))
            fila.addLayout(texto)
            fila.addStretch(1)
            fila.addWidget(q(dias, 12, 700, B["texto_medio"]))
            envoltorio = QWidget()
            envoltorio.setLayout(fila)
            envoltorio.setStyleSheet(
                f"background: {B['acento_suave'] if activo else 'transparent'};"
                " border-radius: 10px;"
            )
            col.addWidget(envoltorio)
        col.addStretch(1)
        lista.setFixedWidth(280)
        cuerpo.addWidget(lista)

        detalle = Panel()
        col2 = QVBoxLayout(detalle)
        col2.setContentsMargins(24, 20, 24, 22)
        col2.setSpacing(16)
        col2.addWidget(q("Diciembre 2025", T.TIPO["seccion"], 700))
        conteos = QHBoxLayout()
        conteos.setSpacing(12)
        for rotulo, valor, color in (("Pendientes", "0", B["error"]),
                                     ("Por aprobar", "0", B["ok"]),
                                     ("Días con datos", "1", B["acento"])):
            cajita = Panel(fondo=B["superficie_alt"], radio=10)
            fila = QVBoxLayout(cajita)
            fila.setContentsMargins(16, 10, 16, 12)
            fila.setSpacing(4)
            fila.addWidget(q(rotulo.upper(), 9, 800, B["tenue"]))
            fila.addWidget(q(valor, 20, 800, color))
            conteos.addWidget(cajita)
        col2.addLayout(conteos)

        grilla = QGridLayout()
        grilla.setSpacing(6)
        for indice, dia in enumerate(["LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB", "DOM"]):
            grilla.addWidget(q(dia, 9, 800, B["tenue"]), 0, indice)
        for numero in range(1, 15):
            celda = Panel(fondo=B["superficie_alt"] if numero != 2 else B["acento_suave"],
                          radio=8)
            dentro = QVBoxLayout(celda)
            dentro.setContentsMargins(10, 8, 10, 8)
            dentro.setSpacing(2)
            dentro.addWidget(q(str(numero), 12, 700))
            dentro.addWidget(q("—", 10, 500, B["tenue"]))
            grilla.addWidget(celda, (numero + 0) // 7 + 1, (numero - 1) % 7)
        col2.addLayout(grilla)
        col2.addStretch(1)
        cuerpo.addWidget(detalle, 1)
        self.caja.addLayout(cuerpo, 1)


class Resumen(Pagina):
    def __init__(self):
        super().__init__()
        self.caja.addWidget(Titulo("Estación Central 78486",
                                   "Resumen mensual · septiembre 2026",
                                   "Cargar mes"))
        fila = QHBoxLayout()
        fila.setSpacing(T.ESPACIO[2])
        for rotulo, valor, unidad in (("Máxima", "36.0", "°C"), ("Mínima", "24.8", "°C"),
                                      ("Promedio", "30.2", "°C"),
                                      ("Lluvia del mes", "118.4", "mm")):
            fila.addWidget(Cifra(rotulo, valor, unidad))
        self.caja.addLayout(fila)
        panel = Panel()
        dentro = QVBoxLayout(panel)
        dentro.setContentsMargins(24, 20, 24, 18)
        dentro.setSpacing(14)
        encabezado = QHBoxLayout()
        encabezado.addWidget(q("Temperatura promedio por día", T.TIPO["seccion"], 700))
        encabezado.addStretch(1)
        encabezado.addWidget(q("●", 10, 800, B["acento"]))
        encabezado.addWidget(q("Promedio diario", T.TIPO["rotulo"], 600, B["texto_medio"]))
        dentro.addLayout(encabezado)
        dentro.addWidget(Grafico([30.2, 31.0, 30.6, 31.4, 30.8, 29.9, 30.1, 31.6,
                                  30.9, 31.2, 30.4, 30.0, 31.8, 30.7, 30.3, 31.1]), 1)
        self.caja.addWidget(panel, 1)


class Transformar(Pagina):
    def __init__(self):
        super().__init__()
        self.caja.addWidget(Titulo("Transformar",
                                   "Convertir los Excel de estación al esquema nuevo",
                                   "Convertir"))
        panel = Panel()
        col = QVBoxLayout(panel)
        col.setContentsMargins(24, 22, 24, 24)
        col.setSpacing(18)
        col.addWidget(q("Origen", T.TIPO["rotulo"], 800, B["tenue"]))
        seleccion = QHBoxLayout()
        ruta = q("~/Documentos/OMS/RAW/Central/2026/Septiembre",
                 13, 500, B["texto_medio"])
        caja_ruta = Panel(fondo=B["superficie_alt"], radio=10)
        dentro = QHBoxLayout(caja_ruta)
        dentro.setContentsMargins(16, 12, 16, 12)
        dentro.addWidget(ruta)
        seleccion.addWidget(caja_ruta, 1)
        seleccion.addWidget(Boton("Elegir carpeta", secundario=True))
        col.addLayout(seleccion)
        col.addWidget(q("Destino", T.TIPO["rotulo"], 800, B["tenue"]))
        col.addWidget(q("~/Documentos/OMS/synop", 13, 500, B["texto_medio"]))
        col.addSpacing(8)
        resultado = Panel(fondo=B["superficie_alt"], radio=10)
        dentro2 = QVBoxLayout(resultado)
        dentro2.setContentsMargins(18, 14, 18, 16)
        dentro2.setSpacing(6)
        dentro2.addWidget(q("Última conversión", T.TIPO["rotulo"], 800, B["tenue"]))
        dentro2.addWidget(q("30 archivos procesados · 0 descartados · 0 existentes",
                            14, 600, B["ok"]))
        col.addWidget(resultado)
        col.addStretch(1)
        self.caja.addWidget(panel, 1)


class Configuracion(Pagina):
    def __init__(self):
        super().__init__()
        self.caja.addWidget(Titulo("Configuración",
                                   "Rutas, respaldos y mantenimiento",
                                   "Guardar cambios"))
        for titulo, detalle, botones in (
            ("Rutas", "Define dónde viven los documentos y los respaldos",
             ("Probar acceso", "Migrar")),
            ("Respaldo", "Copia periódica del árbol de documentos",
             ("Respaldar ahora",)),
            ("Seguridad", "Usuarios, roles y política de contraseñas",
             ("Ver usuarios",)),
        ):
            panel = Panel()
            col = QHBoxLayout(panel)
            col.setContentsMargins(24, 20, 24, 20)
            col.setSpacing(18)
            texto = QVBoxLayout()
            texto.setSpacing(6)
            texto.addWidget(q(titulo, T.TIPO["seccion"], 700))
            texto.addWidget(q(detalle, T.TIPO["cuerpo"], 500, B["texto_medio"]))
            col.addLayout(texto)
            col.addStretch(1)
            for texto_boton in botones:
                col.addWidget(Boton(texto_boton, secundario=True))
            self.caja.addWidget(panel)
        self.caja.addStretch(1)


# ------------------------------------------------------------------ armazón

PANTALLAS = (
    ("panel", "◉", "Panel", PanelPrincipal),
    ("sinoptico", "≋", "Sinóptico", Sinoptico),
    ("cli", "▤", "CLI", Cli3074),
    ("auditoria", "☑", "Auditoría", Auditoria),
    ("resumen", "◫", "Resumen", Resumen),
    ("transformar", "⇄", "Transformar", Transformar),
    ("config", "⚙", "Configuración", Configuracion),
)


class Riel(QWidget):
    def __init__(self, al_elegir, parent=None):
        super().__init__(parent)
        self.setFixedWidth(196)
        self.setStyleSheet(f"background: {B['superficie']};")
        self.botones: dict[str, QPushButton] = {}
        caja = QVBoxLayout(self)
        caja.setContentsMargins(16, 22, 16, 22)
        caja.setSpacing(4)
        marca = QHBoxLayout()
        marca.setSpacing(8)
        marca.addWidget(q("◉", 22, 800, B["acento"]))
        marca.addWidget(q("OMS", 16, 800))
        marca.addStretch(1)
        caja.addLayout(marca)
        caja.addSpacing(20)
        for clave, icono, nombre, _pagina in PANTALLAS:
            boton = QPushButton(f"  {icono}   {nombre}")
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.clicked.connect(lambda _=False, c=clave: al_elegir(c))
            caja.addWidget(boton)
            self.botones[clave] = boton
        caja.addStretch(1)
        caja.addWidget(q("admin@arca.rd", 11, 600, B["tenue"]))
        self.marcar("panel")

    def marcar(self, activa: str) -> None:
        for clave, boton in self.botones.items():
            on = clave == activa
            color = T.MODULOS.get(clave, B["acento"]) if on else B["texto_medio"]
            boton.setStyleSheet(
                f"QPushButton {{ background: {B['acento_suave'] if on else 'transparent'};"
                f" color: {color}; border: none; border-radius: 10px;"
                f" padding: 11px 14px; font-size: 13px; font-weight: {800 if on else 600};"
                " text-align: left; }"
                f"QPushButton:hover {{ background: {B['superficie_alt']}; }}"
            )


class Ventana(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OMS · sandbox de diseño")
        self.resize(1440, 900)
        self.setStyleSheet(f"background: {B['fondo']};")
        fila = QHBoxLayout(self)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(0)
        self.riel = Riel(self.mostrar)
        fila.addWidget(self.riel)
        self.pila = QStackedWidget()
        self.paginas: dict[str, QWidget] = {}
        for clave, _i, _n, clase in PANTALLAS:
            pagina = clase()
            self.paginas[clave] = pagina
            self.pila.addWidget(pagina)
        fila.addWidget(self.pila, 1)

    def mostrar(self, clave: str) -> None:
        self.riel.marcar(clave)
        self.pila.setCurrentWidget(self.paginas[clave])


def main() -> int:
    app = QApplication(sys.argv)
    ventana = Ventana()
    ventana.show()
    destino = os.environ.get("OMS_SANDBOX_CAPTURE")
    if destino:
        app.processEvents()
        pantalla = os.environ.get("OMS_SANDBOX_PANTALLA", "")
        if pantalla:
            ventana.mostrar(pantalla)
            app.processEvents()
        ventana.grab().save(destino)
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
