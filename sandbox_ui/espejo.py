"""Sandbox-espejo: monta las páginas REALES de la app, sin reimplementarlas.

    .venv-gil/bin/python sandbox_ui/espejo.py

Trabaja sobre una COPIA de la base en /tmp: nada de lo que hagas aquí toca los
datos del usuario. Los colores son los reales (`oms_ui.theme`) porque las
páginas son las reales.
"""

from __future__ import annotations

import inspect
import os
import shutil
import sqlite3
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QStyle, QStyleOptionButton, QVBoxLayout, QWidget,
)

from sandbox_ui import win10

BASE_REAL = os.path.expanduser("~/.local/share/oms/oms.db")

#: Estación y fecha con las que abren Sinóptico y los CLI. Cambiables por env.
ESTACION = os.environ.get("OMS_SANDBOX_ESTACION", "78486")
FECHA = os.environ.get("OMS_SANDBOX_FECHA", "2025-08-15")
ROL = os.environ.get("OMS_SANDBOX_ROL", "admin")


def copiar_base() -> sqlite3.Connection:
    """Copia la base real a /tmp y devuelve la conexión del espejo."""
    destino = os.path.join(tempfile.gettempdir(), "oms_espejo.db")
    if os.path.exists(BASE_REAL):
        shutil.copy2(BASE_REAL, destino)
    else:
        destino = os.path.join(tempfile.gettempdir(), "oms_espejo_vacia.db")
    conn = sqlite3.connect(destino)
    conn.row_factory = sqlite3.Row
    if not os.path.exists(BASE_REAL):
        from oms_core.db.migrations import migrate

        migrate(conn)
    return conn


def construir(clase, contexto: dict, extra: dict | None = None) -> QWidget:
    """Instancia una página real resolviendo sus parámetros por nombre."""
    extra = extra or {}
    firma = inspect.signature(clase.__init__)
    argumentos = {}
    for nombre, parametro in firma.parameters.items():
        if nombre == "self" or parametro.kind in (
            inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD
        ):
            continue
        if nombre in extra:
            argumentos[nombre] = extra[nombre]
        elif nombre in contexto:
            argumentos[nombre] = contexto[nombre]
        elif parametro.default is inspect.Parameter.empty:
            raise TypeError(f"falta el argumento «{nombre}»")
    return clase(**argumentos)


class Error(QWidget):
    """Marcador cuando una página real no se puede montar."""

    def __init__(self, nombre: str, exc: BaseException) -> None:
        super().__init__()
        caja = QVBoxLayout(self)
        caja.setContentsMargins(32, 28, 32, 28)
        caja.setSpacing(10)
        titulo = QLabel(f"{nombre}: no se pudo montar")
        titulo.setStyleSheet("font-size: 16px; font-weight: 800; color: #b42318;")
        caja.addWidget(titulo)
        detalle = QLabel(f"{type(exc).__name__}: {exc}\n\n{traceback.format_exc(limit=2)}")
        detalle.setWordWrap(True)
        detalle.setStyleSheet("color: #4a5b70; font-size: 12px;")
        caja.addWidget(detalle)
        caja.addStretch(1)


def paginas_reales(conn) -> list[tuple[str, QWidget]]:
    """Las pantallas del sandbox: reconstruidas en el lenguaje Windows 10."""
    try:
        from sandbox_ui.pages_win10 import PANTALLAS
        from sandbox_ui.resumen_win10 import ResumenWin10
    except Exception as exc:  # noqa: BLE001
        print("espejo: no se pudieron montar las pantallas Win10:", exc)
        return []
    plan = [(nombre, clase, {"conn": conn}) for nombre, clase in PANTALLAS.items()]
    plan.append(("Resumen", ResumenWin10, {"conn": conn}))
    orden = ["Panel", "Sinóptico", "Auditoría", "Resumen", "Transformar",
             "Configuración"]
    plan.sort(key=lambda t: orden.index(t[0]) if t[0] in orden else 99)
    return [(nombre, construir(clase, {"conn": conn}, extra))
            for nombre, clase, extra in plan]


