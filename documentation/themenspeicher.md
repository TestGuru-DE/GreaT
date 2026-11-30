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

**Status:** Alle Punkte 1 bis 11 umgesetzt (2026-11-30).

### Funktionen

1. ✅ **Risikowert fuer ganze Kategorien:** Nicht nur einzelne Werte, sondern ganze Kategorien sollen mit einem Risikowert belegt werden koennen.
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

9. ✅ **Projektinformationen speichern:** Projekte sollen Informationen speichern koennen, z. B. Texte, Dokumentation und das zugehoerige Requirement (etwa ein Jira-Ticket).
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

## 📋 Neue Punkte (aufgenommen 2026-11-30)

**Status:** 12, 14, 17, 18, 19 und 21 umgesetzt (Block 17, 2026-11-30); die uebrigen offen.

### Sicherheit der Bedienung

12. ✅ **Rueckfrage vor dem Loeschen eines Projekts:** Vor jedem Loeschen eine Abfrage "Wirklich loeschen?", damit ein Projekt nicht versehentlich statt geoeffnet geloescht wird.
    - **Ist-Stand:** Ein Projekt ohne Generierungen wird ohne Rueckfrage sofort geloescht; nur bei vorhandenen Generierungen erscheint ein Dialog.

### Beispiele

13. **Projektinformationen im Porto-Beispiel:** Das Beispiel "Portoberechnung" mit sinnvollen, passenden Projektinformationen fuellen. Als Anforderungslink kein echtes Jira, sondern ein Link auf etwas anderes.
14. ✅ **Alle Beispielprojekte nach "Datenbank zuruecksetzen":** Nach dem Zuruecksetzen sollen alle Beispielprojekte wieder erscheinen.
    - **Ist-Stand:** Im Quellcode-Betrieb legt das Zuruecksetzen alle 5 Beispiele neu an (geprueft 2026-11-30). Der Windows-Build (`GREAT.spec`) liefert den Ordner `examples/` aber nicht mit; dort fehlen die Beispiele. Zusaetzlich verschluckt das Anlegen Fehler einzelner Beispiele nur im Log.

### Einstieg

15. **Gefuehrte Tour fuer Einsteiger:** Beim ersten Start und nach "Datenbank zuruecksetzen" startet eine Tour; in den Einstellungen jederzeit wieder aktivierbar. Mit Lernpunkten und Fortschrittsanzeige (z. B. "5 von 20 Lernpunkten erreicht").

### Pruefungen

16. **Umfassende Security-Pruefung:** Systematische Suche nach Sicherheitsluecken (Endpunkte und Rechte, Authentifizierung, Datei-Eingaenge, Ausgaben, Abhaengigkeiten, Updater).
    - **Erste Kartierung (2026-11-30, Hypothesen, noch nicht bestaetigt):** Projektmitgliedschaften werden angelegt, aber von keinem Projekt-Endpunkt durchgesetzt (jeder Nutzer liest alle Projekte, jeder Editor aendert alle); Leser koennen die Komplett-Sicherung herunterladen; Start auf 0.0.0.0 mit bekanntem Erst-Passwort (Uebernahme im LAN moeglich, wer zuerst kommt); kein CSRF-Token (SameSite schuetzt nicht gegen andere Dienste auf localhost); keine Security-Header/CSP; Login-Rate-Limit nur je IP und Benutzer; Modell-Import liest den ganzen Body vor der Groessenpruefung; Restore ohne Gesamtgrenze; Abhaengigkeiten nur mit Untergrenzen; Coverage-CSV ohne Formelschutz; Dateiname im Modell-Export unmaskiert.
    - **Pruefmodule:** automatische Basis (pip-audit, npm audit, bandit, semgrep, gitleaks); Zugriffsmatrix Rolle x Endpunkt als Testsuite (OWASP ASVS V8); Authentifizierung und Sitzung (V6/V7); Frontend, CSRF, Header mit ZAP gegen lokalen Testserver (V3/V4); Eingaben und Dateien mit Fuzzing (V5); Updater und Lieferkette (V10/V15); Konfiguration und Auslieferung (V13/V14).

### Fehler und Inkonsistenzen aus der Code-Analyse (2026-11-30, noch nicht entschieden)

