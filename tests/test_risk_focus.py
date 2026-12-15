"""Risikobasierte Generierung mit Kategorie- und Wertgewichten als Fokus-Testfaelle.

Anteil eines Werts = Kategorieanteil x Wertanteil. Beispiel des Projektinhabers:
Kategorie "Gewicht" 3, "Zone" 1; Werte "leicht" 1 und "schwer" 3 -> schwer = 3/4 x 3/4 = 9/16.
"""
import io
import json
import zipfile
from fractions import Fraction

import pytest

from app import models
from app.database import SessionLocal
from combinatorics.risk_based import allocate, generate, risk_shares, suggested_count
from core.rules.rule_engine import ForbiddenRule, RuleEngine

EXAMPLE = {"Gewicht": [("leicht", 1), ("schwer", 3)], "Zone": [("EU", 1), ("Welt", 1)]}
EXAMPLE_WEIGHTS = {"Gewicht": 3, "Zone": 1}


def test_shares_follow_the_owner_example():
    shares = risk_shares(EXAMPLE, EXAMPLE_WEIGHTS)
    expected = {("Gewicht", "leicht"): Fraction(3, 16), ("Gewicht", "schwer"): Fraction(9, 16),
                ("Zone", "EU"): Fraction(1, 8), ("Zone", "Welt"): Fraction(1, 8)}
    assert {k: Fraction(v).limit_denominator(1000) for k, v in shares.items()} == expected
    assert abs(sum(shares.values()) - 1) < 1e-9


def test_unweighted_categories_count_as_one():
    shares = risk_shares(EXAMPLE)  # keine Kategoriegewichte -> beide 1
    assert shares[("Gewicht", "schwer")] == pytest.approx(0.5 * 0.75)
    assert shares[("Zone", "EU")] == pytest.approx(0.25)


def test_suggestion_and_allocation():
    shares = risk_shares(EXAMPLE, EXAMPLE_WEIGHTS)
    assert suggested_count(shares) == 8  # kleinster Anteil 1/8
    assert allocate(shares, 16) == {("Gewicht", "leicht"): 3, ("Gewicht", "schwer"): 9,
                                    ("Zone", "EU"): 2, ("Zone", "Welt"): 2}
    # Zu kleine Anzahl: jeder Wert trotzdem mindestens einmal
    assert sorted(allocate(shares, 2).values()) == [1, 1, 1, 1]


BIG = {
    "Gewicht": [("leicht", 1), ("mittel", 1), ("schwer", 5)],
    "Zone": [("EU", 1), ("Welt", 1), ("Ueberall", 1)],
    "Art": [("Brief", 1), ("Paket", 1), ("Express", 1)],
    "Kunde": [("Neu", 1), ("Stamm", 1), ("VIP", 1)],
}


def test_first_focus_uses_defaults_and_count_is_met():
    tcs = generate(BIG, category_weights={"Gewicht": 4}, defaults={"Gewicht": "mittel", "Zone": "EU"}, count=30)
    assert len(tcs) == 30
    assert len({tuple(sorted(t.items())) for t in tcs}) == 30  # keine Duplikate
    # Riskantester Wert zuerst, Umfeld auf Default (ohne Default: erster Wert)
    assert tcs[0] == {"Gewicht": "schwer", "Zone": "EU", "Art": "Brief", "Kunde": "Neu"}
    # Jeder Wert kommt vor, der riskante Wert deutlich haeufiger
    for cat, vals in BIG.items():
        for v, _ in vals:
            assert any(t[cat] == v for t in tcs), (cat, v)
    count = {v: sum(t["Gewicht"] == v for t in tcs) for v in ("leicht", "mittel", "schwer")}
    assert count["schwer"] > count["leicht"] and count["schwer"] > 10


def test_category_weight_shifts_focus_between_categories():
    light = generate(BIG, count=40)
    heavy = generate(BIG, category_weights={"Kunde": 10}, count=40)
    vip_light = sum(t["Kunde"] == "VIP" for t in light)
    vip_heavy = sum(t["Kunde"] == "VIP" for t in heavy)
    assert vip_heavy > vip_light


