"""Rellena el grupo YYGGiw en los días ya guardados que lo tienen vacío.

El esquema no se toca: cada grupo del SYNOP ya vive en su propia clave
(`grupos["YYGGiw"]`, `grupos["IrIXHVV"]`, …). Lo que falta es completar el
histórico, guardado antes de que la aplicación lo derivara.

    # ver qué haría
    .venv-gil/bin/python tools/rellenar_yyggiw.py --dry-run

    # aplicar (respalda la base antes)
    .venv-gil/bin/python tools/rellenar_yyggiw.py

Sólo completa horas cuyo `YYGGiw` esté vacío. Un valor existente no se toca.
Cada día modificado queda versionado.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from oms_core.db.connection import connect  # noqa: E402
from oms_core.db.repositories.summaries import upsert_summary_doc  # noqa: E402
from oms_core.paths import database_path  # noqa: E402
from oms_core.services import synoptic as sv  # noqa: E402
from oms_core.services import versions as versions_service  # noqa: E402


def _horas(doc: dict) -> dict:
    horas = doc.get("synop")
    if not isinstance(horas, dict):
        horas = doc.get("horas")
    return horas if isinstance(horas, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sin-respaldo", action="store_true")
    args = parser.parse_args()

    ruta = database_path()
    if not ruta.exists():
        print(f"no existe la base: {ruta}")
        return 1
    if not args.dry_run and not args.sin_respaldo:
        sello = time.strftime("%Y%m%d_%H%M%S")
        respaldo = ruta.with_name(f"{ruta.name}.respaldo_yyggiw_{sello}")
        shutil.copy2(ruta, respaldo)
        print(f"respaldo: {respaldo}")

    conn = connect(ruta)
    conn.row_factory = sqlite3.Row
    dias = conn.execute(
        "SELECT id, station_id, year, month, day, data FROM summary_logs"
        " WHERE kind = 'diario' ORDER BY station_id, year, month, day"
    ).fetchall()

    tocados = horas_rellenas = ya_tenian = sin_lugar = 0
    for fila in dias:
        try:
            doc = json.loads(fila["data"])
        except (TypeError, ValueError):
            continue
        station = str(fila["station_id"])
        iw = sv.iw_de_estacion(conn, station)
        fecha = f"{fila['year']:04d}-{fila['month']:02d}-{int(fila['day']):02d}"
        cambio = False
        for hora, seccion in _horas(doc).items():
            if not isinstance(seccion, dict):
                continue
            grupos = seccion.get("grupos")
            if not isinstance(grupos, dict):
                grupos = seccion.setdefault("grupos", {})
            if str(grupos.get("YYGGiw") or "").strip():
                ya_tenian += 1
                continue
            valor = sv.yyggiw_derivado(fecha, hora, iw)
            if not valor:
                sin_lugar += 1
                continue
            grupos["YYGGiw"] = valor
            horas_rellenas += 1
            cambio = True
        if not cambio:
            continue
        tocados += 1
        if args.dry_run:
            continue
        cuerpo = json.dumps(doc, ensure_ascii=False)
        sha = sv._sha256_text(cuerpo)
        upsert_summary_doc(
            conn, station_id=station, year=int(fila["year"]),
            month=int(fila["month"]), kind="diario", data=cuerpo,
            sha256=sha, day=int(fila["day"]),
        )
        try:
            versions_service.record(
                conn, station, int(fila["year"]), int(fila["month"]),
                int(fila["day"]), actor="relleno-yyggiw",
                sha256_before=sv._sha256_text(fila["data"]), sha256_after=sha,
                summary="relleno del grupo YYGGiw",
            )
        except (sqlite3.Error, ValueError):
            pass

    modo = "SIMULACIÓN" if args.dry_run else "APLICADO"
    print(f"{modo}: {len(dias)} días revisados")
    print(f"  días modificados        : {tocados}")
    print(f"  horas completadas       : {horas_rellenas}")
    print(f"  horas que ya tenían dato: {ya_tenian}")
    print(f"  horas sin lugar         : {sin_lugar}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
