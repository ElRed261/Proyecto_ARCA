"""Punto de entrada del sandbox: monta las páginas REALES de la app.

    .venv-gil/bin/python sandbox_ui/app.py

El maquetado a mano quedó archivado en `sandbox_ui/mockup_v2.py`; se conserva
sólo como referencia de la dirección visual que se discutió.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandbox_ui.espejo import main

if __name__ == "__main__":
    raise SystemExit(main())
