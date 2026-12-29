"""Trae a la base los días del corpus synop que sólo están en disco.

    # ver qué haría, sin tocar nada
    .venv-gil/bin/python tools/importar_corpus.py --dry-run

    # importar de verdad (respalda la base antes)
    .venv-gil/bin/python tools/importar_corpus.py

    # después de transformar con «Sobrescribir»: el día del árbol reemplaza al
    # de la base (sin esto la Auditoría sigue mostrando el documento viejo)
    .venv-gil/bin/python tools/importar_corpus.py --reemplazar

El corpus se lee de la carpeta configurada (la misma que usa la Auditoría).
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from oms_core.db.connection import connect  # noqa: E402
from oms_core.paths import database_path  # noqa: E402
from oms_core.services import audit as audit_service  # noqa: E402
from oms_core.services.corpus_import import importar_corpus  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="", help="carpeta del corpus synop")
    parser.add_argument("--dry-run", action="store_true",
                        help="no escribe nada; sólo informa")
    parser.add_argument("--sin-respaldo", action="store_true",
                        help="no copia la base antes de importar")
    parser.add_argument("--reemplazar", action="store_true",
                        help="reemplaza el día en la base con el del corpus "
                             "(para después de transformar con Sobrescribir)")
    args = parser.parse_args()

    ruta_base = database_path()
    if not ruta_base.exists():
        print(f"no existe la base: {ruta_base}")
        return 1

    conn = connect(ruta_base)
    root = Path(args.root) if args.root else audit_service.resolve_base_dir(conn)
    print(f"base      : {ruta_base}")
    print(f"corpus    : {root}")

    if not args.dry_run and not args.sin_respaldo:
        sello = time.strftime("%Y%m%d_%H%M%S")
        respaldo = ruta_base.with_name(f"{ruta_base.name}.respaldo_{sello}")
        shutil.copy2(ruta_base, respaldo)
        print(f"respaldo  : {respaldo}")

    reporte = importar_corpus(conn, root, dry_run=args.dry_run,
                              reemplazar=args.reemplazar)
    print()
    print(reporte.resumen())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