def test_rules_are_respected():
    engine = RuleEngine([ForbiddenRule("Gewicht", "schwer", "Art", "Brief")])
    tcs = generate(BIG, rule_engine=engine, category_weights={"Gewicht": 4}, count=30)
    assert tcs and all(not (t["Gewicht"] == "schwer" and t["Art"] == "Brief") for t in tcs)
    assert any(t["Art"] == "Brief" for t in tcs) and any(t["Gewicht"] == "schwer" for t in tcs)


# --------------------------------------------------------------------------- ueber die API

@pytest.fixture
def project():
    db = SessionLocal()
    p = models.Project(name="Risiko Kategorien")
    db.add(p)
    db.flush()
    ids = {}
    for i, (cname, vals) in enumerate(BIG.items()):
        c = models.Category(project_id=p.id, name=cname, order_index=i)
        db.add(c)
        db.flush()
        ids[cname] = c.id
        for j, (v, w) in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j, risk_weight=w))
    db.commit()
    pid = p.id
    db.close()
    return pid, ids


def test_category_weight_is_editable_and_drives_generation(auth_client, project):
    pid, ids = project
    r = auth_client.patch(f"/api/categories/{ids['Gewicht']}/properties", json={"risk_weight": 4})
    assert r.status_code == 200 and r.json()["risk_weight"] == 4
    assert auth_client.patch(f"/api/categories/{ids['Gewicht']}/properties", json={"risk_weight": 11}).status_code == 422

    dist = auth_client.get(f"/api/projects/{pid}/risk-distribution").json()
    cats = {c["name"]: c for c in dist["categories"]}
    assert cats["Gewicht"]["share"] == pytest.approx(4 / 7)
    assert dist["suggested_count"] == dist["count"]
    focus = {(v["category"], v["value"]): v["focus"] for v in dist["values"]}
    assert focus[("Gewicht", "schwer")] > focus[("Gewicht", "leicht")]
    assert sum(focus.values()) == dist["count"]

    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "risk_based", "testcase_count": 25})
    assert r.status_code == 200, r.text
    assert r.json()["count"] == 25
    with_25 = auth_client.get(f"/api/projects/{pid}/risk-distribution?count=25").json()
    assert with_25["count"] == 25 and sum(v["focus"] for v in with_25["values"]) == 25


def test_category_weight_in_model_file_and_backup(admin_client, project):
    pid, ids = project
    admin_client.patch(f"/api/categories/{ids['Kunde']}/properties", json={"risk_weight": 7})
    model = admin_client.get(f"/api/v1/projects/{pid}/model?format=json").json()
    assert {c["name"]: c["riskWeight"] for c in model["categories"]}["Kunde"] == 7

    imported = admin_client.post("/api/v1/projects/import-model?content_type=application/json",
                                 content=json.dumps(model | {"projectName": "Risiko Import"}),
                                 headers={"Content-Type": "application/json"})
    assert imported.status_code in (200, 201), imported.text
    new_pid = imported.json()["projectId"]
    cats = {c["name"]: c["risk_weight"] for c in admin_client.get(f"/api/projects/{new_pid}/categories").json()}
    assert cats["Kunde"] == 7 and cats["Zone"] == 1

    backup = admin_client.get("/api/backup")
    data = json.loads(zipfile.ZipFile(io.BytesIO(backup.content)).read("backup.json"))
    proj = next(p for p in data["projects"] if p["name"] == "Risiko Kategorien")
    assert {c["name"]: c["risk_weight"] for c in proj["categories"]}["Kunde"] == 7
    r = admin_client.post("/api/backup/restore", files={"file": ("b.zip", io.BytesIO(backup.content), "application/zip")}, data={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    restored = next(p["id"] for p in admin_client.get("/api/projects").json() if p["name"] == "Risiko Kategorien")
    cats = {c["name"]: c["risk_weight"] for c in admin_client.get(f"/api/projects/{restored}/categories").json()}
    assert cats["Kunde"] == 7
