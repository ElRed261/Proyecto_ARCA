"""Grupo 1: red de seguridad del backend, sin cambiar comportamiento."""

from __future__ import annotations

import json
import sqlite3

import pytest

from oms_core.db.connection import connect, ensure_row_factory
from oms_core.errors import OmsError


def test_todos_los_errores_de_dominio_comparten_raiz():
    from oms_core.db.repositories.audit import MarkConflictError
    from oms_core.paths import PathConfigError
    from oms_core.services.audit import AuditError
    from oms_core.services.auth import AuthError
    from oms_core.services.corpus_import import CorpusError
    from oms_core.services.document_schema import DocumentSchemaError
    from oms_core.services.ingest import IngestError
    from oms_core.services.summary import SummaryError
    from oms_core.services.synoptic import SaveError

    for clase in (SaveError, AuditError, SummaryError, AuthError, PathConfigError,
                  MarkConflictError, IngestError, DocumentSchemaError, CorpusError):
        assert issubclass(clase, OmsError), clase
        assert issubclass(clase, Exception)


def test_los_errores_que_eran_valueerror_siguen_siendo_valueerror():
    """No se rompe ningún `except ValueError` existente."""
    from oms_core.services.ingest import IngestError
    from oms_core.services.document_schema import DocumentSchemaError

    for clase in (IngestError, DocumentSchemaError):
        assert issubclass(clase, ValueError), clase


def test_escritura_atomica_deja_el_archivo_y_no_basura(tmp_path):
    from oms_core.services.atomic_io import escribir_json_atomico

    destino = tmp_path / "sub" / "dia.json"
    escribir_json_atomico(destino, {"a": 1, "b": "ñ"})
    assert json.loads(destino.read_text(encoding="utf-8")) == {"a": 1, "b": "ñ"}
    assert [p.name for p in destino.parent.iterdir()] == ["dia.json"]


def test_escritura_atomica_respeta_modo(tmp_path):
    from oms_core.services.atomic_io import escribir_texto_atomico

    destino = tmp_path / "secreto.txt"
    escribir_texto_atomico(destino, "hola", modo=0o600)
    assert (destino.stat().st_mode & 0o777) == 0o600


def test_si_la_escritura_falla_no_deja_el_destino_a_medias(tmp_path, monkeypatch):
    from oms_core.services import atomic_io

    destino = tmp_path / "x.json"
    destino.write_text("viejo", encoding="utf-8")

    def explotar(*_a, **_k):
        raise OSError("disco lleno")

    monkeypatch.setattr(atomic_io.os, "replace", explotar)
    with pytest.raises(OSError):
        atomic_io.escribir_texto_atomico(destino, "nuevo")
    assert destino.read_text(encoding="utf-8") == "viejo"
    assert [p.name for p in tmp_path.iterdir()] == ["x.json"]


def test_una_conexion_pelada_se_explica_clara():
    pelada = sqlite3.connect(":memory:")
    with pytest.raises(TypeError, match="connection.connect"):
        ensure_row_factory(pelada)
    ensure_row_factory(connect(":memory:"))


def test_get_summary_doc_avisa_si_le_pasan_conexion_pelada(fresh_db):
    from oms_core.db.repositories.summaries import get_summary_doc

    pelada = sqlite3.connect(":memory:")
    with pytest.raises(TypeError, match="connection.connect"):
        get_summary_doc(pelada, "78486", 2026, 8, "diario", day=1)
