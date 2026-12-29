"""Importa el corpus synop en disco a ``summary_logs`` (sólo lo que falta).

El archivo histórico vive como JSON en disco y la base tiene 2.554 días: los
6.378 restantes sólo existen como archivo. El calendario de Auditoría los cuenta
igual, así que sin esta importación cualquier día del archivo abre vacío.

Reglas:

* **No pisa la base.** Si el día ya tiene fila, se deja como está: la base es la
  fuente de lo que se guardó desde la aplicación. Sólo se informa el conflicto.
* **Idempotente.** Correrlo dos veces no agrega nada la segunda.
* **Valida cada archivo** con `ingest.validate_document`; un documento roto se
  cuenta como rechazado con su motivo, nunca se inventa.
* **No escribe nada en ``dry_run``.**
"""

from __future__ import annotations

from oms_core.errors import OmsError

import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from oms_core.db.repositories.summaries import upsert_summary_doc
from oms_core.services import synoptic as synoptic_service
from oms_core.services import versions as versions_service


class CorpusError(ValueError, OmsError):
    """Documento que no se puede importar, con el motivo en el mensaje."""


def datos_del_documento(doc: Any) -> tuple[str, int, int, int]:
    """(estación, año, mes, día) de un documento v3 o del esquema 1.

    No usa `ingest.validate_document`: ese valida el esquema 1 y rechaza los v3
    que escribe la aplicación hoy (``synop`` en vez de ``horas``).
    """
    if not isinstance(doc, dict):
        raise CorpusError("el documento no es un objeto JSON")
    meta = doc.get("meta")
    if not isinstance(meta, dict):
        raise CorpusError("falta el bloque 'meta'")
    station = meta.get("estacion")
    if not isinstance(station, str) or not station.strip():
        raise CorpusError("meta.estacion falta o está vacío")
    fecha = meta.get("fecha")
    if not isinstance(fecha, str) or not fecha.strip():
        raise CorpusError("meta.fecha falta o está vacío")
    if not (isinstance(doc.get("synop"), dict) or isinstance(doc.get("horas"), dict)):
        raise CorpusError("el documento no trae horas ('synop' ni 'horas')")
    # El corpus mezcla formatos: DDMMYYYY (lo que escribe la app) e ISO
    # YYYY-MM-DD (lo que dejó la migración). Se aceptan los dos.
    texto = fecha.strip()
    if "-" in texto:
        partes = texto.split("-")
        if len(partes) != 3 or not all(parte.isdigit() for parte in partes):
            raise CorpusError(f"meta.fecha '{fecha}' no es una fecha ISO válida")
        year, month, day = (int(parte) for parte in partes)
    elif len(texto) == 8 and texto.isdigit():
        day, month, year = int(texto[:2]), int(texto[2:4]), int(texto[4:])
    else:
        raise CorpusError(f"meta.fecha '{fecha}' no es DDMMYYYY ni ISO")
    try:
        station = synoptic_service.validate_station(station)
        synoptic_service.validate_fecha(f"{year:04d}-{month:02d}-{day:02d}")
    except ValueError as exc:
        raise CorpusError(str(exc)) from exc
    return station, year, month, day


@dataclass
class ImportReport:
    """Lo que pasó con el corpus, contado."""

    dry_run: bool = True
    vistos: int = 0
    importados: int = 0
    ya_en_base: int = 0
    conflictos: list[tuple[str, str]] = field(default_factory=list)
    rechazados: list[tuple[str, str]] = field(default_factory=list)

    def resumen(self) -> str:
        modo = "SIMULACIÓN" if self.dry_run else "IMPORTACIÓN"
        lineas = [
            f"{modo}: {self.vistos} archivos revisados",
            f"  importados        : {self.importados}",
            f"  ya estaban en base: {self.ya_en_base}",
            f"  conflictos        : {len(self.conflictos)} (la base manda)",
            f"  rechazados        : {len(self.rechazados)}",
        ]
        for ruta, motivo in self.rechazados[:10]:
            lineas.append(f"    rechazado {ruta}: {motivo}")
        for ruta, motivo in self.conflictos[:5]:
            lineas.append(f"    conflicto {ruta}: {motivo}")
        return "\n".join(lineas)


