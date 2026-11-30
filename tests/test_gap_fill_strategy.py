"""Luecken schliessen mit Strategie und Staerke der Generierung.

Regression: Die Oberflaeche rief den Lueckenschluss immer mit Pairwise (t=2) auf; eine 3-wise-Generierung
wurde so nur auf Paare ergaenzt.
"""
import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def pid():
    db = SessionLocal()
    p = models.Project(name="Lueckenschluss")
    db.add(p)
    db.flush()
    for i in range(4):
        c = models.Category(project_id=p.id, name=f"K{i}", order_index=i)
        db.add(c)
        db.flush()
        for j in range(3):
            db.add(models.Value(category_id=c.id, value=f"w{j}", order_index=j))
    db.commit()
    pid = p.id
    db.close()
    return pid


def _gen(client, pid, **payload):
    r = client.post(f"/api/projects/{pid}/generate", json=payload)
    assert r.status_code == 200, r.text
    return r.json()["generation_id"]


def _stored(gid):
    db = SessionLocal()
    try:
        g = db.get(models.Generation, gid)
        return g.strategy, g.t_strength
    finally:
        db.close()


def _drop_testcases(gid, keep):
    """Generierung kuenstlich lueckenhaft machen: nur die ersten `keep` Testfaelle behalten."""
    db = SessionLocal()
    try:
        tcs = db.query(models.TestCase).filter_by(generation_id=gid).order_by(models.TestCase.id).all()
        for tc in tcs[keep:]:
            db.query(models.TestCaseValue).filter_by(testcase_id=tc.id).delete()
            db.delete(tc)
        db.commit()
    finally:
        db.close()


def test_t_wise_strength_is_stored(auth_client, pid):
    gid = _gen(auth_client, pid, strategy="t_wise", t_strength=3)
    assert _stored(gid) == ("t_wise", 3)
    assert _stored(_gen(auth_client, pid, strategy="pairwise")) == ("pairwise", None)


def test_gap_fill_uses_strategy_and_strength_of_generation(auth_client, pid):
    gid = _gen(auth_client, pid, strategy="t_wise", t_strength=3)
    _drop_testcases(gid, 5)
    r = auth_client.post(f"/api/generations/{gid}/gap-fill")
    assert r.status_code == 200, r.text
    body = r.json()
    assert _stored(body["new_generation_id"]) == ("t_wise", 3)
    assert body["coverage_after"] == 100.0
    # 3-wise mit 4 Kategorien a 3 Werten braucht mindestens 27 Testfaelle (Paare allein: 9)
    assert body["total_testcases"] >= 27


def test_gap_fill_each_choice_stays_each_choice(auth_client, pid):
    gid = _gen(auth_client, pid, strategy="each")
    _drop_testcases(gid, 1)
    body = auth_client.post(f"/api/generations/{gid}/gap-fill").json()
    assert _stored(body["new_generation_id"])[0] == "each"
    assert body["total_testcases"] == 3


def test_explicit_parameters_still_win(auth_client, pid):
    gid = _gen(auth_client, pid, strategy="t_wise", t_strength=3)
    body = auth_client.post(f"/api/generations/{gid}/gap-fill?strategy=pairwise&t_strength=2").json()
    assert _stored(body["new_generation_id"]) == ("pairwise", None)
