"""Zeitlimit (GREAT_GENERATION_TIMEOUT_S) auch fuer Abdeckung, Pruefungen und Lueckenschluss.

- Die Machbarkeitspruefung zaehlt Suchschritte fuer das Zeitbudget ueber alle Aufrufe
  (viele kleine Suchen je Tupel pruefen die Frist ebenso wie eine grosse).
- Abdeckungsabfragen brechen bei ueberschrittenem Zeitlimit mit 422 coverage_timeout ab.
- Die Widerspruchspruefung nach dem Speichern meldet dann nur "unvollstaendig".
- Der Lueckenschluss folgt dem konfigurierten Zeitlimit (keine feste Frist, 422 statt 408).
"""
import time

import pytest

from app import models
from app.database import SessionLocal
from combinatorics.budget import BudgetExceeded, time_budget
from combinatorics.feasibility import FeasibilityChecker
from combinatorics.gap_fill import gap_fill
from core.rules.rule_engine import ForbiddenRule, RuleEngine

N_CATS, N_VALUES = 10, 4


def _catmap():
    return {f"K{i}": [f"w{j}" for j in range(N_VALUES)] for i in range(N_CATS)}


def _engine():
    # Je ein Ausschluss zwischen K0/K1, K2/K3, ...: alle Kategorien sind regelrelevant
    return RuleEngine([ForbiddenRule(f"K{i}", "w0", f"K{i + 1}", "w0") for i in range(0, N_CATS, 2)])


def _expire(monkeypatch):
    """Zeitlimit liegt bereits in der Vergangenheit."""
    monkeypatch.setattr("app.config.get_generation_timeout", lambda: -1.0)
    monkeypatch.setattr("app.routers.api_coverage.get_generation_timeout", lambda: -1.0)
    monkeypatch.setattr("app.routers.api_generate.get_generation_timeout", lambda: -1.0)


@pytest.fixture
def project():
    """Projekt mit 10 Kategorien x 4 Werten und fuenf Ausschlussregeln."""
    db = SessionLocal()
    p = models.Project(name="Zeitlimit Abdeckung")
    db.add(p)
    db.flush()
    cats = []
    for i in range(N_CATS):
        c = models.Category(project_id=p.id, name=f"K{i}", order_index=i)
        db.add(c)
        db.flush()
        cats.append(c)
        for j in range(N_VALUES):
            db.add(models.Value(category_id=c.id, value=f"w{j}", order_index=j))
    for i in range(0, N_CATS, 2):
        db.add(models.Rule(project_id=p.id, type="exclude", if_category_id=cats[i].id, if_value="w0",
                           then_category_id=cats[i + 1].id, then_value="w0"))
    db.commit()
    pid = p.id
    db.close()
    return pid


def _generation(client, pid):
    r = client.post(f"/api/projects/{pid}/generate", json={"strategy": "pairwise"})
    assert r.status_code == 200, r.text
    gid = r.json()["generation_id"]
    # Wie ein Altbestand ohne gespeicherte Abdeckung: GET muss selbst rechnen
    db = SessionLocal()
    try:
        db.get(models.Generation, gid).coverage_meta = None
        db.commit()
    finally:
        db.close()
    return gid


# ---------------------------------------------------------------------------
# Machbarkeitspruefung
# ---------------------------------------------------------------------------

def test_checker_checks_budget_across_many_small_searches():
    checker = FeasibilityChecker(_catmap(), _engine())
    pairs = [{f"K{a}": f"w{x}", f"K{b}": f"w{y}"}
             for a in range(N_CATS) for b in range(a + 1, N_CATS)
             for x in range(N_VALUES) for y in range(N_VALUES)]
    with pytest.raises(BudgetExceeded):
        with time_budget(time.time() - 1):
            for partial in pairs:
                checker.is_feasible(partial)


def test_checker_without_budget_is_unaffected():
    checker = FeasibilityChecker(_catmap(), _engine())
    assert checker.is_satisfiable()
    assert checker.unreachable_values() == []


# ---------------------------------------------------------------------------
# Abdeckungsendpunkte
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("path", ["coverage", "coverage/curve", "coverage/missing"])
def test_coverage_endpoints_stop_at_time_limit(auth_client, project, monkeypatch, path):
    gid = _generation(auth_client, project)
    _expire(monkeypatch)
    r = auth_client.get(f"/api/generations/{gid}/{path}")
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["code"] == "coverage_timeout"


def test_all_coverage_endpoints_have_time_limit():
    # Die Paar-Heatmap ist im Testmodell zu klein, um die Frist zu erreichen; sie traegt
    # denselben Zeitbudget-Mantel wie die anderen Abdeckungsendpunkte.
    from app.routers import api_coverage
    for fn in (api_coverage.get_coverage, api_coverage.get_coverage_curve,
               api_coverage.get_heatmap_pair, api_coverage.get_uncovered_tuples):
        assert getattr(fn, "__wrapped__", None) is not None, fn.__name__


def test_coverage_timeout_message_is_translated(auth_client, project, monkeypatch):
    gid = _generation(auth_client, project)
    _expire(monkeypatch)
    r = auth_client.get(f"/api/generations/{gid}/coverage", headers={"Accept-Language": "en"})
    assert r.status_code == 422
    assert r.json()["detail"]["detail"].startswith("The coverage calculation exceeded the time limit")


def test_coverage_within_time_limit_still_works(auth_client, project):
    gid = _generation(auth_client, project)
    r = auth_client.get(f"/api/generations/{gid}/coverage")
    assert r.status_code == 200, r.text
    assert r.json()["coverage_2wise"]["percentage"] == 100.0


# ---------------------------------------------------------------------------
# Pruefungen
# ---------------------------------------------------------------------------

def test_unsatisfiable_check_reports_incomplete_at_time_limit(project, monkeypatch):
    from app.routers.api_constraints import _run_unsatisfiable_check
    _expire(monkeypatch)
    db = SessionLocal()
    try:
        warnings = _run_unsatisfiable_check(project, {}, db=db)
    finally:
        db.close()
    assert len(warnings) == 1 and warnings[0].startswith("Widerspruchspruefung unvollstaendig")


def test_check_testcase_is_conservative_at_time_limit(auth_client, project, monkeypatch):
    _expire(monkeypatch)
    r = auth_client.post(f"/api/projects/{project}/testcases/check", json={"assignment": {"K0": "w1"}})
    assert r.status_code == 200, r.text
    assert r.json() == {"valid": True, "completable": True, "violations": []}


# ---------------------------------------------------------------------------
# Lueckenschluss
# ---------------------------------------------------------------------------

def test_gap_fill_deadline_is_effective():
    existing = [{c: "w1" for c in _catmap()}]
    with pytest.raises(BudgetExceeded):
        gap_fill(existing, _catmap(), rule_engine=_engine(), deadline=time.time() - 1)


def test_gap_fill_endpoint_uses_configured_time_limit(auth_client, project, monkeypatch):
    gid = _generation(auth_client, project)
    _expire(monkeypatch)
    r = auth_client.post(f"/api/generations/{gid}/gap-fill")
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["code"] == "generation_timeout"


def test_gap_fill_has_no_fixed_time_limit():
    import inspect
    from app import services_seed
    src = inspect.getsource(services_seed.gap_fill_generation)
    assert "timeout = 60" not in src and "408" not in src
