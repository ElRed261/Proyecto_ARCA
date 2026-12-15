"""Base común de los errores de OMS.

Una raíz permite escribir ``except OmsError`` cuando da igual cuál falló (y,
más adelante, mapear a códigos HTTP en la API). Los errores concretos siguen
viviendo en su módulo y conservan su nombre, su mensaje y su ``except`` actual.
"""

from __future__ import annotations


class OmsError(Exception):
    """Raíz de todos los errores de dominio de OMS."""
