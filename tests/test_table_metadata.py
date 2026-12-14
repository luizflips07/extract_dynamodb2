"""Metadados obrigatórios de cada tabela, publicados no catálogo do DataZone.

Roda no `validate` (Pull Request) e no `deploy`: sem os campos, o GitHub Actions falha.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
MIN_COLUMN_DESCRIPTION = 30
REQUIRED = ("description", "owner", "domain", "classification", "update_frequency")
CLASSIFICATIONS = ("public", "internal", "confidential", "restricted")
FREQUENCIES = ("tempo_real", "horaria", "diaria", "semanal", "mensal", "sob_demanda")
FILES = sorted((ROOT / "tables").glob("*.yaml")) + sorted((ROOT / "tables" / "_examples").glob("*.yaml"))


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def problems(table: dict) -> list[str]:
    metadata = table.get("metadata") or {}
    found = [f"metadata.{key} é obrigatório" for key in REQUIRED if not _text(metadata.get(key))]
    if _text(metadata.get("classification")) not in ("", *CLASSIFICATIONS):
        found.append(f"metadata.classification deve ser um de: {', '.join(CLASSIFICATIONS)}")
    if _text(metadata.get("update_frequency")) not in ("", *FREQUENCIES):
        found.append(f"metadata.update_frequency deve ser um de: {', '.join(FREQUENCIES)}")
    for column in table.get("columns") or []:
        if not isinstance(column.get("personal_data"), bool):
            found.append(f"coluna {column.get('name')}: personal_data deve ser true ou false")
        size = len(_text(column.get("description")))
        if size < MIN_COLUMN_DESCRIPTION:
            found.append(f"coluna {column.get('name')}: description com {size} caracteres "
                         f"(mínimo {MIN_COLUMN_DESCRIPTION})")
    return found


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_table_has_metadata(path):
    found = problems(yaml.safe_load(path.read_text(encoding="utf-8")))
    assert not found, f"{path.relative_to(ROOT).as_posix()}:\n  " + "\n  ".join(found)


def _table(description="x" * 30, personal_data=False, update_frequency="diaria") -> dict:
    return {"metadata": {"description": "d", "owner": "o", "domain": "d", "classification": "internal",
                         "update_frequency": update_frequency},
            "columns": [{"name": "a", "description": description, "personal_data": personal_data}]}


@pytest.mark.parametrize("description, ok", [("", False), ("x" * 29, False), (" " * 40, False), ("x" * 30, True)])
def test_column_description_minimum(description, ok):
    assert (not problems(_table(description=description))) is ok


@pytest.mark.parametrize("value, ok", [(True, True), (False, True), (None, False), ("sim", False)])
def test_personal_data_is_a_required_boolean(value, ok):
    assert (not problems(_table(personal_data=value))) is ok


@pytest.mark.parametrize("value, ok", [("diaria", True), ("", False), ("de vez em quando", False)])
def test_update_frequency_values(value, ok):
    assert (not problems(_table(update_frequency=value))) is ok


def test_metadata_is_required():
    assert len(problems({"columns": []})) == len(REQUIRED)
