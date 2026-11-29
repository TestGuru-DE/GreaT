# G.R.E.A.T. – Themenspeicher (Geparkte Themen)

> Themen die vorerst nicht umgesetzt werden, aber nicht verloren gehen sollen.
> Kann jederzeit reaktiviert werden.

---

## 🍓 Raspberry Pi & Deployment (pausiert seit 2026-06-29)

**Entscheidung:** Deployment auf Raspberry Pi ist vorerst pausiert.
**Reaktivierung:** Nach Stabilisierung der Kernfunktionalität.

### Geparkte Vorschläge aus der Vorschlagsliste

| ID | Vorschlag | Original-Quelle |
|---|---|---|
| V4 | Konfigurierbarer Port via `GREAT_PORT` Umgebungsvariable | DevOps |
| V15 | Docker-Container + `docker-compose.yml` für Raspberry Pi | DevOps |

### Geparkte Requirements

| REQ | Titel | Status |
|---|---|---|
| REQ-0010 | Raspberry Pi 4/5 Kompatibilität (ARM64, Raspberry Pi OS) | ⏸ Pausiert |

### Technische Notizen für spätere Reaktivierung
- Python 3.10+ läuft nativ auf ARM64 (Raspberry Pi OS 64-bit)
- FastAPI + SQLite benötigen keine Anpassungen für ARM
- `aarch64`-Build von openpyxl verfügbar via pip
- Empfehlung: `uvicorn --host 0.0.0.0 --port $GREAT_PORT` + systemd-Unit-Datei
- Docker Base Image: `python:3.12-slim` läuft auf ARM64

---

## 🎓 Onboarding-Tour / In-App Guided Tour (geparkt seit 2026-07-01)

**Entscheidung:** Interaktive Onboarding-Tour wird nach UX-Studien und Nutzerfeedback priorisiert.
**Reaktivierung:** Nach Stabilisierung der Kernfunktionalität (Phase 3); geplante Umsetzung Phase 4–5.

### Geparkte Vorschläge aus der Vorschlagsliste

| ID | Vorschlag | Original-Quelle |
|---|---|---|
| V16 | Onboarding-Tour: Kurze geführte Einführung für Erstnutzer (Schritt-für-Schritt durch Projekt anlegen → Kategorien → Generieren) | UX |

### Geparkte Requirements

Keine spezifischen Requirements derzeit – abhängig von UX-Evaluationsergebnissen.

### Szenario & Nutzen

**Zielgruppe:** Erstnutzer, die zum ersten Mal GreaT öffnen.

