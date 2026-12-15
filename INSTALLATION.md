# G.R.E.A.T. – Installationsanleitung

**G.R.E.A.T.** (Georgs Radikal Einfacher Automatisierter TestcaseDesigner)  
Testfall-Design-Tool für strukturierte Äquivalenzklassen und Kombinatorik-Strategien.

Diese Anleitung beschreibt die Installation aus dem Quellcode unter Windows und Linux (auch Raspberry Pi). Starten: **[QUICKSTART.md](QUICKSTART.md)**. Betrieb im Netz mit mehreren Benutzern: **[docs/BETRIEB.md](docs/BETRIEB.md)**.

---

## Voraussetzungen

| Software | Mindestversion | Download |
|---|---|---|
| **Python** | 3.11 | https://www.python.org/downloads/ |
| **Node.js** | 22.12 (LTS) | https://nodejs.org/en/download (LTS wählen) |
| **Git** | beliebig | https://git-scm.com/downloads |
| **Browser** | aktuell | Chrome, Firefox oder Edge |

Getestet wird mit Python 3.11 und 3.14 sowie Node.js 22 (CI) und 24. Ältere Versionen werden nicht unterstützt: Die verwendeten Python-Pakete verlangen mindestens Python 3.11, Vite und Vitest mindestens Node.js 22.12.

> **Windows:** Python und Node.js müssen im `PATH` eingetragen sein. Die Installer erledigen das, wenn „Add python.exe to PATH“ bzw. „Add to PATH“ aktiviert ist.

---

## Schritt 1 – Repository herunterladen

```cmd
git clone https://github.com/TestGuru-DE/GreaT.git
cd GreaT
```

Oder als ZIP: Grünen Button **„Code“ → „Download ZIP“** auf GitHub klicken, entpacken.

---

## Schritt 2 – Python-Abhängigkeiten installieren

Empfohlen ist eine virtuelle Umgebung `.venv` im Projektordner. `Start.sh` legt sie selbst an; `Start.bat` und `start-dev.bat` verwenden sie, wenn sie vorhanden ist, und sonst das Python aus dem `PATH`.

**Windows:**
```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / Raspberry Pi:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional:

| Zweck | Befehl |
|---|---|
| Entwicklung und Tests | `pip install -r requirements-dev.txt` |
| Reproduzierbare Installation mit festen Versionen | `pip install -r requirements.lock` |
| PostgreSQL-Treiber (experimentell, siehe unten) | `pip install -r requirements-postgres.txt` |

> `Start.bat` und `Start.sh` installieren die Pakete aus `requirements.txt` automatisch neu, sobald sich die Datei ändert. Den Schritt brauchen Sie also nur, wenn Sie ohne Startskript arbeiten.

---

## Schritt 3 – Frontend-Abhängigkeiten installieren

```cmd
cd frontend
npm ci
cd ..
```

> `npm ci` installiert genau die Versionen aus `package-lock.json` (wie die Startskripte). Einmalig ausführen – dauert je nach Verbindung 1–3 Minuten.

---

## Schritt 4 – Frontend bauen

```cmd
cd frontend
npm run build
cd ..
```

> Erzeugt den Production-Build unter `frontend/dist/`; das Backend liefert ihn aus.  
> `Start.bat` und `Start.sh` bauen das Frontend bei jedem Start neu. Ohne Startskript nach jedem Update erneut ausführen.

---

## Linux und Raspberry Pi

`Start.sh` funktioniert unter Linux und auf dem Raspberry Pi (64-Bit-Betriebssystem empfohlen):

```bash
chmod +x Start.sh
./Start.sh
```

Das Skript legt `.venv` an, installiert die Python-Pakete und baut das Frontend.

**Node.js wird für den Frontend-Build gebraucht.** `frontend/dist` liegt nicht im Repository. Zwei Wege:

1. **Node.js 22.12+ installieren** (empfohlen), z. B. über die Paketquellen von NodeSource oder `nvm`. Die Version der Distribution ist oft zu alt: `node --version` prüfen.
2. **Ohne Node.js:** Das Frontend auf einem anderen Rechner bauen (Schritt 3 und 4) und den Ordner `frontend/dist` in denselben Ordner auf dem Raspberry Pi kopieren. `Start.sh` verwendet dann den vorhandenen Build und meldet das. Nach jedem Update muss der Build erneut kopiert werden.

Zusätzlich nötige Systempakete (Debian/Raspberry Pi OS): `sudo apt install python3-venv`.

---

## Datenbank: SQLite oder PostgreSQL

### SQLite (Standard, empfohlen)

Ohne weitere Einstellung legt G.R.E.A.T. die Datei `great.db` im Projektordner an (portable EXE: `%USERPROFILE%\.great\great.db`). Mit WAL-Modus und Verbindungs-Pool reicht SQLite für kleine Teams (Richtwert: bis etwa 10 gleichzeitig arbeitende Personen). Neue Spalten nach einem Update ergänzt G.R.E.A.T. beim Start automatisch.

Neben der Datenbank liegen `jwt_secrets.json` (Sitzungsschlüssel) und `great_secret.key` (Schlüssel für gespeicherte KI-API-Keys). Diese drei Dateien gehören zusammen in jede Sicherung (siehe [docs/BETRIEB.md](docs/BETRIEB.md#datensicherung)).

### PostgreSQL (experimentell)

G.R.E.A.T. kann mit PostgreSQL starten, die Unterstützung ist aber **experimentell**:

- Beim **ersten Start** legt G.R.E.A.T. alle Tabellen im aktuellen Stand an.
- **Bei Updates gibt es für PostgreSQL keinen automatischen Migrationsweg.** Die automatische Ergänzung neuer Spalten arbeitet nur mit SQLite. Bringt ein Update neue Spalten mit, passt eine bestehende PostgreSQL-Datenbank danach nicht mehr zum Programm.
- PostgreSQL wird in der CI nicht automatisch getestet.

Einrichtung:

```cmd
rem 1. Datenbank und Benutzer in PostgreSQL anlegen, z. B.:
rem    CREATE USER great_user WITH PASSWORD '...';
rem    CREATE DATABASE great_db OWNER great_user;

