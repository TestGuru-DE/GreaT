"""Dokumentation im Repository: Links, Kodierung, Konsistenz mit Code und Konfiguration.

Die Pruefungen laufen auf den versionierten Markdown-Dateien (README, Anleitungen, docs/,
documentation/, Handbuch) und vergleichen sie mit dem Code (Umgebungsvariablen, Startskripte).
"""
import re
import subprocess
import unicodedata
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _tracked(pattern: str) -> list[Path]:
    out = subprocess.run(["git", "ls-files", pattern], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    files = [REPO / f for f in out.stdout.splitlines() if f]
    # Neue, noch nicht versionierte Dokumente (z. B. docs/) ebenfalls pruefen
    files += [p for p in REPO.glob(pattern) if p not in files]
    return sorted(p for p in files if p.exists())


DOCS = [p for p in _tracked("*.md") + _tracked("docs/*.md") + _tracked("documentation/**/*.md")
        + _tracked("frontend/src/docs/*.md")]
# Projektdokumentation ohne Rechtstexte und ohne die Versionshistorie
GUIDES = [p for p in DOCS if p.name not in ("CHANGELOG.md", "NOTICE.md")]


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig")


def _ids(paths):
    return [p.relative_to(REPO).as_posix() for p in paths]


# ---------------------------------------------------------------------------
# Kodierung
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("path", DOCS, ids=_ids(DOCS))
def test_no_mojibake(path):
    text = _read(path)
    assert "�" not in text, "Ersatzzeichen U+FFFD (Zeichensalat)"
    assert not re.search(r"â€|â†|Ã[¤¶¼„–œŸ]", text), "UTF-8 als Windows-1252 gelesen (Zeichensalat)"


@pytest.mark.parametrize("name", ["README.md", "INSTALLATION.md", "QUICKSTART.md", "TESTING_GUIDE.md"])
def test_root_guides_without_bom(name):
    assert not (REPO / name).read_bytes().startswith(b"\xef\xbb\xbf")


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------

def _slug(heading: str) -> str:
    """Anker wie GitHub."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"[*`]", "", text).strip().lower()
    text = "".join(c for c in text if c in " -_" or unicodedata.category(c)[0] in "LMN")
    return text.replace(" ", "-")


def _anchors(md: str) -> set[str]:
    anchors, in_code = set(), False
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        elif not in_code and (m := re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)):
            anchors.add(_slug(m.group(2)))
    return anchors


LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")


@pytest.mark.parametrize("path", GUIDES, ids=_ids(GUIDES))
def test_relative_links_resolve(path):
    broken = []
    for target in LINK.findall(_read(path)):
        if re.match(r"^[a-z]+:", target):
            continue  # http(s), mailto
        file_part, _, anchor = target.partition("#")
        dest = (path.parent / file_part).resolve() if file_part else path
        if not dest.exists():
            broken.append(target)
        elif anchor and dest.suffix == ".md" and anchor not in _anchors(_read(dest)):
            broken.append(target)
    assert broken == []


# ---------------------------------------------------------------------------
# Inhaltliche Konsistenz
# ---------------------------------------------------------------------------

def test_single_migration_path():
    """Schemaanpassungen laufen beim Start (SQLite); es gibt keine zweite, ungenutzte Migrationskette."""
    assert not (REPO / "alembic.ini").exists()
    assert not (REPO / "src" / "db" / "migrations").exists()
    for name in ("requirements.txt", "requirements.lock", "GREAT.spec"):
        assert "alembic" not in (REPO / name).read_text(encoding="utf-8").lower(), name
    for p in GUIDES:
        assert "alembic upgrade" not in _read(p), p.name


def test_postgresql_marked_experimental():
    for name in ("README.md", "INSTALLATION.md"):
        text = _read(REPO / name)
        assert re.search(r"PostgreSQL\**\s*\(experimentell\)", text), name
        assert "100+" not in text, name


def test_env_example_lists_only_supported_databases():
    text = (REPO / ".env.example").read_text(encoding="utf-8")
    assert "mysql" not in text.lower()


def _env_vars_read_by_backend() -> set[str]:
    names = set()
    for py in (REPO / "src").rglob("*.py"):
        names |= set(re.findall(r"os\.(?:getenv|environ\.get)\(\s*[\"']([A-Z][A-Z0-9_]+)[\"']", py.read_text(encoding="utf-8")))
    return names


def test_env_example_documents_all_backend_settings():
    text = (REPO / ".env.example").read_text(encoding="utf-8")
    internal = {"GREAT_TEST_DB_PATH"}
    missing = sorted(n for n in _env_vars_read_by_backend() - internal if n not in text)
    assert missing == []


def test_operations_guide_covers_network_settings():
    text = _read(REPO / "docs" / "BETRIEB.md")
    for needed in ("GREAT_HOST", "GREAT_TRUSTED_PROXIES", "GREAT_ALLOWED_HOSTS", "GREAT_COOKIE_SECURE",
                   "JWT_SECRET_KEY", "GREAT_SECRET_KEY", "great_secret.key", "jwt_secrets.json", "HTTPS"):
        assert needed in text, needed


def test_script_names_spelled_like_files():
    """Start.sh heisst mit grossem S (Linux unterscheidet Gross- und Kleinschreibung)."""
    for p in GUIDES + [REPO / ".env.example"]:
        assert not re.search(r"(?<![A-Za-z])start\.sh", _read(p)), p.name


def test_project_name_consistent():
    """Langname wie auf der Startseite: "Georgs Radikal Einfacher ..." (Rechtstexte ausgenommen)."""
    for p in GUIDES:
        assert "Georg Radikal" not in _read(p), p.name


def test_known_typos_fixed():
    typos = re.compile(r"\bManuel\b|Bestatig|Unverschlusselt")
    for p in GUIDES:
        assert not typos.search(_read(p)), p.name


def test_changelog_has_single_title():
    lines = (REPO / "CHANGELOG.md").read_text(encoding="utf-8-sig").splitlines()
    assert [l for l in lines if l.startswith("# ")] == [lines[0]]


def test_testing_guide_matches_current_stack():
    text = _read(REPO / "TESTING_GUIDE.md")
    assert "HTMX" not in text
    assert "vitest" in text.lower()
    for ref in re.findall(r"`(tests/[\w/.-]+\.py)`", text):
        assert (REPO / ref).exists(), ref


def test_architecture_doc_describes_react_frontend():
    text = _read(REPO / "documentation" / "architecture" / "current-architecture.md")
    assert "React" in text
    assert "Jinja2-Templates" not in text
