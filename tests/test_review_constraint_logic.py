"""Code-Review 2.4.1: AST-Parser und dreiwertige Auswertung (Tiefe, leere Listen, Stichprobe)."""
import pytest

from app.constraints import evaluator_3vl
from app.constraints.ast_parser import count_leaf_nodes, expression_depth, get_depth, validate_ast
from app.constraints.evaluator_3vl import check_unsatisfiable, evaluate_3vl

LEAF = {"op": "eq", "category_id": 1, "value_id": 1}


def _deep_not(depth):
    node = dict(LEAF)
    for _ in range(depth):
        node = {"op": "not", "arg": node}
    return node


# --- leere bzw. ungültige args ---------------------------------------------

def test_get_depth_with_non_dict_args_does_not_crash():
    assert get_depth({"op": "and", "args": [1, "x"]}) == 1


def test_expression_depth_with_non_dict_args():
    assert expression_depth({"op": "or", "args": [1, 2]}) == 1


# --- sehr tiefe Ausdrücke: keine RecursionError ------------------------------

@pytest.mark.parametrize("func", [count_leaf_nodes, expression_depth, get_depth])
def test_deep_expression_without_recursion_error(func):
    deep = _deep_not(5000)
    func(deep)  # darf nicht mit RecursionError abbrechen


def test_deep_expression_counts():
    deep = _deep_not(3000)
    assert count_leaf_nodes(deep) == 1
    assert expression_depth(deep) == 3000
    assert get_depth(deep) == 3000


def test_validate_ast_rejects_deep_expression_cleanly():
    ok, errors = validate_ast({"kind": "forbid", "condition": _deep_not(5000)})
    assert ok is False
    assert any("Verschachtelungstiefe" in e for e in errors)


def test_api_rejects_deep_expression_with_4xx(auth_client):
    pid = auth_client.post("/api/projects", json={"name": "Review-Tief"}).json()["id"]
    resp = auth_client.post(f"/api/v1/projects/{pid}/constraints", json={
        "name": "tief", "kind": "forbid", "expression": _deep_not(200),
    })
    assert 400 <= resp.status_code < 500, resp.text
    resp = auth_client.post(f"/api/v1/projects/{pid}/constraints/validate", json={
        "kind": "forbid", "expression": _deep_not(200),
    })
    assert 400 <= resp.status_code < 500, resp.text


# --- AND/OR werten jedes Argument nur einmal aus ----------------------------

@pytest.mark.parametrize("op", ["and", "or"])
def test_boolean_evaluates_each_argument_once(monkeypatch, op):
    calls = []
    original = evaluator_3vl.evaluate_3vl

    def counting(ast, assignment):
        calls.append(ast.get("category_id"))
        return original(ast, assignment)

    monkeypatch.setattr(evaluator_3vl, "evaluate_3vl", counting)
    args = [{"op": "eq", "category_id": c, "value_id": 1} for c in (1, 2, 3)]
    # Kategorie 2 unbekannt -> kein Kurzschluss, alle Argumente werden gebraucht
    assignment = {1: 1, 3: 1} if op == "and" else {1: 2, 3: 2}
    assert original({"op": op, "args": args}, assignment) is None
    assert sorted(calls) == [1, 2, 3]


@pytest.mark.parametrize("op,assignment,expected", [
    ("and", {1: 1, 2: 1}, True), ("and", {1: 1, 2: 2}, False), ("and", {1: 1}, None),
    ("and", {2: 2}, False), ("or", {1: 2, 2: 2}, False), ("or", {1: 2, 2: 1}, True),
    ("or", {1: 2}, None), ("or", {2: 1}, True),
])
def test_boolean_kleene_truth_table(op, assignment, expected):
    args = [{"op": "eq", "category_id": c, "value_id": 1} for c in (1, 2)]
    assert evaluate_3vl({"op": op, "args": args}, assignment) is expected


# --- Stichprobe: kein Fehlalarm "unerfüllbar" --------------------------------

def test_sampling_does_not_claim_unsatisfiable():
    # 3 x 10 x 10 = 1000 Kombinationen; genau eine ist erlaubt -> erfüllbar
    cats = {c: {"name": f"K{c}", "values": {c * 100 + v: f"v{v}" for v in range(10)}}
            for c in (1, 2, 3)}
    only = {"op": "and", "args": [
        {"op": "eq", "category_id": 1, "value_id": 109},
        {"op": "eq", "category_id": 2, "value_id": 209},
        {"op": "eq", "category_id": 3, "value_id": 309},
    ]}
    is_unsat, warnings = check_unsatisfiable(cats, {"kind": "forbid", "condition": {"op": "not", "arg": only}}, [])
    assert is_unsat is False
    assert warnings and "Stichprobe" in warnings[0]
    assert "nicht vollständig geprüft" in warnings[0]


def test_full_check_still_detects_unsatisfiable():
    cats = {1: {"name": "A", "values": {1: "a", 2: "b"}}}
    forbid_all = {"kind": "forbid", "condition": {"op": "in", "category_id": 1, "value_ids": [1, 2]}}
    is_unsat, warnings = check_unsatisfiable(cats, forbid_all, [])
    assert is_unsat is True
    assert warnings
