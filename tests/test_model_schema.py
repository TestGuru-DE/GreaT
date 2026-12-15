"""Veroeffentlichtes JSON-Schema des Modellformats (schemas/great-model.v1.schema.json).

Das Schema wird aus dem Pydantic-Modell erzeugt (Import-Format, Feldnamen wie in der Datei)
und darf nicht davon abweichen. Die Beispiele unter examples/ muessen gueltig sein.

Schema neu erzeugen:  python tools/generate_model_schema.py
"""
import json
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO / "schemas" / "great-model.v1.schema.json"
EXAMPLES = sorted((REPO / "examples").glob("*.great.yaml"))

sys.path.insert(0, str(REPO / "tools"))
from generate_model_schema import build_schema  # noqa: E402


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def test_schema_matches_model():
    assert _schema() == build_schema(), "Schema veraltet: python tools/generate_model_schema.py ausfuehren"


def test_schema_describes_all_top_level_fields():
    from app.model_io.models import GreatModel
    expected = {f.alias or name for name, f in GreatModel.model_fields.items()}
    assert set(_schema()["properties"]) == expected


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_are_valid_models(path):
    from app.model_io.models import GreatModel
    GreatModel.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_validate_against_schema(path):
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(instance=yaml.safe_load(path.read_text(encoding="utf-8")), schema=_schema())
