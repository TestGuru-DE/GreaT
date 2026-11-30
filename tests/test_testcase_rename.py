"""Testfaelle umbenennen: einzeln (Doppelklick in Tabelle/Baum) und als Gruppe ("Portotestfall 1, 2, ...").

Namen sind je Generierung eindeutig, erscheinen in allen Exporten, und die Exporte behalten die
Reihenfolge der Erzeugung (nicht die alphabetische Folge der neuen Namen).
"""
import pytest

from app import models
from app.database import SessionLocal
from tests.conftest import _make_token_client


@pytest.fixture
def generation(auth_client):
    db = SessionLocal()
    p = models.Project(name="Umbenennen")
    db.add(p)
    db.flush()
    for i, (name, vals) in enumerate({"Gewicht": ["leicht", "schwer"], "Zone": ["EU", "Welt"]}.items()):
        c = models.Category(project_id=p.id, name=name, order_index=i)
        db.add(c)
        db.flush()
        for j, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j))
    db.commit()
    pid = p.id
    db.close()
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"})
    assert r.status_code == 200, r.text
    gid = r.json()["generation_id"]
    return gid


def _grant_viewer(gid, username):
    """Lese-Freigabe fuer das Projekt der Generierung (Schreiben bleibt verboten)."""
    from app.models.auth import User
    from app.project_access import grant
    db = SessionLocal()
    try:
        pid = db.get(models.Generation, gid).project_id
        grant(db, pid, db.query(User).filter_by(username=username).one().id, "viewer")
        db.commit()
    finally:
        db.close()


def _cases(client, gid):
    return client.get(f"/api/generations/{gid}/testcases").json()["testcases"]


def test_rename_single_testcase(auth_client, generation):
    tc = _cases(auth_client, generation)[0]
    r = auth_client.patch(f"/api/testcases/{tc['id']}/name", json={"name": "  Leichter   Brief \n EU "})
    assert r.status_code == 200, r.text
    assert r.json() == {"id": tc["id"], "name": "Leichter Brief EU"}
    assert _cases(auth_client, generation)[0]["name"] == "Leichter Brief EU"


def test_rename_rejects_empty_and_duplicate_names(auth_client, generation):
    first, second = _cases(auth_client, generation)[:2]
    empty = auth_client.patch(f"/api/testcases/{first['id']}/name", json={"name": "   "})
    assert empty.status_code == 422
    assert auth_client.patch(f"/api/testcases/{first['id']}/name", json={"name": "Brief"}).status_code == 200
    clash = auth_client.patch(f"/api/testcases/{second['id']}/name", json={"name": "brief"},
                              headers={"Accept-Language": "en"})
    assert clash.status_code == 409
    assert "already exists" in clash.text
    # Eigenen Namen erneut setzen ist erlaubt
    assert auth_client.patch(f"/api/testcases/{first['id']}/name", json={"name": "Brief"}).status_code == 200


def test_rename_unknown_testcase(auth_client):
    assert auth_client.patch("/api/testcases/999999/name", json={"name": "X"}).status_code == 404


def test_bulk_rename_numbers_in_generation_order(auth_client, generation):
    ids = [tc["id"] for tc in _cases(auth_client, generation)]
    r = auth_client.post(f"/api/generations/{generation}/testcases/rename", json={"prefix": "Portotestfall"})
    assert r.status_code == 200, r.text
    assert r.json() == {"count": 4, "names": [f"Portotestfall {i}" for i in range(1, 5)]}
    by_id = {tc["id"]: tc["name"] for tc in _cases(auth_client, generation)}
    assert [by_id[i] for i in ids] == [f"Portotestfall {i}" for i in range(1, 5)]

    r = auth_client.post(f"/api/generations/{generation}/testcases/rename", json={"prefix": "Fall", "start": 10})
    assert r.json()["names"] == ["Fall 10", "Fall 11", "Fall 12", "Fall 13"]


def test_bulk_rename_validation(auth_client, generation):
    assert auth_client.post(f"/api/generations/{generation}/testcases/rename", json={"prefix": "  "}).status_code == 422
    assert auth_client.post("/api/generations/999999/testcases/rename", json={"prefix": "X"}).status_code == 404


def test_renaming_needs_write_access(generation):
    viewer = _make_token_client("leserin", "viewer")
    _grant_viewer(generation, "leserin")
    tc_id = _cases(viewer, generation)[0]["id"]
    assert viewer.patch(f"/api/testcases/{tc_id}/name", json={"name": "X"}).status_code == 403
    assert viewer.post(f"/api/generations/{generation}/testcases/rename", json={"prefix": "X"}).status_code == 403


def test_exports_use_names_and_keep_generation_order(auth_client, generation):
    cases = _cases(auth_client, generation)
    # Absichtlich gegen das Alphabet benennen
    for tc, name in zip(cases, ["Zeta", "Alpha", "Mitte", "Beta"]):
        assert auth_client.patch(f"/api/testcases/{tc['id']}/name", json={"name": name}).status_code == 200
    md = auth_client.get(f"/api/generations/{generation}/export/markdown").text
    positions = [md.index(f"| {name} |") for name in ["Zeta", "Alpha", "Mitte", "Beta"]]
    assert positions == sorted(positions)
    csv_rows = [r for r in auth_client.get(f"/api/generations/{generation}/export/csv?lang=de").content
                .decode("utf-8-sig").splitlines() if r and not r.startswith('"sep=')]
    assert csv_rows[0].split(";")[0] == "Testfall"
    assert [r.split(";")[0] for r in csv_rows[1:]] == ["Zeta", "Alpha", "Mitte", "Beta"]

    import io
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(auth_client.get(f"/api/generations/{generation}/export/xlsx?lang=en").content))
    first_col = [row[0] for row in wb.active.iter_rows(values_only=True)]
    assert first_col == ["Test case", "Zeta", "Alpha", "Mitte", "Beta"]
    header = [c.value for c in wb.active[1]]
    tc_id = wb.active.cell(row=2, column=header.index("TC-ID") + 1).value
    assert isinstance(tc_id, int)  # B-05: ID bleibt Zahl


def test_gap_fill_keeps_names(auth_client, generation):
    cases = _cases(auth_client, generation)
    keep = cases[:2]
    # Generierung auf zwei Testfaelle reduzieren, damit der Lueckenschluss etwas ergaenzt
    db = SessionLocal()
    for tc in cases[2:]:
        db.query(models.TestCaseValue).filter(models.TestCaseValue.testcase_id == tc["id"]).delete()
        db.query(models.TestCase).filter(models.TestCase.id == tc["id"]).delete()
    db.commit()
    db.close()
    auth_client.post(f"/api/generations/{generation}/testcases/rename", json={"prefix": "Basisfall"})
    r = auth_client.post(f"/api/generations/{generation}/gap-fill", json={"strategy": "pairwise"})
    assert r.status_code == 200, r.text
    names = [tc["name"] for tc in _cases(auth_client, r.json()["new_generation_id"])]
    assert names[:2] == ["Basisfall 1", "Basisfall 2"]
    assert len(names) > 2 and len(set(n.lower() for n in names)) == len(names)
    assert keep  # Referenz fuer Lesbarkeit
