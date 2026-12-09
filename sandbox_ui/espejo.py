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
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout,
    QWidget,
)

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
        area.viewport().setStyleSheet("background: transparent;")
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


class Espejo(QWidget):
    def __init__(self, conn) -> None:
        super().__init__()
        self.setWindowTitle("OMS · sandbox-espejo (páginas reales)")
        self.resize(1440, 900)
        fila = QHBoxLayout(self)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(0)

        self.riel = QWidget()
        self.riel.setFixedWidth(196)
        self._riel_ancho = 196
        self._colapsado = False
        self.riel.setStyleSheet(
            "QWidget { background: #ffffff; }"
            "QPushButton { text-align: left; border: none; background: transparent;"
            " border-radius: 0; padding: 8px 10px; font-size: 13px; color: #605e5c; }"
            "QPushButton:hover { background: #f3f3f3; color: #1f1f1f; }"
        )
        columna = QVBoxLayout(self.riel)
        columna.setContentsMargins(0, 8, 0, 8)
        columna.setSpacing(0)

        self.boton_riel = QPushButton("☰  Contraer")
        self.boton_riel.setFlat(True)
        self.boton_riel.setFixedHeight(40)
        self.boton_riel.clicked.connect(self.alternar_riel)
        columna.addWidget(self.boton_riel)
        columna.addSpacing(4)

        self.botones: dict[str, QPushButton] = {}
        self._iconos: dict[str, str] = {}
        from sandbox_ui.iconos_win10 import ICONO_DE_MODULO, glifo, icono

        for indice, (nombre, _pagina) in enumerate(self._montadas(conn)):
            clave = ICONO_DE_MODULO.get(nombre, "panel")
            self._iconos[nombre] = clave
            boton = QPushButton(f"   {nombre}")
            boton.setFixedHeight(48)          # Nav Pane del kit: 48 px
            boton.setIcon(glifo(clave, "#333333", 16)
                            or icono(clave, "#333333", 16))
            boton.setIconSize(QSize(16, 16))
            boton.setCheckable(True)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setProperty("modulo", nombre)
            self._pintar_boton(boton, activo=False)
            boton.clicked.connect(lambda _=False, n=nombre: self.mostrar(n))
            columna.addWidget(boton)
            self.botones[nombre] = boton
        columna.addStretch(1)
        fila.addWidget(self.riel)

        # --- cromo de escritorio: barra de comandos + barra de estado ---
        # Header bar al estilo Adwaita: acciones al inicio, título centrado,
        # menús al final (GNOME HIG · Header Bars).
        self.barra = QWidget()
        self.barra.setObjectName("headerBar")
        self.barra.setFixedHeight(46)
        fila_barra = QHBoxLayout(self.barra)
        fila_barra.setContentsMargins(8, 6, 8, 6)
        fila_barra.setSpacing(4)
        fila_barra.addStretch(1)
        self.titulo_barra = QLabel("OMS")
        self.titulo_barra.setStyleSheet(
            "font-size: 14px; font-weight: 800; background: transparent;"
        )
        fila_barra.addWidget(self.titulo_barra)
        fila_barra.addStretch(1)
        fila_barra.addStretch(1)
        self.estado = QLabel("")
        self.estado.setObjectName("barraEstadoTexto")

        self.pila = QStackedWidget()
        self.indice: dict[str, QWidget] = {}
        for nombre, pagina in self._montadas(conn):
            # Un solo nivel de superficie en cualquier página, y el Panel que
            # emite `navegar` se conecta a la navegación del espejo.
            aplanar(pagina)
            if hasattr(pagina, "navegar"):
                pagina.navegar.connect(self.mostrar)
            self.indice[nombre] = pagina
            self.pila.addWidget(pagina)
        centro = QWidget()
        columna_centro = QVBoxLayout(centro)
        columna_centro.setContentsMargins(0, 0, 0, 0)
        columna_centro.setSpacing(0)
        columna_centro.addWidget(self.barra)
        columna_centro.addWidget(self.pila, 1)
        pie = QWidget()
        pie.setObjectName("barraEstado")
        pie.setFixedHeight(26)
        fila_pie = QHBoxLayout(pie)
        fila_pie.setContentsMargins(10, 0, 10, 0)
        fila_pie.addWidget(self.estado)
        fila_pie.addStretch(1)
        fila_pie.addWidget(QLabel("admin@arca.rd"))
        columna_centro.addWidget(pie)
        fila.addWidget(centro, 1)
        if self.indice:
            self.mostrar(next(iter(self.indice)))

    def _montadas(self, conn):
        if not hasattr(self, "_lista"):
            self._lista = paginas_reales(conn)
        return self._lista

    def _color_de_modulo(self, nombre: str) -> tuple[str, str]:
        """(color de texto, fondo tenue) del módulo, según el mapa del proyecto."""
        try:
            from oms_ui import theme
            from oms_ui.main_window import _FAMILIA_PAGINA

            familia = {
                "Panel": "dashboard", "Sinóptico": "synoptic", "Auditoría": "audit",
                "Resumen": "summary", "Transformar": "transform",
                "Configuración": "maintenance",
            }.get(nombre, "dashboard")
            rol = _FAMILIA_PAGINA.get(familia, "acento")
            paleta = theme.palette_actual()
            color = paleta.get(rol) or paleta["acento"]
            suave = paleta.get(f"{rol}_suave") or paleta["acento_suave"]
            return color, suave
        except Exception:  # noqa: BLE001 - sin tema, se usa el acento
            return "#034885", "#e8eff6"

    def _pintar_boton(self, boton: QPushButton, *, activo: bool) -> None:
        """Riel Windows 10: barra de acento de 3 px, sin pastilla de fondo."""
        color, suave = self._color_de_modulo(boton.text().strip())
        boton.setStyleSheet(
            "QPushButton { text-align: left; border: none;"
            " border-bottom: 2px solid transparent; padding: 0 10px 0 15px;"
            " border-radius: 0; font-size: 15px; font-weight: 400;"
            " color: #000000; background: transparent; }"
            "QPushButton:hover { background: #f3f3f3; }"
            f"QPushButton:checked {{ background: transparent; font-weight: 600;"
            f" border-bottom: 2px solid {color}; color: #000000; }}"
        )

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

    def mostrar(self, nombre: str) -> None:
        for clave, boton in self.botones.items():
            boton.setChecked(clave == nombre)
        self.pila.setCurrentWidget(self.indice[nombre])


def main() -> int:
    app = QApplication(sys.argv)
    # El programa aplica `theme.qss` con la paleta del tema activo: sin esto el
    # espejo se vería con el estilo crudo de Qt y no serviría para juzgar nada.
    try:
        from oms_ui import theme

        tema = os.environ.get("OMS_SANDBOX_TEMA", "claro")
        hoja = theme.load_stylesheet(tema)
        version = os.environ.get("OMS_SANDBOX_VERSION", "4")
        if version == "4":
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
