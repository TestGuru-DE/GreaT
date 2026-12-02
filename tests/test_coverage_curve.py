"""Abdeckungskurve: Abdeckung nach den ersten N Testfaellen (Prioritaet bei knapper Testzeit)."""
from combinatorics.coverage import coverage_curve


def test_curve_counts_new_tuples_per_testcase():
    cats = {"A": ["a1", "a2"], "B": ["b1", "b2"]}
    tcs = [{"A": "a1", "B": "b1"}, {"A": "a1", "B": "b1"}, {"A": "a2", "B": "b2"}]
    possible, counts = coverage_curve(tcs, cats, t=2)
    assert possible == 4 and counts == [1, 1, 2]
    possible1, counts1 = coverage_curve(tcs, cats, t=1)
    assert possible1 == 4 and counts1 == [2, 2, 4]


def test_curve_endpoint(auth_client):
    pid = auth_client.post("/api/projects", json={"name": "Kurve"}).json()["id"]
    for name in ("K1", "K2", "K3", "K4"):
        cid = auth_client.post(f"/api/projects/{pid}/categories", json={"name": name}).json()["id"]
        for v in ("x", "y", "z"):
            auth_client.post(f"/api/categories/{cid}/values", json={"value": f"{name}{v}"})
    gid = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "pairwise"}).json()["generation_id"]
    n = len(auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"])
    body = auth_client.get(f"/api/generations/{gid}/coverage/curve").json()
    pcts = [p["pct"] for p in body["points"]]
    assert len(pcts) == n and body["possible"] == 6 * 9
    assert pcts == sorted(pcts) and pcts[-1] == 100.0
    assert body["n_80"] <= body["n_100"] == next(p["n"] for p in body["points"] if p["pct"] == 100.0)
    assert auth_client.get(f"/api/generations/{gid}/coverage/curve?t=1").json()["points"][-1]["pct"] == 100.0
