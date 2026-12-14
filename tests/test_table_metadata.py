"""Metadados obrigatórios de cada tabela, publicados no catálogo do DataZone.

Roda no `validate` (Pull Request) e no `deploy`: sem os campos, o GitHub Actions falha.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
MIN_COLUMN_DESCRIPTION = 30
REQUIRED = ("description", "owner", "domain", "classification")
CLASSIFICATIONS = ("public", "internal", "confidential", "restricted")
FILES = sorted((ROOT / "tables").glob("*.yaml")) + sorted((ROOT / "tables" / "_examples").glob("*.yaml"))


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def problems(table: dict) -> list[str]:
    metadata = table.get("metadata") or {}
    found = [f"metadata.{key} é obrigatório" for key in REQUIRED if not _text(metadata.get(key))]
    if _text(metadata.get("classification")) not in ("", *CLASSIFICATIONS):
        found.append(f"metadata.classification deve ser um de: {', '.join(CLASSIFICATIONS)}")
    for column in table.get("columns") or []:
        size = len(_text(column.get("description")))
        if size < MIN_COLUMN_DESCRIPTION:
            found.append(f"coluna {column.get('name')}: description com {size} caracteres "
                         f"(mínimo {MIN_COLUMN_DESCRIPTION})")
    return found


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_table_has_metadata(path):
    found = problems(yaml.safe_load(path.read_text(encoding="utf-8")))
    assert not found, f"{path.relative_to(ROOT).as_posix()}:\n  " + "\n  ".join(found)


@pytest.mark.parametrize("description, ok", [("", False), ("x" * 29, False), (" " * 40, False), ("x" * 30, True)])
def test_column_description_minimum(description, ok):
    table = {"metadata": {"description": "d", "owner": "o", "domain": "d", "classification": "internal"},
             "columns": [{"name": "a", "description": description}]}
    assert (not problems(table)) is ok


def test_metadata_is_required():
    assert len(problems({"columns": []})) == len(REQUIRED)
