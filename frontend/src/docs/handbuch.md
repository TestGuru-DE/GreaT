# G.R.E.A.T. — Benutzerhandbuch

**Georgs Radikal Einfacher Automatisierter TestcaseDesigner**

*Version 2.5.0 | Stand Dezember 2026*

> **Hinweis zu den Abbildungen:** Einige Screenshots stammen aus einer früheren Version (z. B. Seitenleiste ohne Projektgruppen, Archiv, Analyse und Reviews). Beschriftung und Anordnung können in Ihrer Installation abweichen; maßgeblich ist der Text.

---

## Inhaltsverzeichnis

1. [Erste Schritte](#1-erste-schritte)
   - 1.1 Anmeldung
   - 1.2 Erststart & Standardpasswort
   - 1.3 Passwort wechseln
   - 1.4 Projektübersicht
   - 1.5 Beispielprojekte
   - 1.6 Einsteiger-Tour und Lernpfad
2. [Projekte verwalten](#2-projekte-verwalten)
   - 2.1 Projekt anlegen
   - 2.2 Projekt löschen
   - 2.3 Datenbank zurücksetzen
   - 2.4 Modell als Datei exportieren und importieren
   - 2.5 Projektinformationen
   - 2.6 Projekte archivieren
   - 2.7 Projektgruppen
   - 2.8 Rückgängig und Wiederholen
3. [Kategorien & Werte](#3-kategorien--werte)
   - 3.1 Kategorien anlegen
   - 3.2 Kategorien umbenennen & löschen
   - 3.3 Kategorie-Typen (Normal, Ursache, Wirkung, Ergebnis)
   - 3.4 Werte verwalten
   - 3.5 Fehlerwerte markieren
   - 3.6 Default-Wert (Lineare Expansion)
   - 3.7 Risiko-Gewichtung
   - 3.8 Drag & Drop Sortierung
   - 3.9 BVA (Grenzwertanalyse)
   - 3.10 Klassifikationsbaum
4. [Entscheidungstabelle](#4-entscheidungstabelle)
   - 4.1 Überblick & Einstieg
   - 4.2 Ursache- und Wirkungskategorien
   - 4.3 Entscheidungstabelle-Ansicht
   - 4.4 Automatische Regelgenerierung
   - 4.5 Constraints (E, O, I, R, M)
   - 4.6 Constraint-Dialog
   - 4.7 Collapsing (Regeln zusammenfassen)
   - 4.8 Don't Care (—)
   - 4.9 Extended Entry (multiple Werte pro Ursache)
   - 4.10 Wirkungen als Text
   - 4.11 Checksum-Validierung
   - 4.12 Widerspruchserkennung
   - 4.13 Vollständigkeitsprüfung (Lücken)
   - 4.14 Ursache-Wirkungs-Graph
   - 4.15 Testfälle und Export aus der Entscheidungstabelle
5. [Regeln (klassisch)](#5-regeln-klassisch)
   - 5.1 Regeltypen überblick
   - 5.2 Verbotene Kombinationen (Forbidden)
   - 5.3 Abhängigkeiten (Dependency)
   - 5.4 Kombinieren (Combine)
   - 5.5 Regelvisualisierung
   - 5.6 Regelwidersprüche erkennen
   - 5.7 Logische Constraints (mehrere Bedingungen)
   - 5.8 Orakel-Regeln (erwartete Ergebnisse)
6. [Testfall-Generierung](#6-testfall-generierung)
   - 6.1 Generierungsstrategien überblick
   - 6.2 All Combinations
   - 6.3 Pairwise
   - 6.4 Each Choice
   - 6.5 Lineare Expansion
   - 6.6 T-Wise
   - 6.7 MC/DC
   - 6.8 Risk-Based
   - 6.9 Regeln bei Generierung anwenden
   - 6.10 Pflicht-Testfälle (Seeds) und Lückenschluss
   - 6.11 Abdeckungsanzeige
   - 6.12 Testfälle benennen
   - 6.13 Testfalltabelle filtern
   - 6.14 Generierungen wiederholen
   - 6.15 Modell seit der Generierung geändert
   - 6.16 Stabil neu generieren (Delta)
   - 6.17 Geänderte Werte in Testfälle übernehmen
7. [Risikoabdeckung](#7-risikoabdeckung)
   - 7.1 Risikoabdeckung pro Testfall
   - 7.2 Risikoabdeckungs-Prozentsatz
   - 7.3 Risiko-Zusammenfassung
8. [Export](#8-export)
   - 8.1 CSV-Export
   - 8.2 JSON-Export
   - 8.3 Excel-Export
   - 8.4 Fehlerwert-Kennzeichnung im Export
   - 8.5 Sprache und lange Werte im Export
   - 8.6 Weitere Exportformate
9. [Datenklassen](#9-datenklassen)
   - 9.1 System-Datenklassen
   - 9.2 Eigene Datenklassen
   - 9.3 Datenklassen in Projekten verwenden
10. [Einstellungen](#10-einstellungen)
   - 10.1 Erscheinungsbild (Themes)
   - 10.2 Maximale Anzahl Testfälle
   - 10.3 Datensicherung
   - 10.4 Updates
   - 10.5 KI-Anbindung (siehe Kapitel 11)
11. [KI-Anforderungs-Analyse](#11-ki-anforderungs-analyse)
   - 11.1 Überblick und Ablauf
   - 11.2 KI-Anbindung einrichten (Admin)
   - 11.3 Agenten-Kette und Prompts
   - 11.4 Anforderungen sammeln
   - 11.5 Kategorien und Werte analysieren
   - 11.6 Regeln und Entscheidungstabelle ableiten
   - 11.7 Ins Projekt übernehmen
   - 11.8 Herkunft und Rückverfolgbarkeit
   - 11.9 Datenschutz, Kosten und Grenzen
   - 11.10 Tipps für gute Ergebnisse
12. [Reviews (statischer Test)](#12-reviews-statischer-test)
   - 12.1 Überblick
   - 12.2 Reviews anlegen und Anforderungen importieren
   - 12.3 KI-Review
   - 12.4 Schnellprüfung ohne KI
   - 12.5 Bad-Word-Liste
   - 12.6 Checkliste typischer Schwachstellen
   - 12.7 Story-Splitting
13. [Benutzer & Rollen](#13-benutzer--rollen)
   - 13.1 Rollen: Admin, Editor, Viewer
   - 13.2 Projekt-Freigabe
   - 13.3 Benutzer verwalten
   - 13.4 Wer hat zuletzt geändert?
14. [Tastaturnavigation & Shortcuts](#14-tastaturnavigation--shortcuts)
15. [Glossar](#15-glossar)
16. [Häufige Fragen (FAQ)](#16-häufige-fragen-faq)
17. [API-Einbindung](#17-api-einbindung-für-entwickler)

---

## 1. Erste Schritte

### 1.1 Anmeldung

![Login-Seite](./screenshots/01-login.png)

G.R.E.A.T. startet mit einer Login-Seite. Geben Sie Ihren Benutzernamen und Ihr Passwort ein.

| Feld | Beschreibung |
|------|-------------|
| **Benutzername** | Ihr vom Admin zugewiesener Benutzername |
| **Passwort** | Ihr persönliches Passwort |

Bei falscher Eingabe erscheint eine Fehlermeldung. Nach drei fehlgeschlagenen Versuchen wird das Konto kurz gesperrt.

### 1.2 Erststart & Standardpasswort

Beim allerersten Start des Systems zeigt die Login-Seite das **Standardpasswort** des Admin-Accounts an. Dies ist ein bewusster Kompromiss aus Einfachheit und Sicherheit:

- Der Standard-Admin-Benutzer heißt `admin`
- Das Standardpasswort wird einmalig bei der Login-Seite angezeigt
- Nach der ersten Anmeldung sind Sie **verpflichtet**, das Passwort zu ändern (siehe 1.3)
- Das Standardpasswort funktioniert **nur am eigenen Rechner** (localhost). Von anderen Rechnern aus wird die Anmeldung damit abgewiesen, und die Login-Seite zeigt dort keinen Hinweis darauf.

**Netzwerk:** G.R.E.A.T. ist standardmäßig nur am eigenen Rechner erreichbar (`127.0.0.1`). Für den Zugriff aus dem Netz setzen Sie `GREAT_HOST=0.0.0.0` als Umgebungsvariable oder als Zeile in der Datei `.env` und starten neu. Ändern Sie vorher das Admin-Passwort. Aufrufen lässt sich G.R.E.A.T. dann über den Rechnernamen und die eigenen IP-Adressen; für weitere Namen (z. B. einen DNS-Alias oder einen Reverse-Proxy) tragen Sie diese in `GREAT_ALLOWED_HOSTS` ein. Hinter einem Reverse-Proxy setzen Sie außerdem `GREAT_TRUST_PROXY_HEADERS=true` und `GREAT_TRUSTED_PROXIES` (Adressen der Proxies).

> **Hinweis:** Kopieren Sie das Standardpasswort sofort in einen Passwort-Manager. Nach dem Verlassen der Login-Seite ist es nicht mehr einsehbar.

### 1.3 Passwort wechseln

![Passwortwechsel](./screenshots/02-passwortwechsel.png)

Nach der Erstanmeldung werden Sie automatisch zur Passwortwechsel-Seite weitergeleitet. Auch später können Sie Ihr Passwort über die Seitenleiste unter **"Passwort ändern"** wechseln.

**Anforderungen an das neue Passwort:**

| Kriterium | Minimum |
|-----------|---------|
| Länge | 12 Zeichen |
| Großbuchstaben | mindestens 1 |
| Kleinbuchstaben | mindestens 1 |
| Ziffern | mindestens 1 |
| Sonderzeichen | mindestens 1 |

> **Warnung:** Das alte Standardpasswort kann nicht wieder als neues Passwort verwendet werden (`password_is_default`).

### 1.4 Projektübersicht

Nach der Anmeldung sehen Sie links die **Seitenleiste** (Übersicht, Projekte, Generierungen, Datenklassen, Einstellungen, Hilfe). Unter **Projekte** finden Sie alle Projekte, auf die Sie Zugriff haben. Die Suche oben in der Seitenleiste (Strg+K) filtert die Projektliste nach Namen. Mit dem Knopf neben dem Logo klappen Sie die Seitenleiste ein oder aus. In einem schmalen Fenster oder bei starker Vergrößerung (z. B. 200 % Zoom) klappt sie automatisch ein; wird das Fenster wieder breiter, gilt wieder Ihre gespeicherte Wahl.

![Projektübersicht](./screenshots/03-projektuebersicht.png)

| Aktion | Beschreibung |
|--------|-------------|
| **Neues Projekt** | Legt ein neues, leeres Projekt an |
| **Projekt löschen** | Entfernt ein Projekt unwiderruflich (mit Bestätigung) |
| **Bulk-Delete** | Löscht mehrere Projekte auf einmal |
| **Datenbank zurücksetzen** | Stellt die Startkonfiguration wieder her (alle Daten gehen verloren) |

### 1.5 Beispielprojekte

Beim ersten Start und nach dem Zurücksetzen der Datenbank legt G.R.E.A.T. fünf Beispielprojekte an. Sie zeigen die wichtigsten Techniken an einem durchgehenden Thema (Versand eines Onlineshops):

| Beispielprojekt | Zeigt |
|-----------------|-------|
| **Portoberechnung (Beispiel)** | Kategorien, Werte, Risiko-Gewichtung und eine Ergebnis-Kategorie (`Portopreis`), deren Wert Sie je Testfall als erwartetes Ergebnis eintragen |
| **Lieferbedingungen – Regeln (Beispiel)** | Fünf klassische Regeln aller drei Typen: Abhängig, Verboten, Kombinieren (Kapitel 5) |
| **Versandkosten – Constraints (Beispiel)** | Fünf logische Constraints mit und/oder/nicht, "ist einer von" und Wenn-Dann (Kapitel 5.7) |
| **Retourenabwicklung – Entscheidungstabelle (Beispiel)** | Drei Ursachen und drei Wirkungen; "Generieren" im Reiter Entscheidungstabelle ergibt 2³ = 8 Regeln (Kapitel 4) |
| **Versandoptionen – Entscheidungstabelle mit Constraints (Beispiel)** | Alle Constraint-Typen E, O, I, R und M; von 2⁷ = 128 Kombinationen bleiben 21 gültige Regeln, die Wirkungen sind ausgefüllt (Kapitel 4.5) |

Die Beispiele sind für alle Benutzer freigegeben. Editoren können ihren Inhalt bearbeiten; umbenennen, archivieren, Freigaben ändern und endgültig löschen darf nur ein Admin. Löscht ein Editor ein Beispiel, verschwindet es nur aus seiner eigenen Projektliste. Von einem Admin gelöschte Beispiele kommen erst nach einem Zurücksetzen der Datenbank wieder. In der Freigabeliste eines Beispiels sehen Nicht-Admins nur sich selbst. Die Beispiele liegen zusätzlich als Modelldateien im Ordner `examples/` (Kapitel 2.4).

Für die **KI-Anforderungs-Analyse** (Kapitel 11) legt G.R.E.A.T. ausserdem drei **Beispiel-Analysen** an. Sie enthalten nur die Anforderungen, typische Formen, in denen Anforderungen vorliegen; die KI-Analyse starten Sie selbst (ein Admin muss vorher einen KI-Anbieter freigeben):

| Beispiel-Analyse | Form der Anforderung |
|------------------|----------------------|
| **Rabattcode einlösen (Beispiel)** | User Story mit acht Akzeptanzkriterien (Wertebereiche, Grenzwerte, Verbote) |
| **Anmeldung mit Kontosperre (Beispiel)** | Feature-Datei im Given/When/Then-Format: Szenarien und ein Szenariogrundriss mit Beispieltabelle; jedes Szenario ist eine eigene Anforderung |
| **Eintrittspreise Freizeitbad (Beispiel)** | Fachliche Beschreibung als Prosatext mit einer ATDD-Tabelle (17 Akzeptanztests mit erwartetem Preis) |

Auch die Beispiel-Analysen kommen nach dem Löschen erst mit dem Zurücksetzen der Datenbank wieder; sie liegen als Dateien im Ordner `examples/analysen/`.

### 1.6 Einsteiger-Tour und Lernpfad

Beim ersten Anmelden (und nach **"Datenbank zurücksetzen"**) begrüßt G.R.E.A.T. Sie mit einem kurzen Dialog:

![Willkommen](./screenshots/01-06-willkommen.png)

- **Rundgang starten:** zeigt in sechs Schritten die wichtigsten Bereiche der Seitenleiste (Projekte, Generierungen, Anforderungs-Analyse, Reviews, Lernpfad, Hilfe) und öffnet danach den Lernpfad.
- **Später:** schließt den Dialog für diese Sitzung; beim nächsten Anmelden erscheint er wieder.
- **Nicht mehr anzeigen:** blendet den Dialog dauerhaft aus. Der Lernpfad bleibt über die Seitenleiste erreichbar.

Der **Lernpfad** (Seitenleiste, mit Punktestand wie "3/38") führt in sechs Kapiteln durch die Testfallerstellung: Testmodell aufbauen, Testfälle erzeugen, Ergebnisse nutzen, Fortgeschrittenes (u. a. Projektgruppen und stabil neu generieren, 6.16), **KI-Anforderungs-Analyse** (Anforderungen sammeln, KI-Vorschläge prüfen, ins Projekt übernehmen; Kapitel 11) und **Reviews und Story-Splitting** (Schnellprüfung ohne KI, Review anlegen und befüllen, KI-Review prüfen, Bericht herunterladen, User Story zerlegen, Teil-Stories exportieren oder übernehmen; Kapitel 12). Für die KI-Lektionen muss ein Admin vorher einen KI-Anbieter einrichten und freigeben.

![Lernpfad](./screenshots/01-06-lernpfad.png)

- **Lernpunkte** gibt es nur, wenn Sie die Aufgabe tatsächlich ausführen, z. B. eine Regel anlegen oder Testfälle generieren. Eine Meldung zeigt die erreichten Punkte ("+2 Lernpunkte ... 7 von 38").
- **"Zeig mir wo"** wechselt zur passenden Ansicht und hebt die Stelle hervor. Üben können Sie im Beispielprojekt "Portoberechnung".
- Viewer (nur lesend) sehen nur Aufgaben, die ohne Schreibrechte möglich sind.
- Der Fortschritt wird je Benutzer gespeichert. In den **Einstellungen** unter "Einsteiger-Tour" öffnen Sie den Lernpfad oder starten die Tour neu (der Fortschritt wird dabei zurückgesetzt).

---

## 2. Projekte verwalten

### 2.1 Projekt anlegen

Geben Sie unter **Projekte** einen Namen in das Feld "Neues Projekt" ein und klicken Sie auf **"Anlegen"**. Das Projekt ist zunächst leer. Gibt es Projektgruppen, wählen Sie daneben auf Wunsch gleich die Gruppe des neuen Projekts (2.7).

### 2.2 Projekt löschen

In der Projektliste löscht **"Löschen"** ein einzelnes Projekt; mit den Kontrollkästchen und dem Knopf **"Löschen"** in der Auswahlleiste mehrere auf einmal. Vor dem Löschen erscheint immer eine Rückfrage ("Wirklich löschen?", bei vorhandenen Generierungen mit deren Anzahl). Der Fokus liegt auf "Abbrechen"; Esc bricht ebenfalls ab.

> **Achtung:** Alle Kategorien, Werte, Regeln und generierten Testfälle des Projekts gehen unwiderruflich verloren. Wer das Projekt später vielleicht noch braucht, wählt in der Rückfrage **"Archivieren statt löschen"** oder **"Als Archivdatei speichern und löschen"** (2.6).

### 2.3 Datenbank zurücksetzen

In den **Einstellungen** finden Sie den Button **"Datenbank zurücksetzen"**. Er löscht alle Projekte, Generierungen und eigenen Datenklassen und legt die Beispielprojekte (1.5) neu an. Benutzerkonten bleiben erhalten.

> **Warnung:** Diese Aktion ist unwiderruflich. Sichern Sie wichtige Daten vorher (siehe 10.3).

### 2.4 Modell als Datei exportieren und importieren

Ein Testmodell (Kategorien, Werte, Regeln, Constraints, Seed-Sätze) lässt sich als lesbare Datei speichern, z. B. um es zu versionieren oder weiterzugeben:

- **Modell exportieren** (Kopf der Projektansicht): YAML (Standard) oder JSON. Generierungen, Benutzer und IDs sind nicht enthalten; Verweise erfolgen über Namen.
- **Modell importieren**: als neues Projekt oder zur Aktualisierung eines bestehenden Projekts. Vor einer Aktualisierung zeigt eine Vorschau, was hinzukommt, sich ändert oder entfällt. Bestehende Generierungen bleiben unverändert.

Die Datei wird beim Import geprüft: Pflichtfeld `schemaVersion` (Zahl), keine unbekannten Schlüssel, eindeutige Kategorienamen (ohne Groß-/Kleinschreibung). Constraints, deren Kategorien oder Werte fehlen, werden als "ungültig" importiert und gemeldet. Beispiele liegen im Ordner `examples/`.

### 2.5 Projektinformationen

![Projektinformationen](./screenshots/02-05-projektinformationen.png)

Über den Umschalter **"Testmodell | Projektinformationen"** unter dem Projekttitel erfassen Sie Angaben zum Projekt, angelehnt an den Testplan nach ISTQB und ISO/IEC/IEEE 29119-3:

- **Allgemein:** Beschreibung (Markdown mit Vorschau), Testobjekt und Version, Testziele, Testumfang (im und außerhalb), Annahmen und Einschränkungen.
- **Anforderungen (Testbasis):** Liste mit ID, Titel und Link, z. B. ein Jira-Ticket. Links müssen mit `http://` oder `https://` beginnen und öffnen sich in einem neuen Tab.
- **Testumgebung:** Hardware, Software, Netz und Testdaten.
- **Beteiligte:** Name, Rolle und Kontakt.
- **Eingangs- und Endekriterien** sowie **Projektrisiken** mit Stufe (niedrig, mittel, hoch) und Massnahme.
- **Dateianhänge**, z. B. eine Spezifikation als PDF: höchstens 10 MB je Datei (einstellbar über `GREAT_MAX_ATTACHMENT_MB`), bis zu 50 Anhänge je Projekt. Anhänge werden immer heruntergeladen, nie im Browser ausgeführt.

Gespeichert wird mit **"Speichern"**; **"Verwerfen"** stellt den gespeicherten Stand wieder her. Ungespeicherte Änderungen zeigt ein Punkt am Umschalter an, sie bleiben beim Wechsel zum Testmodell erhalten.

**Weitergabe:** Die Angaben gehen mit der Modelldatei (Schlüssel `projectInfo`) und der Datensicherung mit. Die Inhalte der Anhänge stehen nur in der Datensicherung (bei verschlüsselter Sicherung ebenfalls verschlüsselt); die Modelldatei listet die Anhänge nur mit Name, Typ und Größe auf. Eine Modelldatei ohne `projectInfo` lässt vorhandene Angaben beim Aktualisieren unverändert.

---

### 2.6 Projekte archivieren

![Rückfrage mit Archivieren](./screenshots/02-06-loeschdialog-archiv.png)

Statt ein Projekt zu löschen, können Sie es archivieren. Die Rückfrage beim Löschen (2.2) bietet dafür zwei Wege an:

- **"Archivieren statt löschen"**: Das Projekt bleibt mit allen Daten erhalten, verschwindet aber aus der Projektliste und ist schreibgeschützt. Änderungen und neue Generierungen sind erst nach dem Wiederherstellen möglich. Mehrere markierte Projekte archivieren Sie über **"Archivieren"** in der Auswahlleiste.
- **"Als Archivdatei speichern und löschen"** (nur für ein Projekt): G.R.E.A.T. lädt eine Archivdatei `<Projektname>.great-archiv.zip` herunter und löscht das Projekt erst danach. Kann die Datei nicht erzeugt werden, bleibt das Projekt erhalten. Prüfen Sie, ob die Datei in Ihrem Download-Ordner angekommen ist.

Archivierte Projekte stehen unter der Projektliste im aufklappbaren Bereich **"Archiv"** mit dem Archivierungsdatum. Dort können Sie ein Projekt **wiederherstellen**, als **Archivdatei** herunterladen oder **endgültig löschen** (mit Rückfrage).

![Bereich Archiv](./screenshots/02-06-archiv.png)

**Was steht in der Archivdatei?** Alles, was zum Projekt gehört: Kategorien und Werte, Regeln, logische Constraints, Entscheidungstabelle mit ihren Constraints, Seed-Sätze, alle Generierungen mit ihren Testfällen und Einstellungen, Projektinformationen und Dateianhänge mit Inhalt. Nicht enthalten sind Benutzer, Freigaben und die projektübergreifenden Datenklassen.

**Archivdatei importieren:** Der Knopf **"Archivdatei importieren"** neben "Projekt anlegen" legt das Projekt aus der Datei vollständig wieder an, als aktives Projekt. Gibt es den Namen schon, heißt das neue Projekt "Name (wiederhergestellt)". Wer importiert, erhält die Bearbeiter-Freigabe. Eine Komplettsicherung (10.3) ist keine Archivdatei und wird hier abgelehnt.

**Rechte:** Archivieren, Wiederherstellen und die Archivdatei sind wie das Löschen Nutzern mit Schreibrecht und Bearbeiter-Freigabe für das Projekt vorbehalten.

> **Tipp:** Für lesbare, versionierbare Modelle ohne Generierungen eignet sich weiterhin der Modell-Export (2.4); für eine vollständige Sicherung eines einzelnen Projekts die Archivdatei.

### 2.7 Projektgruppen

Eine **Projektgruppe** fasst zusammengehörige Projekte zusammen, z. B. alle Projekte, die aus einer User Story entstehen: das Projekt für die fachlichen Kombinationen, je ein Grenzwert-Projekt pro Wertebereich und das Projekt mit der Entscheidungstabelle (11.7).

- **Gruppe anlegen:** **"Neue Projektgruppe"** neben "Anlegen" öffnet ein Feld für den Namen; **"Gruppe anlegen"** legt die leere Gruppe an. Darunter öffnet sich gleich das Feld für ihr erstes Projekt.
- **Projekt in einer Gruppe anlegen:** **"+ Projekt"** in der Zeile der Gruppe legt ein neues Projekt direkt in dieser Gruppe an. Alternativ beim Anlegen oben die Gruppe auswählen (2.1). Eine leere Gruppe zeigt einen Hinweis, wie sie gefüllt wird.
- **Zuordnen:** Vorhandene Projekte in der Liste ankreuzen, in der Auswahlleiste unter **"In Gruppe verschieben"** eine Gruppe oder **"Neue Gruppe …"** wählen und **"Zuordnen"**. **"Aus der Gruppe nehmen"** löst die Zuordnung.
- **Eine Ebene:** Eine Gruppe enthält Projekte, aber keine weiteren Gruppen – wie die Gruppen, die die KI-Anforderungs-Analyse anlegt.
- **Ansicht:** Die Projektliste zeigt zuerst die Gruppen (alphabetisch) mit ihren Projekten, darunter **"Ohne Gruppe"**. Der Pfeil klappt eine Gruppe zu. Die Suche findet Projekte auch über den Gruppennamen.
- **Umbenennen** und **Auflösen** stehen in der Zeile der Gruppe. Beim Auflösen entfällt nur die Gruppe; ihre Projekte bleiben unverändert erhalten.

**Rechte:** Eine Gruppe hat keine eigenen Freigaben; jedes Projekt behält seine. Sie sehen eine Gruppe, wenn Sie mindestens eines ihrer Projekte sehen (Admins und der Ersteller immer), und darin nur Ihre Projekte. Zuordnen darf, wer Schreibrecht auf das Projekt hat; Umbenennen und Auflösen der Ersteller, ein Admin oder wer alle Projekte der Gruppe bearbeiten darf. Archivdatei und Datensicherung merken sich den Gruppennamen; beim Import wird die Gruppe bei Bedarf angelegt.

### 2.8 Rückgängig und Wiederholen

Änderungen am Testmodell lassen sich zurücknehmen. Jedes Projekt hat **eine gemeinsame Historie** für alle Reiter: **Strg+Z** (Mac: Cmd+Z) oder **↩ Rückgängig** rechts neben „Testmodell / Projektinformationen“ nimmt die letzte Änderung im Projekt zurück, egal in welchem Reiter sie war. **Strg+Y** (oder Strg+Umschalt+Z) bzw. **↪ Wiederholen** führt sie erneut aus. Der Tooltip der Knöpfe nennt, was zurückgenommen wird, z. B. „Rückgängig: Regel gelöscht“.

| Bereich | Rückgängig möglich für |
|---------|----------------------------|
| Kategorien | Anlegen, Löschen (samt Werten und den dabei gelöschten Regeln), Umbenennen, Sortieren, Typ, Kategoriegewicht |
| Werte | Anlegen, Löschen (samt den dabei gelöschten Regeln), Umbenennen, Sortieren, Risiko, Datentyp, Fehlerwert, Default-Wert, Werteliste einfügen, Massenbearbeitung (3.4), Grenzwertanalyse (3.9), Datenklasse übernehmen |
| Klassische Regeln | Anlegen, Bearbeiten, Löschen (5.1) |
| Logische Constraints | Anlegen, Bearbeiten, Löschen (5.7) |
| Orakel-Regeln | Anlegen, Bearbeiten, Löschen, Reihenfolge, Umwandeln einer klassischen Regel (5.8) |
| Seed-Sätze | Anlegen, CSV-Import, Ändern, Löschen (6.10), Speichern als Seed-Satz im Klassifikationsbaum |
| Entscheidungstabelle | Zellen ändern, Tabelle erzeugen, Zusammenfassen (4.3); kurz hintereinander geänderte Zellen bilden einen Schritt |
| Generierungen | Umbenennen, Löschen samt Testfällen und Ergebniswerten |

- Nach dem Löschen erscheint unten rechts ein Hinweis mit **Rückgängig**; ein Klick nimmt genau dieses Löschen zurück, solange danach nichts anderes geändert wurde. Hinweise mit „Rückgängig“ bleiben stehen, bis Sie sie über **✕** schließen; andere Hinweise verschwinden nach einigen Sekunden, solange Maus oder Tastaturfokus nicht darauf liegen.
- In einem Eingabefeld wirken Strg+Z und Strg+Y nur auf den getippten Text, nicht auf das Modell.
- Die Historie gilt für die Sitzung im geöffneten Projekt (bis zu 100 Schritte). Nach dem Neuladen der Seite oder beim Wechsel in ein anderes Projekt beginnt sie leer.
- Wird ein gelöschter Wert oder eine gelöschte Kategorie zurückgeholt, zeigen logische Constraints und Orakel-Regeln, die dadurch ungültig wurden, wieder darauf und sind wieder gültig. Orakel-Regeln, die mit ihrer Ergebniskategorie entfallen sind, kommen an ihrer alten Stelle zurück.
- Eine gelöschte Generierung kehrt mit Namen, Testfällen und Ergebniswerten zurück; die Rückgabe ist bis zu 12 Stunden nach dem Löschen möglich. Auf der Seite „Generierungen“ (außerhalb eines Projekts) geht das nur über den Hinweis direkt nach dem Löschen.
- Ein wiederhergestellter Seed-Satz ist nicht mehr mit den Generierungen verknüpft, die ihn verwendet haben.
- Hat sich der Stand inzwischen anders geändert (z. B. durch eine andere Person), meldet G.R.E.A.T., dass Rückgängig nicht möglich war, und leert die Historie.

## 3. Kategorien & Werte

Kategorien sind die Grundbausteine eines Testprojekts. Jede Kategorie entspricht einem Testparameter (z. B. "Betriebssystem", "Browser", "Datenbank").

### 3.1 Kategorien anlegen

![Kategorie anlegen](./screenshots/03-01-kategorie-anlegen.png)

1. Öffnen Sie ein Projekt
2. Im linken Bereich (Kategoriebaum) erscheint ein Eingabefeld **"Neue Kategorie"**
3. Geben Sie den Namen ein und drücken Sie Enter
4. Die Kategorie erscheint im Baum

**Kategorie-Typen bei der Anlage:**

| Typ | Bedeutung | Symbol |
|-----|-----------|--------|
| **Normal** | Standard-Kategorie | — |
| **Ursache** | Ursache in Ursache-Wirkung-Diagrammen | U |
| **Wirkung** | Wirkung in Ursache-Wirkung-Diagrammen | W |
| **Ergebnis** | Nicht an Generierung beteiligt; erwartetes Ergebnis, von Hand oder per Orakel-Regel (5.8) | E |

### 3.2 Kategorien umbenennen & löschen

| Aktion | Wie |
|--------|-----|
| **Umbenennen** | Rechtsklick → "Umbenennen" oder **F2** auf ausgewählter Kategorie |
| **Löschen** | Rechtsklick → "Löschen" (mit Bestätigung) |
| **Typ ändern** | Rechtsklick → "Typ: Normal/Ursache/Wirkung" |

### 3.3 Kategorie-Typen im Detail

**Ergebnis-Kategorien (`is_result=True`):**
- Werden **nicht** bei der automatischen Testfall-Generierung berücksichtigt
- Werden aus den **Orakel-Regeln** automatisch gefüllt (5.8) oder nach der Generierung von Hand in der Testfalltabelle eingetragen
- Erkennbar am **E**-Badge im Kategoriebaum

### 3.4 Werte verwalten

Jede Kategorie kann beliebig viele Werte enthalten. Werte stellen die möglichen Eingabewerte für einen Testparameter.

![Werte verwalten](./screenshots/03-04-werte-verwalten.png)

| Aktion | Wie |
|--------|-----|
| **Wert hinzufügen** | Klick auf "+" neben der Kategorie |
| **Wert umbenennen** | Rechtsklick → "Umbenennen" oder **F2**; kommt der Wert in Testfällen vor, fragt G.R.E.A.T., ob sie angepasst werden sollen (6.17) |
| **Wert löschen** | Rechtsklick → "Löschen" |
| **Werte sortieren** | Drag & Drop im Wertelistenbereich |
| **Werteliste einfügen** | Liste kopieren (eine Zeile je Wert, auch Spalte oder Zeile aus einer Tabelle) und ins Feld „Neuer Wert“ einfügen |
| **Mehrere Werte auswählen** | **Strg**-Klick (Mac: **Cmd**) auf einzelne Werte, **Umschalt**-Klick für einen Bereich, Rechtsklick auf die Kategorie → „Alle Werte auswählen“ |

**Werteliste einfügen:** Enthält die Zwischenablage mehrere Zeilen oder Tabellenzellen, legt G.R.E.A.T. jeden Eintrag als eigenen Wert an. Leere Zeilen werden ignoriert, Leerzeichen am Rand entfernt. Werte, die es in der Kategorie schon gibt, werden übersprungen; die Meldung nennt, wie viele. Ein einzelner Wert wird wie gewohnt ins Feld eingefügt.

**Massenbearbeitung:** Sobald mehrere Werte ausgewählt sind (auch aus verschiedenen Kategorien), erscheint über dem Baum eine Leiste:

| Aktion | Wirkung |
|--------|---------|
| **Risiko** | setzt die Risiko-Gewichtung (1–10, siehe 3.7) für alle ausgewählten Werte |
| **Als Fehlerwert** / **Als gültig** | markiert alle ausgewählten Werte als Fehlerwert bzw. wieder als gültig (3.5) |
| **Löschen** (oder Taste **Entf**) | löscht alle ausgewählten Werte nach Rückfrage; Regeln mit diesen Werten werden mitgelöscht, verweisende Constraints nach einer weiteren Rückfrage als ungültig markiert |
| **Auswahl aufheben** | beendet die Mehrfachauswahl (ebenso ein normaler Klick auf einen Wert) |

Jede Sammelaktion und das Einfügen einer Werteliste ist **ein** Schritt für Rückgängig/Wiederholen (Strg+Z / Strg+Y).

**Werte-Zähler:** Rechts neben jeder Kategorie zeigt ein Badge die Anzahl der Werte an. Ist die Kategorie noch nicht geöffnet, erscheint "…" — ein Klick lädt die Werte.

### 3.5 Fehlerwerte markieren

Fehlerwerte (auch "Ungültige Werte" genannt) sind Eingaben, die **nicht erlaubt** sind und die das System ablehnen soll. Sie sind wichtig für negative Tests.

![Fehlerwert markieren](./screenshots/03-05-fehlerwert.png)

**Markierung als Fehlerwert:**
1. Rechtsklick auf den Wert
2. **"Als Fehlerwert markieren"** anklicken
3. Der Wert wird mit einem **✕**-Symbol (rot) gekennzeichnet

**Verhalten bei Generierung:**
- Fehlerwerte werden in die Testfallgenerierung einbezogen; standardmäßig mit **höchstens einem Fehlerwert je Testfall** (6.9)
- Testfälle mit Fehlerwerten werden **ans Ende der Liste** sortiert
- Im Export erscheint eine Spalte "Fehlerwert" (JA/NEIN)

### 3.6 Default-Wert (Lineare Expansion)

Die Strategie **"Lineare Expansion"** benötigt pro Kategorie einen **Default-Wert**. Die Default-Werte aller Kategorien bilden zusammen den **Basistestfall (TF_1)**. In jedem weiteren Testfall weicht genau eine Kategorie davon ab; alle anderen Kategorien behalten ihren Default-Wert.

Wählen Sie als Default den **üblichen, gültigen Normalfall** (z. B. die häufigste Eingabe), nicht den riskantesten Wert: Der Basistestfall ist die Referenz, gegen die jede Abweichung geprüft wird. Ein **Fehlerwert** wird nie als Basis verwendet. Hat eine Kategorie keinen Default, gilt ihr gültiger Wert mit dem **höchsten Risikogewicht**; haben alle gültigen Werte dasselbe Gewicht (z. B. alle 1), ihr erster gültiger Wert. Die Generierung weist in beiden Fällen darauf hin.

**MC/DC** (6.7) bildet seinen Basistestfall nach denselben Regeln. Bei **Risk-Based** (6.8) entscheidet der Default nur bei gleichem Risiko über das Umfeld der Fokus-Testfälle.

![Default-Wert](./screenshots/03-06-default-wert.png)

**Default-Wert setzen:**
1. Rechtsklick auf den Wert
2. **"★ Als Default markieren"** anklicken
3. Der Wert wird mit einem **★**-Symbol (gold) gekennzeichnet

**Per Tastatur:** Wert anklicken und **D** drücken. Die Taste schaltet den Default ein und aus.

**Default-Wert entfernen:**
1. Rechtsklick auf den Default-Wert
2. **"✕ Default entfernen"** anklicken (oder Wert anklicken und **D** drücken)

> **Wichtig:** Pro Kategorie kann nur **ein** Default-Wert existieren. Setzen Sie einen neuen Default, wird der alte automatisch entfernt.

**Symbolüberblick:**

| Symbol | Bedeutung | Farbe |
|--------|-----------|-------|
| ★ | Default-Wert (Lineare Expansion) | Gold/Amber |
| ✕ | Fehlerwert (nicht erlaubt) | Rot |
| R1–R10 | Risiko-Gewichtung | Orange |

### 3.7 Risiko-Gewichtung

Risiko-Gewichte (1–10) steuern die Strategie **"Risikobasiert"** (6.8). Es gibt zwei Ebenen:

- **Wertgewicht:** Eingabefeld neben jedem Wert (Standard 1). Werte mit Gewicht über 2 tragen das Badge **R{n}**.
- **Kategoriegewicht:** Eingabefeld "Kategoriegewicht" oben in der aufgeklappten Kategorie (Standard 1). Ein Gewicht über 1 zeigt die Kopfzeile als **×{n}**.

![Risiko-Gewichtung](./screenshots/03-07-risiko.png)

**So wird verteilt:** Jede Kategorie erhält ihren Anteil am Gesamtgewicht aller Kategorien; dieser Anteil wird nach den Wertgewichten auf ihre Werte verteilt. Kategorien ohne eigenes Gewicht zählen mit 1.

> **Beispiel:** Kategorie "Gewicht" hat das Gewicht 3, "Zone" das Gewicht 1. "Gewicht" erhält damit 3/4, "Zone" 1/4. Die Werte "leicht" (1) und "schwer" (3) teilen sich die 3/4 im Verhältnis 1 : 3: "leicht" = 3/16, "schwer" = 9/16. "EU" und "Welt" (je 1) erhalten je 1/8.

Die Gewichte gehen mit Modelldatei und Datensicherung mit. Die Risikospalte der Testfalltabelle und die Risikoabdeckung (Kapitel 7) verwenden weiterhin die Wertgewichte.

### 3.8 Drag & Drop Sortierung

Kategorien und Werte können per **Drag & Drop** sortiert werden:

- **Kategorien:** Ziehen Sie eine Kategorie im Baum nach oben/unten
- **Werte:** Ziehen Sie einen Wert in der Werteliste um. Werte lassen sich nur innerhalb ihrer Kategorie verschieben.
- **Per Tastatur:** Kategorie oder Wert mit **Tab** bzw. den **Pfeiltasten** ansteuern und **Alt+Pfeil nach oben/unten** drücken. Alternativ im Menü der Kategorie bzw. des Werts „Nach oben verschieben“ oder „Nach unten verschieben“ wählen.

Beide Aktionen lassen sich mit **Strg+Z** rückgängig machen (2.8). Während der Eingabe in einem Feld wirken Strg+Z und Strg+Y nur auf den getippten Text, nicht auf das Modell.

Die Sortierung bestimmt die Reihenfolge in generierten Testfällen und Exporten.

### 3.9 BVA (Grenzwertanalyse)

**Boundary Value Analysis (BVA)** generiert automatisch Testwerte an den Grenzen von Wertebereichen. Sie ist direkt in der Kategorieverwaltung integriert.

![BVA-Dialog](./screenshots/03-09-bva.png)

**Einstieg:**
1. Rechtsklick auf eine Kategorie oder Klick auf das **BVA-Symbol** (↗↘) neben der Kategorie
2. Der BVA-Dialog öffnet sich

**Einfache BVA (ein Bereich):**
| Feld | Beschreibung |
|------|-------------|
| **Minimum** | Untere Grenze des erlaubten Bereichs |
| **Maximum** | Obere Grenze des erlaubten Bereichs |
| **Punkte pro Grenze** | 2, 3 oder 4 Werte pro Grenze |

**Punkte pro Grenze:**
| Punkte | Generierte Werte pro Grenze |
|--------|----------------------------|
| 2 | Grenze, Grenze+1 |
| 3 | Grenze-1, Grenze, Grenze+1 |
| 4 | Grenze-2, Grenze-1, Grenze, Grenze+1 |

**Beispiel (Minimum=10, Maximum=100, 3 Punkte):**
| Position | Wert | Typ |
|----------|-----|-----|
| Unterhalb | 9 | Fehlerwert (✕) |
| Untere Grenze | 10 | Gültig |
| Innerhalb | 11 | Gültig |
| Innerhalb | 99 | Gültig |
| Obere Grenze | 100 | Gültig |
| Oberhalb | 101 | Fehlerwert (✕) |

**Multi-Range BVA (mehrere Bereiche):**
Für komplexe Szenarien mit mehreren erlaubten/verbotenen Bereichen:
1. Im BVA-Dialog auf **"Mehrere Bereiche"** umschalten
2. Pro Bereich Minimum, Maximum und erlaubten/verbotenen Status definieren
3. BVA generiert Werte an allen Grenzen aller Bereiche

**Offene Bereiche:** Bleibt Minimum oder Maximum leer, ist der Bereich nach unten bzw. oben offen. An der vorhandenen Grenze entstehen dieselben Werte wie bei einem geschlossenen Bereich, auch der Wert außerhalb. Beispiel: nur Maximum 100, 2 Punkte ergibt 100 (gültig) und 101 (Fehlerwert). Ob ein Wert gültig ist, richtet sich allein danach, in welchem Bereich er liegt.

**Nachkommastellen:** Die Schrittweite richtet sich nach der Grenze mit den meisten Nachkommastellen (höchstens 10), z. B. 0,0000001 bei 0 bis 0,0000001. Auch nachgestellte Nullen zählen: 1,50 bis 2,50 ergibt die Schrittweite 0,01 (1,49 und 2,51), 0,1 bis 0,9 ergibt 0,0 und 1,0. Werte werden immer ausgeschrieben, nie in Exponentialschreibweise wie 1E-7.

**Vorschau und Prüfung:** Während der Eingabe zeigt der Dialog für alle Datentypen eine Vorschau der Werte mit Position (z. B. min-1, max), Bereich und Status, bei Zahlen zusätzlich den Zahlenstrahl. Die Vorschau berechnet der Server mit derselben Berechnung wie beim Anwenden; sie zeigt also genau die Werte, die angelegt werden. Ungültige Eingaben (z. B. Minimum größer als Maximum, sich überschneidende Bereiche, ein Bereich ganz ohne Grenzen, Text statt Zahl) meldet der Dialog mit der Nummer des Bereichs; **Anwenden** ist dann gesperrt.

**Ergebnis:**
- Gültige Werte werden als normale Werte angelegt
- Ungültige Werte (außerhalb der Bereiche) werden automatisch als **Fehlerwerte** (✕) markiert
- Die Werte erscheinen in der Kategorie und können sofort für die Generierung verwendet werden

---

### 3.10 Klassifikationsbaum

Der Reiter **Klassifikationsbaum** zeigt das Testmodell als Baum nach der Klassifikationsbaum-Methode: Wurzel, darunter die Kategorien (Klassifikationen), darunter deren Werte (Klassen). Unter dem Baum steht die Testfallmatrix mit einer Spalte je Klasse; ein Punkt (●) markiert die Klasse, die der Testfall verwendet.

![Klassifikationsbaum](./screenshots/03-10-klassifikationsbaum.png)

| Aktion | Bedienung |
|--------|-----------|
| Klassifikation oder Klasse hinzufügen | "+ Klassifikation" bzw. "+ Klasse" |
| Umbenennen | Doppelklick oder F2 |
| Löschen | Entf (mit Rückfrage) |
| Reihenfolge ändern | Ziehen oder Alt+Pfeiltaste |
| Rückgängig / Wiederholen | Strg+Z / Strg+Y |
| Zoomen | Strg+Mausrad, "+" und "−", "Einpassen" |
| Testfall umbenennen | Doppelklick auf den Namen in der Testfallmatrix (6.12) |
| Manuellen Testfall anlegen | "+ Testfall", dann je Klassifikation eine Klasse anklicken; Regelverstöße werden sofort markiert |
| Exportieren | SVG oder PNG, wahlweise mit Matrix |

Symbole: ★ Ergebnis-Kategorie, ⚠ Fehlerwert, ◆ Standardwert. Manuell angelegte Testfälle lassen sich als Seed-Satz speichern (6.10).

---

## 4. Entscheidungstabelle

Die **Entscheidungstabelle** (Cause-Effect-Table) ist eine systematische Testdesign-Technik nach ISTQB. Sie modelliert die logischen Zusammenhänge zwischen **Ursachen** (Eingaben) und **Wirkungen** (Ergebnisse) und generiert daraus minimale, vollständige Testsätze.

### 4.1 Überblick & Einstieg

![Entscheidungstabelle Überblick](./screenshots/04-01-uebersicht.png)

**Einstieg:**
1. Öffnen Sie ein Projekt
2. Klicken Sie auf den **"Entscheidungstabelle"** Button im Bereich "Kategorien & Werte"
3. Die Entscheidungstabelle-Ansicht öffnet sich in einem neuen Karteireiter

**Wichtige Regel:**
- Sobald die Entscheidungstabelle aktiv ist, werden die klassischen Kombinatorik-Strategien (All Combinations, Pairwise, etc.) **ausgegraut**
- Die Generierung erfolgt ausschließlich über die Entscheidungstabelle

### 4.2 Ursache- und Wirkungskategorien

Die Entscheidungstabelle unterscheidet zwei Kategorie-Typen:

| Typ | Symbol | Rolle | Position in Tabelle |
|-----|--------|-------|---------------------|
| **Ursache** | U | Eingabe/Condition | Obere Halfte der Tabelle |
| **Wirkung** | W | Ergebnis/Effect | Untere Halfte der Tabelle |

**Kategorie-Typ zuweisen:**
1. Rechtsklick auf Kategorie im Baum
2. **"Typ: Ursache"** oder **"Typ: Wirkung"** auswahlen
3. Der Typ wird durch das entsprechende Badge (U/W) im Baum angezeigt

**Anforderungen:**
- Mindestens **eine Ursache** und **eine Wirkung** ist erforderlich
- Normal-Kategorien und Ergebnis-Kategorien werden in der Entscheidungstabelle nicht verwendet
- Der Typ kann jederzeit nachträglich geändert werden

### 4.3 Entscheidungstabelle-Ansicht

![Entscheidungstabelle Ansicht](./screenshots/04-03-tabelle.png)

Die Tabelle besteht aus drei Bereichen:

**Obere Halfte — Ursachen (Conditions):**
| Spalte | Bedeutung |
|--------|-----------|
| Ursache-Name | Kategoriename der Ursache |
| Ja/Nein/— | Wertzuordnung für diese Regel (Spalte) |

**Trennlinie:** Visuelle Trennung zwischen Ursachen und Wirkungen

**Untere Halfte — Wirkungen (Effects):**
| Spalte | Bedeutung |
|--------|-----------|
| Wirkung-Name | Kategoriename der Wirkung |
| Ja/Nein/Text/— | Ergebnis für diese Regel (Spalte) |

**Rechte Spalte — Constraints:**
- Constraints pro Ursache (E, O, I, R, M, siehe 4.5)

**Jede vertikale Spalte** repräsentiert eine **Regel** (ein Testfall).

### 4.4 Automatische Regelgenerierung

Bei Aktivierung der Entscheidungstabelle generiert G.R.E.A.T. **automatisch** alle gültigen Kombinationen der Ursachen:

- Bei 2 Ursachen: 2 × 2 = **4 Regeln** (Ja/Ja, Ja/Nein, Nein/Ja, Nein/Nein)
- Bei 3 Ursachen: 2 × 2 × 2 = **8 Regeln**
- Bei n Ursachen: **2^n Regeln**

**Ablauf:**
1. Tabelle wird mit allen Ursache-Kombinationen befüllt
2. Wirkungen sind initial leer (—)
3. Sie füllen die Wirkungen manuell oder halb-automatisch
4. Mit **"Regeln zusammenfassen"** fassen Sie gleichwertige Regeln zusammen (Collapsing, siehe 4.7)

> **Erneut generieren:** Sind bereits Wirkungen eingetragen, fragt "Regeln generieren" nach: **Wirkungen übernehmen** (für Regeln mit denselben Ursachen), **Alle Wirkungen verwerfen** oder **Abbrechen**.

> **Hinweis:** Die Anzahl der Regeln wird durch die Maximale-Testfälle-Einstellung begrenzt (Default 1000).

### 4.5 Constraints (E, O, I, R, M)

**Constraints** (Einschränkungen) definieren logische Zusammenhänge zwischen Ursachen. Sie reduzieren die Anzahl der gültigen Kombinationen und damit der Testfälle.

| Constraint | Abkürzung | Bedeutung | Beispiel |
|------------|-----------|-----------|----------|
| **Exclusive** | E | Maximal eine Ursache kann "Ja" sein | Nur ein Format kann ausgewählt sein |
| **One-and-Only-One** | O | Genau eine Ursache muss "Ja" sein | Genau eine Zahlungsart muss gewählt werden |
| **Inclusive** | I | Mindestens eine Ursache muss "Ja" sein | Mindestens eine Kontaktmöglichkeit muss angegeben werden |
| **Requires** | R | Wenn A="Ja", dann B="Ja" | Wenn "Premium", dann "Login erforderlich" |
| **Mask** | M | Wenn Wirkung A gesetzt ist (X), wird Wirkung B geleert | Wenn "Versandkostenfrei liefern", dann keine "Versandkosten berechnen" |

**Anwendung:**
- E, O und I gelten für eine Gruppe von Ursachen, R für zwei Ursachen, M für zwei Wirkungen.
- Beim Erzeugen der Tabelle werden Kombinationen entfernt, die E, O, I oder R verletzen.
- M wirkt beim Eintragen der Wirkungen: Setzen Sie Wirkung A auf X (im Text-Modus: ein beliebiger Text), wird Wirkung B in dieser Regel geleert.
- Ändern Sie Constraints, wird eine vorhandene Tabelle beim Schließen des Dialogs neu erzeugt. Bereits eingetragene Wirkungen bleiben für gleiche Ursachen-Kombinationen erhalten.
- Constraints werden mit der Modelldatei und der Datensicherung gespeichert (über die Kategorienamen).

> **Beispiel:** Das Beispielprojekt "Versandoptionen – Entscheidungstabelle mit Constraints" nutzt alle fünf Typen.

### 4.6 Constraint-Dialog

![Constraint-Dialog](./screenshots/04-06-constraint-dialog.png)

**Öffnen:** Im Reiter **Entscheidungstabelle** auf **"Constraint hinzufügen"** klicken.

**Im Dialog:**
1. **Constraint-Typ** auswahlen (E, O, I, R, M)
2. **Betroffene Ursachen** markieren (mehrere auswahlbar)
3. Bei **Requires (R)**: Ursache A (Auslöser) und Ursache B (Anforderung) wählen
4. Bei **Mask (M)**: Wirkung A (Auslöser) und Wirkung B (wird geleert) wählen
5. **"Anwenden"** → Der Constraint wird gespeichert und unten im Dialog aufgelistet; dort lässt er sich auch löschen
6. **Dialog schließen** → Eine vorhandene Tabelle wird mit den geänderten Constraints neu erzeugt

**Erklärung im Dialog:** Unten im Dialog erklärt ein Kasten den gewählten Constraint-Typ mit einem Beispiel. Über das Häkchen **"Erklärung zum Constraint-Typ anzeigen"** blenden Sie ihn aus und ein; die Einstellung bleibt im Browser gespeichert.

### 4.7 Collapsing (Regeln zusammenfassen)

**Collapsing** reduziert die Anzahl der Regeln, indem Regeln mit identischem Wirkungsverhalten zusammengefasst werden.

**Prinzip:**
- Wenn zwei Regeln dieselben Wirkungen haben, werden sie zu einer Regel zusammengefasst
- Die Ursache, die in beiden Regeln unterschiedlich ist, wird zu **"—" (Don't Care)**

**Beispiel (vor Collapsing):**

| | Regel 1 | Regel 2 |
|---|---------|---------|
| Ursache A | Ja | Nein |
| Ursache B | Ja | Ja |
| Wirkung X | Ja | Ja |

**Nach Collapsing:**

| | Regel 1+2 |
|---|---------|
| Ursache A | — (Don't Care) |
| Ursache B | Ja |
| Wirkung X | Ja |

**Ergebnis:**
- Die Anzahl der Regeln (Testfälle) wird reduziert
- Die Vollständigkeit bleibt gewährleistet
- Collapsing starten Sie mit dem Knopf **"Regeln zusammenfassen"**; die Anzahl zusammengefasster Regeln steht danach am Knopf

### 4.8 Don't Care (—)

**"—" (Don't Care / Irrelevant)** bedeutet: "Der Wert dieser Ursache ist für diese Regel unerheblich."

**Entsteht durch:**
- Collapsing ("Regeln zusammenfassen", siehe 4.7)
- Manuelle Auswahl von **"—"** in der Auswahlliste einer Ursachen-Zelle

**Bei der Generierung:**
- Don't Care bedeutet: "Beide Werte (Ja und Nein) sind möglich"
- Daraus werden **zwei Testfälle** generiert (einer mit Ja, einer mit Nein)
- Dies gewährleistet, dass keine Kombination übersehen wird

**Beispiel:**
| Ursache A | Ursache B | Wirkung |
|-----------|-----------|---------|
| — | Ja | X=Ja |

→ Generiert: (A=Ja, B=Ja → X=Ja) **und** (A=Nein, B=Ja → X=Ja)

### 4.9 Extended Entry (multiple Werte pro Ursache)

Klassische Entscheidungstabellen verwenden nur **Ja/Nein** (binar). G.R.E.A.T. unterstützt **Extended Entry**: multiple Werte pro Ursache in einer Regel.

**Anwendung:**
- Rechtsklick auf Zelle → Wert aus der Werteliste auswahlen
- Nicht auf Ja/Nein beschrankt — alle Werte der Kategorie sind verwendbar

**Vorteil:**
- Realistischere Modellierung (nicht alles ist binar)
- Weniger Regeln bei komplexen Szenarien

**Beispiel:**
| Browser | OS | Wirkung |
|---------|-----|---------|
| Chrome | Windows | Kompatibel |
| Firefox | Linux | Kompatibel |
| IE | — | Inkompatibel |

### 4.10 Wirkungen als Text

Neben binaren Wirkungen (Ja/Nein) können Wirkungen als **freier Text** definiert werden.

**Einstellung:**
- Rechtsklick auf Wirkungskategorie → **"Wirkungen als Text"** aktivieren
- Ab jetzt können in der Tabelle beliebige Textwerte eingetragen werden

**Beispiel:**
| Ursache: Login | Wirkung: Nachricht |
|---------------|-------------------|
| Ja | "Willkommen" |
| Nein | "Bitte melden Sie sich an" |

**Vorteil:**
- Direkt die erwarteten Testergebnisse als Text
- Bessere Nachvollziehbarkeit der Testfälle

### 4.11 Checksum-Validierung

Die **Checksum-Validierung** prüft, ob die Tabelle konsistent ist:

**Prüfung:**
- Jede Regel hat eine eindeutige Kombination von Ursache-Werten
- Keine zwei Regeln haben identische Ursache-Werte (Duplikat)
- Alle Wirkungen sind für jede Regel definiert (oder explizit Don't Care)

**Anzeige:**
- **Grün:** Tabelle ist konsistent ✓
- **Rot:** Widerspruch oder Lücke erkannt ✕
- Hover zeigt Details zur Fehlermeldung

**Aktivierung:**
- In der Tabelle-Toolbar auf **"Checksum prüfen"** klicken

### 4.12 Widerspruchserkennung

G.R.E.A.T. erkennt automatisch **Widersprüche** in der Entscheidungstabelle:

| Typ | Beschreibung | Beispiel |
|-----|-------------|----------|
| **Duplikat** | Zwei Regeln mit gleichen Ursachen | Regel 1 und 3 haben beide A=Ja, B=Ja |
| **Konflikt** | Gleiche Ursachen, unterschiedliche Wirkungen | Regel 1: A=Ja → X=Ja; Regel 2: A=Ja → X=Nein |
| **Unmöglich** | Constraint wird verletzt | E-Constraint, aber zwei Ursachen sind "Ja" |

**Anzeige:**
- Betroffene Zellen/Regeln werden **rot markiert**
- Toast-Nachricht mit Beschreibung des Widerspruchs
- **"Widersprüche anzeigen"** Button in der Toolbar

### 4.13 Vollständigkeitsprüfung (Lücken)

Die **Vollständigkeitsprüfung** identifiziert **fehlende Kombinationen** der Ursachen:

**Prinzip:**
- Alle möglichen Ursache-Kombinationen werden mit der Tabelle verglichen
- Fehlende Kombinationen werden als **Lücken** markiert

**Anzeige:**
- **Vollständig:** Alle Kombinationen abgedeckt ✓
- **Lücken:** n Kombinationen nicht abgedeckt (Details aufklappbar)

**Beispiel:**
- 2 Ursachen (A, B) → 4 mögliche Kombinationen
- Tabelle hat nur 3 Regeln → 1 Lücke
- Lücke: "A=Nein, B=Nein" ist nicht in der Tabelle

**Aktion:**
- **"Lücken auffüllen"** → fehlende Regeln werden automatisch hinzugefügt
- Oder manuell: neue Regel mit den fehlenden Werten hinzufügen

### 4.14 Ursache-Wirkungs-Graph

Unter der Entscheidungstabelle fasst der **Ursache-Wirkungs-Graph** die Tabelle zusammen. Er beantwortet zwei Fragen: Welche Ursachen bestimmen welche Wirkung? Und welche Constraints gelten?

![Ursache-Wirkungs-Graph](./screenshots/04-14-graph.png)

| Element | Bedeutung |
|---------|-----------|
| Rechteck links (blau) | Ursache |
| Rechteck rechts (grün) | Wirkung |
| Pfeil Ursache → Wirkung | Die Ursache bestimmt den Wert der Wirkung mit |
| Kreis **E**, **O**, **I** | Constraint über eine Gruppe von Ursachen (höchstens eine, genau eine, mindestens eine) |
| Kreis **R** mit Pfeil | Ursache 1 erfordert Ursache 2 |
| Kreis **M**, gestrichelt | Wirkung 1 maskiert Wirkung 2 |

**Woher kommen die Pfeile?** Aus den eingetragenen Wirkungen: Für jede Wirkung sucht G.R.E.A.T. die kleinste Gruppe von Ursachen, die ihren Wert in allen Regeln eindeutig festlegt. Solange keine Wirkungen eingetragen sind, zeigt der Graph nur die Ursachen, die Wirkungen und die Constraints. Bei Constraints wie O kann eine Ursache stellvertretend für eine andere stehen: Ist genau eine von "Standardversand", "Expressversand" und "Abholung im Shop" gewählt, legt "Abholung im Shop = Nein" bereits fest, dass versendet wird.

**Bedienung:** Der Graph aktualisiert sich bei jeder Änderung der Tabelle oder der Constraints. Mit **−**, **+** und **Zurücksetzen** zoomen Sie. Fahren Sie mit der Maus über einen Knoten, werden die übrigen abgeblendet; der Tooltip zeigt den vollständigen Namen bzw. Typ und Beschreibung des Constraints.

> **Beispiel:** Öffnen Sie das Beispielprojekt "Versandoptionen – Entscheidungstabelle mit Constraints". Der Graph zeigt alle fünf Constraint-Typen, zum Beispiel den Kreis **O** an den drei Versandarten und den gestrichelten Kreis **M** von "Versandkostenfrei liefern" zu "Versandkosten berechnen".

### 4.15 Testfälle und Export aus der Entscheidungstabelle

Die Entscheidungstabelle wird je Projekt **automatisch gespeichert**: nach "Regeln generieren", "Regeln zusammenfassen" und jeder Änderung einer Zelle (Anzeige "Gespeichert" neben den Knöpfen). Beim nächsten Öffnen ist sie wieder da; sie ist auch in Datensicherung und Modelldatei enthalten.

**In Testfälle übernehmen**

1. Ursachen und Wirkungen ausfüllen.
2. Auf **"In Testfälle übernehmen"** klicken.
3. G.R.E.A.T. legt eine neue Generierung "Entscheidungstabelle" an, mit **einem Testfall je Regel**:
   - Ursachen werden zu Eingabewerten. Y/N wird auf die ersten beiden Werte der Kategorie abgebildet (z. B. "ja"/"nein"), sonst auf "ja"/"nein".
   - Wirkungen werden zum **erwarteten Ergebnis**. Im Binär-Modus wird X zum ersten Wert der Kategorie, eine leere Zelle zum zweiten; im Text-Modus wird der eingetragene Text übernommen.
   - Don't Care (—) wird als **"beliebig"** übernommen: ein Testfall je Regel, die Testerin oder der Tester wählt einen passenden Wert.
4. Die Testfälle stehen im Reiter **"Generierte Testfälle"** und lassen sich in **allen Formaten** exportieren (CSV, Excel, JSON, JSON data-driven, Gherkin, pytest, Robot, Markdown, Xray, TestRail, Azure DevOps). In den Testmanagement-Formaten stehen die Wirkungen unter "Expected Result", in Gherkin als "Dann"-Schritte.

Haben sich die Ursachen seit dem Speichern geändert (Kategorie hinzugefügt oder entfernt), zeigt G.R.E.A.T. einen Hinweis; die Übernahme ist dann erst nach "Regeln generieren" möglich.

**Tabelle exportieren**

**"Tabelle exportieren"** speichert die Entscheidungstabelle in der klassischen Darstellung (Bedingungen und Aktionen als Zeilen, Regeln R1 … Rn als Spalten) als **CSV**, **Excel** oder **Markdown**, z. B. für Reviews mit der Fachseite oder die Testdokumentation.

> **Beispiel:** Im Beispielprojekt "Retourenabwicklung – Entscheidungstabelle" ist eine vollständig ausgefüllte Tabelle mit 8 Regeln gespeichert.

---

## 5. Regeln (klassisch)

Regeln definieren Zusammenhänge zwischen Werten verschiedener Kategorien. Sie reduzieren den Testraum auf relevante Kombinationen.

### 5.1 Regeltypen überblick

| Typ | Symbol | Bedeutung | Farbe |
|-----|--------|-----------|-------|
| **Verboten** (Forbidden) | ✕ | Wenn A=X, dann B!=Y | Rot |
| **Abhängig** (Dependency) | → | Wenn A=X, dann B=Y | Violett |
| **Kombinieren** (Combine) | ⊂ | Wenn A=X, dann B in [Y,Z,...] | Grün |

**Benennen und bearbeiten:** Jede Regel kann einen frei wählbaren **Namen** tragen (optional, z. B. „Kein Bargeld bei Auslandsversand“); er steht in der Regel-Liste über der Regel. Mit dem Stift-Symbol an einer Regel laden Sie sie ins Formular und ändern Name, Regeltyp, Wenn und Dann; **„Änderungen speichern“** übernimmt sie, **„Abbrechen“** verwirft sie. Die Regel behält ihre Nummer. Beim Speichern gelten dieselben Prüfungen wie beim Anlegen (5.6). Name und Änderungen gehen in Modell-Export, Datensicherung und den Modellstand der Generierungen ein (6.15).

### 5.2 Verbotene Kombinationen (Forbidden)

Eine verbotene Kombination sagt: "Wenn Kategorie A den Wert X hat, darf Kategorie B **nicht** den Wert Y haben."

![Forbidden-Regel](./screenshots/05-02-forbidden.png)

**Beispiel:**
- Wenn **Browser = Internet Explorer**, dann **CSS-Feature != Grid Layout**
- Diese Kombination wird bei der Generierung automatisch ausgeschlossen

**Anlegen:**
1. Im Regelbereich auf **"Verbotene Regel"** klicken
2. Wenn-Kategorie und Wenn-Wert auswahlen
3. Dann-Kategorie und Dann-Wert auswahlen
4. Regel wird sofort gespeichert

### 5.3 Abhängigkeiten (Dependency)

Eine Abhängigkeit sagt: "Wenn Kategorie A den Wert X hat, **muss** Kategorie B den Wert Y haben."

![Dependency-Regel](./screenshots/05-03-dependency.png)

**Beispiel:**
- Wenn **Datenbank = Oracle**, dann **Treiber = JDBC**
- Bei der Generierung mit Regeln entstehen nur Testfälle, in denen die Abhängigkeit erfüllt ist; die Generierung wählt die übrigen Werte so, dass alle anderen Regeln und Constraints ebenfalls eingehalten werden.

### 5.4 Kombinieren (Combine)

Eine Combine-Regel sagt: "Wenn Kategorie A den Wert X hat, darf Kategorie B **nur** einen der Werte aus der Liste [Y, Z, ...] haben."

![Combine-Regel](./screenshots/05-04-combine.png)

**Beispiel:**
- Wenn **Betriebssystem = Linux**, dann **Webserver in [Apache, Nginx]**
- Andere Webserver (IIS, Tomcat) werden für Linux ausgeschlossen

### 5.5 Regelvisualisierung

![Regelvisualisierung](./screenshots/05-05-visualisierung.png)

Im Reiter **Regeln** stehen unter der Regel-Liste die **Regel-Verbindungen**: G.R.E.A.T. zeigt Regeln als **SVG-basierte Verbindungslinien** zwischen den Werten verschiedener Kategorien. Nach dem Anlegen oder Löschen einer Regel aktualisiert sich die Darstellung von selbst.

| Regeltyp | Linienstil | Farbe |
|----------|-----------|-------|
| Verboten | Gestrichelt + ✕ | Rot |
| Abhängig | Durchgehend + → | Violett |
| Kombinieren | Punktiert + ⊂ | Grün |

**Interaktion:**
- **Hover:** Mauszeiger über Linie zeigt Tooltip mit Regeldetails
- **Refresh:** ↻-Button aktualisiert die Visualisierung
- **Höhe anpassen:** Resize-Handle zum Vergrößern/Verkleinern

### 5.6 Regelwidersprüche erkennen

G.R.E.A.T. prüft Regeln an diesen Stellen:

- **Duplikate:** Beim Anlegen wird eine Regel, die es schon gibt, abgelehnt. Die Regel wird nicht gespeichert, und es erscheint eine Fehlermeldung.
- **Widersprüche:** Erzwingt eine neue Regel einen anderen Wert als eine bestehende, erscheint beim Speichern der Hinweis „Regelwiderspruch mit Regel #…“. Die betroffenen Regeln bleiben in der Liste markiert.
- **Tote Werte:** Werte, die durch die Regeln in keinem Testfall mehr vorkommen können, nennt G.R.E.A.T. sofort beim Anlegen oder Bearbeiten einer klassischen Regel und beim Speichern eines logischen Constraints (5.7), z. B. „Diese Werte können durch die Regeln in keinem Testfall mehr vorkommen: Zahlart = Bar.“ Erfüllt keine Wertekombination mehr alle Regeln, weist G.R.E.A.T. ebenfalls darauf hin. Die Regel wird trotzdem gespeichert. Nach der Generierung meldet G.R.E.A.T. tote Werte zusätzlich (6.9).

---

### 5.7 Logische Constraints (mehrere Bedingungen)

Klassische Regeln verbinden genau zwei Kategorien. **Logische Constraints** (Reiter **Constraints**) beschreiben Bedingungen über beliebig viele Kategorien:

| Art | Bedeutung | Beispiel aus "Versandkosten – Constraints" |
|-----|-----------|---------------------------------------------|
| **Verbieten** (forbid) | Diese Kombination darf in keinem Testfall vorkommen | Versandart = Spedition **und** Gewicht = bis 2 kg |
| **Wenn-Dann** (implies) | Wenn die Bedingung gilt, muss auch die Folge gelten | **Wenn** Gewicht = über 10 kg, **dann** Versandart = Spedition |

Bausteine einer Bedingung:

- **=** / **!=**: Kategorie hat (nicht) einen bestimmten Wert
- **IN** / **NOT IN**: Kategorie hat einen bzw. keinen von mehreren Werten (z. B. Zielland NOT IN Deutschland, EU)
- **UND-Gruppe**, **ODER-Gruppe** für mehrere Bedingungen; **NICHT** verneint eine Bedingung oder Gruppe (bis zu 5 Ebenen tief)

Beim Speichern prüft G.R.E.A.T. den Constraint und nennt Werte, die danach in keinem gültigen Testfall mehr vorkommen können. Wird eine verwendete Kategorie oder ein Wert gelöscht, fragt G.R.E.A.T. vorher nach; betroffene Constraints werden als **ungültig** markiert und bei der Generierung nicht angewendet, bis Sie sie bearbeiten. Die Generierung meldet nicht angewendete Constraints als Hinweis.


**Bedienung (Reiter "Constraints"):**
1. Typ wählen: **Verbot** oder **Implikation** (Wenn-Dann), Namen vergeben.
2. Bedingung aufbauen: **"Bedingung hinzufügen"** (Kategorie, Operator, Wert bzw. Werte) und bei Bedarf **"Gruppe hinzufügen"** (UND/ODER, mit NICHT verneinbar). Bei einer Implikation folgt die **Folge** genauso.
3. Die **Textdarstellung** zeigt den Constraint als Satz (z. B. "WENN Gewicht = über 10 kg DANN Versandart = Spedition"); **"Kopieren"** übernimmt sie, z. B. für Reviews.
4. **"Constraint speichern"**. Gespeicherte Constraints stehen in der Liste darunter; **"Bearbeiten"** lädt einen Constraint zurück in den Editor, das Papierkorb-Symbol löscht ihn nach Rückfrage.

**Regel, logischer Constraint oder Constraint der Entscheidungstabelle?**

| | Klassische Regel (5.1-5.4) | Logischer Constraint (5.7) | Constraint der Entscheidungstabelle (4.5) |
|---|---|---|---|
| Reiter | Regeln | Constraints | Entscheidungstabelle |
| Umfang | genau zwei Kategorien | beliebig viele Kategorien, UND/ODER/NICHT | Ursachen und Wirkungen der Entscheidungstabelle |
| Wirkt auf | alle Generierungsstrategien (Option "Mit Regeln generieren") | alle Generierungsstrategien (wie Regeln) | nur die Regeln der Entscheidungstabelle |
| Typisch für | einfache Verbote, Abhängigkeiten, erlaubte Wertemengen | fachliche Bedingungen über mehrere Parameter | E, O, I, R, M nach der Ursache-Wirkungs-Graph-Methode |

> **Tipp:** Beginnen Sie mit klassischen Regeln. Reicht eine Regel mit zwei Kategorien nicht aus (z. B. "Spedition nur bei Gewicht über 10 kg **und** Zielland Deutschland"), formulieren Sie einen logischen Constraint.

### 5.8 Orakel-Regeln (erwartete Ergebnisse)

Ein Testfall ist erst vollständig, wenn sein **erwartetes Ergebnis** feststeht (das „Testorakel“). Orakel-Regeln füllen die Ergebniskategorien (3.3) jedes Testfalls automatisch, statt sie Zeile für Zeile von Hand einzutragen:

> **WENN** Gewicht = "über 10 kg" **UND** Ziel = "EU" **DANN** Porto = "16,49"

Sie stehen im Reiter **„Orakel-Regeln“** der Projektansicht. Voraussetzung ist mindestens eine Ergebniskategorie.

**Regel anlegen:**
1. **„Neue Orakel-Regel“**, Namen eingeben.
2. Die **WENN**-Bedingung bauen Sie wie bei den logischen Constraints (5.7): Bedingungen und Gruppen mit UND/ODER/NICHT, nur über Eingabekategorien. Mehrere Bedingungen untereinander sind UND-verknüpft. Bedingungen mit Oberwerten gelten auch für deren Unterklassen.
3. **„Ohne Bedingung“** macht eine Regel, die immer gilt, typischerweise als letzte Regel für „sonst“.
4. **DANN**: Ergebniskategorie wählen und den Wert aus der Liste nehmen oder frei eingeben (z. B. ein Betrag oder eine Fehlermeldung).

**Reihenfolge:** Je Testfall und Ergebniskategorie gilt die **erste passende Regel von oben**. Mit den Pfeilen ändern Sie die Reihenfolge; spezielle Regeln gehören nach oben, die „Sonst“-Regel ans Ende. Passt keine Regel, bleibt die Zelle leer.

**Wann wird gefüllt?**
- Bei **jeder neuen Generierung** automatisch, unabhängig von „Regeln anwenden“. Auch der Lückenschluss füllt die ergänzten Testfälle.
- Für **bestehende Generierungen**: **„Ergebnisse neu berechnen“** über der Testfalltabelle, z. B. nachdem Sie Regeln geändert haben. Werte, die eine Regel gesetzt hat und zu denen keine Regel mehr passt, werden dabei geleert.
- **Von Hand eingetragene Ergebnisse werden nie überschrieben.** Das gilt für jeden Wert, den nicht eine Orakel-Regel gesetzt hat, auch für Ergebnisse aus älteren Versionen und aus klassischen Abhängigkeitsregeln. Ein Zauberstab-Symbol in der Zelle zeigt einen Wert aus einer Regel (Tooltip mit dem Regelnamen), eine Hand einen Handeintrag. Leeren Sie eine Zelle, darf sie beim nächsten Neuberechnen wieder aus den Regeln gefüllt werden.
- Generierungen aus der **Entscheidungstabelle** haben eigene Wirkungen und werden nicht verändert.

**Ergebnisse prüfen:** Der Knopf **„Ergebnisse prüfen“** über der Testfalltabelle prüft die angezeigte Generierung, ohne etwas zu ändern. Die Übersicht zählt die Befunde, ein Ausrufezeichen in der Zelle nennt sie im Tooltip, und der Filter **„Mit Befund der Ergebnisprüfung“** zeigt nur die betroffenen Testfälle:

| Befund | Bedeutung | Was tun? |
|--------|-----------|----------|
| **Ohne Ergebnis** | Die Ergebniszelle ist leer. Der Tooltip sagt, ob eine Regel passt. | Regel ergänzen oder „Ergebnisse neu berechnen“ |
| **Widersprüchliche Regeln** | Mehrere Regeln **mit Bedingung** passen und liefern verschiedene Werte; es gilt die erste. Die Regel ohne Bedingung zählt nicht mit, sie ist bewusst der Rest-Fall. | Bedingungen schärfer fassen oder Reihenfolge prüfen |
| **Handeintrag weicht ab** | Der Wert stammt nicht aus einer Orakel-Regel (von Hand, aus einer älteren Version oder einer Abhängigkeitsregel), die erste passende Regel ergibt etwas anderes. | Handeintrag oder Regel korrigieren |
| **Veraltet** | Der Wert stammt aus einer Regel, die Regeln ergeben inzwischen etwas anderes. | „Ergebnisse neu berechnen“ |

Ungültige Regeln (siehe unten) nennt die Prüfung ebenfalls. Die Übersicht aktualisiert sich, solange sie offen ist, nach jeder Änderung in der Tabelle.

**Exporte:** Alle Formate übernehmen die Ergebnisse: Gherkin als „Dann“-Schritte, pytest als `expected_...` mit Prüfung (8.6), Robot Framework als „Expected …“, Xray, TestRail und Azure DevOps als „Expected Result“.

**Klassische Abhängigkeitsregeln** mit einer Ergebniskategorie im DANN setzen ebenfalls ein Ergebnis, aber nur mit „Regeln anwenden“ und nur mit einer Bedingung. Sie wirken weiter wie bisher; der Reiter „Orakel-Regeln“ listet sie und wandelt sie per **„In Orakel-Regel umwandeln“** um (die klassische Regel entfällt dabei).

**Löschen:** Wird eine Kategorie oder ein Wert gelöscht, den eine Bedingung nennt, wird die Regel als **ungültig** markiert und nicht mehr angewendet, bis Sie sie bearbeiten. Wird die Ergebniskategorie gelöscht, entfallen ihre Regeln. Orakel-Regeln sind Teil der Datensicherung und der Modelldatei.

---

## 6. Testfall-Generierung

### 6.1 Generierungsstrategien überblick

| Strategie | Abkürzung | Beschreibung | Wann verwenden |
|-----------|-----------|-------------|----------------|
| **All Combinations** | All | Vollständige kartesische Produkt | Kleine Projekte, Referenz |
| **Pairwise** | Pair | Jede Wertepaar-Kombination mindestens einmal | Standard, guter Coverage/Aufwand |
| **Each Choice** | Each | Jeder Wert mindestens einmal | Minimaler Testsatz |
| **Lineare Expansion** | Linear | Basistestfall aus Defaults, je weiterer Wert ein Test mit genau einer Abweichung | Geringer Aufwand |
| **T-Wise** | T-Wise | T-weise Kombinationen (t=2–5) | Konfigurierbare Tiefe |
| **MC/DC** | MC/DC | Modified Condition/Decision Coverage | Sicherheitskritisch (DO-178C) |
| **Risk-Based** | Risk | Risikogewichtete Auswahl | Risikofokus |
| **BVA** | BVA | Boundary Value Analysis | Numerische Bereiche |

**Unterklassen (Verfeinerung):** Hat ein Wert Unterklassen (z. B. aus der KI-Übernahme, "bis 20 kg" -> "bis 5 kg", "5 bis 20 kg"), kombinieren alle Strategien nur die **Blattklassen**, nicht den Oberwert selbst. Ein Oberwert steht für "eine seiner Blattklassen": Regeln und Constraints mit einem Oberwert gelten für alle seine Blattklassen (bei Abhängig im Dann-Teil: "dann eine seiner Blattklassen"); ein als Fehlerwert markierter Oberwert macht seine Blattklassen zu Fehlerwerten; ein Default auf einem Oberwert gilt für seine gültige Blattklasse mit dem höchsten Risiko (Hinweis). **Risiko:** Eine Blattklasse erhält das höhere Gewicht von ihr selbst und allen ihren Oberwerten, ein hohes Risiko am Oberwert geht also nicht verloren (Oberwert 5, Blattklasse 1 -> 5; Blattklasse 7, Oberwert 5 -> 7).

### 6.2 All Combinations

Generiert **alle möglichen Kombinationen** aller Werte aller Kategorien.

**Formel:** `Anzahl Testfaelle = W1 × W2 × ... × Wn` (W = Werte pro Kategorie)

**Beispiel:** 3 Kategorien mit je 3 Werten → 3 × 3 × 3 = **27 Testfälle**

> **Achtung:** Bei vielen Kategorien/Werten explodiert die Anzahl schnell. Standardlimit: 1000 Testfälle pro Generierung.

**Eigenschaften:**
- 100%ige kombinatorische Abdeckung
- Theoretisches Maximum für Risikoabdeckung
- Gut als Referenz für andere Strategien

### 6.3 Pairwise

**Pairwise (All Pairs):** Testet jede **Paar-Kombination** von Werten mindestens einmal. Bei 3 Kategorien mit je 3 Werten: statt 27 nur ca. 9 Testfälle.

**Hinweis zu „Orthogonal“:** Echte orthogonale Arrays bietet G.R.E.A.T. nicht an. Ältere Projekte und API-Aufrufe mit der Strategie `orthogonal` funktionieren weiter. Sie werden genauso wie **Pairwise** erzeugt.

**Wann verwenden:**
- Paarweise Fehler sind am häufigsten (Studien: 95%+ der Fehler entstehen durch Interaktionen von 1–2 Parametern)
- Gutes Verhältnis von Abdeckung zu Aufwand

### 6.4 Each Choice

Stellt sicher, dass **jeder Wert** in mindestens einem Testfall vorkommt. Liefert den **minimal möglichen** Testsatz.

**Beispiel:** 3 Kategorien mit 3, 4, 2 Werten → mindestens 4 Testfälle (determiniert durch die größte Kategorie)

**Wann verwenden:**
- Schneller Überblick
- Sehr große Testräume
- Kombination mit anderen Strategien

**Negativtests:** Mit der Option "Höchstens ein Fehlerwert je Testfall" (6.9) erhält jeder Fehlerwert einen eigenen Testfall, und zuletzt folgt ein Sammel-Negativtestfall mit allen Fehlerwerten zugleich.

### 6.5 Lineare Expansion

Die Lineare Expansion (auch *Base Choice*) beginnt mit einem **Basistestfall** und erzeugt dann für **jeden weiteren Wert** jeder Kategorie einen Testfall, der **genau in dieser einen Kategorie** vom Basistestfall abweicht. Alle anderen Kategorien behalten ihren Default-Wert. Ergebnis-Kategorien werden nicht variiert.

**Basistestfall (TF_1):** Der **Default-Wert** jeder Kategorie (markiert mit ★, siehe 3.6). Er steht immer an erster Stelle. Die Sortierung nach Risiko ordnet nur die folgenden Testfälle, Testfälle mit Fehlerwerten stehen am Ende.

**Ohne Default:** Es gilt der gültige Wert mit dem höchsten Risikogewicht (bei Gleichstand an der Spitze der erste davon). Haben alle gültigen Werte dasselbe Gewicht, gilt der erste gültige Wert. Ein Hinweis nennt je Kategorie den gewählten Wert und den Grund. Ein als Default markierter **Fehlerwert** wird nicht als Basis verwendet (ebenfalls mit Hinweis); Fehlerwerte erscheinen je einzeln in einem eigenen Testfall.

**Mit Regeln:** Verbieten die Regeln die Default-Kombination, ist TF_1 die **nächstgelegene gültige** Kombination (so wenige Abweichungen vom Default wie möglich); ein Hinweis nennt die Abweichung. Ist eine einzelne Abweichung verboten, wird der Wert in einem Testfall geprüft, der so wenig wie möglich vom Basistestfall abweicht.

**Seeds:** Bei einer Generierung mit Seeds ergänzt die Lineare Expansion nur die Werte, die in den Seeds noch fehlen (ohne eigenen Basistestfall).

**Anzahl:** 1 + Summe (Werte je Kategorie − 1). **Beispiel:** Gewicht (4 Werte), Größe (4), Transportart (3), Zielland (3) → 1 + 3 + 3 + 2 + 2 = **11 Testfälle**.

**Wann verwenden:**
- Minimaler Testaufwand
- Smoke Tests
- Schnelle Regression

### 6.6 T-Wise

Verallgemeinerung von Pairwise: Testet alle **T-fachen Kombinationen**. Standard: t=2 (identisch mit Pairwise). Konfigurierbar bis t=5.

**Formel:** Höheres t → bessere Abdeckung, aber exponentiell mehr Testfälle

**Einstellung:** In der Generierungs-UI wählen Sie die T-Stärke (2–5).

**Abdeckung:** Jede Wertekombination von je t Kategorien kommt mindestens einmal vor. Ist t so groß wie die Anzahl der Kategorien, entspricht das All Combinations. Mit Regeln zählen nur Kombinationen, die in einem gültigen Testfall vorkommen können, auch wenn sie erst über mehrere verkettete Regeln unmöglich werden. Gleiche Eingaben ergeben immer dieselben Testfälle, auch bei großen Modellen.

### 6.7 MC/DC

**Modified Condition/Decision Coverage** ist ein Testkriterium aus der Luft- und Raumfahrt (DO-178C). Es stellt sicher, dass jede Bedingung in einer booleschen Formel unabhängig von den anderen Bedingungen den Ausgang beeinflusst.

In G.R.E.A.T. ist jede Kategorie eine Bedingung. Der Nachweis ist ein **Testfallpaar, das sich nur in dieser Kategorie unterscheidet** (Unique-Cause). Ausgangspunkt ist ein **Basistestfall (TF_1) wie bei der Linearen Expansion (6.5)**: der Default-Wert jeder Kategorie, ohne Default der gültige Wert mit dem höchsten Risikogewicht (bei Gleichstand der erste gültige), nie ein Fehlerwert; Hinweise nennen fehlende Defaults und Abweichungen durch Regeln. Je weiterem Wert entsteht ein Testfall, der nur in diesem Wert abweicht. Bei n Kategorien mit je zwei Werten sind das n+1 Testfälle.

**Mit Regeln:** Verbieten die Regeln den Basistestfall, gilt die nächstgelegene gültige Kombination. Ist eine Abweichung verboten, bildet G.R.E.A.T. das Paar in einem Umfeld, das so wenig wie möglich vom Basistestfall abweicht. Gibt es für einen Wert unter den Regeln gar kein solches Paar, wird er in einem gültigen Testfall geprüft, und ein Hinweis nennt ihn ("MC/DC: Für Wert ... gibt es unter den Regeln kein Testfallpaar ...").

**Wann verwenden:**
- Sicherheitskritische Software (Avionics, Medizintechnik, Automotive)
- Zertifizierungsanforderungen (DO-178C, ISO 26262)

### 6.8 Risk-Based

Erzeugt **Fokus-Testfälle** nach den Risiko-Gewichten (3.7): Jeder Testfall prüft gezielt einen Wert. Wie viele Testfälle einen Wert prüfen, richtet sich nach seinem Anteil am Gesamtrisiko; jeder Wert wird mindestens einmal geprüft.

- Auch das **Umfeld** richtet sich nach dem Risiko: Im ersten Fokus-Testfall eines Werts stehen die übrigen Kategorien auf ihrem **riskantesten Wert** (bei gleichem Risiko auf dem Default, 3.6). Weitere Fokus-Testfälle desselben Werts prüfen ihn in anderem Umfeld; riskante Werte kommen dabei entsprechend ihrem Anteil häufiger vor. So entstehen keine identischen Testfälle, und riskante Werte werden insgesamt am häufigsten geprüft.
- **Anzahl Testfälle:** Eingabefeld neben der Strategie. Leer gelassen gilt der **Vorschlag**: die kleinste Anzahl, bei der jeder Wert nach seinem Anteil mindestens einmal drankommt. Eine größere Anzahl verteilt die zusätzlichen Testfälle nach den Anteilen.
- **"Verteilung anzeigen"** listet je Wert den Anteil und die Zahl der Fokus-Testfälle für die gewählte Anzahl.
- Regeln und Constraints werden eingehalten. Gibt es weniger verschiedene gültige Testfälle als gewünscht (kleines Modell oder viele Regeln), entstehen entsprechend weniger.

> **Beispiel (aus 3.7):** Für 16 Testfälle zeigt "Verteilung anzeigen": 9 Fokus-Testfälle für "schwer", 3 für "leicht" und je 2 für "EU" und "Welt". Der Vorschlag ist 8, denn der kleinste Anteil beträgt 1/8. Da dieses kleine Modell nur 4 verschiedene Kombinationen hat, entstehen tatsächlich höchstens 4 Testfälle; in größeren Modellen wird die Verteilung erreicht.

**Wann verwenden:**
- Fokus auf hochriskante Bereiche
- Begrenzter Testzeitrahmen

### 6.9 Regeln bei Generierung anwenden

In der Generierungs-UI finden Sie die Option **"Regeln anwenden"** (Checkbox). Sie ist voreingestellt, sobald das Projekt Regeln oder Constraints hat. Wenn aktiviert:

1. Die Regel-Engine wird vor der Generierung geladen
2. Generate Testfälle werden nach Regeln gefiltert
3. Verbotene Kombinationen werden entfernt
4. Abhängigkeiten werden erzwungen
5. Combine-Regeln beschränken erlaubte Werte

> **Hinweis:** Regeln können die Anzahl der generierten Testfälle deutlich reduzieren. Das Abdeckungsziel der Methode (z. B. jedes Wertepaar bei Pairwise) gilt für alle Kombinationen, die unter den Regeln möglich sind.

**Reihenfolge:** (1) Regeln und gültige Constraints werden zu einer Regel-Engine zusammengefasst. (2) Die Methode erzeugt die Testfälle bereits regelkonform: Sie wählt nur Werte, die keine Regel und keinen Constraint verletzen, setzt Abhängigkeiten und prüft danach erneut. So bleibt die Abdeckung unter den Regeln vollständig (nachträgliches Löschen verbotener Testfälle würde gültige Kombinationen mit entfernen). (3) Testfälle für Fehlerwerte werden ergänzt. (4) Eine abschließende Prüfung entfernt verbleibende Verstöße (Kombinieren, Verboten, Abhängig, Constraints) und Duplikate und meldet Werte, die in keinem gültigen Testfall vorkommen können. (5) Sortierung nach Risiko und Fehlerwerten, (6) Limit. All Combinations erzeugt zuerst alle Kombinationen; Schritt 4 lässt genau die gültigen übrig. Widersprechen sich Regeln oder Constraints, entsteht kein Testfall.

Ohne Haken werden weder Regeln noch Constraints angewendet; ein Hinweis nennt, wie viele es im Projekt gibt.


**Höchstens ein Fehlerwert je Testfall (Negativtests)**

Die Option **"Höchstens ein Fehlerwert je Testfall"** (Checkbox, standardmäßig an) sorgt für saubere Negativtests: Treffen mehrere Fehlerwerte in einem Testfall zusammen, verdeckt der erste Fehler die weiteren, weil das System beim ersten abbricht.

- Die gewählte Strategie arbeitet nur mit den **gültigen** Werten (z. B. alle gültigen Paare bei Pairwise).
- **Jeder Fehlerwert** erhält einen **eigenen Testfall**; die übrigen Kategorien stehen auf ihrem Default-Wert (3.6), sonst auf dem ersten gültigen Wert. Verbietet eine Regel diese Kombination, nimmt G.R.E.A.T. einen passenden Testfall der Generierung als Grundlage; ist der Fehlerwert gar nicht prüfbar, erscheint ein Hinweis.
- **Each Choice:** Zuletzt folgt ein **Sammel-Negativtestfall** mit allen Fehlerwerten zugleich (hat eine Kategorie mehrere Fehlerwerte, entstehen so viele, bis jeder einmal dabei war).
- Die **Paar-Abdeckung** (6.11) zählt für solche Generierungen nur gültige Werte; die 1-wise-Abdeckung zeigt, dass jeder Fehlerwert geprüft wird. "Lücken schließen" ergänzt ebenfalls nur gültige Kombinationen.
- Ohne Haken werden Fehlerwerte wie alle anderen Werte kombiniert (früheres Verhalten). Per API steuert `single_error` (Standard `true`) die Option; Seed-Generierungen sind nicht betroffen.

---

### 6.10 Pflicht-Testfälle (Seeds) und Lückenschluss

**Seeds** sind Testfälle, die in jeder Generierung enthalten sein müssen, z. B. aus Fehlerberichten oder Abnahmetests. Im Reiter **Seeds** legen Sie Seed-Sätze an, bearbeiten sie oder importieren sie aus einer CSV-Datei (Spaltenköpfe = Kategorienamen). Ein leeres Feld bedeutet "beliebig": Die Generierung füllt es passend auf, und zwar mit dem regelkonformen Wert, der die meisten noch nicht abgedeckten Wertepaare ergänzt (bei Gleichstand der erste Wert der Kategorie); in der Testfalltabelle sind solche Felder *kursiv* markiert.

Bei der Generierung wählen Sie einen Seed-Satz aus. G.R.E.A.T. übernimmt alle Seeds und ergänzt nur die noch fehlenden Kombinationen der gewählten Stärke. Das Limit für die Testfallanzahl kürzt nie Seeds, sondern nur die Ergänzung (mit Hinweis).

**Lückenschluss:** Zu einer vorhandenen Generierung erzeugt "Lücken schließen" eine neue Generierung, die die bisherigen Testfälle behält und nur fehlende Kombinationen ergänzt. Dabei gelten Strategie und Stärke der Generierung: Eine 3-wise-Generierung wird auf alle Dreierkombinationen ergänzt, Each Choice auf jeden Wert einmal. Generierungen aus der Entscheidungstabelle werden paarweise ergänzt.

### 6.11 Abdeckungsanzeige

Die Generierungsübersicht zeigt je Generierung die **2-wise-Abdeckung** in Prozent. Kombinationen, die durch Regeln oder Constraints unmöglich sind, zählen nicht als "möglich". G.R.E.A.T. berechnet die Abdeckung einmal beim Erzeugen der Generierung und speichert sie mit ihr. Ändert sich danach das Modell oder ein Testfall der Generierung, wird sie beim nächsten Öffnen der Abdeckungsmatrix neu berechnet; das gilt auch für Generierungen aus älteren Versionen. Das Anzeigen ändert keine Daten, auch nicht in archivierten Projekten.

**Abdeckungsmatrix öffnen:** Klicken Sie in der Zeile einer Generierung auf **"Abdeckung"**, entweder im Projekt im Reiter **"Generierte Testfälle"** oder in der Seitenleiste unter **"Generierungen"** (dort die Generierungen aller Projekte). Darunter klappt die Abdeckungsmatrix auf:

- oben die **1-wise-** und **2-wise-Abdeckung** in Prozent (abgedeckt / möglich),
- darunter **eine Kachel je Kategorienpaar** mit Prozent und Anzahl der abgedeckten Wertepaare; die Farbe zeigt, wie gut das Paar abgedeckt ist,
- bei Lücken die Knöpfe **"… nicht abgedeckt"** (Liste der fehlenden Wertepaare) und **"Als CSV exportieren"**.

![Abdeckungsmatrix mit Kacheln](./screenshots/06-11-abdeckung-kacheln.png)

**Heatmap eines Kategorienpaars:** Ein Klick auf eine Kachel öffnet die Heatmap für dieses Paar. Die Zeilen sind die Werte der ersten, die Spalten die Werte der zweiten Kategorie; jede Zelle zeigt, in wie vielen Testfällen das Wertepaar vorkommt:

- **grün bzw. blaugrün**: abgedeckt (je kräftiger, desto häufiger),
- **✕ auf dunkelrotem Grund**: nicht abgedeckt; ein Klick darauf erinnert an **"Lücken schließen"**,
- **⊘ grau**: durch eine Regel oder ein Constraint ausgeschlossen.

Über **"Kategorie A"** und **"Kategorie B"** wählen Sie ein anderes Paar, ohne zur Übersicht zurückzukehren; **"← Zurück zur Übersicht"** führt zu den Kacheln. Fehlende Paare ergänzt **"Lücken schließen"** in der Zeile der Generierung (6.10).

![Heatmap eines Kategorienpaars](./screenshots/06-11-heatmap.png)

**Abdeckungskurve:** Unter der Abdeckungsmatrix zeigt eine Kurve, wie viel Prozent der Paare die ersten N Testfälle abdecken (in der Reihenfolge der Generierung, also hohe Risiken zuerst). Darüber steht, nach wie vielen Testfällen 80 % und 100 % erreicht sind; die gestrichelte Linie markiert 80 %. Fahren Sie mit der Maus über die Kurve, um den Wert für einen bestimmten Testfall zu sehen; **"Als Tabelle anzeigen"** listet alle Werte. Bei knapper Testzeit sehen Sie so, ab welchem Testfall sich weitere Tests kaum noch lohnen.

![Abdeckungskurve](./screenshots/06-11-abdeckungskurve.png)

### 6.12 Testfälle benennen

Neue Testfälle heißen TC_1, TC_2 usw. Aussagekräftige Namen vergeben Sie direkt in der Oberfläche:

| Aktion | Bedienung |
|--------|-----------|
| Einen Testfall umbenennen (Testfalltabelle) | **Doppelklick** auf den Namen in der Spalte "Name" (oder Name anwählen und **F2**), Namen eingeben, **Enter**; **Esc** bricht ab |
| Einen Testfall umbenennen (Klassifikationsbaum) | **Doppelklick** auf den Namen links in der Testfallmatrix |
| Alle Testfälle einer Generierung benennen | **"Testfälle benennen ..."** über der Tabelle: Namen (z. B. "Portotestfall") und erste Nummer eingeben, Vorschau prüfen, **"Benennen"**. Ergebnis: Portotestfall 1, Portotestfall 2, ... |

- Namen sind je Generierung **eindeutig** (Groß-/Kleinschreibung wird nicht unterschieden); ein doppelter Name wird abgelehnt.
- Die Gruppenumbenennung nummeriert in der Reihenfolge der Erzeugung und **ersetzt alle bisherigen Namen** der Generierung. Haben Testfälle bereits eigene Namen (nicht TC_n), fragt G.R.E.A.T. vorher nach.
- Die Namen erscheinen in **allen Exporten** (CSV und Excel in der ersten Spalte "Testfall", JSON, Markdown, Gherkin, Testmanagement- und Automatisierungsformate). Die Reihenfolge der Testfälle in den Exporten bleibt die der Erzeugung (absteigend nach Risiko, Fehlerwerte am Ende; siehe 7.1).
- Beim **Lückenschluss** behalten die übernommenen Testfälle ihre Namen; ergänzte Testfälle heißen TC_n.

### 6.13 Testfalltabelle filtern

Über der Testfalltabelle stehen ein Auswahlfeld **"Anzeigen"** und ein Suchfeld:

| Filter | Zeigt |
|--------|-------|
| Alle Testfälle | alle (Standard) |
| Nur Negativtests | Testfälle mit einem Fehlerwert (8.4) |
| Nur Positivtests | Testfälle ohne Fehlerwert |
| Nur Pflicht-Testfälle (Seeds) | aus einem Seed-Satz übernommene Testfälle (nur wenn es welche gibt; 6.10) |
| Nur ergänzte Testfälle | beim Lückenschluss ergänzte Testfälle (nur wenn es welche gibt) |

Das **Suchfeld** findet Testfälle, deren Name oder einer ihrer Werte den Text enthält (Groß-/Kleinschreibung egal) und wirkt zusätzlich zur Auswahl. Bei aktivem Filter steht daneben "x von y angezeigt" und **"Filter zurücksetzen"**. Der Filter gilt nur für die Ansicht und den Knopf **"CSV (Tabelle)"**: Dieser exportiert genau die angezeigten Zeilen in der angezeigten Sortierung. Die übrigen Exporte (JSON, Excel, CSV (API) und die Formate unter "Export") enthalten immer alle Testfälle der Generierung.

### 6.14 Generierungen wiederholen

Jede neue Generierung speichert ihre **Parameter**: Strategie, "Regeln anwenden", Limit, Stärke t (T-Wise), gewünschte Anzahl (Risk-Based), "Höchstens ein Fehlerwert je Testfall" und die Seeds. In der Liste der Generierungen (Reiter **"Generierte Testfälle"**) stehen sie unter dem Namen, zusammen mit dem Benutzer, der die Generierung erstellt hat.

**"Neu generieren"** erzeugt mit genau diesen Parametern eine neue Generierung, z. B. nachdem Sie Werte oder Regeln geändert haben. Die bisherige Generierung bleibt erhalten, sodass Sie beide vergleichen können. Generierungen aus älteren Versionen und Lückenschluss-Generierungen haben keine gespeicherten Parameter; bei ihnen fehlt der Knopf. Wurde ein verwendeter Seed-Satz inzwischen gelöscht, meldet G.R.E.A.T. das beim Neu-Generieren.

### 6.15 Modell seit der Generierung geändert

Jede neue Generierung merkt sich den **Stand des Testmodells**, aus dem sie entstanden ist: Kategorien und Werte (mit Risiko, Fehlerwert, Typ und Standardwert), klassische Regeln, logische Constraints und Orakel-Regeln.

Ändern Sie danach etwas davon, erscheint an der Generierung der Hinweis **"Modell geändert"**, in der Liste im Projekt und auf der Seite **Generierungen**. Ein Klick darauf klappt die Unterschiede auf, nach Bereichen getrennt, z. B.:

- Kategorie "Versandart" heißt jetzt "Versand"
- Werte: "Express" neu, "Brief" entfernt, Risiko von "Paket" 1 → 5
- Klassische Regel neu: Verboten, wenn Gewicht = 0 kg, dann Versandart = Express

Die Testfälle passen dann eventuell nicht mehr zum Modell. Mit **"Neu generieren"** (6.14) erzeugen Sie eine aktuelle Generierung.

Gut zu wissen:

- Nur die **Reihenfolge** von Kategorien und Werten zu ändern, gilt nicht als Änderung. Bei Orakel-Regeln zählt die Reihenfolge, weil die erste passende Regel gilt.
- Machen Sie eine Änderung rückgängig, verschwindet der Hinweis wieder.
- Projektinfos, Anhänge und Seed-Sätze gehören nicht zum Modellstand.
- Generierungen aus älteren Versionen haben keinen gespeicherten Modellstand und zeigen keinen Hinweis.
- Datensicherungen enthalten den Modellstand. Nach dem Wiederherstellen ordnet G.R.E.A.T. Kategorien und Werte über ihre Namen zu; ein umbenannter Wert erscheint dann als "neu" und "entfernt".

Mit **"Stabil neu generieren"** (6.16) bringen Sie die Testfälle auf den neuen Stand, ohne ihre IDs zu verlieren.

### 6.16 Stabil neu generieren (Delta)

**"Neu generieren"** (6.14) erzeugt eine komplett neue Testmenge. Haben Sie Ihre Testfälle aber schon in ein Testmanagement-Werkzeug übernommen, sollen sie möglichst gleich bleiben. Dafür gibt es **"Stabil neu generieren"** an jeder Generierung (außer Entscheidungstabellen; die erzeugen Sie in der Entscheidungstabelle neu). Hat sich das Modell geändert (6.15), ist der Knopf hervorgehoben.

G.R.E.A.T. legt eine **neue Generierung** an; die bisherige bleibt unverändert. Dabei gilt:

1. Jeder bisherige Testfall wird übernommen und **behält seinen Namen** (TC-ID).
2. Ein umbenannter Wert wird mitgeführt.
3. Fehlt ein Wert (Wert entfernt, Kategorie neu) oder verbietet eine Regel jetzt die alte Kombination, ersetzt G.R.E.A.T. nur diesen Wert. Der Testfall gilt als **geändert**.
4. Lässt sich ein Testfall nicht reparieren oder ist er danach gleich wie ein anderer, **entfällt** er.
5. Zum Schluss ergänzt G.R.E.A.T. nur die Testfälle, die für die Abdeckung der Strategie noch fehlen. Sie sind **neu** und setzen die Nummerierung fort (z. B. TC_13, TC_14).

Strategie, Stärke t, "Regeln anwenden", "Höchstens ein Fehlerwert" und das Limit übernimmt G.R.E.A.T. von der bisherigen Generierung.

**Erwartete Ergebnisse:** Von Hand eingetragene Ergebnisse bleiben nur bei Testfällen erhalten, deren Eingaben gleich geblieben sind (auch bei nur umbenannten Werten). Bei inhaltlich geänderten Testfällen ist die Ergebniszelle wieder leer; Orakel-Regeln (5.8) füllen sie neu.

**Delta ansehen:** Unter der neuen Generierung steht die Basis und die Zahl der unveränderten, geänderten, neuen und entfallenen Testfälle. **"Delta"** klappt die Einzelheiten auf: welche Werte sich je Testfall geändert haben und warum, welche Testfälle neu sind und welche entfallen. In der Testfalltabelle sind geänderte und neue Testfälle markiert (Tooltip mit den Änderungen); der Filter bietet **"Geändert (Delta)"** und **"Neu (Delta)"**.

**Delta exportieren:** In den Delta-Einzelheiten:

| Knopf | Inhalt |
|---|---|
| **Nur Delta (CSV)** | neue, geänderte und entfallene Testfälle mit Spalte "Status" und "Änderungen" |
| **Alle mit Status (CSV)** | alle Testfälle, auch unveränderte |
| **JSON** | alle Testfälle mit Status und Änderungen, dazu Basis und Zahlen |

So pflegen Sie im Testmanagement nur, was sich geändert hat: neue Testfälle anlegen, geänderte anpassen, entfallene schließen.

### 6.17 Geänderte Werte in Testfälle übernehmen

Die Werte in den Testfällen sind mit den Werten in **Kategorien & Werte** verknüpft. Benennen Sie einen Wert um (z. B. "Paket" in "Paket bis 5 kg"), ändert G.R.E.A.T. sofort alles, was zum Modell gehört: klassische Regeln, Orakel-Ergebnisse, Seed-Sätze und die gespeicherte Entscheidungstabelle. Die **Testfälle** ändert G.R.E.A.T. nie ungefragt.

Stattdessen erscheint nach dem Umbenennen die Frage **"Geänderte Werte in Testfälle übernehmen?"**, wenn der Wert in Testfällen vorkommt:

- Jede offene Änderung steht mit altem und neuem Wert, der Zahl der Testfälle und den betroffenen Generierungen in der Liste. Der gerade umbenannte Wert ist vorausgewählt.
- Haben Sie mehrere Werte umbenannt, ohne sie zu übernehmen, stehen alle zur Auswahl. **"Alle auswählen"** wählt alle aus.
- Je Änderung können Sie einzelne Generierungen abwählen, z. B. eine Generierung, deren Testfälle schon ausgeführt wurden.
- **"Übernehmen"** ändert die ausgewählten Testfälle; **"Später"** lässt alles unverändert.

Noch nicht übernommene Änderungen zeigt jede betroffene Generierung mit dem Hinweis **"Wertänderungen offen"** (im Projekt und auf der Seite **Generierungen**). Ein Klick darauf öffnet dieselbe Auswahl, vorausgewählt für diese Generierung.

Gut zu wissen:

- Die Übernahme ist **ein** Schritt für Rückgängig/Wiederholen (Strg+Z / Strg+Y). Auf der Seite **Generierungen** bietet der Hinweis nach dem Übernehmen "Rückgängig" an. Danach sind die Änderungen wieder offen.
- Benennen Sie einen Wert mehrmals um, steht nur der aktuelle Name zur Übernahme an (z. B. "Paket" → "Paket bis 5 kg"). Benennen Sie ihn zurück, ist nichts mehr offen.
- Von Hand eingetragene Werte, die keinem Wert der Kategorie entsprechen, bleiben unverändert.
- Nach der Übernahme gilt die Umbenennung auch im Modellstand der Generierung als erledigt: Der Hinweis "Modell geändert" (6.15) verschwindet, wenn es keine weiteren Änderungen gibt. Die Abdeckung wird neu berechnet.
- Löschen Sie einen Wert, behalten die Testfälle den Text; die Verknüpfung entfällt.
- Datensicherungen enthalten die Verknüpfung nicht. Nach dem Wiederherstellen verknüpft G.R.E.A.T. die Testfälle wieder über den Text; noch nicht übernommene Änderungen gelten dann als erledigt.

---

## 7. Risikoabdeckung

### 7.1 Risikoabdeckung pro Testfall

Jeder Testfall erhält einen **risk_coverage**-Wert: die **Summe der Risiko-Gewichte** aller zugewiesenen Werte.

**Beispiel:**
| Testfall | Browser (R3) | OS (R5) | DB (R2) | risk_coverage |
|----------|-------------|---------|---------|--------------|
| TC_1 | Chrome | Linux | MySQL | 3 + 5 + 2 = **10** |
| TC_2 | Firefox | Windows | Oracle | 3 + 1 + 5 = **9** |

Testfälle werden **absteigend nach risk_coverage** sortiert (hohe Risiken zuerst). Testfälle mit Fehlerwerten kommen trotzdem ans Ende.

### 7.2 Risikoabdeckungs-Prozentsatz

Der **risk_coverage_percent** gibt an, wie groß der Anteil der erfassten Risiken am theoretischen Maximum (All Combinations) ist:

```
Prozent = (Summe aller risk_coverage / Maximum bei All Combinations) × 100
```

| Strategie | Typischer Wert |
|-----------|---------------|
| All Combinations | 100% |
| Pairwise | 40–70% |
| Each Choice | 10–30% |
| Lineare Expansion | 5–15% |

> **Hinweis:** Ein niedriger Prozentsatz bedeutet nicht schlechte Qualität — er zeigt nur, dass weniger Kombinationen getestet werden. Pairwise deckt z. B. 95%+ der paarenweise Fehler ab bei nur 30–50% Risikoabdeckung.

### 7.3 Risiko-Zusammenfassung

Nach der Generierung zeigt G.R.E.A.T. eine **Risiko-Zusammenfassung**:

| Kennzahl | Bedeutung |
|----------|-----------|
| **total_risk** | Summe aller risk_coverage-Werte |
| **max_possible_risk** | Theoretisches Maximum (All Combinations) |
| **risk_coverage_percent** | Erreichter Anteil in % |
| **testcase_count** | Anzahl generierter Testfälle |

---

## 8. Export

### 8.1 CSV-Export

Exportiert Testfälle als CSV-Datei (semikolon-getrennt, UTF-8 mit BOM für Excel-Kompatibilität).

**Spalten:**
- `Testfall` (Name des Testfalls, siehe 6.12)
- Eine Spalte pro Kategorie
- `TC-ID`, `Generierungs-ID`, `Strategie`
- `Status` (optional, mit `?status=1`)
- `Fehlerwert` (JA/NEIN)

**URL-Parameter:**
| Parameter | Standard | Beschreibung |
|-----------|---------|-------------|
| `encoding` | `utf-8-sig` | utf-8-sig, utf-8, cp1252, iso-8859-1, latin-1, utf-16le, utf-16be |
| `excel` | `true` | Fügt `sep=;` als erste Zeile hinzu |
| `bom` | auto | BOM ein/aus |
| `status` | `false` | Regel-Status-Spalte hinzufügen |

Enthält ein Wert Zeichen, die es in cp1252 bzw. ISO-8859-1 nicht gibt (z. B. ✓ oder chinesische Schriftzeichen), lehnt der Export mit 422 (`export_encoding_unsupported`) ab und nennt das Zeichen. Wählen Sie dann UTF-8.

> **Sicherheit:** Werte, die mit `=`, `+`, `-` oder `@` beginnen, werden beim CSV-Export mit einem Apostroph geschützt, damit Excel/LibreOffice sie nicht als Formel ausführt (Formel-Injection-Schutz).

### 8.2 JSON-Export

Exportiert Testfälle als strukturiertes JSON mit Projekt-, Kategorie- und Testfall-Hierarchie.

**Struktur:**
```json
{
  "generation_id": 1,
  "project_id": 1,
  "strategy": "all",
  "testcase_count": 27,
  "testcases": [
    {
      "name": "TC_1",
      "assignments": {"Browser": "Chrome", "OS": "Linux"},
      "has_error_value": false
    }
  ]
}
```

### 8.3 Excel-Export

Exportiert Testfälle als `.xlsx`-Datei (openpyxl). Gleiche Spalten wie CSV, aber als native Excel-Tabelle mit fettgedruckten Überschriften.

> **Sicherheit:** Alle Textzellen werden als String-Typ markiert, sodass Excel keine Werte als Formeln interpretiert (Formel-Injection-Schutz). Numerische IDs (TC-ID, Generierungs-ID) bleiben als Zahlen.

### 8.4 Fehlerwert-Kennzeichnung im Export

Alle Export-Formate enthalten eine Spalte/Field `Fehlerwert` (bzw. `has_error_value`), die **JA/NEIN** (bzw. `true/false`) angibt, ob der Testfall mindestens einen Fehlerwert enthält.

In den Testmanagement-Formaten steht die Kennzeichnung so, dass sie beim Import erhalten bleibt; dort steht auch die Herkunft (Seed, Lückenschluss):

| Format | Fehlerwert | Herkunft |
|--------|-----------|----------|
| Xray (Jira) | Spalte `Labels`: `error-value` | `Labels`: `seed` bzw. `gap-fill` |
| TestRail | Spalte `Error Value`: Yes/No | Spalte `Origin`: generated, seed, supplemented |
| Azure DevOps | Spalte `Tags`: `error-value` (erste Zeile des Testfalls) | `Tags`: `seed` bzw. `gap-fill` |
| JSON (data-driven) | `has_error_value` | `origin` |

Im JSON-Format "data-driven" behalten `id`, `has_error_value` und `origin` ihre Bedeutung; eine Kategorie mit einem dieser Namen erscheint als `id (2)` usw.

### 8.5 Sprache und lange Werte im Export

- Spaltenköpfe folgen der Sprache der Oberfläche. Per API wählt `?lang=de|en` die Sprache; ohne Angabe gilt der Header `Accept-Language`, sonst Deutsch.
- Sehr lange Werte aus der Grenzwertanalyse (Stringlänge über 500 Zeichen) speichert G.R.E.A.T. als Platzhalter, z. B. `<STR len=1001 charset=alnum>`. Beim Export der Testfälle wird daraus eine echte Zeichenkette der angegebenen Länge; derselbe Platzhalter ergibt immer dieselbe Zeichenkette. In der Oberfläche und in der Modelldatei bleibt der Platzhalter stehen.
- Für ausgeschriebene Langwerte gelten zwei Grenzen: Ein Wert mit mehr als 1 Million Zeichen bleibt auch im Export als Platzhalter stehen. Haben alle Langwerte eines Exports zusammen mehr als 50 Millionen Zeichen, bricht der Export mit einer Meldung ab; verwenden Sie dann weniger oder kürzere Langwerte. Jeder Testfall zählt einzeln, auch wenn derselbe Wert mehrfach vorkommt.

### 8.6 Weitere Exportformate

Über **"Export"** in der Generierungsübersicht stehen neben CSV, Excel und JSON weitere Formate bereit, gruppiert nach Zweck:

| Gruppe | Format | Inhalt |
|---|---|---|
| Automatisierung | **Gherkin (DE/EN)** | `.feature`-Datei mit Szenariogrundriss und Beispieltabelle; Schritte mit Platzhaltern, Ergebniskategorien als "Dann"-Schritte |
| Automatisierung | **pytest** | `.py`-Datei mit `@pytest.mark.parametrize`; Ergebniskategorien als `expected_...` mit Prüfung, Negativtests mit Marker `negative` (siehe unten) |
| Automatisierung | **Robot Framework** | `.robot`-Datei als datengetriebener Test (`Test Template`, eine Zeile je Testfall) |
| Automatisierung | **JSON (data-driven)** | Liste von Objekten, eins je Testfall, z. B. für `test.each` oder JUnit 5 |
| Testmanagement | **Xray (Jira)** | CSV nach dem Xray-Testimport, ein Testfall je Zeile |
| Testmanagement | **TestRail** | CSV, ein Testfall je Zeile |
| Testmanagement | **Azure DevOps** | CSV nach "Bulk import" der Azure Test Plans, jeder Schritt eine Zeile; die Spalte ID bleibt leer (neue Testfälle) |
| Dokumentation | **Markdown** | Tabelle für Wikis und Pull Requests |

Alle Formate verwenden die Testfallnamen (6.12), kennzeichnen Fehlerwerte (8.4) und schützen Tabellenformate gegen Formel-Injektion.

**pytest-Datei:** Eingabekategorien werden zu Parametern, Ergebniskategorien zu `expected_<Kategorie>`. Die einzige Stelle zum Ausfüllen ist die Funktion `run_system_under_test(...)`: Sie ruft das System unter Test mit den Eingaben auf und gibt die tatsächlichen Ergebnisse als Dictionary `{Ergebniskategorie: Wert}` zurück. Der Test vergleicht jedes Ergebnis mit dem erwarteten Wert; ist für einen Testfall kein Ergebnis eingetragen, entfällt dieser Vergleich. Solange die Funktion nicht ausgefüllt ist, werden die Tests übersprungen. Testfälle mit Fehlerwert tragen den Marker `negative`: `pytest -m negative` führt nur die Negativtests aus, `pytest -m "not negative"` nur die positiven. Registrieren Sie den Marker in der `pytest.ini` (`markers = negative: Test mit Fehlerwert`), sonst gibt pytest eine Warnung aus.

---

## 9. Datenklassen

### 9.1 System-Datenklassen

G.R.E.A.T. liefert vordefinierte Datenklassen (Äquivalenzklassen) für häufige Testparameter:

| Datenklasse | Inhalt |
|-------------|-------|
| **Text – Grenzwerte & Sonderzeichen** | Leerer Text, Leerzeichen, sehr lange Texte, Sonderzeichen, Umlaute und Zeichen, die Systeme oft zum Absturz bringen |
| **Zahlen – Grenzwerte & Sonderwerte** | 0, -1, 1, Extremwerte wie -2147483648, Gleitkomma- und Sonderwerte |
| **Datum – Grenzwerte** | Schaltjahr, ungültige Daten, sehr alte und sehr ferne Daten |
| **E-Mail – Gültige Beispiele** | Gültige Adressen für Positivtests, z. B. mit Plus-Zeichen oder Subdomain |
| **E-Mail – Ungültige Beispiele** | Ungültige Adressen für Negativtests, z. B. ohne Domain oder ohne @ |
| **Wahrheitswerte – Alle Varianten** | Übliche Schreibweisen von wahr/falsch inklusive Randfälle |
| **URLs – Grenzwerte** | URL-Eingaben für Sicherheits- und Validierungstests |
| **Passwörter – Schwache Beispiele** | Häufige schwache Passwörter und Randfälle für Passwortfelder |

Die Werte übernehmen Sie mit **"Datenklasse anwenden"** in eine Kategorie (9.3).

System-Datenklassen und die Knoten eines importierten System-Katalogs (z. B. BugMagnet) ändern und löschen nur Admins; Editoren nutzen sie lesend. Eigene Datenklassen und Datenknoten importieren Sie als JSON-Datei bis 5 MB.

### 9.2 Eigene Datenklassen

Erstellen Sie eigene Datenklassen in der **Datenklassen-Ansicht** (`/dataclasses`). Eine Datenklasse ist eine benannte Menge von Werten, die in mehreren Projekten wiederverwendbar ist.

### 9.3 Datenklassen in Projekten verwenden

Beim Anlegen einer Kategorie können Sie eine bestehende Datenklasse als Vorlage verwenden. Alle Werte der Datenklasse werden automatisch als Werte der Kategorie angelegt.

---

## 10. Einstellungen

### 10.1 Erscheinungsbild (Themes)

![Theme-Auswahl](./screenshots/09-01-themes.png)

G.R.E.A.T. unterstützt mehrere Themes. Alle haben dieselbe Gestaltung (Seitenleiste, Karten, Icon-Kacheln) und sind in allen Menüs und Dialogen gut lesbar (Kontrast nach WCAG AA, automatisch geprüft):

| Theme | Beschreibung |
|-------|-------------|
| **Normal (Graphit)** | Standard: dunkler Graphit-Hintergrund, helle Schrift, blauer Akzent |
| **Hell** | Heller Hintergrund, weiße Karten, dunkle Schrift, blauer Akzent |
| **Dunkel** | Tiefschwarzer Hintergrund, blauer Akzent |
| **Steampunk** | Braun/Gold in Steampunk-Ästhetik |
| **Regenbogen** | Helles Theme mit pinken/lila Akzenten |
| **Heavy Metal** | Schwarz/Rot |
| **System (OS)** | Folgt der Betriebssystem-Einstellung: Hell bei Light-Mode, Dunkel bei Dark-Mode |

Die Auswahl wird automatisch im Browser gespeichert (localStorage).

**System (OS):** Nutzt `prefers-color-scheme` des Browsers/Betriebssystems. Ändert sich die Systemeinstellung, passt sich G.R.E.A.T. automatisch an.

### 10.2 Maximale Anzahl Testfälle

Standardmäßig werden maximal **1000 Testfälle** pro Generierung erzeugt. Dies verhindert unbeabsichtigte Ressourcen-Explosion bei großen Testräumen.

**Konfiguration:**
- In den Einstellungen als Karte einsehbar und änderbar
- Backend: Umgebungsvariable `GREAT_MAX_TESTCASES`
- Ein expliziter `limit`-Parameter in der Generierungsanfrage kann den Wert nur verkleinern; ein größeres `limit` wird auf die Obergrenze begrenzt (mit Warnung)

### 10.3 Datensicherung

In den Einstellungen finden Sie die Option zur **Datenbank-Sicherung**. Dies erstellt einen JSON-Export aller Projekte, Kategorien, Werte, Regeln und Testfälle.

> **Nur für Administratoren:** Sicherung, Wiederherstellung und das Zurücksetzen der Datenbank betreffen alle Projekte. Editoren und Viewer sehen in den Einstellungen stattdessen einen Hinweis; einzelne Projekte geben sie über **"Modell exportieren"** weiter (2.4).

**Sicherungsoptionen:**
- **Unverschlüsselt:** Herunterladen ohne Passwort (schnell, für lokale Sicherung)
- **Verschlüsselt:** Passwort eingeben für AES-128-Verschlüsselung (empfohlen für externe Speicherung); das Passwort muss mindestens 8 Zeichen haben

**Bestätigung mit dem Anmeldepasswort:** Wiederherstellen und Zurücksetzen ersetzen alle Daten. Beides führt G.R.E.A.T. erst aus, wenn Sie Ihr eigenes Anmeldepasswort eingeben (Feld unter der Dateiauswahl bzw. im Dialog "Datenbank zurücksetzen"). Per API: Formularfeld `current_password` bei `POST /backup/restore`, JSON `{"current_password": "..."}` bei `POST /backup/reset`; ohne oder mit falschem Passwort antwortet der Server mit 403.

**Was wird gesichert:**
- Alle Projekte, Kategorien, Werte (inkl. Risiko-Gewichtung, Default-Markierung, Fehlerwerte)
- Alle Regeln (Abhängigkeiten, Verbote, Kombinieren)
- Alle Generierungen und Testfälle
- Benutzerdefinierte Datenklassen
- Hierarchische Datenknoten
- Entscheidungstabelle-Constraints
- Projektinformationen und Dateianhänge (2.5)

**Datenklassen und Datenknoten** gelten für alle Projekte. Die Sicherung enthält sie genau einmal, auch wenn es kein Projekt gibt. Beim Wiederherstellen werden sie mit den vorhandenen zusammengeführt: Ein Datenknoten mit gleichem Namen an gleicher Stelle wird weiterverwendet und um fehlende Werte und Unterknoten ergänzt. Ebenso wird eine Datenklasse mit gleichem Namen weiterverwendet und um fehlende Werte ergänzt; vorhandene Werte und der Wertetyp bleiben, System-Datenklassen bleiben unverändert. Ältere Sicherungen, die diese Daten noch je Projekt enthalten, lassen sich weiter einlesen; auch dort entsteht jeder Knoten und jede Datenklasse nur einmal.

**Was wird NICHT gesichert:**
- **Benutzer und Passwörter:** Aus Sicherheitsgründen werden keine Benutzerdaten oder Passwörter gesichert. Nach dem Wiederherstellen müssen Sie sich mit bestehenden Accounts anmelden.
- **System-Datenklassen:** Vordefinierte System-Datenklassen (Grenzwerte für Text, Zahlen, Datum usw.) werden nicht gesichert. Sie werden automatisch beim nächsten Start neu angelegt.
- **System-Datenknoten:** Vordefinierte System-Datenknoten werden nicht gesichert.

> **Tipp:** Vor dem Zurücksetzen der Datenbank (s. 2.3) immer eine Sicherung erstellen.
> **Hinweis:** Verschlüsselte Sicherungen können nur mit dem korrekten Passwort wiederhergestellt. Bei Verlust des Passworts sind die Daten nicht wiederherstellbar.

### 10.4 Updates

Unter **Einstellungen → Updates** (nur Admins) legst du fest, ob und wie G.R.E.A.T. nach neuen Versionen sucht:

| Einstellung | Wirkung |
|-------------|---------|
| **Aus** | Es wird nicht nach Updates gesucht. |
| **Nur prüfen und melden** (Standard) | Neue Versionen werden angezeigt (Seitenleiste: Punkt an "Einstellungen"); installiert wird erst, wenn du es auslöst. |
| **Automatisch installieren** | Neue Versionen werden beim Start geladen, mit automatischer Sicherung, und beim nächsten Start eingespielt. |
| **Beim Start auf Updates prüfen** | Prüfung bei jedem Start im Hintergrund. |
| **Vorabversionen anbieten** | Auch Pre-Releases werden angeboten. |

**Ablauf einer Installation**

1. **"Version … installieren"** wählen.
2. G.R.E.A.T. fragt, ob vorher eine **Sicherung** erstellt werden soll (empfohlen). Sie landet im Ordner `backups/` des Programmverzeichnisses: eine Datensicherung (wie 10.3) und bei SQLite zusätzlich eine Kopie der Datenbankdatei. Beide sind **unverschlüsselt**; unter Linux/macOS sind sie nur für den Besitzer lesbar, unter Windows gelten die Rechte des Programmordners. Bewahren Sie den Ordner `backups/` entsprechend geschützt auf und löschen Sie alte Sicherungen, die Sie nicht mehr brauchen.
3. Das Update wird geladen und seine **Signatur** geprüft. Nur Pakete, die mit dem Schlüssel des Projekts signiert sind, werden installiert.
4. **"Jetzt neu starten"**: G.R.E.A.T. beendet sich, `Start.bat` bzw. `Start.sh` spielt das Update ein, aktualisiert die Pakete und startet neu. Die Seite lädt danach von selbst neu.

**Deine Daten bleiben erhalten:** Datenbanken (`*.db`), Sitzungsschlüssel (`jwt_secrets.json`), der Schlüssel für gespeicherte API-Keys (`great_secret.key`), `.env`, die Ordner `backups/` und `updates/` werden nie überschrieben. Die vorherigen Programmdateien liegen unter `updates/previous/`; schlägt das Einspielen fehl, wird automatisch die alte Version wiederhergestellt.

**Git-Klon:** Ist G.R.E.A.T. per `git clone` installiert, zeigt der Updater neue Versionen nur an. Aktualisieren mit `git pull` und G.R.E.A.T. neu starten.

> **Für Release-Verantwortliche:** Ein Release ist nur installierbar, wenn es die Dateien `great-<version>.zip` und `great-<version>.zip.sig` enthält. Einmalig `python tools/make_release.py keygen` ausführen (der private Schlüssel liegt danach unter `~/.great/` und gehört nicht ins Repository), dann je Release `python tools/make_release.py build <version>` und die beiden Dateien mit `gh release upload` an das Release hängen.

### 10.5 KI-Anbindung

Die KI-Anbindung (Anbieter, Freigaben, Kostenbremse, Agenten-Kette und Prompts) richtet ein Admin unter **Einstellungen** ein. Sie ist zusammen mit der Anforderungs-Analyse in **Kapitel 11** beschrieben (11.2 und 11.3).

---

## 11. KI-Anforderungs-Analyse

Mit einem angebundenen KI-Modell leitet G.R.E.A.T. aus Anforderungen (User Storys, Spezifikationen, Gherkin-Szenarien, Tabellen) Vorschläge für **Kategorien, Werte und Unterklassen**, **Constraints** und eine **Entscheidungstabelle** ab. Die KI schlägt nur vor: Sie prüfen jeden Vorschlag einzeln, und nur Angenommenes gelangt ins Projekt. Jeder Vorschlag nennt die Textstelle, auf die er sich stützt; diese Herkunft bleibt auch im Projekt erhalten.

### 11.1 Überblick und Ablauf

| Schritt | Wer | Wo |
|---|---|---|
| 1. KI-Modell anbinden und freigeben | Admin | Einstellungen → KI-Anbindung (11.2) |
| 2. Agenten-Kette und Prompts anpassen (optional) | Admin | Einstellungen → Agenten-Kette (11.3) |
| 3. Analyse anlegen, Anforderungen importieren, zusammenfassen oder zerlegen | Editor | Anforderungs-Analyse (11.4) |
| 4. KI-Analyse starten und Kategorien, Werte, Unterklassen prüfen | Editor | Funkel-Symbol an der Anforderung, Laufseite (11.5) |
| 5. Regeln ableiten: Constraints und Entscheidungstabelle prüfen | Editor | Laufseite → Regeln ableiten (11.6) |
| 6. Ins Projekt übernehmen | Editor mit Schreibrecht im Projekt | Laufseite → Übernehmen … (11.7) |
| 7. Herkunft nachvollziehen | alle mit Projektfreigabe | Projekt → Herkunft (11.8) |

Viewer sehen Analysen, Läufe und Vorschläge, ändern aber nichts. Benutzer hinterlegen keine eigenen API-Keys; welche Anbieter sie nutzen dürfen, legt der Admin fest.

### 11.2 KI-Anbindung einrichten (Admin)

Unter **Einstellungen → KI-Anbindung** bindet ein **Admin** ein oder mehrere KI-Modelle an. Andere Rollen sehen diesen Bereich nicht.

**Anbieter:** OpenAI, Azure OpenAI, Anthropic (Claude), Google Gemini, Mistral sowie **Lokal / OpenAI-kompatibel** (z. B. Ollama, LM Studio, vLLM im eigenen Netz). Je Anbieter tragen Sie einen Anzeigenamen, das Modell (bei Azure den Deployment-Namen), bei Bedarf eine URL und den API-Key ein. Bei Azure und lokalen Servern ist die URL Pflicht, bei lokalen Servern ist der Key optional. **Ziel-URL:** Lokale Modelle auf demselben Rechner erreichen Sie über `localhost` (z. B. `http://localhost:11434/v1`). Adressen im internen Netz (z. B. `192.168.x.x`, `10.x.x.x`, Link-Local) sowie `localhost` für Cloud-Anbieter lehnt G.R.E.A.T. ab, bis ein Admin sie mit der Umgebungsvariable `GREAT_AI_ALLOW_PRIVATE_URLS=1` freigibt (z. B. für Ollama auf einem Server im LAN). Aendern Sie URL oder Anbieter, geben Sie den API-Key erneut ein; der gespeicherte Key geht nicht ungefragt an ein neues Ziel.

**Temperatur:** Bestimmt, wie stark die Antworten der KI streuen. Standard ist **0,2**: niedrig, damit wiederholte Läufe möglichst ähnlich ausfallen. Erlaubt sind 0 bis 2, bei Anthropic 0 bis 1. Ein **leeres Feld** schickt keine Temperatur mit, dann gilt der Standard des Anbieters. Das ist nötig, wenn ein Modell keine Temperatur annimmt (manche Reasoning-Modelle melden sonst einen Fehler; „Verbindung testen“ zeigt das). Die Temperatur gilt für alle Aufrufe dieses Anbieters und geht in den Fingerabdruck der Kette ein (siehe „Wiederholbarkeit“ in 11.5).

**API-Keys:** Der Key wird verschlüsselt gespeichert und danach nie wieder angezeigt, nur ein Hinweis auf die letzten vier Zeichen (z. B. `Key …WXYZ`). Beim Bearbeiten bleibt ein leeres Key-Feld unverändert; "Gespeicherten Key entfernen" löscht ihn. Der Schlüssel liegt in der Datei `great_secret.key` neben der Datenbank (oder in der Umgebungsvariable `GREAT_SECRET_KEY`). Geht diese Datei verloren, müssen die Keys neu eingegeben werden. Die Datensicherung enthält die KI-Anbindung nicht; "Datenbank zurücksetzen" entfernt sie.

**Datenschutz-Freigabe:** Ein Anbieter wird erst für Analysen genutzt, wenn Sie **"Für Analysen freigeben"** ankreuzen. Bei Cloud-Anbietern weist der Dialog darauf hin, dass Anforderungstexte die Installation verlassen. "Verbindung testen" funktioniert auch ohne Freigabe; dabei wird nur ein kurzer Testtext gesendet.

**Wer darf was nutzen:** "Alle Benutzer" macht den Anbieter für alle Editoren und Viewer verfügbar. Ohne diesen Haken wählen Sie die Benutzer einzeln aus. Admins dürfen jeden freigegebenen Anbieter nutzen. Benutzer hinterlegen keine eigenen Keys.

**Verbindung testen:** Schickt eine kurze Anfrage und zeigt das Ergebnis mit Token-Verbrauch oder eine verständliche Fehlermeldung (z. B. "API-Key prüfen", "Modell oder URL nicht gefunden", "Anbieter nicht erreichbar").

**Kostenbremse:** Höchstzahl an Tokens je Analyse und je Monat (alle Benutzer zusammen); `0` bedeutet keine Grenze. Darunter steht der Verbrauch im laufenden Monat.

**Aufrufprotokoll:** Jeder KI-Aufruf mit Zeitpunkt, Benutzer, Anbieter, Modell, Zweck, Tokens und Ergebnis. Inhalte (Anforderungstexte, Antworten) werden nicht protokolliert.

### 11.3 Agenten-Kette und Prompts

**Agenten-Kette:** Die Analyse ist ein Dialog mehrerer KI-Rollen. Standard: **Analyst** (erstellt den Entwurf) → **Kritiker** (prüft ihn) → **Zusammenführer** (liefert das bereinigte Ergebnis als JSON). Unter **Einstellungen → Agenten-Kette** können Admins Schritte hinzufügen (z. B. einen zweiten Kritiker als Fachexperten), verschieben, entfernen und je Schritt eine Bezeichnung, einen eigenen Anbieter und die maximale Antwortlänge festlegen. Regeln: Die Kette beginnt mit einem Analysten, enthält mindestens einen Kritiker und endet mit einem Zusammenführer; höchstens 10 Schritte.

Es gibt **vier Ketten**, oben in der Karte umschaltbar: **Kategorien und Werte** (erster Schritt der Analyse), **Regeln und Entscheidungstabelle** (zweiter Schritt, „Regeln ableiten“), **Review** (KI-Review im Bereich Reviews, 12.3) und **Zerlegen** (Story-Splitting: zerlegt eine große User Story nach bekannten Mustern in kleinere, mit INVEST-Bewertung vorher und nachher). Alle haben eigene Schritte, Anbieter und Prompts und werden getrennt gespeichert oder zurückgesetzt.

**Prompts:** Jeder Schritt hat einen deutschen und einen englischen Prompt; verwendet wird der Prompt in der Sprache der Analyse. "Standard-Prompt einsetzen" holt den mitgelieferten Text zurück, "Standard wiederherstellen" setzt die ganze Kette zurück. Platzhalter werden beim Ausführen ersetzt:

| Platzhalter | Inhalt |
|---|---|
| `{anforderung}` | der zu analysierende Anforderungstext (muss in mindestens einem Prompt vorkommen) |
| `{datenklassen}` | Katalog der Datenklassen (Pfad: Werte) als Ideengeber für Fehler- und Grenzwerte, gekürzt |
| `{entwurf}` | letzter Entwurf (Ergebnis des letzten Analysten oder Zusammenführers) |
| `{kritik}` | Kritik seit dem letzten Entwurf |
| `{verlauf}` | bisheriger Dialog aller Schritte |
| `{sprache}` | Sprache der Antwort (Deutsch oder English) |
| `{kategorien}` | geprüfte Kategorien und Werte mit Unterklassen (nur Regel-Kette; muss dort in mindestens einem Prompt vorkommen) |
| `{kriterien}` | Prüfkriterien mit Schlüssel und Erklärung: ISO 29148, bei User Stories zusätzlich INVEST (nur Review-Kette; muss dort vorkommen) |
| `{badwords}` | in der Anforderung gefundene Bad-Words und die aktive Bad-Word-Liste (nur Review-Kette) |
| `{checkliste}` | aktive Punkte der Checkliste (nur Review-Kette) |
| `{muster}` | Muster zum Zerlegen von User Stories mit Schlüssel und Erklärung; vom Nutzer vorgegebene Muster stehen vorne (nur Kette „Zerlegen“; muss dort vorkommen) |
| `{invest}` | INVEST-Kriterien mit Schlüssel und Erklärung (nur Kette „Zerlegen“) |

Unbekannte Platzhalter werden beim Speichern gemeldet. Andere geschweifte Klammern, etwa ein JSON-Beispiel im Prompt, bleiben unverändert.

**Probelauf:** Führt die Kette im angezeigten Stand (auch ungespeichert) mit einem kurzen Beispieltext und einem freigegebenen Anbieter aus und zeigt die Antwort jedes Schritts, den Token-Verbrauch und das Ergebnis. Bei Cloud-Anbietern fragt G.R.E.A.T. vorher nach. Die Token-Grenze je Analyse gilt für die ganze Kette. Für die Regel-Kette geben Sie zusätzlich die Kategorien und Werte ein, je Zeile etwa „- Ziel: Inland | EU“.

### 11.4 Anforderungen sammeln

Unter **Anforderungs-Analyse** in der Seitenleiste sammeln Sie die Anforderungen, aus denen die KI später Testvorschläge ableitet. Admins und Editoren legen Analysen an und bearbeiten sie, Viewer sehen sie. Titel, Beschreibung und Sprache ändern und die Analyse löschen darf nur, wer sie angelegt hat, oder ein Admin.

**Neue Analyse:** Titel und Sprache der Analyse (Deutsch oder Englisch) festlegen. Die Sprache bestimmt später, in welcher Sprache die KI antwortet.

**Zum Ausprobieren:** Die drei Beispiel-Analysen (1.5) zeigen eine User Story mit Akzeptanzkriterien, eine Given/When/Then-Feature-Datei und einen Prosatext mit ATDD-Tabelle. Öffnen Sie eine davon, wählen Sie die Anforderung aus und starten Sie die Analyse.

**Anforderungen übernehmen:**
- **Text einfügen:** als eine Anforderung, je Absatz eine Anforderung oder nach Markdown-Überschriften (`#`, `##`).
- **Datei importieren** (höchstens 10 MB) mit der Aufteilung **Automatisch**, **Als eine Anforderung** oder **Je Absatz**:

| Format | Automatisch |
|---|---|
| `.txt` | ganzer Text |
| `.md` | nach Überschriften, Unterkapitel als Unterpunkte |
| `.feature` | Feature → Regel → Szenarien (Gherkin, deutsch und englisch) |
| `.docx` | nach Überschriften (Formatvorlagen „Überschrift 1, 2, …“); Tabellenzeilen als „Zelle \| Zelle“ |
| `.pdf` | ganzer Text mit Seitenangabe; nur PDFs mit Text, keine eingescannten Dokumente |
| `.csv`, `.xlsx` | je Zeile eine Anforderung; Spalten wie *ID/Schlüssel*, *Titel/Zusammenfassung*, *Beschreibung* und *Epic/Parent* werden erkannt, weitere Spalten als „Spalte: Wert“ angehängt; Zeilen mit gleichem Epic werden gruppiert |

Jede Anforderung behält ihre **Herkunft** (Dateiname und Stelle, z. B. „Zeile 5“, „Seite 2“ oder „Szenario: …“).

**Zusammenfassen:** Mehrere Anforderungen derselben Ebene ankreuzen, einen Titel eingeben, **Zusammenfassen**. Es entsteht eine Story mit den gewählten Anforderungen als Unterpunkten.

**Zerlegen:** Schere-Symbol bei einer Anforderung ohne Unterpunkte. An jeder Trennstelle eine eigene Zeile mit `---` einsetzen oder **Nach Absätzen trennen** wählen. Die Teile werden Unterpunkte; der Text selbst bleibt unverändert (Änderungen vorher über **Bearbeiten**).

**Mit KI zerlegen:** Das Baum-Symbol an einer Anforderung mit Text legt eine Zerlegung im Story-Splitting an (12.7): Die KI schlägt kleinere User Stories vor. Anders als die Schere ändert das die Analyse nicht; angenommene Teil-Stories lassen sich später zurück übernehmen.

**Gruppe auflösen** holt die Unterpunkte eine Ebene nach oben; eine Gruppe ohne eigenen Text entfällt dabei. Mit den Pfeilen ändern Sie die Reihenfolge, mit **Bearbeiten** Titel, Kennung und Text.

### 11.5 Kategorien und Werte analysieren

**KI-Analyse einer Anforderung:** Funkel-Symbol bei einer Anforderung mit Text (bei einer Gruppe werden ihre Unterpunkte mitgeschickt). Stehen zusammengehörige Teile in getrennten Anforderungen, etwa Story, Akzeptanzkriterien und Tariftabelle, kreuzen Sie diese an und wählen **KI-Analyse der Auswahl**: Alle gewählten Anforderungen gehen dann mit ihrer Überschrift in **einen** Lauf. Nur so sieht die KI z. B. die Gewichtsbereiche aus der Tariftabelle und kann dafür Grenzwerte vorschlagen. Anbieter wählen; bei einem Cloud-Anbieter bestätigen Sie vorher, dass der Text an ihn gesendet werden darf. Ist kein Anbieter für Sie freigegeben, steht dort ein Hinweis. Die Analyse läuft im Hintergrund über die Agenten-Kette (11.3); je Analyse läuft immer nur ein Lauf gleichzeitig. Die Laufseite zeigt einen **Fortschrittsbalken** je Schritt der Kette mit Laufzeit und verbrauchten Tokens und aktualisiert sich selbst; Sie können die Seite verlassen, der Lauf geht weiter. Die Dauer hängt fast nur an der Menge Text, die die KI erzeugt; die Standard-Prompts verlangen deshalb knappe Antworten und kompaktes JSON. Bricht ein Lauf mit **„an der Token-Grenze abgeschnitten“** ab, war die Antwort länger als erlaubt: Lauf neu starten oder in der Agenten-Kette die maximale Antwortlänge des Schritts erhöhen.

**Laufseite in Schritten:** Oben führt eine Schrittleiste durch den Lauf: **1 Prüfen**, **2 Baum**, **3 Regeln**, **4 Übernehmen**; rechts daneben der **KI-Dialog**. Ein Haken zeigt, dass ein Schritt erledigt ist (z. B. keine offenen Vorschläge mehr). Mit den Knöpfen unten oder den Pfeiltasten in der Leiste wechseln Sie den Schritt; jeder Schritt hat eine eigene Adresse und lässt sich als Lesezeichen merken. Lange Spalten scrollen in sich, die Seite bleibt kurz. Offene Fragen der KI stehen aufklappbar über dem Ergebnis.

Im Schritt **Prüfen** erscheint das Ergebnis in zwei Spalten:
- **Links** der analysierte Text. Die Stellen, auf die sich die Vorschläge berufen, sind markiert. Ein Klick auf einen Vorschlag hebt seine Belegstelle hervor.
- **Rechts** die vorgeschlagenen **Kategorien** mit ihren **Äquivalenzklassen** (gültig, ungültig) und **Grenzwerten** (innerhalb, außerhalb). Unterscheidet die Anforderung innerhalb eines Werts weiter, schlägt die KI **Unterklassen** vor (Verfeinerung, z. B. „bis 20 kg“ → „bis 5 kg“); sie stehen eingerückt unter ihrem Wert. Jeden Vorschlag einzeln **annehmen**, **ablehnen**, **bearbeiten** oder wieder auf offen setzen, oder alle auf einmal mit **Alle annehmen**, **Alle ablehnen** und **Zurücksetzen** über der Liste. Wer eine Kategorie oder einen Wert annimmt, nimmt die noch offenen Werte und Unterklassen darunter mit an (bereits abgelehnte bleiben abgelehnt) und alles darüber ebenfalls; wer eine Kategorie oder einen Wert ablehnt, lehnt alles darunter mit ab. Kategorien lassen sich über den Pfeil zuklappen; dann steht dort nur, wie viele Werte angenommen und offen sind. Gleichnamige Kategorien der KI sind bereits zusammengeführt, doppelte Werte entfernt.

**Prüfung nachvollziehbar machen:**
- **Wer hat geprüft?** Fahren Sie über die Knöpfe eines angenommenen oder abgelehnten Vorschlags; dort steht, wer ihn wann geprüft hat. Auf „offen“ zurückgesetzte Vorschläge verlieren diesen Nachweis.
- **Ablehnungsgrund (optional):** Bei abgelehnten Vorschlägen erscheint der Knopf **Grund**. Wählen Sie per Schnellwahl **falsch**, **doppelt**, **nicht relevant** oder **Quelle fehlt** und ergänzen Sie bei Bedarf eine Notiz. Der Grund lässt sich jederzeit ändern oder entfernen; nimmt man den Vorschlag später doch an, verfällt er.
- **Alle annehmen mit Rückfrage:** Gibt es Vorschläge ohne Beleg im Anforderungstext, fragt G.R.E.A.T. nach. **Nur belegte annehmen** lässt die unbelegten offen, damit Sie sie einzeln prüfen; **Trotzdem alle annehmen** nimmt alle an.
- **Annahmequote:** Unter der Überschrift der Vorschläge steht, wie viel Prozent der geprüften Vorschläge angenommen wurden, und welche Ablehnungsgründe wie oft vorkamen. Eine niedrige Quote oder häufige Gründe wie „falsch“ zeigen, wo Prompts der Agenten-Kette nachgeschärft werden sollten.

**Äquivalenzklassen und Grenzwerte getrennt:** Je Kategorie stehen zwei Gruppen untereinander, weil sie verschiedenen Zwecken dienen und nicht vermischt werden dürfen:
- **Äquivalenzklassen** (gültige und ungültige Klassen, z. B. „über 0 bis 2 kg“, „leer“, „keine Zahl“) bilden die **fachlichen Kombinationen** („Land X mit Gewicht Y ergibt Porto Z“). Nur sie gehen in den Regel-Lauf und ins Projekt für die Kombinationen.
- **Grenzwerte** (z. B. 0 kg, 0,01 kg, 2 kg, 2,01 kg) prüfen, ob die **Wertebereiche** im Testobjekt richtig gesetzt sind, jeweils **innerhalb** oder **außerhalb** des Bereichs. Die KI schlägt sie nur vor, wenn die Anforderung Bereiche nennt (Zahlen, Beträge, Zeiten, Datumswerte, Textlängen, Mengen). Randwerte wie -1, 0 oder zu hohe Werte gehören hierher.

Liegt ein Wert in der falschen Gruppe, ändern Sie beim **Bearbeiten** die **Art** (gültige/ungültige Klasse, Grenzwert innerhalb/außerhalb). Unterklassen gehören immer zur Gruppe ihres Werts.

**Textstelle nicht wörtlich gefunden** (gelb markiert) bedeutet: Das Zitat, mit dem die KI den Vorschlag begründet, steht so nicht in der Anforderung. Bei der Suche zählen Markdown-Zeichen (`**`, `|`, `#`), Anführungszeichen, ein vorangestellter Verweis wie „AK2:“ und Auslassungen („…“) nicht; steht das Zitat nicht im Text, wohl aber der Wert selbst, wird der Wert markiert. Solche Vorschläge besonders kritisch prüfen; oft hat die KI hier umschrieben oder etwas ergänzt, das nicht gefordert ist. **Offene Fragen** listen, was die KI im Text nicht eindeutig fand. Den vollständigen **KI-Dialog** öffnen Sie oben rechts in der Schrittleiste: je Agent ein aufklappbarer Abschnitt mit Tokens und Laufzeit. Antworten in Markdown erscheinen formatiert (Überschriften, Fettdruck, Listen, Tabellen), JSON eingerückt; **Rohtext** zeigt die unveränderte Antwort.

Im Schritt **Baum** zeigt die **Klassifikationsbaum-Vorschau**, wie der Baum aussähe: angenommene Vorschläge durchgezogen umrandet, offene gestrichelt, ungültige Klassen rot. Ein **Klick auf einen Knoten** schaltet ihn an (annehmen) oder aus (ablehnen); ausgeschaltete Knoten sind grau und durchgestrichen und werden nicht übernommen. „Nur angenommene“ blendet offene und ausgeschaltete aus. Gibt es Grenzwerte, zeigt eine zweite Vorschau **Wertebereiche (Grenzwerte)** das spätere Grenzwert-Projekt.

Jeder Lauf speichert den Text so, wie er analysiert wurde. Wird die Anforderung später geändert oder gelöscht, bleibt der Lauf nachvollziehbar. Unter **KI-Läufe** auf der Seite der Analyse stehen alle Läufe mit Status; Editoren können abgeschlossene Läufe löschen. Bricht ein Lauf ab (z. B. Token-Grenze oder Fehler beim Anbieter), nennt die Laufseite den Schritt und den Grund. Läufe, die bei einem Neustart des Servers noch arbeiteten, gelten als unterbrochen.

**Wiederholbarkeit:** Im Kopf der Laufseite steht, mit welcher Agenten-Kette der Lauf erstellt wurde, z. B. „Kette: Standard (3f9a…)“ oder „Kette: angepasst (…)“. Der Fingerabdruck fasst Schritte, Anbieter, Token-Grenzen, Prompts in der Sprache des Laufs und die Temperatur je Schritt zusammen; gleicher Fingerabdruck heißt gleiche Kette. Wurde die Kette seit dem Lauf geändert, steht dort **„seitdem geändert“**: Ein neuer Lauf kann dann anders ausfallen. Zusätzlich speichert jeder Schritt einen Fingerabdruck seines Prompts. Auch mit gleicher Kette können KI-Antworten von Lauf zu Lauf leicht abweichen. Läufe aus älteren Versionen haben keinen Fingerabdruck.

### 11.6 Regeln und Entscheidungstabelle ableiten

**Regeln ableiten (zweiter Schritt):** Sind Kategorien und Werte geprüft, startet **Regeln ableiten** auf der Laufseite die Regel-Kette. Sie erhält den Text und **nur die angenommenen** Kategorien, Äquivalenzklassen und Unterklassen (keine Grenzwerte); mindestens eine Kategorie mit einem angenommenen Wert ist nötig. Der Regel-Lauf schlägt vor:
- **Constraints:** Verbote („NICHT (Gewicht = über 20 kg UND Ziel = EU)“) und Wenn-dann-Abhängigkeiten („WENN Versandart = Express DANN Ziel = Inland“).
- **Entscheidungstabelle:** **Ursachen** als Ja/Nein-Bedingungen (z. B. „Paket bis 20 kg“, „Ziel Inland“) und **Wirkungen** als Ergebnisse (z. B. „Preis 6,99 EUR“), jeweils mit eigenen Namen – sie müssen nicht zu den Kategorien passen, denn die Entscheidungstabelle wird ein eigenes Projekt. Die Rolle lässt sich umstellen. Dazu die **Regelzeilen** (Ja, Nein oder „–“ = egal je Bedingung, X je eintretender Wirkung) und die **Constraints der Entscheidungstabelle**: **E** (höchstens eine Bedingung ist wahr), **O** (genau eine), **I** (mindestens eine), **R** (die erste verlangt die zweite) und **M** (die erste Wirkung maskiert die zweite).

Im Schritt **Regeln** starten Sie den Regel-Lauf und sehen die bisherigen Regel-Läufe dieses Laufs; **Prüfen** öffnet einen davon. Auch hier wird jeder Vorschlag mit seiner Belegstelle im Text angezeigt; Constraints und Entscheidungstabelle haben je eigene Knöpfe **Alle annehmen**, **Alle ablehnen** und **Zurücksetzen**. Eine angenommene Regelzeile oder ein angenommener Constraint der Entscheidungstabelle nimmt die Ursachen und Wirkungen mit an, die sie verwenden; eine abgelehnte Ursache oder Wirkung lehnt die Regelzeilen und Constraints ab, die sie verwenden. Verweist die KI auf eine Kategorie oder einen Wert, die nicht unter den geprüften sind, steht der Hinweis rot am Vorschlag. Der Regel-Lauf merkt sich die Grundlage (aufklappbar unter dem Text); ändern Sie danach die Prüfung der Werte, starten Sie einfach einen neuen Regel-Lauf. In der Laufliste tragen Regel-Läufe das Kennzeichen **Regeln**.

**Weiter zur Übernahme:** Ist ein Regel-Lauf fertig, steht unter dem Ergebnis die Karte **Regeln geprüft?**. **Weiter zur Übernahme** führt zum Schritt **Übernehmen** des zugehörigen Werte-Laufs, in dem dieser Regel-Lauf schon ausgewählt ist; **Zu den Kategorien und Werten** führt zurück zur Prüfung. Ein Regel-Lauf hat zwei Ziele: Die Constraints gehen mit den Äquivalenzklassen ins Projekt für die fachlichen Kombinationen, die Entscheidungstabelle in ein eigenes Projekt (11.7).

### 11.7 Ins Projekt übernehmen

**Ins Projekt übernehmen:** Eine Anforderung führt so zu bis zu drei Arten von Projekten. Im Schritt **Übernehmen** eines Werte-Laufs gibt es dafür drei Abschnitte, je mit eigenem Ziel (**bestehendes** oder **neues Projekt**):
- **Äquivalenzklassen ins Projekt übernehmen** – das Projekt für die fachlichen Kombinationen.
- **Grenzwerte ins Projekt übernehmen** – **je Wertebereich (Kategorie) ein eigenes Projekt**, z. B. Gewicht, Größe und Lieferdauer getrennt (Vorschlag für den Namen: „… – Grenzwerte Gewicht“). Jede Kategorie mit angenommenen Grenzwerten hat dafür ein eigenes Feld. Werte außerhalb des Bereichs werden nicht erlaubte Werte; Regeln gehen hier nicht mit.
- **Entscheidungstabelle ins Projekt übernehmen** – erscheint, sobald ein Regel-Lauf fertig ist; ein eigenes Projekt (Vorschlag: „… – Entscheidungstabelle“). Jede angenommene Ursache wird eine Ursache-Kategorie mit den Werten „ja“ und „nein“, jede Wirkung eine Wirkungs-Kategorie; die Tabelle nutzt Aktionen (X). Die Regelzeilen werden angehängt, doppelte übersprungen; die Constraints E, O, I, R und M werden angelegt, sofern es sie nicht schon gibt.

**Projektgruppe:** Oben im Schritt ist **„Projekte in eine Projektgruppe aufnehmen“** angekreuzt, vorbelegt mit dem Titel der Anforderung. Alle Projekte, die Sie aus diesem Lauf übernehmen, landen dann zusammen in dieser Gruppe der Projektliste (2.7); gibt es sie noch nicht, wird sie angelegt.

Bei den Äquivalenzklassen gehen wahlweise die angenommenen **Constraints** eines Regel-Laufs dieses Laufs mit. Bevor etwas gespeichert wird, zeigt die **Vorschau**, was entsteht, was es schon gibt und was übersprungen wird. Dabei gilt:
- Gleichnamige Kategorien und Werte (ohne Groß/Klein) werden weiterverwendet, nicht doppelt angelegt. Unterklassen werden Verfeinerungen ihres Werts.
- Ungültige Klassen werden nicht erlaubte Werte. Kategorien ohne Werte der jeweiligen Gruppe werden nicht angelegt; die Herkunft von Grenzwerten vermerkt „Grenzwert“.
- Constraints mit gleichem Inhalt wie ein vorhandener Constraint werden übersprungen. Haben verschiedene Constraints denselben Namen, erhält der Name eine Nummer, z. B. „Kein Tarif (2)“. Constraints, die auf Kategorien oder Werte verweisen, die es im Projekt nicht gibt (etwa von der KI ergänzt), werden übersprungen und in der Vorschau genannt.
- Regel-Läufe aus früheren Versionen, deren Ursachen und Wirkungen Kategorien sind, hängen ihre Entscheidungstabelle weiterhin an das Projekt der Äquivalenzklassen an. Für die neue Form starten Sie einen neuen Regel-Lauf; eine in den Einstellungen angepasste Regel-Kette setzen Sie dazu mit **Standard wiederherstellen** zurück.
- Wiederholtes Übernehmen legt nichts doppelt an. Unter dem Abschnitt stehen die Projekte, in die der Lauf schon übernommen wurde.

Nötig sind Schreibrechte im Zielprojekt; archivierte Projekte sind ausgeschlossen. Ein neues Projekt wird für Sie freigegeben.

### 11.8 Herkunft und Rückverfolgbarkeit

**Herkunft im Projekt (Rückverfolgbarkeit):** Übernommene Kategorien, Werte und Constraints tragen im Projekt ein **Herkunfts-Symbol**. Ein Klick zeigt Anforderung, Analyse, die Textstelle und führt zurück zum Analyselauf. Die Ansicht **Herkunft** (neben Testmodell und Projektinformationen, sobald etwas übernommen ist) listet alle Elemente mit Anforderung und Textstelle, durchsuchbar. Im Projekt gelöschte Elemente bleiben durchgestrichen sichtbar; wird die Analyse gelöscht, bleiben Anforderung und Zitat erhalten.

Die Rückverfolgung geht in beide Richtungen: vom Projektelement zur Textstelle (Symbol, Ansicht **Herkunft**) und vom Analyselauf zu den Projekten (Liste unter **Ins Projekt übernehmen** auf der Laufseite). Die Anforderung selbst behält ihre Herkunft aus dem Import (Datei und Stelle, 11.4).

### 11.9 Datenschutz, Kosten und Grenzen

- **Datenschutz:** Bei einem Cloud-Anbieter verlassen der Anforderungstext und beim Regeln-Ableiten die geprüften Kategorien und Werte die Installation; G.R.E.A.T. fragt vor jedem Lauf nach. Ein lokales Modell (z. B. Ollama im eigenen Netz) hält alle Daten im Haus. Ein Anbieter wird erst genutzt, wenn der Admin ihn freigegeben hat.
- **Protokoll:** Jeder KI-Aufruf wird mit Benutzer, Anbieter, Modell und Tokens protokolliert, ohne Inhalte. API-Keys liegen verschlüsselt in der Datenbank.
- **Kosten:** Jeder Lauf zeigt seinen Token-Verbrauch. Die Kostenbremse begrenzt Tokens je Analyse und je Monat.
- **Datensicherung:** KI-Anbindung, Analysen und die Herkunft der Projektelemente sind nicht Teil der Datensicherung und der Modelldatei; **Datenbank zurücksetzen** löscht sie. Übernommene Kategorien, Werte, Constraints und die Entscheidungstabelle sind normale Projektinhalte und werden mitgesichert.
- **Grenzen:** Ein Lauf analysiert höchstens 100.000 Zeichen; je Analyse läuft immer nur ein Lauf gleichzeitig. Eingescannte PDFs ohne Text werden nicht gelesen (keine Texterkennung). Eine direkte Anbindung an Jira oder andere ALM-Werkzeuge gibt es nicht; nutzen Sie den Excel/CSV-Export dieser Werkzeuge.

### 11.10 Tipps für gute Ergebnisse

- **Klein schneiden:** Kurze, klar abgegrenzte Anforderungen liefern genauere Vorschläge als lange Dokumente. Zerlegen Sie große Storys vor der Analyse (11.4).
- **Grenzen nennen:** Stehen Grenzwerte und Ausnahmen ausdrücklich im Text („bis 20 kg“, „ab 18 Jahren“), findet die KI auch die passenden Grenz- und Fehlerwerte.
- **Kritisch prüfen:** Vorschläge mit **Textstelle nicht wörtlich gefunden** und die **offenen Fragen** zeigen, wo die KI ergänzt oder der Text unklar ist. Klären Sie das mit dem Fachbereich, statt es einfach anzunehmen.
- **Reihenfolge einhalten:** Erst Kategorien und Werte sorgfältig prüfen, dann Regeln ableiten; die Regel-Kette kennt nur Angenommenes.
- **Kette anpassen:** Ein zweiter Kritiker als Fachexperte (11.3) verbessert oft die Ergebnisse. Neue Prompts zuerst mit dem **Probelauf** testen.
- **Testentwurf bleibt Ihre Aufgabe:** Die Vorschläge ersetzen keine Testanalyse. Ergänzen Sie im Projekt fehlende Klassen und Regeln (Kapitel 3 bis 5) und wählen Sie die passende Generierungsstrategie (Kapitel 6).

---

## 12. Reviews (statischer Test)

### 12.1 Überblick

Ein **Review** prüft eine Anforderung, bevor daraus Testfälle entstehen (statischer Test). Fehler, die hier auffallen, kosten am wenigsten. Der Bereich **„Reviews (statischer Test)“** in der Seitenleiste ist unabhängig von Projekten und von der KI-Anforderungs-Analyse.

Er enthält fünf Reiter:

| Reiter | Zweck |
|--------|-------|
| **Reviews** | Anforderungen sammeln und importieren, Bad-Words je Anforderung sehen (12.2), KI-Review (12.3) |
| **Story-Splitting** | Große User Stories mit KI-Hilfe in kleinere zerlegen (12.7) |
| **Schnellprüfung** | Text einfügen, missverständliche Wörter werden markiert (ohne KI) |
| **Bad-Word-Liste** | Wörter und Wendungen, die oft missverstanden werden, mit Hinweis |
| **Checkliste** | Typische Schwachstellen in Anforderungen als Prüfleitfaden |

Beide Listen gibt es je auf Deutsch und Englisch. Sie gelten für die ganze Installation. Lesen und die Schnellprüfung darf jeder angemeldete Nutzer; ändern dürfen Admins und Editoren. Das KI-Review (12.3) nutzt beide Listen.

### 12.2 Reviews anlegen und Anforderungen importieren

Im Reiter **„Reviews“** legen Admins und Editoren mit **„Neues Review“** eine Sammlung von Anforderungen an, die gemeinsam geprüft werden. Titel und Sprache genügen; die Sprache bestimmt, welche Bad-Word-Liste gilt.

Auf der Seite des Reviews fügen Sie Anforderungen hinzu, wie in der Anforderungs-Analyse (11.4): **Text einfügen** (als Ganzes, je Absatz oder nach Überschriften getrennt) oder **Datei importieren** (Text, Markdown, Gherkin, Word, PDF, CSV, Excel). Überschriften ohne eigenen Text werden nicht zu Anforderungen, sondern Teil des Titels, z. B. „Kapitel 2 › Login“.

Für jede Anforderung zeigt G.R.E.A.T.:
- den Text mit **markierten Bad-Words** (Hinweis beim Darüberfahren), ohne KI;
- den **Typ**: **Anforderung** oder **User Story**. User Stories erkennt G.R.E.A.T. am Muster „Als … möchte ich …“ („As a … I want …“); der Hinweis „erkannt“ zeigt das. Stimmt die Erkennung nicht, stellen Sie den Typ um; er gilt dann als „von Hand“ gesetzt. Beim Bearbeiten stellt „automatisch erkennen“ die Erkennung wieder her. Das KI-Review (12.3) bewertet alle Anforderungen nach ISO 29148, User Stories zusätzlich nach INVEST.

Über den Stift ändern Sie Kennung, Titel, Text und Typ; der Papierkorb entfernt eine Anforderung. Das Baum-Symbol an einer User Story legt eine Zerlegung im Story-Splitting an (12.7). Titel, Beschreibung und Sprache eines Reviews ändern und das Review löschen darf, wer es angelegt hat, oder ein Admin. Reviews sind wie Analysen nicht Teil der Datensicherung.

### 12.3 KI-Review

Das **KI-Review** prüft jede Anforderung mit einer eigenen Agenten-Kette **„Review“**: Prüfer → Kritiker → Zusammenführer (anpassbar unter Einstellungen → Agenten-Kette, siehe 11.3). Grundlage sind
- die Merkmale guter Anforderungen nach **ISO/IEC/IEEE 29148** (notwendig, angemessen, eindeutig, vollständig, einzeln, machbar, prüfbar, korrekt, konform) für jede Anforderung,
- zusätzlich **INVEST** (unabhängig, verhandelbar, wertvoll, schätzbar, klein, testbar) für User Stories (Typ siehe 12.2),
- die **Bad-Word-Liste** (mit den bereits gefundenen Stellen) und die **Checkliste** in der Sprache des Reviews.

**Starten:** „KI-Review starten“ prüft alle Anforderungen, der Funken-Knopf an einer Anforderung nur diese. Wählen Sie den Anbieter; bei Cloud-Anbietern bestätigen Sie vorher, dass die Texte die Installation verlassen. Je Anforderung entsteht ein eigener Lauf, die Läufe werden nacheinander abgearbeitet (höchstens 200 je Start). Während das Review läuft, zeigt jede Anforderung ihren Stand: „wartet“, „läuft“, „fertig“ oder „abgebrochen“.

**Ergebnis** („Ergebnis ansehen“):
- **Bewertung:** je Kriterium 1 (nicht erfüllt) bis 5 (voll erfüllt), dazu ein kurzer Gesamteindruck. In der Liste der Anforderungen steht der Mittelwert.
- **Befunde**, nach Schweregrad sortiert (**kritisch**, **hoch**, **mittel**, **niedrig**): Kriterium, Problem, Verbesserungsvorschlag und die zitierte Textstelle, die im geprüften Text markiert wird. Ein Klick auf einen Befund springt zur Stelle. Findet G.R.E.A.T. das Zitat nicht im Text, steht dort „nicht im Text gefunden“ – ein Hinweis auf eine erfundene Angabe.
- **Vorschläge für die Listen:** neue Einträge für Bad-Word-Liste oder Checkliste, die die KI vorschlägt. Admins und Editoren übernehmen einen Vorschlag mit dem Haken, passen ihn vorher mit dem Stift an (z. B. `*` für beliebige Endung) oder verwerfen ihn. Übernommene Einträge stehen in der Liste mit der Herkunft „KI-Vorschlag“ und wirken sofort, auch in der Schnellprüfung. Steht ein Begriff schon in der Liste, ist das vermerkt.
- **Dialog der Agenten:** alle Antworten der Schritte, zum Nachvollziehen.

**Befunde prüfen** wie die Vorschläge der Anforderungs-Analyse (11.5): annehmen, ablehnen (optional mit Grund und Notiz) oder wieder öffnen; gespeichert wird, wer wann geprüft hat. „Alle annehmen“ fragt nach, wenn Befunde ohne Beleg im Text dabei sind. **Angenommene Befunde gehen in den Bericht; der Anforderungstext bleibt unverändert.**

**Bericht:** Auf der Seite des Reviews laden alle Nutzer den Bericht als **Markdown** oder **CSV** herunter (Texte in der Sprache des Reviews). Je Anforderung zählt der jüngste abgeschlossene KI-Review-Lauf.
- **Markdown:** Übersicht aller Anforderungen (Typ, mittlere Bewertung, Zahl der angenommenen Befunde, Bad-Words), danach je Anforderung Text, gefundene Bad-Words, Gesamteindruck, Bewertung je Kriterium und die angenommenen Befunde mit Schweregrad, Zitat, Vorschlag und Prüfnachweis. Anforderungen ohne KI-Review sind vermerkt.
- **CSV** (Semikolon, UTF-8): eine Zeile je angenommenem Befund mit Kennung, Anforderung, Typ, mittlerer Bewertung, Kriterium, Schweregrad, Problem, Vorschlag, Zitat, geprüft von und am – zum Weiterverarbeiten, z. B. als Aufgaben im Ticketsystem.

Offene und abgelehnte Befunde stehen nicht im Bericht; die Zahl noch offener Befunde wird genannt, damit sichtbar ist, dass die Prüfung noch nicht abgeschlossen ist.

### 12.4 Schnellprüfung ohne KI

1. Reiter **„Schnellprüfung“** öffnen und den Text einer Anforderung einfügen.
2. Sprache wählen und **„Text prüfen“** klicken.
3. Gefundene Wörter sind im Text markiert. Fahren Sie mit der Maus darüber, um den Hinweis zu sehen. Darunter steht je Eintrag, wie oft er vorkommt und was besser wäre.

Die Prüfung läuft vollständig in G.R.E.A.T.; der Text verlässt die Installation nicht und wird nicht gespeichert. Ein Treffer ist ein Hinweis, kein Fehler: „schnell“ in „Schnellstart“ ist harmlos, „schnell laden“ ist es nicht.

### 12.5 Bad-Word-Liste

Die Liste enthält Wörter und Wendungen wie „üblich“, „ähnlich“, „so wie bisher“, „vergleichsweise“, „modern“, „benutzerfreundlich“, „ggf.“ oder „usw.“, jeweils mit einem Hinweis, wie es besser geht.

- **\*** am Ende trifft jede Wortendung: „üblich\*“ findet „übliche“ und „üblichen“. Ohne \* zählt nur das ganze Wort, deshalb trifft „gut“ nicht „Gutschein“.
- Groß- und Kleinschreibung spielt keine Rolle; Wendungen aus mehreren Wörtern sind möglich.
- **Aktiv** abschalten nimmt einen Eintrag aus der Prüfung, ohne ihn zu löschen.
- **Herkunft** zeigt, ob ein Eintrag mitgeliefert, selbst angelegt oder (später) von einem KI-Agenten vorgeschlagen wurde.
- **„Standard ergänzen“** fügt mitgelieferte Einträge wieder hinzu, die in der Liste fehlen. Eigene Einträge bleiben erhalten.

### 12.6 Checkliste typischer Schwachstellen

Die Checkliste nennt typische Schwachstellen, zum Beispiel fehlende Fehler- und Ausnahmefälle, unklare Grenzen und Einheiten, eine unvollständige Fallunterscheidung, fehlende Rollen und Rechte, nicht prüfbare Formulierungen oder offene Punkte wie „TBD“. Jeder Punkt hat einen Hinweis, worauf zu achten ist.

Nutzen Sie die Checkliste als Leitfaden für Reviews im Team. Ergänzen Sie Punkte, die in Ihren Projekten immer wieder auffallen; gepflegt wird sie wie die Bad-Word-Liste.

### 12.7 Story-Splitting

Eine User Story, die nicht in eine Iteration passt, lässt sich mit KI-Hilfe in kleinere Stories zerlegen. Jede Teil-Story soll einen eigenen Nutzen haben (ein durchgehender Schnitt, keine technische Schicht), und zusammen decken die Teile die Ausgangs-Story ab.

**Zerlegung anlegen** (Admin, Editor):
- Im Reiter **Story-Splitting** mit **„Neue Zerlegung“** und eingefügtem Text, oder
- in einem Review mit dem Baum-Symbol an einer User Story, oder
- in der Anforderungs-Analyse mit dem Baum-Symbol an einer Anforderung.

Die Zerlegung merkt sich die Quelle und verweist darauf zurück. Optional geben Sie ein oder mehrere **Muster** vor; ohne Auswahl wählt die KI selbst.

**Muster** (nach bekannten Aufteilungsmustern für User Stories, u. a. von Richard Lawrence):

| Muster | Schnitt |
|---|---|
| Workflow-Schritte | je Schritt eines Ablaufs eine Story; zuerst ein schmaler Durchstich von Anfang bis Ende |
| Operationen | je Tätigkeit eine Story, z. B. anlegen, anzeigen, ändern, löschen |
| Varianten von Geschäftsregeln | erst die einfache Regel, weitere Regeln und Ausnahmen in eigenen Stories |
| Datenvarianten | erst eine Datenart, ein Format oder ein Teil der Daten |
| Schnittstellen und Eingabewege | erst ein Kanal, eine Oberfläche oder ein Gerät |
| Einfacher Kern zuerst | die einfachste nützliche Variante zuerst, Ausbau danach |
| Größter Aufwand zuerst | den aufwendigsten oder riskantesten Teil zuerst |
| Nichtfunktionale Anteile später | erst die Funktion, dann Leistung, Sicherheit, Bedienbarkeit |
| Spike | nur wenn Wissen fehlt: zeitlich begrenzte Klärung, danach neu zerlegen |

**Zerlegen:** „Zerlegen“ startet die Agenten-Kette „Zerlegen“ (11.3) mit einem freigegebenen Anbieter; bei Cloud-Anbietern fragt G.R.E.A.T. vorher nach. Der Lauf arbeitet im Hintergrund. Das Ergebnis zeigt:
- **Bewertung der Ausgangs-Story:** Empfehlung, ob zerlegt werden sollte, mit Begründung, und INVEST je Kriterium 1–5.
- **Teil-Stories** als Baum mit höchstens zwei Ebenen (Stories und kleine Stories): Kennung, Muster, Text mit Akzeptanzkriterien, Begründung des Musters, INVEST je Teil (K 4 = Klein 4 von 5) und Abhängigkeiten („Hängt ab von: S1“).
- den **Dialog der Agenten**.

**Prüfen und bearbeiten** (Admin, Editor): Teil-Stories annehmen, ablehnen (optional mit Grund) oder wieder öffnen, einzeln oder mit „Alle annehmen“. Bearbeiten ändert Titel, Text und Muster. Mit den Pfeilen ändern Sie die Reihenfolge, mit den Einrück-Symbolen machen Sie eine Story zur kleinen Story der vorherigen oder umgekehrt; eine Story mit kleinen Stories bleibt oben. Eigene Stories und kleine Stories ergänzen Sie mit „+“; sie gelten als angenommen. Ändern Sie die Ausgangs-Story oder die Muster, starten Sie danach einen neuen Lauf; frühere Läufe bleiben wählbar. Ausgangs-Story, Titel und Muster ändern und die Zerlegung löschen darf, wer sie angelegt hat, oder ein Admin.

**Weiterverwenden:** Unter dem Baum steht die Karte „Weiterverwenden“.
- **Exportieren** (alle Nutzer): Markdown, CSV (Jira) oder JSON, wahlweise nur angenommene oder alle Teil-Stories. Die CSV-Datei (Komma, UTF-8) passt zum Jira-Import: Die Ausgangs-Story wird ein Epic (`Issue Id` E), Stories und kleine Stories werden Stories mit `Parent Id`; das Muster steht in `Labels`. Ordnen Sie die Spalten beim Import in Jira zu.
- **Übernehmen** (Admin, Editor): angenommene Teil-Stories in ein bestehendes oder neues Review oder eine Analyse übernehmen. Im Review werden sie User Stories mit ihrer Kennung (z. B. S2a) und lassen sich dort mit dem KI-Review prüfen (12.3). In der Analyse entsteht ein Baum unter einer Gruppe mit dem Titel der Zerlegung. Ist eine Story nicht angenommen, ihre kleine Story aber schon, rückt die kleine Story eine Ebene hoch.

---

## 13. Benutzer & Rollen

### 13.1 Rollen

| Rolle | Berechtigungen |
|-------|---------------|
| **Admin** | Alles: Benutzer verwalten, Projekte anlegen/löschen, Datenbank resetten |
| **Editor** | Projekte bearbeiten, Kategorien/Werte/Regeln anlegen, generieren, exportieren |
| **Viewer** | Nur lesen: Projekte ansehen, Testfälle exportieren |

### 13.2 Projekt-Freigabe

![Freigaben](./screenshots/11-02-freigaben.png)

Jeder sieht nur die Projekte, die für ihn freigegeben sind. **Admins sehen alle Projekte.**

- Wer ein Projekt anlegt oder als Modelldatei importiert, erhält automatisch die Freigabe **"Bearbeiten"**.
- **"Freigaben"** im Kopf der Projektansicht zeigt, wer Zugriff hat. Admins und Editoren mit der Freigabe "Bearbeiten" können dort Personen hinzufügen, ihre Rolle ändern oder die Freigabe entfernen. Einer anderen Person die Freigabe "Bearbeiten" entziehen oder sie auf "Lesen" herabstufen dürfen nur der Ersteller des Projekts (die älteste Freigabe "Bearbeiten") und Admins; die eigene Freigabe kann jeder entfernen.
- **"Bearbeiten"** erlaubt Änderungen, sofern die Person Editor ist; **"Lesen"** nur das Ansehen und Exportieren. Ein Leser (Rolle Viewer) kann auch mit "Bearbeiten" nichts ändern. Leser sehen auf der Projektseite den Hinweis „Nur Lesezugriff“; Felder und Knöpfe zum Ändern (z. B. Neue Kategorie, Umbenennen, Modell importieren, Neu generieren) sind ausgeblendet oder gesperrt, der Menüpunkt „API-Docs“ fehlt. Scheitert eine Änderung an einer fehlenden Freigabe, nennt der Hinweis den Grund.
- Die **Beispielprojekte** sind für alle Benutzer freigegeben, auch für später angelegte.
- Technische Benutzer (API-Tokens) brauchen ebenfalls eine Freigabe für die Projekte, auf die ihre Pipeline zugreift.

> **Umstellung:** Beim ersten Start mit dieser Version werden alle vorhandenen Projekte einmalig allen bisherigen Benutzern freigegeben (Editoren mit "Bearbeiten", alle anderen mit "Lesen"), damit niemand den Zugriff verliert. Danach steuern Sie die Freigaben gezielt.

### 13.3 Benutzer verwalten

Admins können über die Einstellungen neue Benutzer anlegen, Rollen zuweisen und bestehende Benutzer bearbeiten oder deaktivieren.

### 13.4 Wer hat zuletzt geändert?

Wurde eine Kategorie, ein Wert oder ein Testfall geändert (z. B. umbenannt, Risiko oder Fehlerwert geändert, Wert in einem Testfall angepasst), zeigt G.R.E.A.T. daneben ein kleines **Uhr-Symbol**. Mit dem Mauszeiger darüber (oder per Screenreader) steht dort, **wer** zuletzt geändert hat und **wann**. Elemente, die seit dem Anlegen nicht geändert wurden, haben kein Symbol. In der Liste der Generierungen steht zusätzlich, wer die Generierung erstellt hat (6.14). Wird ein Benutzer gelöscht, bleiben seine Änderungen erhalten; das Symbol nennt dann nur noch den Zeitpunkt.

---

## 14. Tastaturnavigation & Shortcuts

| Tastenkombination | Aktion |
|------------------|--------|
| **F1** | Hilfe öffnen |
| **Strg+K** | Suche in der Seitenleiste (Projekte nach Namen filtern) |
| **Alt+N** | Kategoriebaum: in das Feld für eine neue Kategorie springen |
| **F2** / **Doppelklick** | Ausgewählte Kategorie bzw. ausgewählten Wert umbenennen |
| **Entf** | Ausgewählte Kategorie bzw. ausgewählten Wert löschen (mit Rückfrage) |
| **D** | Kategoriebaum: Default-Wert setzen oder entfernen (Kapitel 3.6) |
| **Strg+Z** | Rückgängig (Kapitel 2.8) |
| **Strg+Y** | Wiederholen (auch **Strg+Umschalt+Z**) |
| **Pfeil nach oben/unten** (Kategoriebaum) | Zur vorigen/nächsten Kategorie bzw. zum vorigen/nächsten Wert wechseln; **Enter** oder **Leertaste** klappt eine Kategorie auf oder zu |
| **Alt+Pfeiltasten** (Kategoriebaum, nach oben/unten) | Fokussierte Kategorie bzw. fokussierten Wert verschieben (Alternative zu Drag & Drop) |
| **Pfeiltasten** | Im Export-Menü zwischen den Formaten wechseln |
| **Enter** | Bestätigen / Kategorie aufklappen |
| **Escape** | Schließen / Abbrechen |
| **Rechtsklick** | Kontextmenü öffnen |
| **Menütaste** oder **Umschalt+F10** | Kontextmenü der fokussierten Kategorie bzw. des fokussierten Werts öffnen; im Menü wählen **Pfeiltasten** den Eintrag, **Enter** führt ihn aus, **Escape** schließt |
| **⋯ (Aktionen)** | Knopf neben jeder Kategorie; öffnet dasselbe Menü wie der Rechtsklick |
| **Ziehen** | Kategorien und Werte sortieren (Kapitel 3.8) |
| **Tab** | Zwischen Elementen navigieren |
| **Enter** oder **Leertaste** (Abdeckungs-Matrix) | Fokussierte Zelle bzw. Kachel öffnen, wie ein Klick |
| **Pfeil nach oben/unten** (Höhen-Griff der Regelgrafik) | Ansicht verkleinern bzw. vergrößern |

Einfache Tasten wie **D** und **Entf** wirken nicht, solange ein Eingabefeld den Fokus hat; dort gehören **Strg+Z** und **Strg+Y** dem Text im Feld.

---

## 15. Glossar

| Begriff | Definition |
|---------|-----------|
| **Bad-Word** | Wort oder Wendung, die oft missverstanden wird, z. B. „üblich“ oder „so wie bisher“ (12.5) |
| **Äquivalenzklasse** | Menge von Eingabewerten, die vom System gleich behandelt werden (ISTQB) |
| **Agenten-Kette** | Folge von KI-Rollen (Analyst, Kritiker, Zusammenführer), die eine Anforderung im Dialog analysieren (11.3) |
| **All Combinations** | Vollständige kartesische Produkt aller Werte |
| **Belegstelle** | Textstelle der Anforderung, auf die sich ein KI-Vorschlag stützt (11.5) |
| **Constraint (Entscheidungstabelle)** | Bedingung zwischen Ursachen bzw. Wirkungen der Entscheidungstabelle (E, O, I, R, M; Kapitel 4.5) |
| **Constraint (logisch)** | Verbot oder Wenn-Dann-Bedingung über beliebig viele Kategorien (Kapitel 5.7) |
| **Boundary Value Analysis (BVA)** | Testtechnik, die die Grenzen von Wertebereichen untersucht |
| **Default-Wert** | Standardwert für Lineare Expansion; pro Kategorie genau einer |
| **Fehlerwert** | Wert mit `allowed=False`; repräsentiert ungültige Eingabe |
| **Herkunft** | Verknüpfung eines Projektelements mit Anforderung und Textstelle, aus der es übernommen wurde (11.8) |
| **Kategorie** | Testparameter; enthält eine Menge möglicher Werte |
| **Kombinatorisches Testing** | Testtechnik, die systematisch Kombinationen von Eingabeparametern untersucht |
| **Lineare Expansion** | Generierungsstrategie (Base Choice): Basistestfall aus den Defaults, je weiterer Wert ein Testfall mit genau einer Abweichung |
| **MC/DC** | Modified Condition/Decision Coverage; Testkriterium für Sicherheitskritische Software |
| **Orakel-Regel** | Regel „WENN Eingaben … DANN Ergebnis = Wert“, die das erwartete Ergebnis jedes Testfalls automatisch füllt (5.8) |
| **Orthogonales Array** | Mathematische Struktur für gleichverteilte Testsätze mit Paar-Abdeckung; in G.R.E.A.T. nicht als eigene Strategie umgesetzt (6.3) |
| **Negativtest** | Testfall mit einem Fehlerwert; prüft, dass das System ungültige Eingaben ablehnt (6.9) |
| **Pairwise Testing** | Testung aller möglichen Paare von Werten (T=2) |
| **Regel** | Beziehung zwischen genau zwei Kategorien: Verbot, Abhängigkeit oder Kombinieren (Kapitel 5) |
| **Regel-Lauf** | KI-Lauf, der aus den angenommenen Werten eines Werte-Laufs Constraints und eine Entscheidungstabelle ableitet (11.6) |
| **Review (statischer Test)** | Prüfung einer Anforderung ohne Ausführung, bevor daraus Testfälle entstehen (Kapitel 12) |
| **Risiko-Gewicht** | Wert 1–10 pro Wert; höher = risikoreicher |
| **Risk-Based Testing** | Teststrategie, die den Fokus auf hochriskante Bereiche legt |
| **Testfall** | Eine konkrete Kombination von Werten aller Kategorien |
| **T-Wise** | Verallgemeinerung von Pairwise auf T-fache Kombinationen |
| **Wert** | Mögliche Eingabe für eine Kategorie |
| **Werte-Lauf** | KI-Lauf, der aus einer Anforderung Kategorien, Werte und Unterklassen vorschlägt (11.5) |

---

## 16. Häufige Fragen (FAQ)

**Warum erscheinen bei All Combinations mehr als 1000 Testfälle nicht?**
Standardmäßig greift ein Limit von 1000 Testfällen pro Generierung. Ändern Sie dies in den Einstellungen oder übergeben Sie einen expliziten `limit`-Parameter.

**Warum ist meine Risikoabdeckung nur 30% bei Pairwise?**
Das ist normal. Pairwise testet nur ~30–50% aller möglichen Kombinationen, deckt aber >95% der paarenweise Fehler ab. Der Prozentsatz bezieht sich auf das All-Combinations-Maximum.

**Wie entferne ich einen Default-Wert?**
Rechtsklick auf den Wert mit ★-Symbol → "✕ Default entfernen".

**Kann ich nach der Generierung noch Werte ändern?**
Nein. Die generierten Testfälle sind fest. Ändern Sie die Werte vor der Generierung oder legen Sie eine neue Generierung an.

**Was bedeutet das ✕-Symbol bei einem Wert?**
Der Wert ist als Fehlerwert markiert (`allowed=False`). Testfälle mit diesem Wert werden ans Ende sortiert und im Export als "Fehlerwert: JA" gekennzeichnet.

**Warum erscheinen Ergebnis-Kategorien nicht in generierten Testfällen?**
Ergebnis-Kategorien (`is_result=True`) sind nicht an der automatischen Generierung beteiligt. Sie dienen der manuellen Eingabe von Erwartungswerten nach der Generierung.

**Wie wechsle ich vom Standardpasswort?**
Nach der Erstanmeldung werden Sie automatisch zur Passwortwechsel-Seite weitergeleitet. Später: Seitenleiste → "Passwort ändern".

**Werden meine Anforderungen an einen Cloud-Dienst geschickt?**
Nur, wenn Sie einen Cloud-Anbieter wählen; G.R.E.A.T. fragt vor jedem Lauf nach. Mit einem lokalen Modell bleiben alle Daten im eigenen Netz (11.9).

**Warum kann ich keine KI-Analyse starten?**
Das Funkel-Symbol erscheint nur für Editoren und Admins bei Anforderungen mit Text oder Unterpunkten. Meldet der Startdialog, dass kein KI-Anbieter für Sie freigegeben ist, muss ein Admin einen Anbieter freigeben und Ihnen zuweisen (11.2).

**Ich habe einen Vorschlag versehentlich übernommen. Was nun?**
Löschen Sie das Element im Projekt wie gewohnt. In der Ansicht **Herkunft** bleibt es durchgestrichen sichtbar, damit nachvollziehbar ist, was übernommen wurde.

---

## 17. API-Einbindung (für Entwickler)

G.R.E.A.T. bietet eine **RESTful API** mit OpenAPI-Dokumentation, die es ermöglicht, das Programm in andere Werkzeuge und Prozesse zu integrieren (z. B. CI/CD-Pipelines, Testmanagement-Systeme, eigene Skripte).

### 17.1 Grundlegendes

| Eigenschaft | Wert |
|-------------|------|
| **Basis-URL** | `http://localhost:8000/api/v1` (empfohlen; `/api/...` bleibt als gleichwertiger Alias) |
| **Anmeldung** | `/auth/*` (ohne `/api`) |
| **OpenAPI-Docs** | `http://localhost:8000/docs` (Swagger UI), `http://localhost:8000/redoc` |
| **Authentifizierung** | API-Token (`Authorization: Bearer great_pat_...`) für Skripte und CI; Sitzungs-Cookie in der Oberfläche |
| **Content-Type** | `application/json` |
| **Sprache der Meldungen** | Header `Accept-Language: de` oder `en` |

Die Pfade in 17.3 sind relativ zur Basis-URL angegeben, z. B. `/projects` = `http://localhost:8000/api/v1/projects`.

### 17.2 Authentifizierung

**Empfohlen für Skripte und CI: API-Token.** Unter **Einstellungen → API-Tokens** legen Sie ein Token an (Name, Ablaufdatum, Berechtigungen). Der Klartext wird **nur einmal** angezeigt; speichern Sie ihn als Geheimnis Ihrer CI (z. B. `GREAT_TOKEN`).

| Berechtigung (Scope) | Erlaubt |
|----------------------|---------|
| `projects:read` | Projekte, Kategorien, Generierungen lesen |
| `projects:write` | Projekte und Modelle ändern |
| `generate` | Testfälle generieren, Lücken schließen |
| `export` | Testfälle exportieren |
| `models:read` / `models:write` | Modelldatei exportieren / importieren |

Es gilt immer die Schnittmenge aus Rolle des Token-Besitzers und Scopes. Fehlt ein Scope, antwortet die API mit 403 `insufficient_scope`. Für Benutzerverwaltung, Passwortänderung, Token-Verwaltung, Sicherung/Wiederherstellung, KI-Anbindung, Anforderungs-Analyse, Reviews und Story-Splitting sind Tokens gesperrt. Leser können keine Tokens mit schreibenden Scopes (`projects:write`, `models:write`, `generate`) anlegen. Technische Nutzer (Rolle `api_user`) können sich nicht an der Oberfläche anmelden; ein Admin legt ihre Tokens an.

```bash
export GREAT_URL=http://localhost:8000
export GREAT_TOKEN=great_pat_...   # aus Einstellungen → API-Tokens

curl -H "Authorization: Bearer $GREAT_TOKEN" "$GREAT_URL/api/v1/projects"
```

**Alternativ: Anmeldung mit Benutzername und Passwort** (Sitzungs-Cookie, z. B. für schnelle Versuche):

```bash
curl -X POST "$GREAT_URL/auth/login" -d "username=admin&password=IHR-PASSWORT" -c cookies.txt
curl -b cookies.txt "$GREAT_URL/auth/me"
```

> **Hinweis:** Das Passwort gehört nie in die URL. Anfragen mit `?password=` werden abgewiesen; im Zugriffslog erscheinen solche Werte nur als `***`.

### 17.3 API-Endpunkte nach Kategorien

#### Authentifizierung (`/auth/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `POST` | `/auth/login` | Login mit Username/Password | — |
| `POST` | `/auth/logout` | Logout, Tokens invalidate | — |
| `POST` | `/auth/refresh` | Access-Token erneuern | — |
| `GET` | `/auth/me` | Eigene Benutzerinfo | Alle |
| `POST` | `/auth/change-password` | Passwort ändern | Alle |
| `GET` | `/auth/first-start-hint` | Erststart-Hinweis anzeigen | — |

#### Projekte (`/projects/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/projects` | Alle Projekte listen | Alle |
| `POST` | `/projects` | Neues Projekt anlegen | Writer |
| `GET` | `/projects/{pid}/categories` | Kategorien eines Projekts | Alle |
| `POST` | `/projects/{pid}/categories` | Kategorie anlegen | Writer |
| `DELETE` | `/categories/{cid}` | Kategorie löschen | Writer |
| `PATCH` | `/categories/{cid}/rename` | Kategorie umbenennen; mit `version` (aus der Kategorie) meldet ein zwischenzeitlich geänderter Stand 409 `version_conflict` | Writer |
| `PATCH` | `/categories/{cid}/properties` | Kategorie-Eigenschaften ändern | Writer |
| `PATCH` | `/projects/{pid}/categories/reorder` | Kategorien sortieren | Writer |
| `DELETE` | `/projects/{pid}` | Projekt löschen | Writer |
| `PUT` | `/projects/{pid}` | Projekt aktualisieren | Writer |
| `POST` | `/projects/bulk-delete` | Mehrere Projekte löschen | Writer |
| `GET` | `/projects?archived=true` | Archivierte Projekte | Alle |
| `POST` | `/projects/{pid}/archive` | Projekt archivieren (ausgeblendet, schreibgeschützt) | Writer |
| `POST` | `/projects/{pid}/unarchive` | Archiviertes Projekt wiederherstellen | Writer |
| `GET` | `/projects/{pid}/archive-file` | Archivdatei (ZIP) herunterladen | Writer |
| `POST` | `/projects/import-archive` | Archivdatei als neues Projekt importieren (multipart, Feld `file`) | Writer |

#### Werte (`/categories/{cid}/values/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/categories/{cid}/values` | Werte einer Kategorie | Alle |
| `POST` | `/categories/{cid}/values` | Wert anlegen | Writer |
| `DELETE` | `/values/{vid}` | Wert löschen | Writer |
| `PATCH` | `/values/{vid}/rename` | Wert umbenennen | Writer |
| `PATCH` | `/values/{vid}/properties` | Wert-Eigenschaften ändern | Writer |
| `PATCH` | `/values/{vid}/set-default` | Als Default-Wert markieren | Writer |
| `PATCH` | `/values/{vid}/unset-default` | Default-Markierung entfernen | Writer |
| `POST` | `/categories/{cid}/values/bulk` | Werteliste anlegen (`values`); Antwort `created`, `skipped` (schon vorhanden) | Writer |
| `PATCH` | `/projects/{pid}/values/properties` | Risiko/Fehlerwert für mehrere Werte (`items` mit `id`, `risk_weight`, `allowed`) | Writer |
| `POST` | `/projects/{pid}/values/delete` | Mehrere Werte löschen (`value_ids`, `force` wie beim einzelnen Löschen) | Writer |
| `POST` | `/categories/{cid}/bva` | BVA für Kategorie (Grenzwertanalyse); vertauschte Grenzen werden getauscht und mit `swapped` und `warnings` gemeldet | Writer |
| `POST` | `/categories/{cid}/bva/ranges` | BVA mit mehreren Bereichen | Writer |
| `POST` | `/categories/{cid}/bva/preview` | Vorschau der BVA ohne Speichern (`type`, `ranges`, `points`, `options` wie `/bva/extended`); Antwort `values` mit `value`, `is_error`, `label`, `kind`, `source_range`; Fehler mit `detail.code` und `detail.params` | Writer |

#### Regeln (`/projects/{pid}/rules/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/projects/{pid}/rules` | Alle Regeln eines Projekts | Alle |
| `POST` | `/projects/{pid}/rules` | Neue Regel anlegen (optional mit `name`); Antwort mit `conflict_with`, `unreachable_values`, `unsatisfiable` | Writer |
| `PUT` | `/projects/{pid}/rules/{rid}` | Regel bearbeiten (gleiche Felder und Prüfungen wie beim Anlegen) | Writer |
| `DELETE` | `/projects/{pid}/rules/{rid}` | Regel löschen | Writer |

**Regeltypen:** `exclude` (verboten), `dependency`, `combine`

**Logische Constraints** (Prefix `/api/v1/projects/{project_id}/constraints`):

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/api/v1/projects/{project_id}/constraints` | Alle logischen Constraints eines Projekts | Alle |
| `POST` | `/api/v1/projects/{project_id}/constraints` | Constraint anlegen (`name`, `kind`: `forbid`/`implies`, `expression`) | Writer |
| `PUT` | `/api/v1/projects/{project_id}/constraints/{constraint_id}` | Constraint ändern | Writer |
| `DELETE` | `/api/v1/projects/{project_id}/constraints/{constraint_id}` | Constraint löschen | Writer |
| `POST` | `/api/v1/projects/{project_id}/constraints/validate` | Constraint prüfen, ohne zu speichern | Alle |
| `POST` | `/api/v1/projects/{project_id}/constraints/convert-from-rule/{rule_id}` | Klassische Regel in einen logischen Constraint umwandeln | Writer |

**Orakel-Regeln** (Prefix `/api/v1/projects/{project_id}`, Kapitel 5.8):

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/oracle-rules` | Orakel-Regeln in Prioritätsreihenfolge | Alle |
| `POST` | `/oracle-rules` | Regel anlegen (`name`, `condition` wie `expression` oder `null` = immer, `result_category_id`, `result_value`) | Writer |
| `PUT` | `/oracle-rules/{oracle_rule_id}` | Regel ändern | Writer |
| `DELETE` | `/oracle-rules/{oracle_rule_id}` | Regel löschen | Writer |
| `PUT` | `/oracle-rules/order` | Reihenfolge setzen (`ids`: alle Regel-IDs) | Writer |
| `POST` | `/oracle-rules/from-rule/{rule_id}` | Abhängigkeitsregel mit Ergebnis umwandeln | Writer |
| `POST` | `/generations/{generation_id}/apply-oracle` | Ergebnisse einer Generierung neu berechnen (Handeinträge bleiben) | Writer |
| `GET` | `/generations/{generation_id}/oracle-check` | Ergebnisse prüfen: `missing`, `conflict`, `manual_differs`, `stale` je Testfall und Ergebniskategorie, dazu ungültige Regeln | Alle |

#### Generierung (`/projects/{pid}/generate`, `/generations/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `POST` | `/projects/{pid}/generate` | Testfälle generieren; Kategorien ohne Werte meldet der Fehler `category_without_values` mit ihren Namen, eine t-Stärke über der Anzahl der Kategorien eine Warnung | Writer |
| `POST` | `/projects/{pid}/generate?export=csv&persist=false` | Testfälle direkt im Exportformat liefern (csv, json, xlsx oder ein Testmanagement-Format); `persist=false` speichert keine Generierung. Per Token zusätzlich Scope `export` | Writer |
| `GET` | `/projects/{pid}/generations` | Alle Generierungen eines Projekts | Alle |
| `GET` | `/generations/{gid}/testcases` | Testfälle einer Generierung | Alle |
| `PATCH` | `/testcases/{tcid}/assignments` | Testfall-Assignments ändern | Writer |
| `PATCH` | `/testcases/{tcid}/name` | Testfall umbenennen (`{"name": "..."}`; 409 bei doppeltem Namen) | Writer |
| `POST` | `/generations/{gid}/testcases/rename` | Alle Testfälle benennen (`{"prefix": "Portotestfall", "start": 1}`) | Writer |
| `DELETE` | `/generations/{gid}` | Generierung löschen; mit `?undo=true` enthält die Antwort einen signierten Schnappschuss für Rückgängig | Writer |
| `POST` | `/projects/{pid}/generations/restore` | Gelöschte Generierung aus dem Schnappschuss wiederherstellen (2.8) | Writer |
| `PATCH` | `/generations/{gid}/rename` | Generierung umbenennen | Writer |
| `POST` | `/generations/{gid}/regenerate` | Stabil neu generieren (neue Generierung; Antwort mit `generation_id`, `counts`, `warnings`) | Writer |
| `GET` | `/generations/{gid}/delta` | Delta einer stabil neu generierten Generierung (Basis, Zahlen, entfallene Testfälle) | Alle |
| `GET` | `/generations/{gid}/delta/export` | Delta-Export (`format=csv\|json`, `scope=delta\|all`, `lang=de\|en`) | Alle |
| `GET` | `/generations/{gid}/model-diff` | Änderungen am Testmodell seit der Generierung (`available`, `changed`, `changes` nach Bereichen); die Liste der Generierungen enthält dazu `model_changed` | Alle |

**Generierungsstrategien:**
```json
{
  "strategy": "pairwise",
  "strength": 2,
  "limit": 1000
}
```

| Strategie | Beschreibung |
|-----------|-------------|
| `all` | Vollständige kartesische Produkt |
| `pairwise` | Pairwise Testing (T=2) |
| `t_wise` | T-fache Kombinationen |
| `each` | Each Choice |
| `linear` | Lineare Expansion |
| `mcdc` | Modified Condition/Decision Coverage |
| `risk_based` | Risk-Based Testing |

#### Export (`/generations/{gid}/export/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/generations/{gid}/export/csv` | CSV-Export | Alle |
| `GET` | `/generations/{gid}/export/json` | JSON-Export | Alle |
| `GET` | `/generations/{gid}/export/xlsx` | Excel-Export | Alle |

#### Entscheidungstabelle (`/decision-table/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `POST` | `/decision-table/generate` | Regeln aus Entscheidungstabelle generieren | Writer |
| `GET` | `/decision-table/categories/{project_id}` | Kategorien für Entscheidungstabelle | Alle |
| `GET` | `/decision-table/graph/{project_id}` | Cause-Effect-Graph | Alle |
| `GET` | `/decision-table/constraints/{project_id}` | Constraints listen | Alle |
| `POST` | `/decision-table/constraints` | Constraint anlegen | Writer |
| `DELETE` | `/decision-table/constraints/{id}` | Constraint löschen | Writer |
| `POST` | `/decision-table/collapse` | Collapsing (Reduktion) | Writer |
| `POST` | `/decision-table/validate` | Validierung (Checksum, Lücken) | Writer |
| `GET` | `/decision-table/state/{project_id}` | Gespeicherte Tabelle laden | Alle |
| `PUT` | `/decision-table/state/{project_id}` | Tabelle speichern (Regeln, Ursachen, Wirkungen) | Writer |
| `POST` | `/decision-table/testcases/{project_id}` | In Testfälle übernehmen (ein Testfall je Regel) | Writer |
| `GET` | `/decision-table/export/{project_id}/{csv\|xlsx\|markdown}` | Tabelle als Datei | Alle |

#### Datenklassen (`/dataclasses/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/dataclasses` | Alle Datenklassen | Alle |
| `POST` | `/dataclasses` | Neue Datenklasse | Writer |
| `DELETE` | `/dataclasses/{dcid}` | Datenklasse löschen | Writer |
| `PUT` | `/dataclasses/{dcid}` | Datenklasse aktualisieren | Writer |
| `GET` | `/dataclasses/{dcid}/values` | Werte einer Datenklasse | Alle |
| `POST` | `/dataclasses/{dcid}/values` | Wert anlegen | Writer |
| `DELETE` | `/dataclasses/values/{vid}` | Wert löschen | Writer |
| `PUT` | `/dataclasses/{dcid}/values/reorder` | Werte sortieren | Writer |
| `POST` | `/categories/{cid}/apply-dataclass` | Datenklasse auf Kategorie anwenden | Writer |
| `GET` | `/dataclasses/export-user` | Datenklassen exportieren | Alle |
| `POST` | `/dataclasses/import-user` | Datenklassen importieren | Writer |

#### Benutzer & Freigabe (`/users/*`, `/project/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/users/` | Alle Benutzer | Admin |
| `POST` | `/users/` | Benutzer anlegen | Admin |
| `PUT` | `/users/{user_id}` | Benutzer aktualisieren | Admin |
| `DELETE` | `/users/{user_id}` | Benutzer löschen | Admin |
| `GET` | `/project/{project_id}/members` | Projektmitglieder | Alle |
| `POST` | `/project/{project_id}/members` | Mitglied hinzufügen | Admin/Owner |

#### KI-Anbindung (`/ai/*`, nur in der Oberfläche, nicht per API-Token)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/ai/providers` | KI-Anbieter mit Freigaben (ohne Keys) | Admin |
| `POST` | `/ai/providers` | KI-Anbieter anlegen | Admin |
| `PUT` | `/ai/providers/{provider_id}` | KI-Anbieter ändern (leerer Key = unverändert) | Admin |
| `DELETE` | `/ai/providers/{provider_id}` | KI-Anbieter löschen | Admin |
| `POST` | `/ai/providers/{provider_id}/test` | Verbindung testen | Admin |
| `GET` / `PUT` | `/ai/settings` | Kostenbremse und Monatsverbrauch | Admin |
| `GET` | `/ai/log` | Aufrufprotokoll (ohne Inhalte) | Admin |
| `GET` / `PUT` / `DELETE` | `/ai/chain?chain=values\|rules` | Agenten-Kette lesen, speichern, auf Standard zurücksetzen | Admin |
| `GET` | `/ai/chain/defaults?chain=values\|rules` | Standard-Prompts je Rolle | Admin |
| `POST` | `/ai/chain/trial` | Probelauf der Kette mit Beispieltext | Admin |
| `GET` / `POST` | `/ai/analyses` | Anforderungs-Analysen auflisten / anlegen | Alle / Editor |
| `GET` / `PUT` / `DELETE` | `/ai/analyses/{analysis_id}` | Analyse mit Anforderungsbaum lesen, ändern, löschen | Alle / Ersteller oder Admin / Ersteller oder Admin |
| `POST` | `/ai/analyses/{analysis_id}/import/text` | Eingefügten Text übernehmen | Editor |
| `POST` | `/ai/analyses/{analysis_id}/import/file` | Datei importieren (txt, md, feature, docx, pdf, csv, xlsx) | Editor |
| `PUT` / `DELETE` | `/ai/analyses/{analysis_id}/requirements/{req_id}` | Anforderung ändern / mit Unterpunkten löschen | Editor |
| `POST` | `/ai/analyses/{analysis_id}/requirements/merge` | Anforderungen zu einer Story zusammenfassen | Editor |
| `POST` | `/ai/analyses/{analysis_id}/requirements/{req_id}/split` / `ungroup` / `move` | Zerlegen, Gruppe auflösen, verschieben | Editor |
| `GET` / `POST` | `/ai/analyses/{analysis_id}/runs` | KI-Läufe auflisten / KI-Analyse einer Anforderung starten (202, läuft im Hintergrund) | Alle / Editor |
| `GET` / `DELETE` | `/ai/analyses/{analysis_id}/runs/{run_id}` | Lauf mit Text, Dialog, Fragen und Vorschlägen lesen / löschen | Alle / Editor |
| `POST` | `/ai/analyses/{analysis_id}/runs/{run_id}/rules` | Regeln ableiten aus den angenommenen Werten eines Laufs (202, Hintergrund) | Editor |
| `POST` | `/ai/analyses/{analysis_id}/runs/{run_id}/transfer` | Angenommene Vorschläge ins Projekt übernehmen (`dry_run`: nur Vorschau) | Editor |
| `GET` | `/projects/{project_id}/ai-traces` | Herkunft der übernommenen Projektelemente | Projektfreigabe |
| `PUT` | `/ai/analyses/{analysis_id}/suggestions/{suggestion_id}` | Vorschlag annehmen, ablehnen, bearbeiten (Name, Art, Rolle); bei abgelehnten optional `reject_reason` (`wrong`, `duplicate`, `irrelevant`, `no_source`) und `reject_note`. Antwort enthält `reviewed_by_name` und `reviewed_at` | Editor |
| `GET` | `/ai/available` | Nutzbare KI-Anbieter des angemeldeten Benutzers | Alle |

#### Reviews (`/reviews/*`, Kapitel 12)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/reviews/lists?kind=badword\|check&language=de\|en` | Bad-Word-Liste oder Checkliste | Alle |
| `POST` | `/reviews/lists` | Eintrag anlegen (`kind`, `language`, `term`, `hint`, `active`) | Writer |
| `PUT` | `/reviews/lists/{entry_id}` | Eintrag ändern (`term`, `hint`, `active`) | Writer |
| `DELETE` | `/reviews/lists/{entry_id}` | Eintrag löschen | Writer |
| `POST` | `/reviews/lists/defaults` | Fehlende mitgelieferte Einträge ergänzen (`kind`, `language`) | Writer |
| `POST` | `/reviews/scan` | Bad-Words in einem Text finden (`text`, `language`); liefert Fundstellen mit Position und Hinweis | Alle |
| `GET` | `/reviews/sessions` | Alle Reviews mit Anzahl der Anforderungen | Alle |
| `POST` | `/reviews/sessions` | Review anlegen (`title`, `language`, optional `description`) | Writer |
| `GET` | `/reviews/sessions/{review_id}` | Review mit Anforderungen, Typ und Bad-Word-Fundstellen (`hits`) | Alle |
| `PUT` | `/reviews/sessions/{review_id}` | Titel, Beschreibung, Sprache ändern (Ersteller oder Admin) | Writer |
| `DELETE` | `/reviews/sessions/{review_id}` | Review löschen (Ersteller oder Admin) | Writer |
| `POST` | `/reviews/sessions/{review_id}/import/text` | Text importieren (`title`, `text`, `mode`: `whole`, `paragraphs`, `auto`) | Writer |
| `POST` | `/reviews/sessions/{review_id}/import/file` | Datei importieren (Multipart `file`, `mode`) | Writer |
| `PUT` | `/reviews/sessions/{review_id}/items/{item_id}` | Anforderung ändern (`title`, `key`, `text`, `item_type`: `requirement`, `user_story` oder `null` = erkennen) | Writer |
| `DELETE` | `/reviews/sessions/{review_id}/items/{item_id}` | Anforderung entfernen | Writer |
| `POST` | `/reviews/sessions/{review_id}/runs` | KI-Review starten (`item_ids`, leer = alle; `provider_id`, `privacy_ack`); je Anforderung ein Lauf | Writer |
| `GET` | `/reviews/sessions/{review_id}/runs` | Läufe des Reviews (Status, Befunde, Mittel der Bewertung) | Alle |
| `GET` | `/reviews/sessions/{review_id}/runs/{run_id}` | Lauf mit Dialog, Kriterien, Bewertung (`ratings`), Befunden und Listen-Vorschlägen | Alle |
| `DELETE` | `/reviews/sessions/{review_id}/runs/{run_id}` | Lauf löschen | Writer |
| `PUT` | `/reviews/sessions/{review_id}/findings/{finding_id}` | Befund prüfen (`status`, `reject_reason`, `reject_note`) | Writer |
| `POST` | `/reviews/sessions/{review_id}/runs/{run_id}/findings/review` | Mehrere Befunde prüfen (`status`, `ids`, `only_open`, `only_quoted`) | Writer |
| `POST` | `/reviews/sessions/{review_id}/runs/{run_id}/list-suggestions/{index}` | Listen-Vorschlag der KI übernehmen (`action`: `adopt`, optional `term`, `hint`; Herkunft `ai`), verwerfen (`dismiss`) oder wieder öffnen (`reopen`) | Writer |
| `GET` | `/reviews/sessions/{review_id}/report?format=md\|csv` | Bericht: Bewertung und angenommene Befunde je Anforderung | Alle |
| `GET`, `POST` | `/reviews/splits` | Zerlegungen (Story-Splitting) auflisten; anlegen aus Text oder aus einer Anforderung (`review_item_id` eines Reviews, `requirement_id` der Analyse), optional mit vorgegebenen Mustern (`patterns`) | Alle / Writer |
| `GET`, `PUT`, `DELETE` | `/reviews/splits/{split_id}` | Zerlegung mit Läufen; Titel, Text, Sprache, Muster ändern; löschen | Alle / Ersteller oder Admin |
| `POST` | `/reviews/splits/{split_id}/runs` | Zerlegen mit der Kette „Zerlegen“ starten (`provider_id`, `privacy_ack`) | Writer |
| `GET`, `DELETE` | `/reviews/splits/{split_id}/runs/{run_id}` | Ergebnis: INVEST vorher, Empfehlung, Teil-Stories mit Muster, Begründung, INVEST und Abhängigkeiten; Lauf löschen | Alle / Writer |
| `POST` | `/reviews/splits/{split_id}/runs/{run_id}/nodes` | Eigene Teil-Story ergänzen (`title`, `text`, `pattern`, optional `parent_id`); gilt als angenommen | Writer |
| `POST` | `/reviews/splits/{split_id}/runs/{run_id}/nodes/review` | Teil-Stories gesammelt annehmen, ablehnen oder zurücksetzen (`status`, `only_open`) | Writer |
| `PUT`, `DELETE` | `/reviews/splits/{split_id}/nodes/{node_id}` | Teil-Story prüfen (`status`, `reject_reason`, `reject_note`) oder bearbeiten (`title`, `text`, `pattern`, `depends_on`); löschen mit kleinen Stories | Writer |
| `POST` | `/reviews/splits/{split_id}/nodes/{node_id}/move` | Teil-Story verschieben (`parent_id`, `position`; höchstens zwei Ebenen) | Writer |
| `POST` | `/reviews/splits/{split_id}/runs/{run_id}/adopt` | Angenommene Teil-Stories übernehmen (`target` review/analysis, `target_id` leer = neu, `title`) | Writer |
| `GET` | `/reviews/splits/{split_id}/runs/{run_id}/export` | Export (`format` md/csv/json, `scope` accepted/all) | Alle |

#### Sonstiges

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/health` | Health-Check: ohne Anmeldung nur der Status, Version, Datenbank und Laufzeit nur für angemeldete Admins | — |
| `GET` | `/strategies` | Verfügbare Generierungsstrategien | — |
| `GET` | `/docs` | OpenAPI-Dokumentation (Swagger) | Admin/Editor oder gültiges API-Token |
| `GET` | `/redoc` | ReDoc-Dokumentation | Admin/Editor oder gültiges API-Token |

### 17.4 Rollen und Berechtigungen

| Rolle | API-Zugriff |
|-------|------------|
| **Admin** | Vollständiger Zugriff auf alle Endpoints |
| **Editor** | Lese- und Schreibzugriff auf Projekte, Kategorien, Werte, Regeln, Generierung |
| **Viewer** | Nur Lesezugriff (GET-Requests), Export |
| **api_user** | Technischer Nutzer für CI/Testwerkzeuge: kein Login an der Oberfläche, Zugriff nur per API-Token. Ein Admin legt das Token unter Einstellungen > API-Tokens an und wählt den technischen Nutzer als Besitzer. Keine Passwortwechsel-Pflicht. |

**Writer = Admin + Editor** (alle Endpoints, die `require_writer` als Dependency haben)

### 17.5 Beispiel: Kompletter Workflow per API

Projekt anlegen, Kategorien und Werte hinzufügen, generieren und exportieren (Token mit `projects:read`, `projects:write`, `generate`, `export`):

```bash
API="$GREAT_URL/api/v1"
AUTH="Authorization: Bearer $GREAT_TOKEN"

# 1. Projekt anlegen (Antwort enthaelt "id")
curl -s -X POST "$API/projects" -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"name":"Browser-Matrix"}'

# 2. Kategorie anlegen (Antwort enthaelt "id")
curl -s -X POST "$API/projects/1/categories" -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"name":"Browser"}'

# 3. Werte hinzufuegen
for v in Chrome Firefox Safari; do
  curl -s -X POST "$API/categories/1/values" -H "$AUTH" -H "Content-Type: application/json" \
    -d "{\"value\":\"$v\"}"
done

# 4. Generieren und direkt als CSV erhalten, ohne die Generierung zu speichern
curl -s -X POST "$API/projects/1/generate?export=csv&persist=false" -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"strategy":"pairwise"}' -o testfaelle.csv

# 5. Oder: generieren, speichern und spaeter in einem Testmanagement-Format exportieren
GEN=$(curl -s -X POST "$API/projects/1/generate" -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"strategy":"pairwise"}' | jq '.generation_id')
curl -s "$API/generations/$GEN/export/xray-csv" -H "$AUTH" -o xray.csv
```

Ein Projekt per Namen finden: `GET /projects?name=Browser-Matrix` (exakt, ohne Groß-/Kleinschreibung).

### 17.6 Fehlerbehandlung

Die API verwendet standardmäßige HTTP-Statuscodes:

| Code | Bedeutung |
|------|----------|
| `200` | Erfolg |
| `201` | Erzeugt |
| `400` | Ungültige Anfrage (z. B. fehlendes Feld) |
| `401` | Nicht authentifiziert |
| `403` | Keine Berechtigung |
| `404` | Nicht gefunden |
| `409` | Konflikt (z. B. doppelter Name) |
| `422` | Validierungsfehler |
| `429` | Zu viele Anfragen (Rate Limiting) |
| `500` | Interner Serverfehler |

Fehlerantworten enthalten ein `detail`-Feld mit Beschreibung und für feste Meldungen einen sprachneutralen `code`, auf den Skripte reagieren können:
```json
{"detail": "Projekt nicht gefunden", "code": "project_not_found"}
```
Mit `Accept-Language: en` ist `detail` englisch; der `code` bleibt gleich.

### 17.7 Rate Limiting

| Endpoint | Limit |
|----------|-------|
| `/auth/login` | 10 Versuche/Minute/IP |
| `/auth/change-password` | 10 Versuche/Minute/Konto |
| `/auth/first-start-hint` | 10 Requests/Minute/IP |
| API-Token | 600 Anfragen/Minute je Token (`GREAT_TOKEN_RATE_LIMIT`) |

Bei Uberschreitung: HTTP 429 mit `Retry-After` Header.

### 17.8 OpenAPI-Spezifikation

Die vollständige OpenAPI-Spezifikation (Swagger) ist unter `http://localhost:8000/docs` verfügbar (Authentifizierung erforderlich). Dort können Sie:

- Alle Endpunkte durchsuchen
- Requests direkt im Browser testen
- Request/Response-Schemas einsehen
- Die OpenAPI-Spezifikation als JSON/YAML herunterladen (`/openapi.json`)

Mit **Authorize** tragen Sie ein API-Token ein (`great_pat_...`); alle `/api`-Aufrufe aus der Swagger-Oberfläche senden es dann als `Authorization: Bearer`. Auch `/openapi.json` lässt sich mit einem beliebigen gültigen API-Token abrufen.

> **Tipp für CI/CD:** Laden Sie `/openapi.json` herunter und verwenden Sie Tools wie `openapi-generator`, um Client-Bibliotheken in verschiedenen Programmiersprachen zu generieren.

---

*Ende des Benutzerhandbuchs*

### 17.9 Einbindung in CI/CD

Die Beispiele erzeugen bei jedem Lauf frische Testfälle aus einem Projekt und legen sie als Artefakt ab. Hinterlegen Sie dafür `GREAT_URL` und `GREAT_TOKEN` (Token mit `projects:read`, `generate`, `export`) als Geheimnisse.

**GitHub Actions**

```yaml
name: Testfaelle erzeugen
on: [workflow_dispatch]
jobs:
  testcases:
    runs-on: ubuntu-latest
    steps:
      - name: Projekt-ID suchen und Testfaelle exportieren
        env:
          GREAT_URL: ${{ secrets.GREAT_URL }}
          GREAT_TOKEN: ${{ secrets.GREAT_TOKEN }}
        run: |
          PID=$(curl -sf -H "Authorization: Bearer $GREAT_TOKEN" \
            "$GREAT_URL/api/v1/projects?name=Portoberechnung%20(Beispiel)" | jq '.[0].id')
          curl -sf -X POST -H "Authorization: Bearer $GREAT_TOKEN" -H "Content-Type: application/json" \
            "$GREAT_URL/api/v1/projects/$PID/generate?export=json-data-driven&persist=false" \
            -d '{"strategy":"pairwise"}' -o testcases.json
      - uses: actions/upload-artifact@v4
        with:
          name: testcases
          path: testcases.json
```

**GitLab CI**

```yaml
testcases:
  image: alpine:3.20
  script:
    - apk add --no-cache curl jq
    - PID=$(curl -sf -H "Authorization: Bearer $GREAT_TOKEN" "$GREAT_URL/api/v1/projects?name=Portoberechnung%20(Beispiel)" | jq '.[0].id')
    - >
      curl -sf -X POST -H "Authorization: Bearer $GREAT_TOKEN" -H "Content-Type: application/json"
      "$GREAT_URL/api/v1/projects/$PID/generate?export=gherkin&persist=false"
      -d '{"strategy":"pairwise"}' -o testcases.feature
  artifacts:
    paths: [testcases.feature]
```

**Jenkins (Declarative Pipeline)**

```groovy
pipeline {
  agent any
  environment {
    GREAT_URL   = 'http://great.intern:8000'
    GREAT_TOKEN = credentials('great-token')   // Secret text
  }
  stages {
    stage('Testfaelle') {
      steps {
        sh '''
          PID=$(curl -sf -H "Authorization: Bearer $GREAT_TOKEN" "$GREAT_URL/api/v1/projects?name=Portoberechnung%20(Beispiel)" | jq '.[0].id')
          curl -sf -X POST -H "Authorization: Bearer $GREAT_TOKEN" -H "Content-Type: application/json" \
            "$GREAT_URL/api/v1/projects/$PID/generate?export=robot&persist=false" \
            -d '{"strategy":"pairwise"}' -o testcases.robot
        '''
        archiveArtifacts artifacts: 'testcases.robot'
      }
    }
  }
}
```

Verfügbare Formate für `export=`: `csv`, `json`, `xlsx`, `json-data-driven`, `gherkin`, `pytest`, `robot`, `markdown`, `xray-csv`, `testrail-csv`, `azuredevops-csv`.
