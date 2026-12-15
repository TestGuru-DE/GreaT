"""Importe lesen hochgeladene Dateien nur bis zu einer Groessengrenze (413 statt Speicherlast)."""
import io
import itertools

from app import upload_limits

_counter = itertools.count()
_BIG = b'{"dataclasses": [], "pad": "' + b"x" * (upload_limits.MAX_IMPORT_BYTES + 10) + b'"}'


def test_dataclasses_import_too_large(auth_client):
    r = auth_client.post("/api/dataclasses/import-user",
                         files={"file": ("dc.json", io.BytesIO(_BIG), "application/json")})
    assert r.status_code == 413
    assert r.json()["code"] == "upload_too_large"


def test_dataclasses_import_rejects_non_object(auth_client):
    r = auth_client.post("/api/dataclasses/import-user",
                         files={"file": ("dc.json", io.BytesIO(b"[1, 2]"), "application/json")})
    assert r.status_code == 400


def test_seed_csv_import_too_large(auth_client):
    pid = auth_client.post("/api/projects", json={"name": f"Upload-{next(_counter)}"}).json()["id"]
    big = b"a\n" + b"x" * (upload_limits.MAX_IMPORT_BYTES + 10)
    r = auth_client.post(f"/api/projects/{pid}/seed-sets/import-csv", data={"name": "S"},
                         files={"csv_content": ("s.csv", io.BytesIO(big), "text/csv")})
    assert r.status_code == 413


def test_dataclasses_import_rejects_bad_items(auth_client):
    r = auth_client.post("/api/dataclasses/import-user",
                         files={"file": ("dc.json", io.BytesIO(b'{"dataclasses": [1, {"name": 3}]}'),
                                         "application/json")})
    assert r.status_code == 400