17. ✅ **Strg+Z/Strg+Y beim Tippen** macht die letzte Modellaenderung auf dem Server rueckgaengig statt den getippten Text (Undo-Leiste prueft das Eingabefeld nicht).
18. ✅ **"Regeln generieren" in der Entscheidungstabelle** verwirft eingetragene Wirkungen ohne Rueckfrage.
19. ✅ **"Luecken schliessen"** ist fest auf Pairwise (Staerke 2) eingestellt, unabhaengig von der Strategie der Generierung.
20. **Handbuch-Abweichungen:** 9.1 nennt andere System-Datenklassen als vorhanden; 7.1 (Sortierung nach Risiko) widerspricht 6.12; 4.4 nennt automatisches Collapsing (ist ein Knopf); Kapitel 8 beschreibt die Exporte Gherkin, pytest, Robot, Markdown, Xray, TestRail und Azure nicht; Pfeiltasten in Tabellen sind versprochen, in der Entscheidungstabelle aber nicht vorhanden.
21. ✅ **Gruppenumbenennung ohne Rueckfrage** und ohne Rueckgaengig.

### Feature-Ideen (uebernommen 2026-11-30)

Alle 10 Vorschlaege aus Webrecherche und Code-Analyse sind als Ideen uebernommen; Umsetzung nach Absprache.

- **F1 Mixed-/Variable-Strength:** ausgewaehlte Kategorien 3-wise, der Rest pairwise (wie ACTS, PICT-Teilmodelle).
- **F2 Ungueltige Aequivalenzklassen:** hoechstens ein Fehlerwert je Testfall, damit sich Fehler nicht gegenseitig verdecken (wie PICT `~`, Tosca).
- **F3 Abdeckungskurve:** Paarabdeckung nach den ersten N Testfaellen, z. B. 80-%-Marke (wie Hexawise); hilft bei knapper Testzeit.
- **F4 Rueckverfolgbarkeit Anforderung -> Testfall:** Anforderungen aus den Projektinformationen mit Werten bzw. Testfaellen verknuepfen, Bericht nicht abgedeckter Anforderungen, Verknuepfung im Xray-Export.
- **F5 Zustandsuebergangstest** (ISTQB CTAL-TA): Zustandsdiagramm bzw. -tabelle, Generierung fuer 0-Switch- und 1-Switch-Abdeckung sowie ungueltige Uebergaenge.
  - **Import und Kompatibilitaet mit anderen Werkzeugen beruecksichtigen (Wunsch 2026-11-30):** Zustandsmodelle aus CATIA Magic System of Systems Architect, IBM Rhapsody, Sparx Systems Enterprise Architect und MATLAB (Stateflow) uebernehmen. Vorab klaeren, welche Exportformate die Werkzeuge liefern (z. B. XMI fuer UML/SysML-Zustandsautomaten, Stateflow-Modelle aus Simulink) und welche Elemente fuer die Testableitung noetig sind (Zustaende, Uebergaenge, Ereignisse, Waechterbedingungen, Start- und Endzustaende).
- **F6 Testsequenzen und Anwendungsfall-Pfade:** mehrschrittige Ablaeufe aus Klassifikationen (wie im CTE), Use-Case-Testing nach ISTQB.
- **F7 Generierungen vergleichen:** Anzahl, Abdeckung, neue, weggefallene und geaenderte Testfaelle; fuer Regression nach Modellaenderungen.
- **F8 Testausfuehrung erfassen** (Status, Kommentar, Rueckimport). **Niedrige Prioritaet**; Ueberschneidung mit TestRail/Xray beachten, schlank halten.
- **F9 Aequivalenzklassen-Assistent:** **ueber einen Import von User Stories und anschliessende Ermittlung der Aequivalenzklassen mit KI-Unterstuetzung** (Vorschlaege fuer gueltige und ungueltige Klassen, Bereiche und Grenzwerte), Anbindung an die vorhandene Grenzwertanalyse; Vorschlaege werden vom Nutzer geprueft und uebernommen.
- **F10 Konkrete Testdaten je Klasse:** Generatoren wie Zufallswert im Bereich oder Beispielwert nach Muster (Trennung von Logik und Testdaten wie in Tosca).

**Weitere kleine Ideen aus der Code-Analyse:**
- **Filter und Suche** in Generierungsuebersicht und Testfalltabelle.
- **pytest-Export** mit erwarteten Ergebnissen statt `pytest.skip("TODO")`.
- **Tour (Punkt 15):** driver.js (MIT, klein, barrierearm); Intro.js und Shepherd.js stehen unter AGPL. 3 Kapitel (Modell, Generieren, Ergebnis) mit je 3-4 Schritten; Lernpunkte nur fuer tatsaechlich ausgefuehrte Aktionen, Fortschritt je Benutzer serverseitig.

---
