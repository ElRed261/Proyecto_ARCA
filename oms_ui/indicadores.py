"""Indicadores del main que QSS no puede dibujar: QPainter a PNG.

QSS sabe dibujar cajas, pero no una tilde, un punto de radio ni un chevron. En
vez de inventar un `QProxyStyle`, se generan las imágenes una vez en el
directorio temporal de la sesión y se referencian con `image: url(...)`.

Todo lo que sale de acá respeta el radio 0 del kit, salvo el círculo de los
radios y la pastilla del interruptor, que son redondos por definición.
"""

from __future__ import annotations

import os
import tempfile

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

# Tokens locales (los mismos valores medidos de la linea grafica): este modulo
# vive en el main y no debe depender del sandbox.
LADO = 20


def _paleta(oscuro: bool) -> dict[str, str]:
    if oscuro:
        return {"borde_boton": "#999999", "superficie": "#2b2b2b",
                "texto": "#ffffff"}
    return {"borde_boton": "#7a7a7a", "superficie": "#ffffff",
            "texto": "#000000"}


def _acento(oscuro: bool) -> str:
    return "#4cc2ff" if oscuro else "#004578"


def directorio() -> str:
    """Directorio con los PNG generados (para url(...) en la hoja)."""
    return _dir().replace(os.sep, "/")

ESCALA = 2  # se pinta al doble: nítido en pantalla HiDPI
_CACHE: dict[str, str] = {}


def _dir() -> str:
    destino = os.path.join(tempfile.gettempdir(), "oms_win10_indicadores")
    os.makedirs(destino, exist_ok=True)
    return destino


def _lienzo(ancho: int, alto: int) -> tuple[QPixmap, QPainter]:
    pm = QPixmap(ancho * ESCALA, alto * ESCALA)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(ESCALA, ESCALA)
    return pm, p


def _guardar(nombre: str, pm: QPixmap) -> str:
    ruta = os.path.join(_dir(), nombre)
    pm.save(ruta, "PNG")
    return ruta.replace(os.sep, "/")


# ------------------------------------------------------------- casillas ----
def _casilla(marcada: bool, oscuro: bool) -> str:
    """Check Box del kit: cuadrado de 20, esquina recta."""
    clave = f"check_{'on' if marcada else 'off'}_{'d' if oscuro else 'c'}.png"
    if clave in _CACHE:
        return _CACHE[clave]
    if QGuiApplication.instance() is None:
        # Sin aplicacion (tests de tema): la ruta es determinista; no se pinta.
        ruta = os.path.join(_dir(), clave).replace(os.sep, "/")
        _CACHE[clave] = ruta
        return ruta
    lado = LADO
    pal = _paleta(oscuro)
    pm, p = _lienzo(lado, lado)

    if marcada:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(_acento(oscuro)))
        p.drawRect(QRectF(0, 0, lado, lado))
        pluma = QPen(QColor("#ffffff"))
        pluma.setWidthF(2.0)
        pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
        pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pluma)
        p.setBrush(Qt.BrushStyle.NoBrush)
        tilde = QPainterPath(QPointF(4.6, 10.4))
        tilde.lineTo(QPointF(8.4, 14.2))
        tilde.lineTo(QPointF(15.4, 6.2))
        p.drawPath(tilde)
    else:
        pluma = QPen(QColor(pal["borde_boton"]))
        pluma.setWidthF(1.0)
        p.setPen(pluma)
        p.setBrush(QColor(pal["superficie"]))
        p.drawRect(QRectF(0.5, 0.5, lado - 1, lado - 1))

    p.end()
    ruta = _guardar(clave, pm)
    _CACHE[clave] = ruta
    return ruta


# --------------------------------------------------------------- radios ----
def _opcion(marcada: bool, oscuro: bool) -> str:
    """Radio Button del kit: anillo y punto en el acento."""
    clave = f"radio_{'on' if marcada else 'off'}_{'d' if oscuro else 'c'}.png"
    if clave in _CACHE:
        return _CACHE[clave]
    if QGuiApplication.instance() is None:
        # Sin aplicacion (tests de tema): la ruta es determinista; no se pinta.
        ruta = os.path.join(_dir(), clave).replace(os.sep, "/")
        _CACHE[clave] = ruta
        return ruta
    lado = LADO
    pal = _paleta(oscuro)
    pm, p = _lienzo(lado, lado)
    p.setBrush(QColor(pal["superficie"]))

    if marcada:
        pluma = QPen(QColor(_acento(oscuro)))
        pluma.setWidthF(2.0)
        p.setPen(pluma)
        p.drawEllipse(QRectF(1, 1, lado - 2, lado - 2))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(_acento(oscuro)))
        centro = lado / 2 - 4
        p.drawEllipse(QRectF(centro, centro, 8, 8))
    else:
        pluma = QPen(QColor(pal["borde_boton"]))
        pluma.setWidthF(1.0)
        p.setPen(pluma)
        p.drawEllipse(QRectF(0.5, 0.5, lado - 1, lado - 1))

    p.end()
    ruta = _guardar(clave, pm)
    _CACHE[clave] = ruta
    return ruta


# ------------------------------------------------------------- chevrons ----
def _chevron(oscuro: bool, arriba: bool = False) -> str:
    """Flecha del Combo Box y del Spin Box: trazo de 1,5 px."""
    clave = f"chevron_{'up' if arriba else 'down'}_{'d' if oscuro else 'c'}.png"
    if clave in _CACHE:
        return _CACHE[clave]
    if QGuiApplication.instance() is None:
        # Sin aplicacion (tests de tema): la ruta es determinista; no se pinta.
        ruta = os.path.join(_dir(), clave).replace(os.sep, "/")
        _CACHE[clave] = ruta
        return ruta
    ancho, alto = 12, 8
    pal = _paleta(oscuro)
    pm, p = _lienzo(ancho, alto)
    pluma = QPen(QColor(pal["texto"]))
    pluma.setWidthF(1.4)
    pluma.setCapStyle(Qt.PenCapStyle.RoundCap)
    pluma.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pluma)
    p.setBrush(Qt.BrushStyle.NoBrush)
    trazo = QPainterPath()
    if arriba:
        trazo.moveTo(1.5, alto - 1.5)
        trazo.lineTo(ancho / 2, 1.5)
        trazo.lineTo(ancho - 1.5, alto - 1.5)
    else:
        trazo.moveTo(1.5, 1.5)
        trazo.lineTo(ancho / 2, alto - 1.5)
        trazo.lineTo(ancho - 1.5, 1.5)
    p.drawPath(trazo)
    p.end()
    ruta = _guardar(clave, pm)
    _CACHE[clave] = ruta
    return ruta


# ---------------------------------------------------------------- API -----
def casilla(marcada: bool, oscuro: bool = False) -> str:
    return _casilla(marcada, oscuro)


def opcion(marcada: bool, oscuro: bool = False) -> str:
    return _opcion(marcada, oscuro)


def chevron(oscuro: bool = False, arriba: bool = False) -> str:
    return _chevron(oscuro, arriba)
