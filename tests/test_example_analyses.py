"""Beispiel-Analysen der KI-Anforderungs-Analyse: beim ersten Start und nach dem Zuruecksetzen vorhanden,
nur mit Anforderungen (keine KI-Laeufe), loeschbar ohne Wiederkehr, Inhalt wie ein echter Import."""
import pytest

from app.ai import importer
from app.database import SessionLocal
from app.models import AppState
from app.models.ai import AiAnalysis, AiRequirement, AiRun
from app.seed_example import ANALYSES_DIR, example_analyses, seed_example_analyses

STORY = "Rabattcode einlösen (Beispiel)"
GHERKIN = "Anmeldung mit Kontosperre (Beispiel)"
PROSE = "Eintrittspreise Freizeitbad (Beispiel)"
ALL = [STORY, GHERKIN, PROSE]


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _purge(db):
    ids = [a.id for a in db.query(AiAnalysis).filter(AiAnalysis.title.in_(ALL))]
    if ids:
        db.query(AiRequirement).filter(AiRequirement.analysis_id.in_(ids)).delete(synchronize_session=False)
        db.query(AiAnalysis).filter(AiAnalysis.id.in_(ids)).delete(synchronize_session=False)
    db.commit()


@pytest.fixture
def seeded(db):
    _purge(db)
    seed_example_analyses(db, force=True)
    yield {a.title: a for a in db.query(AiAnalysis).filter(AiAnalysis.title.in_(ALL))}
    _purge(db)


def _reqs(db, analysis):
    return (db.query(AiRequirement).filter(AiRequirement.analysis_id == analysis.id)
            .order_by(AiRequirement.parent_id.isnot(None), AiRequirement.position).all())


def test_manifest_lists_three_existing_files():
    entries = example_analyses()
    assert [e["title"] for e in entries] == ALL
    for e in entries:
        assert (ANALYSES_DIR / e["file"]).is_file(), e["file"]
        assert e["mode"] in importer.MODES
        assert e["description"]


def test_all_three_examples_are_created_without_runs(db, seeded):
    assert sorted(seeded) == sorted(ALL)
    for a in seeded.values():
        assert a.language == "de" and a.description
        assert a.created_by is None and a.created_by_name == "G.R.E.A.T."
        assert db.query(AiRun).filter(AiRun.analysis_id == a.id).count() == 0
        assert _reqs(db, a), a.title
    assert db.get(AppState, "example_analyses_version") is not None


def test_user_story_with_acceptance_criteria_is_one_requirement(db, seeded):
    reqs = _reqs(db, seeded[STORY])
    assert len(reqs) == 1
    r = reqs[0]
    assert (r.title, r.key, r.source_kind, r.source_name) == (
        "Rabattcode im Warenkorb einlösen", "SHOP-142", "md", "rabattcode-user-story.md")
    assert r.text.startswith("**User Story SHOP-142")
    assert "Als registrierte Kundin" in r.text and "damit ich" in r.text
    for n in range(1, 9):
        assert f"AK{n}:" in r.text
    assert "50,00 €" in r.text and "8 bis 12 Zeichen" in r.text


def test_given_when_then_feature_keeps_its_scenarios(db, seeded):
    reqs = _reqs(db, seeded[GHERKIN])
    roots = [r for r in reqs if r.parent_id is None]
    assert len(roots) == 1
    feature = roots[0]
    assert feature.title == "Anmeldung mit Kontosperre" and feature.source_kind == "feature"
    assert "Grundlage:" in feature.text and "anna@example.org" in feature.text
    scenarios = [r for r in reqs if r.parent_id == feature.id]
    assert [s.title for s in scenarios] == [
        "Erfolgreiche Anmeldung", "Falsches Passwort", "Unbekannte E-Mail-Adresse", "Sperre nach Fehlversuchen",
        "Anmeldung während der Sperre", "Anmeldung nach Ablauf der Sperre", "Abgelaufenes Passwort",
        "Deaktiviertes Konto"]
    for s in scenarios:
        assert "Wenn " in s.text and "Dann " in s.text, s.title
    outline = scenarios[3]
    assert outline.source_ref == "Szenariogrundriss: Sperre nach Fehlversuchen"
    assert "Beispiele:" in outline.text and "| 4      | für 15 Minuten gesperrt" in outline.text


