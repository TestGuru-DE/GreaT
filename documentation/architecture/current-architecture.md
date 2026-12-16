# Architektur – G.R.E.A.T.

Stand: Version 2.4 (Dezember 2026). Überblick über den Aufbau der Anwendung; Details stehen im Code und im Handbuch (`frontend/src/docs/handbuch.md`, Kapitel 17 für die REST-API).

---

## 1. Überblick

```
┌──────────────────────────────────────────────────────────┐
│ Browser: React-Single-Page-App (frontend/)               │  Präsentation
│ React 18, TypeScript, Vite, Tailwind CSS, Zustand, i18n  │
└───────────────────────────┬──────────────────────────────┘
                            │ HTTP/JSON (/api, /api/v1, /auth)
┌───────────────────────────▼──────────────────────────────┐
│ FastAPI-Backend (src/app/)                               │  Anwendung
│ Router (src/app/routers/), Middleware (Herkunftsprüfung, │
│ Security-Header, Doku-Zugriff), Authentifizierung (JWT-  │
│ Cookies, API-Tokens), Dienste, Exporter, Modell-Import/  │
│ -Export, KI-Anbindung, Reviews, Updater                  │
└──────────────┬──────────────────────────┬────────────────┘
               │                          │
┌──────────────▼─────────────┐ ┌──────────▼───────────────┐
│ SQLAlchemy-Modelle         │ │ Kombinatorik              │  Domäne
│ (src/app/models/)          │ │ (src/combinatorics/,      │
└──────────────┬─────────────┘ │  src/core/)               │
               │               └───────────────────────────┘
┌──────────────▼─────────────┐
│ SQLite (great.db, WAL)     │  Persistenz
│ PostgreSQL experimentell   │
└────────────────────────────┘
```

Das Backend liefert im Betrieb auch die gebaute Oberfläche (`frontend/dist`) aus; im Entwicklungsmodus läuft zusätzlich der Vite-Server auf Port 5173 mit Proxy zum Backend.

---

## 2. Backend (`src/app/`)

| Bereich | Ort | Aufgabe |
|---|---|---|
| Einstieg | `main.py` | App, Middleware, Router, Lebenszyklus (Tabellen anlegen, Schemaanpassung, Beispieldaten) |
| Konfiguration | `config.py`, `.env` | Umgebungsvariablen (siehe `.env.example`, `docs/BETRIEB.md`) |
| Datenbank | `database.py`, `models/` | Engine, Sitzungen, ORM-Modelle |
| Schemaanpassung | `main.py` (`_migrate_db`) | Ergänzt beim Start fehlende Spalten (nur SQLite); neue Tabellen legt `create_all` an |
| API | `routers/` | REST-Endpunkte je Fachgebiet, unter `/api` und `/api/v1` |
| Anmeldung und Rechte | `auth_*.py`, `routers/auth.py`, `project_access.py`, `api_token_service.py` | JWT in httpOnly-Cookies, API-Tokens mit Scopes, Projektfreigaben |
| Fachlogik | `services*.py`, `oracle.py`, `constraints/`, `stable_regeneration.py`, `single_error.py` | Kategorien, Regeln, Orakel, Constraints, Generierung |
| Export | `exporters/`, `export_utils.py` | CSV, Excel, JSON, Markdown, Gherkin, pytest, Robot, Xray, TestRail, Azure DevOps |
| Modellformat | `model_io/` | YAML/JSON-Export und -Import (Schema `schemas/great-model.v1.schema.json`) |
| KI-Anbindung | `ai/` | Anbieter, Agenten-Kette, Analyse und Vorschläge |
| Reviews | `review/` | Bad-Word-Liste, KI-Review, Story-Splitting |
| Updater | `updater/` | Signierte Update-Pakete von GitHub prüfen und bereitlegen (`tools/apply_update.py` spielt sie beim Start ein) |
| Übersetzungen | `i18n/` | Meldungen des Backends auf Deutsch und Englisch |

## 3. Kombinatorik (`src/combinatorics/`, `src/core/`)

Reine Python-Module ohne Abhängigkeit zur Datenbank: All Combinations, Each Choice, Pairwise/t-wise, Lineare Expansion, MC/DC, risikobasierte Sortierung, Grenzwertanalyse. Die Router übergeben Kategorien, Werte und Regeln und erhalten Testfälle zurück.

## 4. Frontend (`frontend/src/`)

| Bereich | Ort |
|---|---|
| Seiten | `pages/` (Projekte, Projektansicht, Generierungen, Analyse, Reviews, Einstellungen, Hilfe) |
| Komponenten | `components/` |
| API-Zugriff | `api/` (axios-Client mit Fehlerbehandlung) |
| Zustand | `store/` (Zustand) |
| Übersetzungen | `i18n/de.json`, `i18n/en.json` |
| Handbuch | `docs/handbuch.md`, `docs/handbuch.en.md` (in der App unter *Hilfe*) |
| Einsteiger-Tour | `tour/` |

## 5. Betrieb

- Start über `Start.bat` / `Start.sh` (Installation, Build, Start, Neustart für Updates) oder `python -m uvicorn app.main:app --app-dir src`.
- Portable Windows-EXE über `build-exe.bat` (PyInstaller, `GREAT.spec`); Daten dann unter `%USERPROFILE%\.great\`.
- Betrieb im Netz: `docs/BETRIEB.md`.

## 6. Tests

pytest (`tests/`), Vitest (`frontend/src`), Playwright (`frontend/e2e/`); siehe `TESTING_GUIDE.md`.
