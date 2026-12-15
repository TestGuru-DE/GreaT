# G.R.E.A.T.

**Georgs Radikal Einfacher Automatisierter TestcaseDesigner**  
**Version 2.4.0** – Pflegbar im Projekt: Modellstand, stabile Neugenerierung, Rückgängig im ganzen Projekt (2026-12-14)

Open-Source-Tool für strukturiertes Testfall-Design nach ISTQB-Methodik – von der Anforderung bis zum exportierten Testfall.  
Unterstützt Äquivalenzklassen, Grenzwertanalyse, Entscheidungstabellen, Constraints, Pairwise und weitere Kombinatorik-Strategien.
Neu in 2.0: Eine KI (optional) analysiert Anforderungen und schlägt Testmodelle vor, die Sie prüfen und übernehmen.
Neu in 2.1: Orakel-Regeln füllen die erwarteten Ergebnisse jedes Testfalls automatisch, eine Ergebnisprüfung findet Lücken und Widersprüche.
Neu in 2.3: Reviews (statischer Test) prüfen Anforderungen, bevor Testfälle entstehen – Bad-Word-Liste ohne KI, KI-Review nach ISO 29148 und INVEST, Bericht als Markdown oder CSV. Story-Splitting zerlegt große User Stories mit KI-Hilfe in kleinere.

---

## Schnellstart

### Installation

Voraussetzungen: **Python 3.11+**, **Node.js 22.12+**, Git. Vollständige Anleitung (Windows, Linux, Raspberry Pi): [INSTALLATION.md](INSTALLATION.md)

Kurzfassung:
```cmd
pip install -r requirements.txt
cd frontend && npm ci && npm run build && cd ..
```

### System starten

Vollständige Anleitung: [QUICKSTART.md](QUICKSTART.md)

