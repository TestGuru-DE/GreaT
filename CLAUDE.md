# G.R.E.A.T. – Hinweise für Entwicklung und KI-Assistenten

## Projekt

Testfall-Design-Werkzeug: FastAPI-Backend (`src/app/`), Kombinatorik (`src/combinatorics/`, `src/core/`), React/TypeScript-Frontend (`frontend/`). Überblick: `documentation/architecture/current-architecture.md`.

- Sprache: Oberfläche, Handbuch, Kommentare und Commit-Nachrichten auf Deutsch; englische Oberfläche und `frontend/src/docs/handbuch.en.md` auf Englisch.
- Sichtbare Texte kommen aus `frontend/src/i18n/de.json` und `en.json` (Tests verbieten fest codierte Texte); beide Dateien gemeinsam pflegen.
- Handbuch: `frontend/src/docs/handbuch.md` und `handbuch.en.md` gemeinsam pflegen; Kapitelnavigation und Anker entstehen aus den Überschriften.
- Konfiguration über Umgebungsvariablen (`src/app/config.py`); jede neue Variable in `.env.example` dokumentieren (ein Test prüft das), Betriebsrelevantes in `docs/BETRIEB.md`.
- Schemaänderungen: neue Spalten zusätzlich in `_migrate_db()` (`src/app/main.py`) ergänzen.
- Starten: `Start.bat` / `Start.sh` oder `python -m uvicorn app.main:app --app-dir src`.

## Tests

Testgetrieben arbeiten: erst ein roter Test, dann die Umsetzung. Vor jedem Commit grün:

```bash
python -m pytest -q                 # Backend, eigene temporäre Test-DB
cd frontend
npx vitest run
npx eslint --quiet src
npm run build
```

Details: `TESTING_GUIDE.md`.

## Repository

Das Repository ist öffentlich: keine internen Planungsunterlagen, Zugangsdaten oder Beschreibungen offener Sicherheitslücken einchecken. Laufzeitdaten (`great.db`, `jwt_secrets.json`, `great_secret.key`, `.env`) bleiben lokal.

## graphify (optional, lokal)

Ein Wissensgraph unter `graphify-out/` ist **nicht** Teil des Repositorys; er entsteht lokal mit dem Werkzeug graphify. Die folgenden Regeln gelten nur, wenn er vorhanden ist:

- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