def registrar_documento(
    conn: sqlite3.Connection,
    doc: Any,
    *,
    actor: str = "importacion-corpus",
    reemplazar: bool = False,
    dry_run: bool = False,
) -> str:
    """Guarda un documento en ``summary_logs`` y devuelve el resultado.

    Resultados: ``importado`` (no había fila), ``reemplazado`` (había otra y
    ``reemplazar`` lo permite), ``ya_en_base`` (contenido idéntico) o
    ``conflicto`` (había otra y la base manda).

    ``reemplazar=True`` lo usa la Transformación de Excel: el documento recién
    generado desde la planilla pasa a ser el día guardado, con su versión.
    """
    station, year, month, day = datos_del_documento(doc)
    existente = conn.execute(
        "SELECT data FROM summary_logs WHERE station_id = ? AND year = ?"
        " AND month = ? AND kind = 'diario' AND day = ?",
        (station, year, month, day),
    ).fetchone()
    sha_antes: str | None = None
    if existente is not None:
        anterior = existente["data"] if hasattr(existente, "keys") else existente[0]
        # Se compara el CONTENIDO, no el texto: al importar se reescribe el JSON
        # con otro orden de claves y comparar crudo marcaba como conflicto lo
        # que ya se había importado.
        try:
            iguales = json.loads(anterior) == doc
        except (TypeError, ValueError):
            iguales = False
        if iguales:
            return "ya_en_base"
        if not reemplazar:
            # La base es la fuente de lo guardado desde la aplicación: no se pisa.
            return "conflicto"
        sha_antes = synoptic_service._sha256_text(
            anterior if isinstance(anterior, str) else json.dumps(anterior)
        )
        if dry_run:
            return "reemplazado"

    if dry_run:
        return "importado"

    body = json.dumps(doc, ensure_ascii=False)
    sha = synoptic_service._sha256_text(body)
    upsert_summary_doc(
        conn, station_id=station, year=year, month=month, kind="diario",
        data=body, sha256=sha, day=day,
    )
    try:
        versions_service.record(
            conn, station, year, month, day, actor=actor,
            sha256_before=sha_antes, sha256_after=sha,
            summary=("reemplazo del dia desde la planilla" if sha_antes is not None
                     else "importacion del dia"),
        )
    except (sqlite3.Error, ValueError):
        # La versión es trazabilidad: si falla, el día ya quedó guardado y no
        # se revierte por eso.
        pass
    return "reemplazado" if sha_antes is not None else "importado"


def importar_archivo(
    conn: sqlite3.Connection,
    ruta: Path,
    *,
    dry_run: bool = True,
    actor: str = "importacion-corpus",
    reemplazar: bool = False,
) -> str:
    """Importa un JSON. Devuelve ``importado``/``reemplazado``/``ya_en_base``/
    ``conflicto``. Lanza la excepción de validación si el documento no sirve.
    """
    texto = Path(ruta).read_text(encoding="utf-8")
    doc: Any = json.loads(texto)
    return registrar_documento(conn, doc, actor=actor, reemplazar=reemplazar,
                               dry_run=dry_run)


def importar_corpus(
    conn: sqlite3.Connection, root: str | Path, *, dry_run: bool = True,
    reemplazar: bool = False,
) -> ImportReport:
    """Recorre ``root`` entero y trae a la base los días que falten."""
    report = ImportReport(dry_run=dry_run)
    for ruta in sorted(Path(root).rglob("*.json")):
        report.vistos += 1
        try:
            resultado = importar_archivo(conn, ruta, dry_run=dry_run,
                                         reemplazar=reemplazar)
        except CorpusError as exc:
            report.rechazados.append((str(ruta), str(exc)))
            continue
        except (OSError, ValueError) as exc:
            report.rechazados.append((str(ruta), f"{type(exc).__name__}: {exc}"))
            continue
        except sqlite3.IntegrityError as exc:
            report.rechazados.append(
                (str(ruta), f"estación no registrada en stations: {exc}")
            )
            continue
        if resultado in ("importado", "reemplazado"):
            report.importados += 1
        elif resultado == "ya_en_base":
            report.ya_en_base += 1
        else:
            report.conflictos.append((str(ruta), "el día ya existe con otro contenido"))
    return report


__all__ = ["CorpusError", "ImportReport", "datos_del_documento",
           "importar_archivo", "importar_corpus", "registrar_documento"]
