"""Lineare Expansion nutzt den markierten Default-Wert als Basisfall (Handbuch 3.6, REQ-3008).

Regression: Der Generator wertete is_default nicht aus. Basis war immer der erste Wert jeder
Kategorie, die Default-Markierung blieb ohne Wirkung auf die Testfaelle.
"""
import pytest

from app import models
from app.database import SessionLocal
from app.services import default_values_first


@pytest.fixture
def project():
    db = SessionLocal()
    p = models.Project(name="Linear Default")
    db.add(p)
    db.flush()
    spec = {"Gewicht": ["leicht", "mittel", "schwer"], "Zone": ["EU", "Welt"], "Art": ["Brief", "Paket"]}
    defaults = {"Gewicht": "mittel", "Zone": "Welt"}  # "Art" ohne Default -> erster Wert
    for ci, (cname, vals) in enumerate(spec.items()):
        c = models.Category(project_id=p.id, name=cname, order_index=ci)
        db.add(c)
        db.flush()
        for vi, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=vi, is_default=(defaults.get(cname) == v)))
    db.commit()
    pid = p.id
    db.close()
    yield pid


def _cases(gid):
    db = SessionLocal()
    try:
        out = []
        for tc in db.query(models.TestCase).filter(models.TestCase.generation_id == gid).order_by(models.TestCase.id):
            rows = (
                db.query(models.Category.name, models.TestCaseValue.value)
                .join(models.Category, models.Category.id == models.TestCaseValue.category_id)
                .filter(models.TestCaseValue.testcase_id == tc.id)
            )
            out.append(dict(rows))
        return out
    finally:
        db.close()


BASE = {"Gewicht": "mittel", "Zone": "Welt", "Art": "Brief"}


def _assert_linear_around_base(cases):
    assert BASE in cases
    # Jeder weitere Testfall weicht in genau einer Kategorie von der Basis ab
    for tc in cases:
        assert sum(tc[k] != BASE[k] for k in BASE) <= 1, tc
    # Alle Werte sind abgedeckt: 1 Basis + (3-1) + (2-1) + (2-1) = 5 Testfaelle
    assert len(cases) == 5


def test_generate_linear_uses_default_values_as_base(auth_client, project):
    r = auth_client.post(f"/api/projects/{project}/generate", json={"strategy": "linear"})
    assert r.status_code == 200, r.text
    _assert_linear_around_base(_cases(r.json()["generation_id"]))


def test_generate_linear_with_empty_seed_set_uses_default_values_as_base(auth_client, project):
    """Seed-Pfad ohne Seeds generiert normal und muss ebenfalls die Defaults nutzen.

    (Mit Seeds ergaenzt "linear" nur fehlende Werte zu den Seeds, ohne Basisfall.)"""
    from app.models.seed import SeedSet
    db = SessionLocal()
    ss = SeedSet(project_id=project, name="leer")
    db.add(ss)
    db.commit()
    sid = ss.id
    db.close()
    r = auth_client.post(f"/api/projects/{project}/generate", json={"strategy": "linear", "seed_set_id": sid})
    assert r.status_code == 200, r.text
    _assert_linear_around_base(_cases(r.json()["generation_id"]))


def test_without_default_the_first_value_is_the_base():
    cats = {"A": ["a1", "a2"], "B": ["b1", "b2", "b3"]}
    assert default_values_first(cats, {}) == cats
    assert default_values_first(cats, {"B": "b3"}) == {"A": ["a1", "a2"], "B": ["b3", "b1", "b2"]}
    # Unbekannter Default (z. B. veraltet) aendert nichts
    assert default_values_first(cats, {"A": "zz"}) == cats


def test_other_strategies_keep_value_order(auth_client, project):
    """Nur die Lineare Expansion wird umsortiert; z. B. Each Choice bleibt unveraendert."""
    r = auth_client.post(f"/api/projects/{project}/generate", json={"strategy": "each"})
    assert r.status_code == 200, r.text
    first = _cases(r.json()["generation_id"])[0]
    assert first["Gewicht"] == "leicht"
