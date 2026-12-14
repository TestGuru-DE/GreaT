# G.R.E.A.T.

**Georgs Radikal Einfacher Automatisierter TestcaseDesigner**  
**Version 2.4.0** – Pflegbar im Projekt: Modellstand, stabile Neugenerierung, Rückgängig im ganzen Projekt (2026-12-14)

Open-Source-Tool fuer strukturiertes Testfall-Design nach ISTQB-Methodik – von der Anforderung bis zum exportierten Testfall.  
Unterstuetzt Aequivalenzklassen, Grenzwertanalyse, Entscheidungstabellen, Constraints, Pairwise und weitere Kombinatorik-Strategien.
Neu in 2.0: Eine KI (optional) analysiert Anforderungen und schlaegt Testmodelle vor, die Sie pruefen und uebernehmen.
Neu in 2.1: Orakel-Regeln fuellen die erwarteten Ergebnisse jedes Testfalls automatisch, eine Ergebnispruefung findet Luecken und Widersprueche.
Neu in 2.3: Reviews (statischer Test) pruefen Anforderungen, bevor Testfaelle entstehen – Bad-Word-Liste ohne KI, KI-Review nach ISO 29148 und INVEST, Bericht als Markdown oder CSV. Story-Splitting zerlegt grosse User Stories mit KI-Hilfe in kleinere.

---

## Schnellstart

### Installation

Vollstaendige Anleitung: [INSTALLATION.md](INSTALLATION.md)

Kurzfassung (Windows):
```cmd
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
```

### System starten

Vollstaendige Anleitung: [QUICKSTART.md](QUICKSTART.md)

**Für Anwender (ein Befehl):**
- **Windows:** Doppelklick auf `Start.bat`
- **Linux/Raspberry Pi:** `chmod +x Start.sh && ./Start.sh`

Öffne dann: **http://localhost:8000**

**Für Entwickler (mit Hot-Reload):**
- **Windows:** Doppelklick auf `start-dev.bat`
  - Backend: http://localhost:8000
  - Frontend Dev: http://localhost:5173 (Vite Hot-Reload)

**Manuell (ohne Batch/Shell-Skripte):**
```cmd
set PYTHONPATH=src
python -m uvicorn src.app.main:app --reload --port 8000
```

**Updates:** Unter *Einstellungen → Updates* (nur Admins) laedt G.R.E.A.T. neue Versionen von GitHub; die Pakete sind signiert und werden vor der Installation geprueft. Bei einer Installation per `git clone` aktualisieren Sie mit `git pull`.

---

## Features

### Testmodell und Methodik
| Feature | Beschreibung |
|---|---|
| Projekte und Projektgruppen | Projekte anlegen, freigeben, archivieren (Archivdatei mit Import); zusammengehoerige Projekte, z. B. einer User Story, in **Projektgruppen** |
| Kategorien & Werte | Baum mit Drag & Drop, gueltige und ungueltige Werte, Risikogewicht, Default-Werte, Projektinformationen |
| Datenklassen | Vordefinierte und eigene Kataloge typischer Aequivalenzklassen (Text, Zahl, Datum, E-Mail, …) |
| Grenzwertanalyse (BVA) | 2-, 3- und 4-Punkt-Methode fuer Zahlen, Datum, Uhrzeit und Textlaengen |
| Regeln und Constraints | Verboten, Wenn-Dann, Kombinieren sowie logische Constraints mit Live-Pruefung und Widerspruchserkennung |
| Entscheidungstabelle | Ursachen, Wirkungen, Regelzeilen, Constraints E/O/I/R/M, Ursache-Wirkungs-Graph, Testfaelle je Regel |
| Klassifikationsbaum | SVG-Baum mit Testfallmatrix, Bearbeiten im Baum, Export SVG/PNG |

### Testfaelle erzeugen und auswerten
| Feature | Beschreibung |
|---|---|
| Kombinatorik | Each Choice, Pairwise, t-wise, All Combinations, Lineare Expansion, MC/DC, risikobasierte Sortierung |
| Negativtests | Ein Fehlerwert je Testfall, gekennzeichnet in allen Exporten |
| Erwartete Ergebnisse (Orakel-Regeln) | WENN Eingaben DANN Ergebnis; fuellt die Ergebnisspalten automatisch, Handeintraege bleiben; Pruefung auf fehlende und widerspruechliche Ergebnisse |
| Pflicht-Testfaelle und Lueckenschluss | Eigene Testfaelle vorgeben, fehlende Kombinationen automatisch ergaenzen |
| Abdeckung | Kacheln, Heatmap und Abdeckungskurve je Generierung |
| Export | CSV, Excel, JSON, Markdown, Gherkin (de/en), pytest, Robot Framework, Xray, TestRail, Azure DevOps |
| Testmodell als Datei | Modell als YAML/JSON exportieren und importieren, mit Aenderungsvorschau; Beispiele in [examples/](examples/) |

