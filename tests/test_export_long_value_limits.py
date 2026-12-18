"""Testfall-Export: Langwert-Platzhalter (<STR len=N charset=X>) nur bis zu festen Grenzen ausschreiben."""
import pytest

from app import export_utils
from combinatorics import symbolic_values

FORMATS = ["export/csv", "export/json", "export/xlsx", "export/json-data-driven", "export/pytest", "delta/export?scope=all"]


def _symbolic(length, charset="alnum"):
    return f"<STR len={length} charset={charset}>"


@pytest.fixture
def generation(auth_client):
    """Legt ein Projekt mit den Werten an und liefert die Generierungs-ID."""
    def make(*values):
        pid = auth_client.post("/api/projects", json={"name": "Langwerte"}).json()["id"]
        cid = auth_client.post(f"/api/projects/{pid}/categories", json={"name": "Text"}).json()["id"]
        for value in values:
            assert auth_client.post(f"/api/categories/{cid}/values", json={"value": value}).status_code == 200
        gid = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"}).json()["generation_id"]
        # Stabile Neugenerierung: nur dafuer gibt es auch den Delta-Export
        return auth_client.post(f"/api/generations/{gid}/regenerate").json()["generation_id"]
    return make


@pytest.fixture
def small_limits(monkeypatch):
    """Kleine Grenzen, damit die Tests keine grossen Zeichenketten erzeugen."""
    monkeypatch.setattr(symbolic_values, "MAX_CONCRETE_LENGTH", 1000, raising=False)
    monkeypatch.setattr(export_utils, "MAX_EXPORT_CONCRETE_CHARS", 2500, raising=False)


def test_default_limits():
    assert symbolic_values.MAX_CONCRETE_LENGTH == 1_000_000
    assert export_utils.MAX_EXPORT_CONCRETE_CHARS == 50_000_000


def test_value_up_to_limit_is_written_out(small_limits):
    assert len(export_utils.ConcreteValues().value(_symbolic(1000))) == 1000


@pytest.mark.parametrize("value", [_symbolic(1001), _symbolic(0), _symbolic(600, "unbekannt"), _symbolic("9" * 5000)],
                         ids=["zu-lang", "laenge-0", "zeichensatz", "riesige-zahl"])
def test_other_placeholders_stay_unchanged(small_limits, value):
    assert export_utils.ConcreteValues().value(value) == value


def test_concretize_refuses_lengths_over_limit(small_limits):
    with pytest.raises(ValueError):
        symbolic_values.concretize_symbolic(_symbolic(1001), seed=1)


@pytest.mark.parametrize("path", FORMATS)
def test_export_keeps_placeholder_over_limit(auth_client, small_limits, generation, path):
    r = auth_client.get(f"/api/generations/{generation(_symbolic(1001), _symbolic(0))}/{path}")
    assert r.status_code == 200, r.text[:300]
    if "xlsx" not in path:
        assert "len=1001" in r.text and len(r.content) < 10_000


@pytest.mark.parametrize("path", FORMATS)
def test_export_over_total_limit_is_rejected(auth_client, small_limits, generation, path):
    gid = generation(_symbolic(900), _symbolic(901), _symbolic(902))
    r = auth_client.get(f"/api/generations/{gid}/{path}", headers={"Accept-Language": "en"})
    assert r.status_code == 422, (r.status_code, len(r.content))
    assert r.json()["code"] == "export_too_large"
    assert "too large" in r.json()["detail"]


def test_total_limit_counts_every_test_case():
    values = export_utils.ConcreteValues(limit=2000)
    assert len(values.value(_symbolic(1000))) == 1000
    values.value(_symbolic(1000))
    with pytest.raises(Exception) as e:
        values.value(_symbolic(1000))
    assert getattr(e.value, "status_code", None) == 422