**Tour-Ablauf (beispielhafte Schritte):**
1. Willkommensdialog: „Willkommen zu GreaT – Kombinatorische Testfall-Generierung"
2. Schritt 1: Projekt anlegen (mit Highlight auf „Neues Projekt"-Button)
3. Schritt 2: Kategorie hinzufügen (z. B. „Browser" mit Werten: Chrome, Firefox, Safari)
4. Schritt 3: Zweite Kategorie hinzufügen (z. B. „OS" mit Werten: Windows, macOS, Linux)
5. Schritt 4: Generierung starten (mit Erklärung „Pairwise-Strategie")
6. Schritt 5: Testfälle anschauen und exportieren
7. Abschluss: „Tour abgeschlossen – weitere Hilfe unter Dokumentation"

**Mehrwert:**
- Reduziert Einstiegshürde für neue Nutzer
- Verbessert Erstnutzer-Erlebnis und Akzeptanz
- Ermöglicht Nutzer, ohne externe Tutorials zurechtzukommen

### Abhängigkeiten & Vorbedingungen

- **Phase 3 (aktuell):** Kern-Features (Projektverwaltung, Kategorien, Generierung) stabil ✓
- **Phase 4–5 (geplant):** Basis-UX-Verbesserungen (Responsive Design, Mobile-Support) sollten zuerst implementiert sein
- **UX-Studien erforderlich:** Bevor Umsetzung startet, sollten 3–5 Erstnutzer die Tour testen und Feedback geben
- **Abhängigkeiten zu anderen geparken Themen:**
  - Optional kombinierbar mit V-Dark Mode (Theme-Voreinstellung vor Tour)
  - Optional kombinierbar mit In-App Hilfe (V-InAppHilfe) für tiefere Erklärungen nach Tour
  
### Technische Hinweise für spätere Implementierung

- **Bibliothek-Empfehlung:** z. B. Shepherd.js (Browser-Tour) oder Driver.js für Focus-Highlights
- **State Management:** Tour-Status in LocalStorage speichern: `great_onboarding_completed: true/false`
- **Abbrechen/Überspringen:** Nutzer können Tour jederzeit abbrechen; nur beim Erstbesuch automatisch starten
- **Mehrsprachigkeit:** Tour muss mit i18n-System kompatibel sein (Deutsch, Englisch)
- **Tracking (optional):** Welche Schritte wurden abgeschlossen? Wo brechen Nutzer ab?

---

*Weitere geparkte Themen werden hier ergänzt.*
## 🎨 Oberflaeche: modernes Design und lesbare Themes (aufgenommen 2026-11-27)

**Status:** Umgesetzt (Graphit-Design nach Designbeispiel des Projektinhabers, linke Seitenleiste, Hell/Dunkel/System plus farbige Themes, automatischer Kontrast- und Farbklassentest). Offen: Bildschirmfotos im Handbuch erneuern.

### Anforderungen

- Alle Themes muessen trotz Farbwahl in **allen Menues und Untermenues** ein gut sichtbares und lesbares Schriftbild haben (Kontrast mindestens WCAG 2.1 AA: 4,5:1 fuer Text, 3:1 fuer grosse Schrift und Bedienelemente).
- Gestaltung: modernes, Apple-aehnliches Design (ruhige Flaechen, klare Typografie, grosszuegige Abstaende, dezente Rundungen und Schatten, zurueckhaltende Akzentfarbe).
- Gilt fuer **alle** Oberflaechenansichten (Start, Projekte, Projektreiter, Generierungen, Einstellungen, Benutzerverwaltung, Hilfe, Dialoge).

### Technische Hinweise

- Farben ausschliesslich ueber die Theme-Tokens (`theme-*`), keine festen Farbklassen in Komponenten.
- Kontrast je Theme automatisiert pruefen (Token-Paare Text/Hintergrund), damit neue Themes die Regel nicht brechen.
- Vorher Bestandsaufnahme: Bildschirmfotos aller Ansichten je Theme.

---

## 📋 Neue Punkte aus dem Test (aufgenommen 2026-11-29)

**Status:** Punkte 2 bis 8, 10 und 11 umgesetzt (2026-11-29), die uebrigen offen.

### Funktionen

1. **Risikowert fuer ganze Kategorien:** Nicht nur einzelne Werte, sondern ganze Kategorien sollen mit einem Risikowert belegt werden koennen.
   - **Entscheidung (2026-11-29):** Jede Kategorie erhaelt ein Gewicht (Standard 1). Ihr Anteil am Gesamtgewicht wird nach den Wertgewichten auf ihre Werte verteilt: Anteil eines Werts = (Kategoriegewicht / Summe aller Kategoriegewichte) x (Wertgewicht / Summe der Wertgewichte der Kategorie). Beispiel: Kategorie "Gewicht" 3, "Zone" 1; Werte "leicht" 1 und "schwer" 3 -> "schwer" = 3/4 x 3/4 = 9/16.
   - **Wirkung nur in der risikobasierten Generierung, als Fokus-Testfaelle:** Jeder Testfall prueft gezielt einen Wert, die uebrigen Kategorien stehen auf ihrem Default. Ein Wert ist in so vielen Testfaellen der gepruefte Wert, wie es seinem Anteil am Gesamtrisiko entspricht; jeder Wert mindestens einmal.
   - **Anzahl der Testfaelle frei waehlbar** bei der Strategie Risikobasiert; vorgeschlagen wird die kleinste Anzahl, bei der jeder Wert mindestens einmal vorkommt.
2. ✅ **Default-Wert markieren:** Der Default-Wert einer Kategorie laesst sich nicht mehr markieren (weder per rechter Maustaste noch per Tastenkuerzel). Er ist fuer die Methode "Lineare Expansion" wichtig.
3. ✅ **Werte per Drag & Drop verschieben:** Die Werte einer Kategorie lassen sich nicht per Drag & Drop umsortieren.

### Fehler

4. ✅ **Projekt loeschen fehlerhaft:** Das Loeschen von Projekten funktioniert nicht zuverlaessig (beobachtet bei einem Projekt mit Entscheidungstabelle).

### Pruefungen

5. ✅ **Generierung vollstaendig?** Fuer jede Kombinationsmethode pruefen, ob alle Testfaelle nach der jeweiligen Methode erzeugt werden und ob alle Regeln und alle Constraints beruecksichtigt werden.
6. ✅ **Constraints der Entscheidungstabelle:** Pruefen, ob sie wirklich wirken. Dazu ein eigenes Beispielprojekt erstellen.

### Entscheidungstabelle: Verstaendlichkeit

7. ✅ **Kasten unter der Tabelle:** Unter der Entscheidungstabelle stehen Ursachen und Wirkungen noch einmal (Ursache-Wirkungs-Graph, REQ-5018). Sinn klaeren und erklaeren. Wenn er die Constraints grafisch darstellt, braucht es dafuer ein Beispiel.
8. ✅ **Constraint-Typen erklaeren:** Beim Auswaehlen eines Constraint-Typs unten im Fenster einen kurzen Erklaertext mit textuellem Beispiel anzeigen, ein- und ausblendbar ueber ein Haekchen.

### Projekte

9. **Projektinformationen speichern:** Projekte sollen Informationen speichern koennen, z. B. Texte, Dokumentation und das zugehoerige Requirement (etwa ein Jira-Ticket).
   - **Entscheidung (2026-11-29), angelehnt an ISTQB-Testplan und ISO/IEC/IEEE 29119-3:**
     - Allgemein: Beschreibung (Markdown), Testobjekt mit Version, Testziele, Testumfang (im/ausserhalb), Annahmen und Einschraenkungen
     - Anforderungen (Testbasis): Liste mit ID, Titel und Link (z. B. Jira-Ticket)
     - Testumgebung (Hardware, Software, Netz, Testdaten) und Beteiligte mit Name, Rolle und Kontakt
     - Eingangs- und Endekriterien, Projektrisiken, Dateianhaenge (z. B. Spezifikation als PDF)
   - **Weitergabe:** Alle Angaben gehen in Modelldatei und Datensicherung mit; Dateianhaenge nur in die Datensicherung (die Modelldatei listet sie nur auf), Limit je Datei.

### Testfaelle

10. ✅ **Testfaelle umbenennen:** Namen wie TC_1, TC_2 sind nicht aussagekraeftig. Testfaelle sollen per Doppelklick auf das Namensfeld umbenannt werden koennen, sowohl in der Testfalltabelle als auch im Klassifikationsbaum.
11. ✅ **Gruppenumbenennung:** Alle Testfaelle einer Generierung auf einmal benennen, mit fortlaufender Nummer, z. B. "Portotestfall 1", "Portotestfall 2" usw.

---