def aplanar(pagina: QWidget) -> int:
    """Quita el estilo en línea de los contenedores anidados de una página.

    El Resumen se veía «insertado» porque apilaba tarjeta dentro de panel dentro
    de tarjeta, cada una con su borde y su radio. Aquí se deja **un solo nivel**
    de superficie: si el padre ya dibuja una tarjeta, el hijo no la repite.
    Devuelve cuántos contenedores se aplanaron.
    """
    from PySide6.QtWidgets import (QFrame, QLabel, QLineEdit, QPushButton,
                                   QScrollArea, QToolButton)

    tocados = 0
    # La caja externa del módulo es el QScrollArea: si dibuja borde y fondo, la
    # página entera parece un widget insertado dentro de otra cosa.
    for area in pagina.findChildren(QScrollArea):
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        area.viewport().setObjectName("viewportModulo")
        area.viewport().setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        area.viewport().setStyleSheet(
            "QWidget#viewportModulo { background: transparent; }"
        )
        tocados += 1
    for marco in pagina.findChildren(QFrame):
        # QLabel, QPushButton y QLineEdit HEREDAN de QFrame: si se los aplana se
        # les borra el color y la fila que los contiene queda manchada.
        if isinstance(marco, (QLabel, QPushButton, QToolButton, QLineEdit)):
            continue
        # Un objectName significa que la página lo vistió a propósito
        # (filaItem, card): aplanarlo le borra el fondo blanco.
        if marco.objectName():
            continue
        hoja = marco.styleSheet() or ""
        # Un QSS con selector `#id` fue escrito a propósito para ese widget.
        if "QFrame#" in hoja or "QWidget#" in hoja:
            continue
        tiene_caja = "border" in hoja and "background" in hoja
        if not tiene_caja:
            continue
        padre = marco.parentWidget()
        while padre is not None and not isinstance(padre, QFrame):
            padre = padre.parentWidget()
        padre_en_caja = isinstance(padre, QFrame) and "border" in (padre.styleSheet() or "")
        if padre_en_caja:
            marco.setStyleSheet("")
            tocados += 1
    return tocados