def test_prose_with_atdd_table_is_one_requirement_with_the_table(db, seeded):
    reqs = _reqs(db, seeded[PROSE])
    assert len(reqs) == 1
    r = reqs[0]
    assert r.title == "Eintrittspreise im Freizeitbad" and r.key is None
    assert "Der Normalpreis für Erwachsene beträgt 12,00 €" in r.text
    assert "**Akzeptanztests (ATDD)**" in r.text
    rows = [line for line in r.text.split("\n") if line.startswith("| ") and line[2].isdigit()]
    assert len(rows) == 17
    assert rows[0].split("|")[-2].strip() == "12,00 €"


def test_atdd_table_matches_the_prose_rules():
    """Die erwarteten Preise der ATDD-Tabelle folgen aus den Regeln des Prosatexts (Beispiel ist stimmig)."""
    text = (ANALYSES_DIR / "eintrittspreise-atdd.md").read_text(encoding="utf-8")
    weekend = {"Samstag", "Sonntag"}

    def price(kind, age, card, day, time):
        h, m = map(int, time.split(":"))
        minutes = h * 60 + m
        if minutes >= 21 * 60:
            return "kein Verkauf"
        extra = 2 if day in weekend else 0
        if kind == "Familienkarte":
            kids = int(age.split("+")[1].split()[0])
            return "abgelehnt" if kids > 3 else f"{30 + (4 if extra else 0)},00 €"
        if kind == "Begleitperson":
            return "0,00 €"
        age = int(age)
        if age < 6:
            return "0,00 €"
        if card == "Schwerbehindertenausweis" or age <= 17:
            base = 7
        elif age >= 65 and card == "Seniorenausweis":
            base = 9
        else:
            base = 12
        evening = 3 if minutes >= 19 * 60 else 0
        return f"{max(base - evening + extra, 0)},00 €"

    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in text.split("\n")
            if line.startswith("| ") and line[2].isdigit()]
    assert len(rows) == 17
    for nr, kind, age, card, day, time, expected in rows:
        assert price(kind, age, card, day, time) == expected, nr


def test_deleted_example_does_not_come_back_on_restart(db, seeded, admin_client):
    a = seeded[STORY]
    assert admin_client.delete(f"/api/ai/analyses/{a.id}").status_code == 204
    assert seed_example_analyses(db) == []          # wie beim naechsten Start
    assert db.query(AiAnalysis).filter(AiAnalysis.title == STORY).first() is None


def test_seed_does_not_duplicate_existing_examples(db, seeded):
    assert seed_example_analyses(db, force=True) == []
    assert db.query(AiAnalysis).filter(AiAnalysis.title.in_(ALL)).count() == 3


def test_reset_brings_example_analyses_back(db, admin_client):
    r = admin_client.post("/api/backup/reset", json={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    titles = {a["title"] for a in admin_client.get("/api/ai/analyses").json()}
    assert set(ALL) <= titles
    _purge(db)


def test_examples_are_visible_to_every_user_and_runs_can_start_on_them(db, seeded, editor_client):
    import sys
    conftest = next(m for n, m in list(sys.modules.items()) if n.split(".")[-1] == "conftest"
                    and hasattr(m, "_make_token_client"))
    viewer_client = conftest._make_token_client("beispielleser", "viewer")
    for client in (editor_client, viewer_client):
        titles = {a["title"] for a in client.get("/api/ai/analyses").json()}
        assert set(ALL) <= titles
    a = seeded[GHERKIN]
    detail = editor_client.get(f"/api/ai/analyses/{a.id}").json()
    assert detail["title"] == GHERKIN
    # Ohne freigegebenen KI-Anbieter laesst sich keine Analyse starten - die Beispiele enthalten keine Laeufe
    req = _reqs(db, a)[0]
    r = editor_client.post(f"/api/ai/analyses/{a.id}/runs", json={"requirement_id": req.id})
    assert r.status_code in (403, 404, 409, 422), r.text


def test_broken_example_file_does_not_stop_the_others(db, monkeypatch):
    from app import seed_example
    _purge(db)
    entries = example_analyses()
    entries[1] = dict(entries[1], file="fehlt.feature")
    monkeypatch.setattr(seed_example, "example_analyses", lambda: entries)
    created = seed_example.seed_example_analyses(db, force=True)
    assert created == [STORY, PROSE]
    _purge(db)