rem 2. Treiber installieren
pip install -r requirements-postgres.txt

rem 3. In .env eintragen
rem    DATABASE_URL=postgresql://great_user:...@localhost:5432/great_db

rem 4. Wie gewohnt starten (Start.bat / Start.sh)
```

**Vor jedem Update** bei PostgreSQL:

1. In der App unter **Einstellungen → Datensicherung** eine Sicherung herunterladen.
2. Zusätzlich die Datenbank mit `pg_dump` sichern.
3. Nach dem Update prüfen, ob G.R.E.A.T. ohne Datenbankfehler startet. Falls nicht: eine **neue, leere** Datenbank anlegen, `DATABASE_URL` darauf setzen, G.R.E.A.T. starten (legt das aktuelle Schema an) und die Sicherung aus Schritt 1 wiederherstellen. Benutzer, KI-Anbindung, KI-Analysen und Reviews sind in dieser Sicherung **nicht** enthalten und müssen neu angelegt werden.

Andere Datenbanken (z. B. MySQL) werden nicht unterstützt.

---

## Mehrbenutzer- und Netzbetrieb

Standardmäßig ist G.R.E.A.T. nur am eigenen Rechner erreichbar. Wie Sie die Anwendung im Netz bereitstellen (Reverse-Proxy mit HTTPS, Rollen, Sicherung, Updates), beschreibt **[docs/BETRIEB.md](docs/BETRIEB.md)**.

---

## Übersicht der Requirements-Dateien

| Datei | Inhalt | Verwendung |
|---|---|---|
| `requirements.txt` | Laufzeit-Abhängigkeiten der Web-Anwendung | `pip install -r requirements.txt` |
| `requirements.lock` | Laufzeit-Abhängigkeiten mit festen, getesteten Versionen | `pip install -r requirements.lock` |
| `requirements-dev.txt` | Laufzeit + Testwerkzeuge (pytest, pytest-cov, pytest-playwright, ruff) | `pip install -r requirements-dev.txt` |
| `requirements-postgres.txt` | PostgreSQL-Treiber (psycopg2-binary, experimentell) | `pip install -r requirements-postgres.txt` |
| `requirements-rpi.txt` | Alias für requirements.txt (Raspberry Pi / Linux) | `pip install -r requirements-rpi.txt` |
