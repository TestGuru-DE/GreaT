"""JSON-Schema des Modellformats aus dem Pydantic-Modell erzeugen.

Aufruf im Projektordner:  python tools/generate_model_schema.py
Schreibt schemas/great-model.v1.schema.json. tests/test_model_schema.py prueft, dass die
Datei zum Modell passt.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "great-model.v1.schema.json"
SCHEMA_ID = "https://great-testdesign.de/schemas/great-model.v1.schema.json"


def build_schema() -> dict:
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    from app.model_io.models import GreatModel

    schema = GreatModel.model_json_schema(by_alias=True, mode="validation")
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": SCHEMA_ID, **schema}


def main() -> None:
    # Nur das Modell wird gebraucht: beim Import keine Schluesseldatei im Projektordner anlegen
    os.environ.setdefault("JWT_SECRET_KEY", "schema-generator")
    os.environ.setdefault("JWT_REFRESH_SECRET_KEY", "schema-generator")
    SCHEMA_PATH.write_text(json.dumps(build_schema(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Geschrieben: {SCHEMA_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