**Für Anwender (ein Befehl):**
- **Windows:** Doppelklick auf `Start.bat`
- **Linux/Raspberry Pi:** `chmod +x Start.sh && ./Start.sh` – braucht Node.js für den Frontend-Build oder einen fertigen Ordner `frontend/dist` (siehe [INSTALLATION.md](INSTALLATION.md#linux-und-raspberry-pi))

Öffnen Sie dann: **http://localhost:8000** (anderer Port: `GREAT_PORT` in `.env`)

Beim ersten Start melden Sie sich am eigenen Rechner als `admin` mit dem angezeigten Erst-Passwort an und vergeben sofort ein eigenes Passwort.

**Für Entwickler (mit Hot-Reload):**
- **Windows:** Doppelklick auf `start-dev.bat`
  - Backend: http://localhost:8000
  - Frontend Dev: http://localhost:5173 (Vite Hot-Reload)

**Manuell (ohne Batch/Shell-Skripte):**
```cmd
set PYTHONPATH=src
python -m uvicorn app.main:app --app-dir src --reload --port 8000
```

**Betrieb im Netz** (mehrere Benutzer, HTTPS über Reverse-Proxy, Sicherung): [docs/BETRIEB.md](docs/BETRIEB.md)

**Updates:** Unter *Einstellungen → Updates* (nur Admins) lädt G.R.E.A.T. neue Versionen von GitHub; die Pakete sind signiert und werden vor der Installation geprüft. Bei einer Installation per `git clone` aktualisieren Sie mit `git pull`.

---

## Features

### Testmodell und Methodik
| Feature | Beschreibung |
|---|---|
| Projekte und Projektgruppen | Projekte anlegen, freigeben, archivieren (Archivdatei mit Import); zusammengehörige Projekte, z. B. einer User Story, in **Projektgruppen** |
| Kategorien & Werte | Baum mit Drag & Drop, gültige und ungültige Werte, Risikogewicht, Default-Werte, Projektinformationen |
| Datenklassen | Vordefinierte und eigene Kataloge typischer Äquivalenzklassen (Text, Zahl, Datum, E-Mail, …) |
| Grenzwertanalyse (BVA) | 2-, 3- und 4-Punkt-Methode für Zahlen, Datum, Uhrzeit und Textlängen |
| Regeln und Constraints | Verboten, Wenn-Dann, Kombinieren sowie logische Constraints mit Live-Prüfung und Widerspruchserkennung |
| Entscheidungstabelle | Ursachen, Wirkungen, Regelzeilen, Constraints E/O/I/R/M, Ursache-Wirkungs-Graph, Testfälle je Regel |
| Klassifikationsbaum | SVG-Baum mit Testfallmatrix, Bearbeiten im Baum, Export SVG/PNG |

### Testfälle erzeugen und auswerten
| Feature | Beschreibung |
|---|---|
| Kombinatorik | Each Choice, Pairwise, t-wise, All Combinations, Lineare Expansion, MC/DC, risikobasierte Sortierung |
| Negativtests | Ein Fehlerwert je Testfall, gekennzeichnet in allen Exporten |
| Erwartete Ergebnisse (Orakel-Regeln) | WENN Eingaben DANN Ergebnis; füllt die Ergebnisspalten automatisch, Handeinträge bleiben; Prüfung auf fehlende und widersprüchliche Ergebnisse |
| Pflicht-Testfälle und Lückenschluss | Eigene Testfälle vorgeben, fehlende Kombinationen automatisch ergänzen |
| Abdeckung | Kacheln, Heatmap und Abdeckungskurve je Generierung |
| Export | CSV, Excel, JSON, Markdown, Gherkin (de/en), pytest, Robot Framework, Xray, TestRail, Azure DevOps |
| Testmodell als Datei | Modell als YAML/JSON exportieren und importieren, mit Änderungsvorschau; Beispiele in [examples/](examples/) |

### KI-Anforderungs-Analyse (neu in 2.0)
| Feature | Beschreibung |
|---|---|
| Anforderungen sammeln | Text oder Dateien (`.txt`, `.md`, `.feature`, `.docx`, `.pdf`, `.csv`, `.xlsx`) importieren, gliedern, zusammenfassen, zerlegen |
| KI-Analyse | Agenten-Kette Analyst → Kritiker → Zusammenführer schlägt Kategorien, Äquivalenzklassen, Grenzwerte, Constraints und eine Entscheidungstabelle vor – jeder Vorschlag mit Belegstelle im Text |
| Prüfen | Zwei-Spalten-Ansicht (Text mit Belegstellen / Vorschläge), einzeln oder gesammelt annehmen, ablehnen, bearbeiten; Baum-Vorschau |
| Übernahme | Bis zu drei Projektarten je Anforderung: fachliche Kombinationen, Grenzwerte je Wertebereich, Entscheidungstabelle – in einer Projektgruppe |
| Herkunft | Rückverfolgbarkeit jedes Elements bis zur Textstelle der Anforderung |
| Anbieter | OpenAI, Azure OpenAI, Anthropic, Google Gemini, Mistral sowie lokale Server (Ollama, LM Studio, vLLM) |
| Datenschutz und Kosten | Freigabe je Anbieter durch den Admin, Hinweis vor dem Senden, verschlüsselte API-Keys, Aufrufprotokoll ohne Inhalte, Token-Grenzen |

Die KI ist optional: Ohne eingerichteten und freigegebenen Anbieter verlässt kein Text die Installation.

### Reviews – statischer Test (neu in 2.3)
| Feature | Beschreibung |
|---|---|
| Schnellprüfung ohne KI | Text einfügen, Wörter aus der Bad-Word-Liste werden markiert und erklärt; der Text verlässt die Installation nicht |
| Listen | Bad-Word-Liste und Checkliste typischer Schwachstellen, Deutsch und Englisch, mitgeliefert und pflegbar |
| Reviews | Anforderungen per Text oder Datei importieren; Typ (User Story / Anforderung) wird erkannt |
| KI-Review | Agenten-Kette Prüfer → Kritiker → Zusammenführer: Bewertung 1–5 nach ISO 29148, bei User Stories zusätzlich INVEST; Befunde mit Schweregrad, Zitat und Vorschlag; annehmen oder ablehnen mit Prüfnachweis |
| Bericht | Markdown oder CSV mit Bewertung und angenommenen Befunden je Anforderung; KI-Vorschläge für die Listen übernehmen |
| Story-Splitting | Große User Stories nach bekannten Mustern zerlegen (INVEST vorher und je Teil, Begründung, Abhängigkeiten); Teil-Stories prüfen, bearbeiten, in Review oder Analyse übernehmen; Export als Markdown, CSV für Jira und JSON |

### Betrieb und Bedienung
| Feature | Beschreibung |
|---|---|
| Benutzer und Rechte | Rollen Admin, Editor und Viewer (nur lesen); Freigaben je Projekt |
| Oberfläche | Deutsch und Englisch, mehrere Farbthemen, Tastenkürzel, Einsteiger-Tour mit Lernpunkten, Handbuch in der Anwendung |
| REST-API | Vollständige API mit Swagger-Dokumentation und API-Tokens (Scopes) für CI und Testwerkzeuge |
| Datensicherung | Komplettsicherung und Wiederherstellung |

---

## Datenbank und Mehrbenutzerbetrieb

| Datenbank | Einsatz |
|---|---|
| **SQLite** (Standard) | Ohne Einrichtung; WAL-Modus und Verbindungs-Pool; empfohlen, Richtwert bis etwa 10 gleichzeitig arbeitende Personen. Neue Spalten nach Updates ergänzt G.R.E.A.T. automatisch. |
| **PostgreSQL** (experimentell) | Startet mit `DATABASE_URL=postgresql://…` und `pip install -r requirements-postgres.txt`. Bei Updates gibt es **keinen automatischen Migrationsweg** – vor jedem Update sichern, siehe [INSTALLATION.md](INSTALLATION.md#postgresql-experimentell). |

**Details:** [INSTALLATION.md](INSTALLATION.md#datenbank-sqlite-oder-postgresql) und [docs/BETRIEB.md](docs/BETRIEB.md)

---

## Technologie

| Schicht | Technologie |
|---|---|
| Backend | Python 3.11+, FastAPI, SQLAlchemy, SQLite (PostgreSQL experimentell) |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Zustand (Node.js 22.12+ für den Build) |
| Tests | pytest, pytest-cov, Vitest, Playwright |
| Lizenz | AGPL-3.0 (Dual-Licensing) |

---

## Dokumentation

| Datei | Inhalt |
|---|---|
| [INSTALLATION.md](INSTALLATION.md) | Schritt-für-Schritt-Installation (Windows, Linux, Raspberry Pi), Datenbank |
| [QUICKSTART.md](QUICKSTART.md) | System starten, erste Schritte, Tastenkürzel |
| [docs/BETRIEB.md](docs/BETRIEB.md) | Betrieb im Netz: Reverse-Proxy mit HTTPS, Konfiguration, Rollen, Sicherung, Updates |
| [CHANGELOG.md](CHANGELOG.md) | Versionshistorie |
| [Releases](https://github.com/TestGuru-DE/GreaT/releases) | Release-Notes und Update-Pakete |
| Handbuch | In der Anwendung unter *Hilfe* (Deutsch und Englisch), Quelle in [frontend/src/docs/](frontend/src/docs/) |
| [TESTING_GUIDE.md](TESTING_GUIDE.md) | Tests ausführen und Coverage messen |
| [schemas/](schemas/) | JSON-Schema des Modellformats (YAML/JSON-Export) |
| [documentation/](documentation/) | Architekturüberblick und Fachkonzepte |

---

## Tests ausführen

Zunächst die Entwicklungs-Abhängigkeiten installieren:
```cmd
pip install -r requirements-dev.txt
```

Dann Tests ausführen:
```cmd
python -m pytest -q
cd frontend && npx vitest run
```

Mit Coverage:
```cmd
python -m pytest --cov=src --cov-report=term-missing
```

Details: [TESTING_GUIDE.md](TESTING_GUIDE.md)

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