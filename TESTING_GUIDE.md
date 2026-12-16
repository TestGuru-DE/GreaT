# TESTING_GUIDE.md – G.R.E.A.T.

## Übersicht

| Bereich | Werkzeug | Ort |
|---|---|---|
| Backend (API, Fachlogik, Kombinatorik, Dokumentationsprüfungen) | **pytest** | `tests/` (rund 200 Testdateien) |
| Frontend (Komponenten, Hooks, Übersetzungen, Handbuch) | **Vitest** mit Testing Library | `frontend/src/**/__tests__/`, `*.test.ts(x)` |
| Oberfläche im Browser | **Playwright** | `frontend/e2e/` |
| Codestil Backend | **ruff** | Konfiguration in `pyproject.toml` |
| Codestil Frontend | **ESLint** | `frontend/eslint.config.js` |

Neue Funktionen und Fehlerbehebungen entstehen testgetrieben: Zuerst einen Test schreiben, der den gewünschten Zustand beschreibt und **rot** läuft, dann implementieren, bis er **grün** ist.

---

## Backend-Tests (pytest)

Voraussetzung: `pip install -r requirements-dev.txt`. Im Projektordner:

```bash
python -m pytest -q
```

`tests/conftest.py` setzt den Importpfad auf `src/` und legt für jeden Testlauf eine **eigene temporäre SQLite-Datenbank** an; die lokale `great.db` wird nie geöffnet (`tests/db_guard.py` prüft das). Einige Tests prüfen die Auslieferung der Oberfläche und brauchen das gebaute Frontend (`cd frontend && npm run build`).

Ein einzelner Test bzw. eine Datei:

```bash
python -m pytest tests/test_each_choice.py -q
python -m pytest -q -k "pairwise"
```

Die vollständige Suite dauert einige Minuten; während der Entwicklung reicht meist die betroffene Datei.

### Coverage

```bash
python -m pytest --cov=src --cov-report=term-missing
python -m pytest --cov=src --cov-report=html   # Bericht unter htmlcov/index.html
```

Die Konfiguration steht in `.coveragerc` (Branch-Coverage an). Eine Mindestquote wird derzeit **nicht** erzwungen (`fail_under = 0`); Ziel ist, dass neuer Code vollständig durch Tests abgedeckt ist.

### Besondere Testarten

| Datei / Ordner | Inhalt |
|---|---|
| `tests/golden/export/` | Referenzdateien für Exporte (Golden-Files); CSV-Dateien enthalten bewusst CRLF |
| `tests/combinatorics_oracle.py` | Unabhängige Prüfung der Kombinatorik-Ergebnisse |
| `tests/test_repository_docs.py` | Dokumentation: Links, Kodierung, Konsistenz mit Code und `.env.example` |
| `tests/test_start_scripts.py` | Startskripte (`.env`-Auswertung, Reihenfolge Installation/Build/Start) |
| `tests/test_model_schema.py` | JSON-Schema des Modellformats gegen Modell und Beispiele |

---

## Frontend-Tests (Vitest)

Voraussetzung: Node.js 22.12+ und `npm ci` in `frontend/`.

```bash
cd frontend
npx vitest run          # einmal alle Tests
npx vitest              # Beobachtungsmodus
npx eslint --quiet src  # Lint
npm run build           # Typprüfung (tsc) und Build
```

Die Tests laufen in jsdom auf Deutsch (`src/test-setup.ts`). Prüfungen auf fest codierte Texte (`src/__tests__/no-literal-*.test.ts`) stellen sicher, dass sichtbare Texte aus den Übersetzungen (`src/i18n/de.json`, `en.json`) kommen. Das Handbuch (`src/docs/handbuch*.md`) wird ebenfalls geprüft: Anker, Kapitelnavigation, Querverweise und Tastenkürzel.

---

## Browser-Tests (Playwright)

Die Tests unter `frontend/e2e/` laufen gegen eine **laufende** Anwendung auf `http://localhost:8000`:

```bash
# einmalig
cd frontend
npx playwright install chromium

# Anwendung starten (z. B. Start.bat oder Start.sh), dann:
npx playwright test
```

---

## Vor jedem Commit

1. `python -m pytest -q` – grün
2. in `frontend/`: `npx vitest run`, `npx eslint --quiet src`, `npm run build` – grün

Die CI (`.github/workflows/ci.yml`) führt die Backend-Tests mit Python 3.11 und 3.14 sowie Lint, Vitest und Build des Frontends mit Node.js 22 aus.

---

## Bekannte Einschränkungen

| Bereich | Einschränkung |
|---|---|
| PostgreSQL | Die Tests laufen nur mit SQLite. |
| Playwright | Kein automatischer Serverstart; die Anwendung muss vorher laufen. |
| Vitest | Einzelne Komponententests melden in der Konsole fehlgeschlagene Netzwerkaufrufe (kein Backend im Test); das Ergebnis ist davon nicht betroffen. |
