"""Hoechstens ein Fehlerwert je Testfall (Standard) und Sammel-Negativtestfall bei Each Choice."""
import pytest

from app import models
from app.database import SessionLocal
from app.single_error import build_error_cases, split_errors

MODEL = {
    "Zahlung": (["Rechnung", "PayPal"], ["Abgelaufene Karte"]),
    "Menge": (["1", "10"], ["0", "-1"]),
    "Land": (["DE", "AT"], ["XX"]),
}


@pytest.fixture
def pid():
    db = SessionLocal()
    p = models.Project(name="Negativtests")
    db.add(p)
    db.flush()
    for i, (cat, (ok, bad)) in enumerate(MODEL.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        for j, v in enumerate(ok + bad):
            db.add(models.Value(category_id=c.id, value=v, order_index=j, allowed=v in ok,
                                is_default=(v == "PayPal")))
    db.commit()
    pid = p.id
    db.close()
    return pid


ERRORS = {cat: bad for cat, (_ok, bad) in MODEL.items()}


def _errors_in(tc):
    return [cat for cat, bad in ERRORS.items() if tc[cat] in bad]


def _generate(client, pid, **payload):
    r = client.post(f"/api/projects/{pid}/generate", json=payload)
    assert r.status_code == 200, r.text
    gid = r.json()["generation_id"]
    return gid, r.json(), client.get(f"/api/generations/{gid}/testcases").json()["testcases"]


def test_split_errors_keeps_categories_without_valid_values():
    valid, errors = split_errors({"A": ["a", "x"], "B": ["y"]}, {"A": ["x"], "B": ["y"]})
    assert valid == {"A": ["a"], "B": ["y"]} and errors == {"A": ["x"]}


@pytest.mark.parametrize("strategy", ["pairwise", "all", "linear", "t_wise", "risk_based", "mcdc"])
def test_at_most_one_error_value_per_testcase(auth_client, pid, strategy):
    gid, _, tcs = _generate(auth_client, pid, strategy=strategy)
    assert all(len(_errors_in(tc["assignments"])) <= 1 for tc in tcs)
    seen = {(cat, tc["assignments"][cat]) for tc in tcs for cat in _errors_in(tc["assignments"])}
    assert seen == {(cat, v) for cat, bad in ERRORS.items() for v in bad}
    # Fehlerwert-Testfaelle stehen am Ende
    flags = [bool(_errors_in(tc["assignments"])) for tc in tcs]
    assert flags == sorted(flags)


def test_error_testcases_use_default_values(auth_client, pid):
    _, _, tcs = _generate(auth_client, pid, strategy="pairwise")
    error_cases = [tc["assignments"] for tc in tcs if _errors_in(tc["assignments"])]
    assert all(tc["Zahlung"] == "PayPal" for tc in error_cases if "Zahlung" not in _errors_in(tc))


def test_each_choice_ends_with_combined_negative_testcases(auth_client, pid):
    _, _, tcs = _generate(auth_client, pid, strategy="each")
    rows = [tc["assignments"] for tc in tcs]
    combined = [r for r in rows if len(_errors_in(r)) >= 2]
    # Menge hat zwei Fehlerwerte -> zwei Sammel-Negativtestfaelle, beide ganz am Ende
    assert rows[-2:] == combined
    assert combined == [
        {"Zahlung": "Abgelaufene Karte", "Menge": "0", "Land": "XX"},
        {"Zahlung": "Abgelaufene Karte", "Menge": "-1", "Land": "XX"},
    ]
    assert all(len(_errors_in(r)) <= 1 for r in rows[:-2])


def test_switch_off_restores_combined_error_values(auth_client, pid):
    _, _, tcs = _generate(auth_client, pid, strategy="all", single_error=False)
    assert len(tcs) == 3 * 4 * 3
    assert any(len(_errors_in(tc["assignments"])) >= 2 for tc in tcs)


def test_coverage_counts_only_valid_pairs(auth_client, pid):
    gid, _, _ = _generate(auth_client, pid, strategy="pairwise")
    cov = auth_client.get(f"/api/generations/{gid}/coverage").json()
    assert cov["coverage_2wise"]["percentage"] == 100.0
    assert cov["coverage_1wise"]["percentage"] == 100.0
    db = SessionLocal()
    try:
        assert db.get(models.Generation, gid).single_error is True
    finally:
        db.close()


def test_gap_fill_keeps_single_error_rule(auth_client, pid):
    gid, _, tcs = _generate(auth_client, pid, strategy="pairwise")
    body = auth_client.post(f"/api/generations/{gid}/gap-fill").json()
    new = auth_client.get(f"/api/generations/{body['new_generation_id']}/testcases").json()["testcases"]
    assert all(len(_errors_in(tc["assignments"])) <= 1 for tc in new)
    assert body["coverage_after"] == 100.0


def test_rules_are_respected_and_reported():
    valid = {"A": ["a1", "a2"], "B": ["b1"]}
    errors = {"A": ["ax"], "B": ["bx"]}

    class Engine:
        def is_combination_valid(self, tc):
            # "bx" nur zusammen mit "a2"; "ax" nie erlaubt
            return tc.get("A") != "ax" and not (tc.get("B") == "bx" and tc.get("A") != "a2")

    base = [{"A": "a1", "B": "b1"}, {"A": "a2", "B": "b1"}]
    cases, warnings = build_error_cases(base, valid, errors, rule_engine=Engine(), combined=True)
    assert {"A": "a2", "B": "bx"} in cases
    assert not any(tc["A"] == "ax" for tc in cases)
    assert any("'ax'" in w for w in warnings)
    assert any("Sammel-Negativtestfall" in w for w in warnings)
