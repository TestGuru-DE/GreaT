# G.R.E.A.T. – Schnellstart

> **Zwei Startwege:** Startskript (`Start.bat` unter Windows, `Start.sh` unter Linux/Raspberry Pi) oder eine selbst gebaute portable EXE (nur Windows).
> Voraussetzung für die Startskripte: Installation nach **[INSTALLATION.md](INSTALLATION.md)**.

---

## Option 1: Startskript (empfohlen)

### Windows: Doppelklick auf Start.bat

Doppelklick auf **`Start.bat`** im Projektordner. Das Skript

1. prüft Python (mindestens 3.11),
2. spielt ein bereitgelegtes Update ein (siehe Handbuch, Kapitel 10.4),
3. installiert Python- und Frontend-Pakete, wenn sie fehlen oder sich geändert haben,
4. baut das Frontend und startet den Server.

Ist im Projektordner eine virtuelle Umgebung `.venv` vorhanden, verwendet `Start.bat` sie; sonst das Python aus dem `PATH`.

Dann im Browser öffnen: **http://localhost:8000**

### Linux / Raspberry Pi: Start.sh

```bash
chmod +x Start.sh
./Start.sh
```

`Start.sh` legt beim ersten Start die virtuelle Umgebung `.venv` an und installiert die Python-Pakete dort. Ohne Node.js verwendet es einen vorhandenen Frontend-Build (`frontend/dist`); fehlt dieser, bricht es mit einem Hinweis ab (Details: [INSTALLATION.md](INSTALLATION.md#linux-und-raspberry-pi)).

### Port und Netzwerk

Beide Skripte lesen `GREAT_PORT` und `GREAT_HOST` aus der Datei `.env` im Projektordner (Vorlage: `.env.example`). Eine gleichnamige Umgebungsvariable hat Vorrang. Standard: Port `8000`, nur dieser Rechner (`127.0.0.1`).

```ini
# .env
GREAT_PORT=9000
```

Für den Zugriff aus dem Netz siehe **[docs/BETRIEB.md](docs/BETRIEB.md)**: Dort steht unter anderem, wann der Rechnername in `GREAT_ALLOWED_HOSTS` gehört und wie ein Reverse-Proxy mit HTTPS eingerichtet wird.

### Entwicklermodus mit Hot-Reload (Windows)

Doppelklick auf **`start-dev.bat`**: Backend mit automatischem Neuladen auf Port `GREAT_PORT` (Standard `8000`) und in einem zweiten Fenster der Vite-Entwicklungsserver auf **http://localhost:5173**. Zum Beenden beide Fenster schließen.

---

## Option 2: Portable EXE (Windows)

> Für den Start sind keine Entwicklerwerkzeuge nötig. Die EXE wird **nicht** mit dem Repository ausgeliefert; Sie erstellen sie einmalig selbst.

### EXE erstellen

Voraussetzungen wie in [INSTALLATION.md](INSTALLATION.md) (Python, Node.js). Dann im Projektordner:

```cmd
build-exe.bat
```

Das Skript installiert die Pakete und PyInstaller, baut das Frontend und erzeugt **`dist\GREAT.exe`**. Diese Datei können Sie auf andere Windows-Rechner kopieren.

### Starten

1. **Doppelklick auf `GREAT.exe`**
2. Browser öffnen: **http://localhost:8000**

### Stoppen

- **Task-Manager** (STRG + UMSCHALT + ESC)
- Prozess **GREAT.exe** auswählen
- **Task beenden** klicken

### Daten

- Datenbank: `%USERPROFILE%\.great\great.db` (wird beim ersten Start angelegt), daneben `jwt_secrets.json` und `great_secret.key`
- Die Daten bleiben nach dem Beenden erhalten.
- In der EXE ist die Datenbank fest SQLite unter `%USERPROFILE%\.great\`; die Einstellung `DATABASE_URL` wird ignoriert.

---

## Manuell starten (ohne Startskript)

**Backend:**
```cmd
cd C:\...\GreaT
set PYTHONPATH=src
python -m uvicorn app.main:app --app-dir src --reload --port 8000
```

Wenn das Frontend bereits gebaut ist (`cd frontend && npm run build`), liefert das Backend die Oberfläche direkt aus: **http://localhost:8000**.

**Frontend mit Hot-Reload (zweites Terminal, optional):**
```cmd
cd C:\...\GreaT\frontend
npm run dev
```

Browser: **http://localhost:5173**

---

## Adressen im Browser

| Adresse | Inhalt |
|---|---|
| `http://localhost:8000` | Anwendung (vom Backend ausgeliefert) |
| `http://localhost:5173` | Anwendung über den Vite-Entwicklungsserver (nur Entwicklermodus) |
| `http://localhost:8000/docs` | API-Dokumentation (Swagger UI, nach Anmeldung) |

---

## Erste Schritte in der App

### 0. Anmelden und Passwort ändern
- Beim ersten Start zeigt die Login-Seite am eigenen Rechner den Benutzer `admin` und das Erst-Passwort an.
- Anmelden – danach verlangt G.R.E.A.T. sofort ein **neues Passwort** (mindestens 12 Zeichen mit Groß- und Kleinbuchstaben, Ziffer und Sonderzeichen).
- Das Erst-Passwort funktioniert nur am eigenen Rechner. Weitere Benutzer legt der Admin unter **Einstellungen** an (Handbuch Kapitel 13.3).
- Details: Handbuch Kapitel 1.1 bis 1.3 (in der App unter **Hilfe**)

### 1. Projekt anlegen
- Startseite öffnen
- Namen eingeben und auf **Anlegen** klicken

### 2. Kategorien und Werte definieren
- Projekt anklicken → **Öffnen**
- Linke Spalte: Kategoriename eingeben, **+** klicken (oder **Alt+N**)
- Kategorie aufklappen (Pfeil), Werte hinzufügen

### 3. Testfälle generieren
- Rechte Spalte: Strategie wählen
- **Generieren** klicken
- Ergebnis erscheint als Tabelle
- Export als **Excel**, **CSV**, **JSON**, **Gherkin** und weitere Formate möglich

### 4. Projekte gruppieren (optional)
- In der Projektliste **Neue Projektgruppe** klicken, Namen eingeben
- Mit **+ Projekt** in der Gruppenzeile Projekte direkt in der Gruppe anlegen

### 5. Anforderungen mit KI analysieren (optional)
- Ein Admin richtet unter **Einstellungen → KI-Anbindung** einen Anbieter ein und gibt ihn frei
- **Anforderungs-Analyse** → Analyse anlegen, User Story einfügen oder Datei importieren
- **KI-Analyse** starten, Vorschläge prüfen und ins Projekt übernehmen
- Details: Handbuch Kapitel 11

---

## Tastenkürzel

| Tastenkürzel | Aktion |
|---|---|
| **F1** | Hilfe öffnen |
| **Strg+K** | Projekte in der Seitenleiste suchen |
| **Alt+N** | Kategoriebaum: in das Feld für eine neue Kategorie springen |
| **F2** / **Doppelklick** | Kategorie oder Wert umbenennen |
| **Entf** | Ausgewählte Kategorie bzw. ausgewählten Wert löschen |
| **D** | Default-Wert des ausgewählten Werts setzen oder entfernen |
| **Strg+Z** / **Strg+Y** | Rückgängig / Wiederholen |
| **Rechtsklick** / **Menütaste** / **Umschalt+F10** | Kontextmenü öffnen |
| **Pfeiltasten** | Kategoriebaum: Kategorie oder Wert wechseln; Enter klappt auf oder zu |
| **Alt+Pfeiltasten** | Kategorie oder Wert verschieben |
| **Ziehen** | Kategorien und Werte sortieren |
| **Enter** | Eingabe bestätigen |
| **Esc** | Eingabe abbrechen |
| **Spaltenkopf klicken** | Testfalltabelle sortieren |

Die vollständige Liste steht im Handbuch, Kapitel 14.

---

## System stoppen

| Modus | Stoppen |
|---|---|
| **Start.bat / Start.sh** | Terminalfenster schließen oder STRG + C |
| **start-dev.bat** | Beide Fenster schließen |
| **Portable EXE** | Task-Manager → GREAT.exe beenden |
| **Manuell** | In jedem Terminal STRG + C |

---

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| Port 8000 belegt | Anderen Port in `.env` setzen (`GREAT_PORT=9000`) oder den belegenden Prozess suchen: `netstat -ano \| findstr :8000` |
| `pip` nicht gefunden | Python neu installieren, „Add python.exe to PATH“ aktivieren |
| `npm` nicht gefunden | Node.js neu installieren, „Add to PATH“ aktivieren |
| Seite leer / weißer Bildschirm | `cd frontend && npm run build` erneut ausführen |
| `ModuleNotFoundError` | `pip install -r requirements.txt` erneut ausführen. Für Tests: `pip install -r requirements-dev.txt` |
| Datenbankfehler | Meldung im Terminalfenster prüfen. **Die Datenbank `great.db` nicht löschen:** Sie enthält alle Projekte und Benutzer, Löschen bedeutet vollständigen Datenverlust. Nur als letzter Ausweg und nur nach einer Sicherung (siehe unten) die Datei umbenennen, statt sie zu löschen; beim nächsten Start wird eine leere Datenbank angelegt. |
| GREAT.exe startet nicht | Windows Defender/Firewall kann blockieren – Ausnahme hinzufügen |
| Browser öffnet die Seite nicht | Manuell zu `http://localhost:8000` navigieren |

**Sicherung vor Eingriffen:** Server beenden und die Dateien `great.db`, `jwt_secrets.json` und `great_secret.key` (EXE: im Ordner `%USERPROFILE%\.great\`) an einen sicheren Ort kopieren. Zusätzlich können Admins in der App unter **Einstellungen → Datensicherung** eine Sicherung herunterladen (Handbuch Kapitel 10.3; enthält keine Benutzer, KI-Analysen und Reviews).