### KI-Anforderungs-Analyse (neu in 2.0)
| Feature | Beschreibung |
|---|---|
| Anforderungen sammeln | Text oder Dateien (`.txt`, `.md`, `.feature`, `.docx`, `.pdf`, `.csv`, `.xlsx`) importieren, gliedern, zusammenfassen, zerlegen |
| KI-Analyse | Agenten-Kette Analyst → Kritiker → Zusammenfuehrer schlaegt Kategorien, Aequivalenzklassen, Grenzwerte, Constraints und eine Entscheidungstabelle vor – jeder Vorschlag mit Belegstelle im Text |
| Pruefen | Zwei-Spalten-Ansicht (Text mit Belegstellen / Vorschlaege), einzeln oder gesammelt annehmen, ablehnen, bearbeiten; Baum-Vorschau |
| Uebernahme | Bis zu drei Projektarten je Anforderung: fachliche Kombinationen, Grenzwerte je Wertebereich, Entscheidungstabelle – in einer Projektgruppe |
| Herkunft | Rueckverfolgbarkeit jedes Elements bis zur Textstelle der Anforderung |
| Anbieter | OpenAI, Azure OpenAI, Anthropic, Google Gemini, Mistral sowie lokale Server (Ollama, LM Studio, vLLM) |
| Datenschutz und Kosten | Freigabe je Anbieter durch den Admin, Hinweis vor dem Senden, verschluesselte API-Keys, Aufrufprotokoll ohne Inhalte, Token-Grenzen |

Die KI ist optional: Ohne eingerichteten und freigegebenen Anbieter verlaesst kein Text die Installation.

### Reviews – statischer Test (neu in 2.3)
| Feature | Beschreibung |
|---|---|
| Schnellpruefung ohne KI | Text einfuegen, Woerter aus der Bad-Word-Liste werden markiert und erklaert; der Text verlaesst die Installation nicht |
| Listen | Bad-Word-Liste und Checkliste typischer Schwachstellen, Deutsch und Englisch, mitgeliefert und pflegbar |
| Reviews | Anforderungen per Text oder Datei importieren; Typ (User Story / Anforderung) wird erkannt |
| KI-Review | Agenten-Kette Pruefer → Kritiker → Zusammenfuehrer: Bewertung 1–5 nach ISO 29148, bei User Stories zusaetzlich INVEST; Befunde mit Schweregrad, Zitat und Vorschlag; annehmen oder ablehnen mit Pruefnachweis |
| Bericht | Markdown oder CSV mit Bewertung und angenommenen Befunden je Anforderung; KI-Vorschlaege fuer die Listen uebernehmen |
| Story-Splitting | Grosse User Stories nach bekannten Mustern zerlegen (INVEST vorher und je Teil, Begruendung, Abhaengigkeiten); Teil-Stories pruefen, bearbeiten, in Review oder Analyse uebernehmen; Export als Markdown, CSV fuer Jira und JSON |

### Betrieb und Bedienung
| Feature | Beschreibung |
|---|---|
| Benutzer und Rechte | Rollen Admin, Editor, Leser; Freigaben je Projekt |
| Oberflaeche | Deutsch und Englisch, mehrere Farbthemen, Tastenkuerzel, Einsteiger-Tour mit Lernpunkten, Handbuch in der Anwendung |
| REST-API | Vollstaendige API mit Swagger-Dokumentation und API-Tokens (Scopes) fuer CI und Testwerkzeuge |
| Datensicherung | Komplettsicherung und Wiederherstellung |

---

## Multi-User Betrieb

G.R.E.A.T. unterstützt den Betrieb mit mehreren Benutzern:

### SQLite (Standard, bis ~10 gleichzeitige Nutzer)

Funktioniert out-of-the-box mit folgenden Optimierungen:
- **WAL-Mode** (Write-Ahead Logging): Verhindert "database is locked" Fehler bei gleichzeitigen Zugriffen
- **Connection-Pool**: Effizientes Ressourcen-Management
- Datei-basiert → einfaches Backup und Deployment

```cmd
# Keine weitere Konfiguration nötig
python -m uvicorn src.app.main:app --port 8000
```

