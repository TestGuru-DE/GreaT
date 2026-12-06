"""Lueckenschluss und Seed-Generierung in Projekten mit Ergebnis-Kategorie.

Regression: Beide brachen mit Fehler 500 ab, sobald das Projekt eine Ergebnis-Kategorie
hatte (z. B. "Portopreis" im Beispiel Portoberechnung).
"""
import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def pid():
    db = SessionLocal()
    p = models.Project(name="Porto mit Ergebnis")
    db.add(p)
    db.flush()
    for i, (name, is_result) in enumerate([("Gewicht", False), ("Zielland", False), ("Transportart", False),
                                           ("Portopreis", True)]):
        c = models.Category(project_id=p.id, name=name, order_index=i, is_result=is_result)
        db.add(c)
        db.flush()
        for j in range(3):
            db.add(models.Value(category_id=c.id, value=f"{name}-{j}", order_index=j))
    db.commit()
    pid = p.id
    db.close()
    return pid


def test_gap_fill_with_result_category(auth_client, pid):
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "pairwise"})
    assert r.status_code == 200, r.text
    gid = r.json()["generation_id"]
    r = auth_client.post(f"/api/generations/{gid}/gap-fill")
    assert r.status_code == 200, r.text


def test_seed_generation_with_result_category(auth_client, pid):
    seeds = [{"Gewicht": "Gewicht-0", "Zielland": "Zielland-1", "Transportart": None}]
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "pairwise", "seeds": seeds})
    assert r.status_code == 200, r.text
    assert r.json()["seeds_count"] == 1
