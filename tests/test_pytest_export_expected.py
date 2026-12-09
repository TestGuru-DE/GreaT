"""pytest-Export: erwartete Ergebnisse aus Ergebnis-Kategorien, Markierung von Negativtests."""
import importlib.util
import subprocess
import sys

import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def gid(auth_client):
    """Eingabe Menge (0 ist Fehlerwert), Ergebnis-Kategorie Status; Each Choice mit gesetzten Ergebnissen."""
    db = SessionLocal()
    p = models.Project(name="pytest-Export")
    db.add(p)
    db.flush()
    menge = models.Category(project_id=p.id, name="Menge", order_index=0)
    status = models.Category(project_id=p.id, name='Status "Antwort"', order_index=1, is_result=True)
    db.add_all([menge, status])
    db.flush()
    db.add_all([models.Value(category_id=menge.id, value="1", order_index=0),
                models.Value(category_id=menge.id, value="0", order_index=1, allowed=False),
                models.Value(category_id=status.id, value="ok", order_index=0),
                models.Value(category_id=status.id, value="abgelehnt", order_index=1)])
    db.commit()
    pid = p.id
    db.close()
    gid = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "each"}).json()["generation_id"]
    tcs = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
    for tc in tcs:
        value = "abgelehnt" if tc["assignments"]["Menge"] == "0" else "ok"
        r = auth_client.patch(f"/api/testcases/{tc['id']}/assignments",
                              json={"category_name": 'Status "Antwort"', "value": value})
        assert r.status_code == 200, r.text
    return gid


def _write(auth_client, gid, tmp_path, body=None):
    text = auth_client.get(f"/api/generations/{gid}/export/pytest").text
    if body is not None:
        # Anbindung an ein "System unter Test" ersetzen, um die erzeugten Asserts auszufuehren
        text = text.replace('    pytest.skip("run_system_under_test() is not implemented yet")', body)
    path = tmp_path / "test_export_run.py"
    path.write_text(text, encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]\nmarkers =\n    negative: Fehlerwert\n", encoding="utf-8")
    return text, path


def _run(path, *args):
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args, str(path)],
                          cwd=path.parent, capture_output=True, text=True)


def test_expected_parameters_and_negative_marker(auth_client, gid, tmp_path):
    text, path = _write(auth_client, gid, tmp_path)
    assert 'pytest.skip("TODO")' not in text
    spec = importlib.util.spec_from_file_location("export_mod", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    mark = module.test_generated.pytestmark[0]
    assert [a.strip() for a in mark.args[0].split(",")] == ["Menge", "expected_Status__Antwort_"]
    by_value = {p.values[0]: p for p in mark.args[1]}
    assert by_value["1"].values[1] == "ok" and not by_value["1"].marks
    assert by_value["0"].values[1] == "abgelehnt"
    assert [m.name for m in by_value["0"].marks] == ["negative"]


def test_skips_until_system_is_connected(auth_client, gid, tmp_path):
    _, path = _write(auth_client, gid, tmp_path)
    proc = _run(path)
    assert proc.returncode == 0 and "2 skipped" in proc.stdout, proc.stdout + proc.stderr


def test_assertions_compare_actual_with_expected(auth_client, gid, tmp_path):
    good = "    return {'Status \"Antwort\"': 'abgelehnt' if Menge == '0' else 'ok'}"
    _, path = _write(auth_client, gid, tmp_path, good)
    proc = _run(path)
    assert proc.returncode == 0 and "2 passed" in proc.stdout, proc.stdout + proc.stderr
    assert "1 passed" in _run(path, "-m", "negative").stdout

    _, path = _write(auth_client, gid, tmp_path, "    return {'Status \"Antwort\"': 'ok'}")
    proc = _run(path)
    assert "1 failed, 1 passed" in proc.stdout, proc.stdout + proc.stderr


def test_without_result_categories_no_assert(auth_client):
    db = SessionLocal()
    p = models.Project(name="pytest-ohne-Ergebnis")
    db.add(p)
    db.flush()
    c = models.Category(project_id=p.id, name="A", order_index=0)
    db.add(c)
    db.flush()
    db.add(models.Value(category_id=c.id, value="a", order_index=0))
    db.commit()
    pid = p.id
    db.close()
    gid = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "each"}).json()["generation_id"]
    text = auth_client.get(f"/api/generations/{gid}/export/pytest").text
    assert "assert " not in text and "expected_" not in text
    assert "run_system_under_test(A)" in text
    assert "negative" not in text
