"""Escritura de archivos que sobrevive a un corte a mitad.

Escribir con ``Path.write_text`` deja el archivo truncado si el proceso muere a
mitad. El patrón seguro es escribir en un temporal en la misma carpeta y
renombrarlo encima del destino: el renombre es atómico dentro del mismo
sistema de archivos.

Ya se usaba a mano en la publicación del corpus (`synoptic._publicar_en_arbol`);
acá se centraliza para el resto de los archivos.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def escribir_texto_atomico(ruta: str | Path, texto: str, *, modo: int | None = None) -> Path:
    """Escribe ``texto`` en ``ruta`` de forma atómica y devuelve la ruta."""
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(
        dir=str(destino.parent), prefix=f".{destino.name}.", suffix=".tmp"
    )
    tmp = Path(temporal)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            archivo.write(texto)
            archivo.flush()
            os.fsync(archivo.fileno())
        if modo is not None:
            os.chmod(tmp, modo)
        os.replace(tmp, destino)
    except BaseException:
        # Si algo falla a mitad no se deja basura: el destino queda como estaba.
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return destino


def escribir_json_atomico(
    ruta: str | Path, datos: Any, *, indent: int | None = None, modo: int | None = None
) -> Path:
    """Atajo para documentos JSON."""
    return escribir_texto_atomico(
        ruta, json.dumps(datos, ensure_ascii=False, indent=indent), modo=modo
    )
