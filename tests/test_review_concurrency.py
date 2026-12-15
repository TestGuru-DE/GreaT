"""Code-Review 2.4.1: Optimistische Sperre mit WHERE version=? und nur erlaubte Felder."""
import pytest
from fastapi import HTTPException

from app import models
from app.concurrency import check_version, update_with_version


@pytest.fixture
def project_id(auth_client):
    return auth_client.post("/api/projects", json={"name": "Review-Version"}).json()["id"]


def _sessions():
    from app.database import SessionLocal
    return SessionLocal(), SessionLocal()


def test_concurrent_change_between_read_and_write_is_conflict(project_id):
    first, second = _sessions()
    try:
        stale = first.get(models.Project, project_id)  # liest Version n
        version = stale.version
        other = second.get(models.Project, project_id)
        other.name = "Anderer Stand"
        other.version = version + 1
        second.commit()

        # Ohne WHERE version=? würde der veraltete Stand die Änderung überschreiben
        with pytest.raises(HTTPException) as exc:
            update_with_version(first, models.Project, project_id, None, {"name": "Mein Stand"})
        assert exc.value.status_code == 409
        first.rollback()
    finally:
        first.close()
        second.close()

    check, _ = _sessions()
    try:
        assert check.get(models.Project, project_id).name == "Anderer Stand"
    finally:
        check.close()


def test_check_version_increments_once_in_database(project_id):
    first, check = _sessions()
    try:
        before = first.get(models.Project, project_id).version
        check_version(first, models.Project, project_id, before)
        first.commit()
        assert check.get(models.Project, project_id).version == before + 1
    finally:
        first.close()
        check.close()


def test_update_ignores_fields_that_are_not_allowed(project_id):
    db, check = _sessions()
    try:
        project = db.get(models.Project, project_id)
        created = project.created_at
        update_with_version(db, models.Project, project_id, project.version,
                            {"name": "Neu", "created_at": None, "id": 999, "version": 77},
                            allowed_fields={"name"})
        fresh = check.get(models.Project, project_id)
        assert fresh.name == "Neu"
        assert fresh.id == project_id
        assert fresh.version != 77
        assert fresh.created_at == created
    finally:
        db.close()
        check.close()


def test_update_rejects_protected_columns_by_default(project_id):
    db, check = _sessions()
    try:
        project = db.get(models.Project, project_id)
        protected = [c for c in ("created_by", "last_modified_by", "is_system", "owner_id")
                     if hasattr(models.Project, c)]
        before = {c: getattr(project, c) for c in protected}
        update_with_version(db, models.Project, project_id, project.version,
                            {"name": "Neu2", **{c: 4242 for c in protected}})
        fresh = check.get(models.Project, project_id)
        assert fresh.name == "Neu2"
        for c in protected:
            assert getattr(fresh, c) == before[c], c
    finally:
        db.close()
        check.close()
