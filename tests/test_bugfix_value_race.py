"""Gleichzeitiges Anlegen desselben Werts erzeugt genau einen Datensatz."""
import itertools
import sys
import threading

from app.database import SessionLocal
from app import models

_counter = itertools.count()


def _client(username: str, role: str):
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client(username, role)


def test_parallel_create_same_value_only_once(auth_client, monkeypatch):
    pid = auth_client.post("/api/projects", json={"name": f"Race-{next(_counter)}"}).json()["id"]
    cid = auth_client.post(f"/api/projects/{pid}/categories", json={"name": "K", "order_index": 0}).json()["id"]

    # Pruefung und Einfuegen kuenstlich auseinanderziehen, damit sich die Anfragen ueberlappen
    original = models.Value.__init__
    barrier = threading.Barrier(4, timeout=2)

    def slow_init(self, *args, **kwargs):
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            pass
        original(self, *args, **kwargs)

    monkeypatch.setattr(models.Value, "__init__", slow_init)
    clients = [_client("race_user", "editor") for _ in range(4)]
    statuses = []

    def run(c):
        statuses.append(c.post(f"/api/categories/{cid}/values", json={"value": "RACE"}).status_code)

    # race_user braucht Schreibfreigabe
    db = SessionLocal()
    try:
        from app.project_access import grant
        uid = db.query(models.User).filter(models.User.username == "race_user").first().id
        grant(db, pid, uid, "editor")
        db.commit()
    finally:
        db.close()
    threads = [threading.Thread(target=run, args=(c,)) for c in clients]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    db = SessionLocal()
    try:
        count = db.query(models.Value).filter(models.Value.category_id == cid, models.Value.value == "RACE").count()
    finally:
        db.close()
    assert count == 1, statuses
    assert sorted(statuses) == [200, 409, 409, 409]