class _FranjaNav(QWidget):
    """Franja del ítem activo: corta y **centrada sobre el texto del módulo**.

    Centrarla en el ancho del panel la dejaba visiblemente corrida respecto
    del nombre (el texto arranca después del icono, a x≈47). Acá el centro lo
    fija `_pintar_boton` midiendo el texto real: `centro` es el centro del
    nombre del módulo y `largo` la franja. Contraído no hay texto: se centra
    sobre el icono.
    """

    def __init__(self, color: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.color = color
        self.centro: int | None = None
        self.largo = 56
        self.setFixedHeight(2)

    def paintEvent(self, _evento) -> None:  # noqa: N802 - API de Qt
        if not self.color or self.centro is None:
            return
        largo = min(self.largo, max(8, self.width() - 16))
        x = self.centro - largo // 2
        x = max(8, min(x, self.width() - 8 - largo))
        pintor = QPainter(self)
        pintor.fillRect(x, 0, largo, self.height(), QColor(self.color))
        pintor.end()


class Espejo(QWidget):
    def __init__(self, conn) -> None:
        super().__init__()
        self.setWindowTitle("OMS · sandbox-espejo (páginas reales)")
        # Tamaño FIJO: si la ventana creciera con el riel, contraer/expandir el
        # panel lateral agrandaría la ventana (bug reportado).
        self.setFixedSize(1440, 900)
        fila = QHBoxLayout(self)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(0)

        self.riel = QWidget()
        self.riel.setObjectName("navPane")
        self.riel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._riel_ancho = win10.MEDIDAS["nav_ancho"]
        self._riel_colapsado = 56
        self._colapsado = False
        self.riel.setFixedWidth(self._riel_ancho)
        # Selector propio: un `QWidget { background }` suelto pinta también a
        # todos los hijos y apaga los iconos y los botones del panel.
        self.riel.setStyleSheet(
            f"QWidget#navPane {{ background: {win10.CLARO['nav']}; }}"
        )
        columna = QVBoxLayout(self.riel)
        columna.setContentsMargins(0, 12, 0, 12)
        columna.setSpacing(0)

        # Cabecera del panel: hamburguesa + nombre del usuario de la sesión
        # (Guías 1, 5 y 9).
        cabecera_riel = QHBoxLayout()
        cabecera_riel.setContentsMargins(15, 0, 15, 0)
        cabecera_riel.setSpacing(12)
        self.boton_riel = QPushButton("☰")
        self.boton_riel.setFlat(True)
        self.boton_riel.setFixedSize(32, 32)
        self.boton_riel.setToolTip("Contraer el panel")
        self.boton_riel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.boton_riel.setStyleSheet(
            "QPushButton { border: none; background: transparent;"
            f" font-size: 16px; color: {win10.CLARO['texto']}; padding: 0; }}"
            "QPushButton:hover { background: #e6e6e6; }"
        )
        self.boton_riel.clicked.connect(self.alternar_riel)
        cabecera_riel.addWidget(self.boton_riel)
        self.usuario = QLabel("admin@arca.rd")
        self.usuario.setStyleSheet(
            f"font-size: {win10.TIPOS['base'][0]}px; font-weight: 600;"
            f" color: {win10.CLARO['texto']}; background: transparent;"
        )
        cabecera_riel.addWidget(self.usuario)
        cabecera_riel.addStretch(1)
        columna.addLayout(cabecera_riel)
        columna.addSpacing(10)

        self.botones: dict[str, QPushButton] = {}
        self._franjas: dict[str, _FranjaNav] = {}
        self._iconos: dict[str, str] = {}
        from sandbox_ui.iconos_win10 import ICONO_DE_MODULO, glifo, icono

        def _item(nombre: str) -> QWidget:
            clave = ICONO_DE_MODULO.get(nombre, "panel")
            self._iconos[nombre] = clave
            contenedor = QWidget()
            contenedor.setObjectName("itemNav")
            contenedor.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            contenedor.setStyleSheet(
                "QWidget#itemNav { background: transparent; }")
            v = QVBoxLayout(contenedor)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(0)
            boton = QPushButton(f"   {nombre}")
            boton.setFixedHeight(win10.MEDIDAS["nav_item"])
            boton.setIcon(glifo(clave, "#333333", 16)
                          or icono(clave, "#333333", 16))
            boton.setIconSize(QSize(16, 16))
            boton.setCheckable(True)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setProperty("modulo", nombre)
            self._pintar_boton(boton, activo=False)
            boton.clicked.connect(lambda _=False, n=nombre: self.mostrar(n))
            self.botones[nombre] = boton
            v.addWidget(boton)
            franja = _FranjaNav()
            self._franjas[nombre] = franja
            v.addWidget(franja)
            return contenedor

        # El último módulo vive al pie, como «Settings» en Guía 1 y 9.
        pie_nombre = "Configuración"
        for nombre, _pagina in self._montadas(conn):
            if nombre == pie_nombre:
                continue
            columna.addWidget(_item(nombre))

        columna.addStretch(1)

        # Sin bloque de almacenamiento: no viene al caso en esta aplicación. El
        # diseño del medidor queda especificado en la skill para cuando haga falta.
        columna.addWidget(_item(pie_nombre))
        fila.addWidget(self.riel)

        self.pila = QStackedWidget()
        self.indice: dict[str, QWidget] = {}
        for nombre, pagina in self._montadas(conn):
            # Un solo nivel de superficie en cualquier página, y el Panel que
            # emite `navegar` se conecta a la navegación del espejo.
            aplanar(pagina)
            if hasattr(pagina, "navegar"):
                pagina.navegar.connect(self.mostrar)
            if hasattr(pagina, "abrir_cli"):
                pagina.abrir_cli.connect(self.abrir_cli)
            if hasattr(pagina, "abrir_correccion"):
                pagina.abrir_correccion.connect(self.abrir_correccion)
            self.indice[nombre] = pagina
            self.pila.addWidget(pagina)

        # Las tres vistas CLI no son módulos del riel: son vistas del Sinóptico.
        from sandbox_ui.cli_win10 import CliWin10

        for numero in ("3074", "4074", "5074"):
            cli = CliWin10(numero, conn)
            cli.volver.connect(lambda: self.mostrar("Sinóptico"))
            cli.cambiar_cli.connect(self.abrir_cli)
            self.indice[f"CLI {numero}"] = cli
            self.pila.addWidget(cli)

        # Hoja de corrección: vista de Auditoría, no un módulo del riel.
        from sandbox_ui.auditoria_correccion import AuditCorreccionWin10

        correccion = AuditCorreccionWin10(conn)
        correccion.volver.connect(lambda: self.mostrar("Auditoría"))
        self.indice["Corrección"] = correccion
        self.pila.addWidget(correccion)
        # Sin barra de aplicación ni barra de estado: Guías 1, 9 y 10 muestran
        # el panel a la izquierda y el contenido a la derecha, nada más.
        fila.addWidget(self.pila, 1)
        if self.indice:
            self.mostrar(next(iter(self.indice)))

    def _montadas(self, conn):
        if not hasattr(self, "_lista"):
            self._lista = paginas_reales(conn)
        return self._lista

    def _pintar_boton(self, boton: QPushButton, *, activo: bool) -> None:
        """Nav Pane del kit: 48 px, texto 15 px, activo con línea de 2 px del
        acento del módulo **abajo** y peso 600, sin relleno de fondo.

        El acento identifica el área: Panel azul marino, Sinóptico azul,
        Auditoría rust, Resumen iris, Transformar verde, Configuración teal.
        """
        modulo = str(boton.property("modulo") or boton.text().strip())
        color = win10.acento_de(modulo)["base"]
        peso = win10.SEMIBOLD if activo else win10.LIGHT
        boton.setStyleSheet(
            "QPushButton { text-align: left; border: none;"
            " padding: 0 15px; font-size: 15px;"
            f" font-weight: {peso}; color: {win10.CLARO['texto']};"
            " background: transparent; }"
            "QPushButton:hover { background: #e6e6e6; }"
        )
        franja = getattr(self, "_franjas", {}).get(modulo)
        if franja is not None:
            franja.color = color if activo else None
            if self._colapsado:
                # Sin texto: el centro es el del icono (centrado en 56 px).
                franja.centro = 28
                franja.largo = 40
            else:
                # El texto arranca tras padding + icono; se mide dónde.
                opcion = QStyleOptionButton()
                opcion.initFrom(boton)
                opcion.text = modulo
                opcion.iconSize = boton.iconSize()
                contenidos = boton.style().subElementRect(
                    QStyle.SubElement.SE_PushButtonContents, opcion, boton)
                # 16 px = separación icono/texto medida sobre captura.
                inicio_texto = contenidos.x() + boton.iconSize().width() + 16
                ancho_texto = QFontMetrics(boton.font()).horizontalAdvance(modulo)
                franja.centro = inicio_texto + ancho_texto // 2
                franja.largo = 56
            franja.update()

    def alternar_riel(self) -> None:
        """Despliega y oculta el panel izquierdo, como el riel de la app."""
        self._colapsado = not self._colapsado
        self.riel.setFixedWidth(56 if self._colapsado else self._riel_ancho)
        self.boton_riel.setText("☰" if self._colapsado else "☰  Contraer")
        from sandbox_ui.iconos_win10 import glifo, icono

        for nombre, boton in self.botones.items():
            boton.setText("" if self._colapsado else f"   {nombre}")
            clave = self._iconos[nombre]
            boton.setIcon(glifo(clave, "#333333", 16)
                            or icono(clave, "#333333", 16))
            boton.setIconSize(QSize(16, 16))
            boton.setToolTip(nombre)
            self._pintar_boton(boton, activo=boton.isChecked())

    def abrir_correccion(self) -> None:
        """Muestra la hoja de corrección con el riel marcando Auditoría."""
        if "Corrección" not in self.indice:
            return
        for nombre, boton in self.botones.items():
            activo = nombre == "Auditoría"
            boton.setChecked(activo)
            self._pintar_boton(boton, activo=activo)
        self.pila.setCurrentWidget(self.indice["Corrección"])

    def abrir_cli(self, numero: str) -> None:
        """Muestra una vista CLI sin mover el ítem activo del riel: el CLI es
        una vista del Sinóptico, no un módulo propio."""
        clave = f"CLI {numero}"
        if clave not in self.indice:
            return
        for nombre, boton in self.botones.items():
            activo = nombre == "Sinóptico"
            boton.setChecked(activo)
            self._pintar_boton(boton, activo=activo)
        self.pila.setCurrentWidget(self.indice[clave])

    def mostrar(self, nombre: str) -> None:
        for clave, boton in self.botones.items():
            activo = clave == nombre
            boton.setChecked(activo)
            # El estado activo va en el estilo en línea, así que hay que
            # repintarlo: `:checked` solo no alcanza.
            self._pintar_boton(boton, activo=activo)
        self.pila.setCurrentWidget(self.indice[nombre])


def main() -> int:
    app = QApplication(sys.argv)
    # El programa aplica `theme.qss` con la paleta del tema activo: sin esto el
    # espejo se vería con el estilo crudo de Qt y no serviría para juzgar nada.
    try:
        from oms_ui import theme

        tema = os.environ.get("OMS_SANDBOX_TEMA", "claro")
        hoja = theme.load_stylesheet(tema)
        version = os.environ.get("OMS_SANDBOX_VERSION", "5")
        if version == "5":
            from sandbox_ui.theme_v5 import hoja_v5

            hoja += hoja_v5(tema)
        elif version == "4":
            from sandbox_ui.theme_v4 import hoja_v4

            hoja += hoja_v4(tema)
        elif version == "3":
            from sandbox_ui.theme_v3 import hoja_v3

            hoja += hoja_v3(tema)
        elif version == "2":
            from sandbox_ui.theme_v2 import hoja_v2

            hoja += hoja_v2(tema)
        app.setStyleSheet(hoja)
    except Exception as exc:  # noqa: BLE001 - se avisa, no se oculta
        print(f"[espejo] no se pudo aplicar la hoja de estilos: {exc}")

    conn = copiar_base()
    ventana = Espejo(conn)
    ventana.show()
    destino = os.environ.get("OMS_SANDBOX_CAPTURE")
    if destino:
        app.processEvents()
        ventana.grab().save(destino)
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