### PostgreSQL (für größere Teams, 100+ gleichzeitige Nutzer)

Für produktive Multi-User-Installationen mit vielen gleichzeitigen Nutzern:

```cmd
# 1. PostgreSQL installieren (z.B. via postgres.org oder Docker)
# 2. Datenbank anlegen:
#    CREATE DATABASE great_db;

# 3. .env anlegen mit PostgreSQL-Connection:
#    DATABASE_URL=postgresql://great_user:password@localhost:5432/great_db

# 4. PostgreSQL-Treiber installieren:
pip install -r requirements-postgres.txt

# 5. Migrationen ausführen (falls vorhanden):
# Hinweis: Alembic ist konfiguriert, wird aber derzeit nicht aktiv genutzt.
# Der massgebliche Migrationsweg ist _migrate_db() in src/app/main.py.
python -m alembic upgrade head

# 6. System starten
python -m uvicorn src.app.main:app --port 8000
```

### Optimistic Locking (Concurrent Edit Prevention)

Alle kritischen Tabellen haben `updated_at`-Timestamps für optimistisches Sperren:

| Tabelle | updated_at | Funktion |
|---|---|---|
| Projects | ✓ | Konflikt-Erkennung bei gleichzeitiger Bearbeitung |
| Categories | ✓ | Struktur-Änderungen koordinieren |
| Values | ✓ | Wert-Änderungen versionieren |
| Generations | ✓ | Test-Lauf-Generationen konsistent halten |

**Detaillierte Anleitung:** [INSTALLATION.md](INSTALLATION.md#multi-user-betrieb)

---

## Technologie

| Schicht | Technologie |
|---|---|
| Backend | Python 3.10+, FastAPI, SQLAlchemy, SQLite + PostgreSQL (optional) |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Zustand |
| Tests | pytest, pytest-cov, Vitest |
| Lizenz | AGPL-3.0 (Dual-Licensing) |

---

## Dokumentation

| Datei | Inhalt |
|---|---|
| [INSTALLATION.md](INSTALLATION.md) | Schritt-fuer-Schritt Installationsanleitung |
| [QUICKSTART.md](QUICKSTART.md) | System starten, erste Schritte, Tastenkuerzel |
| [CHANGELOG.md](CHANGELOG.md) | Versionshistorie |
| [Releases](https://github.com/TestGuru-DE/GreaT/releases) | Release-Notes und Update-Pakete |
| Handbuch | In der Anwendung unter *Hilfe* (Deutsch und Englisch), Quelle in [frontend/src/docs/](frontend/src/docs/) |
| [TESTING_GUIDE.md](TESTING_GUIDE.md) | Tests ausfuehren und Coverage messen |
| [documentation/](documentation/) | Architektur und Fachkonzepte |

---

## Tests ausfuehren

Zunaechst die Entwicklungs-Abhaengigkeiten installieren:
```cmd
pip install -r requirements-dev.txt
```

Dann Tests ausfuehren:
```cmd
set PYTHONPATH=src
python -m pytest tests/ --ignore=tests/e2e -q
```

Mit Coverage:
```cmd
python -m pytest tests/ --ignore=tests/e2e --cov=src --cov-report=term-missing
```

---

## Lizenz

G.R.E.A.T. steht unter der **AGPL-3.0** mit differenziertem Nutzungsmodell:

### Kostenlose Nutzung (unter AGPL-3.0)

Der Einsatz von G.R.E.A.T. als Werkzeug für den Testfall-Entwurf ist **kostenlos** – auch in kommerziellen Umgebungen:

- ✅ Softwarehersteller, die eigene Produkte testen
- ✅ Interne QA-Teams
- ✅ Private, wissenschaftliche, akademische Nutzung
- ✅ Nicht-kommerzielle Open-Source-Projekte

### Genehmigungspflichtige Nutzung

Wer mit G.R.E.A.T. selbst **Geld verdient**, benötigt vorherige Genehmigung und schließt eine Umsatzbeteiligungs-Vereinbarung:

- ❌ Consultants, die Testfälle als bezahlte Dienstleistung erstellen
- ❌ Tool-Anbieter, die G.R.E.A.T. in kommerzielle Produkte integrieren
- ❌ SaaS-Anbieter, die G.R.E.A.T. gegen Bezahlung hosten

**Details:** siehe [NOTICE.md](NOTICE.md) und [LICENSE](LICENSE)

**Haftung:** Nutzung auf eigene Gefahr, keinerlei Haftung durch den Autor.