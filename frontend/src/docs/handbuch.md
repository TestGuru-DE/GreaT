# G.R.E.A.T. — Benutzerhandbuch

**Georgs Radikal Einfacher Automatisierter TestcaseDesigner**

*Version 2.4.0 | Stand Dezember 2026*

---

## Inhaltsverzeichnis

1. [Erste Schritte](#1-erste-schritte)
   - 1.1 Anmeldung
   - 1.2 Erststart & Standardpasswort
   - 1.3 Passwort wechseln
   - 1.4 Projektuebersicht
   - 1.5 Beispielprojekte
   - 1.6 Einsteiger-Tour und Lernpfad
2. [Projekte verwalten](#2-projekte-verwalten)
   - 2.1 Projekt anlegen
   - 2.2 Projekt loeschen
   - 2.3 Datenbank zuruecksetzen
   - 2.4 Modell als Datei exportieren und importieren
   - 2.5 Projektinformationen
   - 2.6 Projekte archivieren
   - 2.7 Projektgruppen
   - 2.8 Rueckgaengig und Wiederholen
3. [Kategorien & Werte](#3-kategorien-werte)
   - 3.1 Kategorien anlegen
   - 3.2 Kategorien umbenennen & loeschen
   - 3.3 Kategorie-Typen (Normal, Ursache, Wirkung, Ergebnis)
   - 3.4 Werte verwalten
   - 3.5 Fehlerwerte markieren
   - 3.6 Default-Wert (Lineare Expansion)
   - 3.7 Risiko-Gewichtung
   - 3.8 Drag & Drop Sortierung
   - 3.9 BVA (Grenzwertanalyse)
   - 3.10 Klassifikationsbaum
4. [Entscheidungstabelle](#4-entscheidungstabelle)
   - 4.1 Ueberblick & Einstieg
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
   - 4.13 Vollstaendigkeitspruefung (Luecken)
   - 4.14 Ursache-Wirkungs-Graph
   - 4.15 Testfaelle und Export aus der Entscheidungstabelle
5. [Regeln (klassisch)](#5-regeln-klassisch)
   - 5.1 Regeltypen ueberblick
   - 5.2 Verbotene Kombinationen (Forbidden)
   - 5.3 Abhaengigkeiten (Dependency)
   - 5.4 Kombinieren (Combine)
   - 5.5 Regelvisualisierung
   - 5.6 Regelwidersprueche erkennen
   - 5.7 Logische Constraints (mehrere Bedingungen)
   - 5.8 Orakel-Regeln (erwartete Ergebnisse)
6. [Testfall-Generierung](#6-testfall-generierung)
   - 6.1 Generierungsstrategien ueberblick
   - 6.2 All Combinations
   - 6.3 Pairwise
   - 6.4 Each Choice
   - 6.5 Lineare Expansion
   - 6.6 T-Wise
   - 6.7 MC/DC
   - 6.8 Risk-Based
   - 6.9 Regeln bei Generierung anwenden
   - 6.10 Pflicht-Testfaelle (Seeds) und Lueckenschluss
   - 6.11 Abdeckungsanzeige
   - 6.12 Testfaelle benennen
   - 6.13 Testfalltabelle filtern
   - 6.14 Generierungen wiederholen
   - 6.15 Modell seit der Generierung geaendert
   - 6.16 Stabil neu generieren (Delta)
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
   - 10.2 Maximale Anzahl Testfaelle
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
13. [Benutzer & Rollen](#13-benutzer-rollen)
   - 13.1 Rollen: Admin, Editor, Viewer
   - 13.2 Projekt-Freigabe
   - 13.3 Benutzer verwalten
   - 13.4 Wer hat zuletzt geaendert?
14. [Tastaturnavigation & Shortcuts](#14-tastaturnavigation-shortcuts)
15. [Glossar](#15-glossar)
16. [Haeufige Fragen (FAQ)](#16-haeufige-fragen-faq)
17. [API-Einbindung](#17-api-einbindung-fuer-entwickler)

---

## 1. Erste Schritte

### 1.1 Anmeldung

![Login-Seite](./screenshots/01-login.png)

G.R.E.A.T. startet mit einer Login-Seite. Geben Sie Ihren Benutzernamen und Ihr Passwort ein.

| Feld | Beschreibung |
|------|-------------|
| **Benutzername** | Ihr vom Admin zugewiesener Benutzername |
| **Passwort** | Ihr persoenliches Passwort |

Bei falscher Eingabe erscheint eine Fehlermeldung. Nach drei fehlgeschlagenen Versuchen wird das Konto kurz gesperrt.

### 1.2 Erststart & Standardpasswort

Beim allerersten Start des Systems zeigt die Login-Seite das **Standardpasswort** des Admin-Accounts an. Dies ist ein bewusster Kompromiss aus Einfachheit und Sicherheit:

- Der Standard-Admin-Benutzer heisst `admin`
- Das Standardpasswort wird einmalig bei der Login-Seite angezeigt
- Nach der ersten Anmeldung sind Sie **verpflichtet**, das Passwort zu aendern (siehe 1.3)
- Das Standardpasswort funktioniert **nur am eigenen Rechner** (localhost). Von anderen Rechnern aus wird die Anmeldung damit abgewiesen, und die Login-Seite zeigt dort keinen Hinweis darauf.

**Netzwerk:** G.R.E.A.T. ist standardmaessig nur am eigenen Rechner erreichbar (`127.0.0.1`). Fuer den Zugriff aus dem Netz setzen Sie `GREAT_HOST=0.0.0.0` als Umgebungsvariable oder als Zeile in der Datei `.env` und starten neu. Aendern Sie vorher das Admin-Passwort.

> **Hinweis:** Kopieren Sie das Standardpasswort sofort in einen Passwort-Manager. Nach dem Verlassen der Login-Seite ist es nicht mehr einsehbar.

### 1.3 Passwort wechseln

![Passwortwechsel](./screenshots/02-passwortwechsel.png)

Nach der Erstanmeldung werden Sie automatisch zur Passwortwechsel-Seite weitergeleitet. Auch spaeter koennen Sie Ihr Passwort ueber die Seitenleiste unter **"Passwort aendern"** wechseln.

**Anforderungen an das neue Passwort:**

| Kriterium | Minimum |
|-----------|---------|
| Laenge | 12 Zeichen |
| Grossbuchstaben | mindestens 1 |
| Kleinbuchstaben | mindestens 1 |
| Ziffern | mindestens 1 |
| Sonderzeichen | mindestens 1 |

> **Warnung:** Das alte Standardpasswort kann nicht wieder als neues Passwort verwendet werden (`password_is_default`).

### 1.4 Projektuebersicht

Nach der Anmeldung sehen Sie links die **Seitenleiste** (Uebersicht, Projekte, Generierungen, Datenklassen, Einstellungen, Hilfe). Unter **Projekte** finden Sie alle Projekte, auf die Sie Zugriff haben. Die Suche oben in der Seitenleiste (Strg+K) filtert die Projektliste nach Namen.

![Projektuebersicht](./screenshots/03-projektuebersicht.png)

| Aktion | Beschreibung |
|--------|-------------|
| **Neues Projekt** | Legt ein neues, leeres Projekt an |
| **Projekt loeschen** | Entfernt ein Projekt unwiderruflich (mit Bestatigung) |
| **Bulk-Delete** | Loescht mehrere Projekte auf einmal |
| **Datenbank zuruecksetzen** | Stellt die Startkonfiguration wieder her (alle Daten gehen verloren) |

### 1.5 Beispielprojekte

Beim ersten Start und nach dem Zuruecksetzen der Datenbank legt G.R.E.A.T. fuenf Beispielprojekte an. Sie zeigen die wichtigsten Techniken an einem durchgehenden Thema (Versand eines Onlineshops):

| Beispielprojekt | Zeigt |
|-----------------|-------|
| **Portoberechnung (Beispiel)** | Kategorien, Werte, Risiko-Gewichtung und eine Ergebnis-Kategorie (`Portopreis`), deren Wert Sie je Testfall als erwartetes Ergebnis eintragen |
| **Lieferbedingungen – Regeln (Beispiel)** | Fuenf klassische Regeln aller drei Typen: Abhaengig, Verboten, Kombinieren (Kapitel 5) |
| **Versandkosten – Constraints (Beispiel)** | Fuenf logische Constraints mit und/oder/nicht, "ist einer von" und Wenn-Dann (Kapitel 5.7) |
| **Retourenabwicklung – Entscheidungstabelle (Beispiel)** | Drei Ursachen und drei Wirkungen; "Generieren" im Reiter Entscheidungstabelle ergibt 2³ = 8 Regeln (Kapitel 4) |
| **Versandoptionen – Entscheidungstabelle mit Constraints (Beispiel)** | Alle Constraint-Typen E, O, I, R und M; von 2⁷ = 128 Kombinationen bleiben 21 gueltige Regeln, die Wirkungen sind ausgefuellt (Kapitel 4.5) |

Die Beispiele sind fuer alle Benutzer freigegeben. Editoren koennen ihren Inhalt bearbeiten; umbenennen, archivieren, Freigaben aendern und endgueltig loeschen darf nur ein Admin. Loescht ein Editor ein Beispiel, verschwindet es nur aus seiner eigenen Projektliste. Von einem Admin geloeschte Beispiele kommen erst nach einem Zuruecksetzen der Datenbank wieder. In der Freigabeliste eines Beispiels sehen Nicht-Admins nur sich selbst. Die Beispiele liegen zusaetzlich als Modelldateien im Ordner `examples/` (Kapitel 2.4).

Fuer die **KI-Anforderungs-Analyse** (Kapitel 11) legt G.R.E.A.T. ausserdem drei **Beispiel-Analysen** an. Sie enthalten nur die Anforderungen, typische Formen, in denen Anforderungen vorliegen; die KI-Analyse starten Sie selbst (ein Admin muss vorher einen KI-Anbieter freigeben):

| Beispiel-Analyse | Form der Anforderung |
|------------------|----------------------|
| **Rabattcode einlösen (Beispiel)** | User Story mit acht Akzeptanzkriterien (Wertebereiche, Grenzwerte, Verbote) |
| **Anmeldung mit Kontosperre (Beispiel)** | Feature-Datei im Given/When/Then-Format: Szenarien und ein Szenariogrundriss mit Beispieltabelle; jedes Szenario ist eine eigene Anforderung |
| **Eintrittspreise Freizeitbad (Beispiel)** | Fachliche Beschreibung als Prosatext mit einer ATDD-Tabelle (17 Akzeptanztests mit erwartetem Preis) |

Auch die Beispiel-Analysen kommen nach dem Loeschen erst mit dem Zuruecksetzen der Datenbank wieder; sie liegen als Dateien im Ordner `examples/analysen/`.

### 1.6 Einsteiger-Tour und Lernpfad

Beim ersten Anmelden (und nach **"Datenbank zuruecksetzen"**) begruesst G.R.E.A.T. Sie mit einem kurzen Dialog:

![Willkommen](./screenshots/01-06-willkommen.png)

- **Rundgang starten:** zeigt in sechs Schritten die wichtigsten Bereiche der Seitenleiste (Projekte, Generierungen, Anforderungs-Analyse, Reviews, Lernpfad, Hilfe) und oeffnet danach den Lernpfad.
- **Spaeter:** schliesst den Dialog fuer diese Sitzung; beim naechsten Anmelden erscheint er wieder.
- **Nicht mehr anzeigen:** blendet den Dialog dauerhaft aus. Der Lernpfad bleibt ueber die Seitenleiste erreichbar.

Der **Lernpfad** (Seitenleiste, mit Punktestand wie "3/36") fuehrt in sechs Kapiteln durch die Testfallerstellung: Testmodell aufbauen, Testfaelle erzeugen, Ergebnisse nutzen, Fortgeschrittenes (u. a. Projektgruppen), **KI-Anforderungs-Analyse** (Anforderungen sammeln, KI-Vorschlaege pruefen, ins Projekt uebernehmen; Kapitel 11) und **Reviews und Story-Splitting** (Schnellpruefung ohne KI, Review anlegen und befuellen, KI-Review pruefen, Bericht herunterladen, User Story zerlegen, Teil-Stories exportieren oder uebernehmen; Kapitel 12). Fuer die KI-Lektionen muss ein Admin vorher einen KI-Anbieter einrichten und freigeben.

![Lernpfad](./screenshots/01-06-lernpfad.png)

- **Lernpunkte** gibt es nur, wenn Sie die Aufgabe tatsaechlich ausfuehren, z. B. eine Regel anlegen oder Testfaelle generieren. Eine Meldung zeigt die erreichten Punkte ("+2 Lernpunkte ... 7 von 36").
- **"Zeig mir wo"** wechselt zur passenden Ansicht und hebt die Stelle hervor. Ueben koennen Sie im Beispielprojekt "Portoberechnung".
- Leser (Rolle Viewer) sehen nur Aufgaben, die ohne Schreibrechte moeglich sind.
- Der Fortschritt wird je Benutzer gespeichert. In den **Einstellungen** unter "Einsteiger-Tour" oeffnen Sie den Lernpfad oder starten die Tour neu (der Fortschritt wird dabei zurueckgesetzt).

---

## 2. Projekte verwalten

### 2.1 Projekt anlegen

Geben Sie unter **Projekte** einen Namen in das Feld "Neues Projekt" ein und klicken Sie auf **"Anlegen"**. Das Projekt ist zunaechst leer. Gibt es Projektgruppen, waehlen Sie daneben auf Wunsch gleich die Gruppe des neuen Projekts (2.7).

### 2.2 Projekt loeschen

In der Projektliste loescht **"Loeschen"** ein einzelnes Projekt; mit den Kontrollkaestchen und dem Knopf **"Loeschen"** in der Auswahlleiste mehrere auf einmal. Vor dem Loeschen erscheint immer eine Rueckfrage ("Wirklich loeschen?", bei vorhandenen Generierungen mit deren Anzahl). Der Fokus liegt auf "Abbrechen"; Esc bricht ebenfalls ab.

> **Achtung:** Alle Kategorien, Werte, Regeln und generierten Testfaelle des Projekts gehen unwiderruflich verloren. Wer das Projekt spaeter vielleicht noch braucht, waehlt in der Rueckfrage **"Archivieren statt loeschen"** oder **"Als Archivdatei speichern und loeschen"** (2.6).

### 2.3 Datenbank zuruecksetzen

In den **Einstellungen** finden Sie den Button **"Datenbank zuruecksetzen"**. Er loescht alle Projekte, Generierungen und eigenen Datenklassen und legt die Beispielprojekte (1.5) neu an. Benutzerkonten bleiben erhalten.

> **Warnung:** Diese Aktion ist unwiderruflich. Sichern Sie wichtige Daten vorher (siehe 10.3).

### 2.4 Modell als Datei exportieren und importieren

Ein Testmodell (Kategorien, Werte, Regeln, Constraints, Seed-Saetze) laesst sich als lesbare Datei speichern, z. B. um es zu versionieren oder weiterzugeben:

- **Modell exportieren** (Kopf der Projektansicht): YAML (Standard) oder JSON. Generierungen, Benutzer und IDs sind nicht enthalten; Verweise erfolgen ueber Namen.
- **Modell importieren**: als neues Projekt oder zur Aktualisierung eines bestehenden Projekts. Vor einer Aktualisierung zeigt eine Vorschau, was hinzukommt, sich aendert oder entfaellt. Bestehende Generierungen bleiben unveraendert.

Die Datei wird beim Import geprueft: Pflichtfeld `schemaVersion` (Zahl), keine unbekannten Schluessel, eindeutige Kategorienamen (ohne Gross-/Kleinschreibung). Constraints, deren Kategorien oder Werte fehlen, werden als "ungueltig" importiert und gemeldet. Beispiele liegen im Ordner `examples/`.

### 2.5 Projektinformationen

![Projektinformationen](./screenshots/02-05-projektinformationen.png)

Ueber den Umschalter **"Testmodell | Projektinformationen"** unter dem Projekttitel erfassen Sie Angaben zum Projekt, angelehnt an den Testplan nach ISTQB und ISO/IEC/IEEE 29119-3:

- **Allgemein:** Beschreibung (Markdown mit Vorschau), Testobjekt und Version, Testziele, Testumfang (im und ausserhalb), Annahmen und Einschraenkungen.
- **Anforderungen (Testbasis):** Liste mit ID, Titel und Link, z. B. ein Jira-Ticket. Links muessen mit `http://` oder `https://` beginnen und oeffnen sich in einem neuen Tab.
- **Testumgebung:** Hardware, Software, Netz und Testdaten.
- **Beteiligte:** Name, Rolle und Kontakt.
- **Eingangs- und Endekriterien** sowie **Projektrisiken** mit Stufe (niedrig, mittel, hoch) und Massnahme.
- **Dateianhaenge**, z. B. eine Spezifikation als PDF: hoechstens 10 MB je Datei (einstellbar ueber `GREAT_MAX_ATTACHMENT_MB`), bis zu 50 Anhaenge je Projekt. Anhaenge werden immer heruntergeladen, nie im Browser ausgefuehrt.

Gespeichert wird mit **"Speichern"**; **"Verwerfen"** stellt den gespeicherten Stand wieder her. Ungespeicherte Aenderungen zeigt ein Punkt am Umschalter an, sie bleiben beim Wechsel zum Testmodell erhalten.

**Weitergabe:** Die Angaben gehen mit der Modelldatei (Schluessel `projectInfo`) und der Datensicherung mit. Die Inhalte der Anhaenge stehen nur in der Datensicherung (bei verschluesselter Sicherung ebenfalls verschluesselt); die Modelldatei listet die Anhaenge nur mit Name, Typ und Groesse auf. Eine Modelldatei ohne `projectInfo` laesst vorhandene Angaben beim Aktualisieren unveraendert.

---

### 2.6 Projekte archivieren

![Rueckfrage mit Archivieren](./screenshots/02-06-loeschdialog-archiv.png)

Statt ein Projekt zu loeschen, koennen Sie es archivieren. Die Rueckfrage beim Loeschen (2.2) bietet dafuer zwei Wege an:

- **"Archivieren statt loeschen"**: Das Projekt bleibt mit allen Daten erhalten, verschwindet aber aus der Projektliste und ist schreibgeschuetzt. Aenderungen und neue Generierungen sind erst nach dem Wiederherstellen moeglich. Mehrere markierte Projekte archivieren Sie ueber **"Archivieren"** in der Auswahlleiste.
- **"Als Archivdatei speichern und loeschen"** (nur fuer ein Projekt): G.R.E.A.T. laedt eine Archivdatei `<Projektname>.great-archiv.zip` herunter und loescht das Projekt erst danach. Kann die Datei nicht erzeugt werden, bleibt das Projekt erhalten. Pruefen Sie, ob die Datei in Ihrem Download-Ordner angekommen ist.

Archivierte Projekte stehen unter der Projektliste im aufklappbaren Bereich **"Archiv"** mit dem Archivierungsdatum. Dort koennen Sie ein Projekt **wiederherstellen**, als **Archivdatei** herunterladen oder **endgueltig loeschen** (mit Rueckfrage).

![Bereich Archiv](./screenshots/02-06-archiv.png)

**Was steht in der Archivdatei?** Alles, was zum Projekt gehoert: Kategorien und Werte, Regeln, logische Constraints, Entscheidungstabelle mit ihren Constraints, Seed-Saetze, alle Generierungen mit ihren Testfaellen und Einstellungen, Projektinformationen und Dateianhaenge mit Inhalt. Nicht enthalten sind Benutzer, Freigaben und die projektuebergreifenden Datenklassen.

**Archivdatei importieren:** Der Knopf **"Archivdatei importieren"** neben "Projekt anlegen" legt das Projekt aus der Datei vollstaendig wieder an, als aktives Projekt. Gibt es den Namen schon, heisst das neue Projekt "Name (wiederhergestellt)". Wer importiert, erhaelt die Bearbeiter-Freigabe. Eine Komplettsicherung (10.3) ist keine Archivdatei und wird hier abgelehnt.

**Rechte:** Archivieren, Wiederherstellen und die Archivdatei sind wie das Loeschen Nutzern mit Schreibrecht und Bearbeiter-Freigabe fuer das Projekt vorbehalten.

> **Tipp:** Fuer lesbare, versionierbare Modelle ohne Generierungen eignet sich weiterhin der Modell-Export (2.4); fuer eine vollstaendige Sicherung eines einzelnen Projekts die Archivdatei.

### 2.7 Projektgruppen

Eine **Projektgruppe** fasst zusammengehoerige Projekte zusammen, z. B. alle Projekte, die aus einer User Story entstehen: das Projekt fuer die fachlichen Kombinationen, je ein Grenzwert-Projekt pro Wertebereich und das Projekt mit der Entscheidungstabelle (11.7).

- **Gruppe anlegen:** **"Neue Projektgruppe"** neben "Anlegen" oeffnet ein Feld fuer den Namen; **"Gruppe anlegen"** legt die leere Gruppe an. Darunter oeffnet sich gleich das Feld fuer ihr erstes Projekt.
- **Projekt in einer Gruppe anlegen:** **"+ Projekt"** in der Zeile der Gruppe legt ein neues Projekt direkt in dieser Gruppe an. Alternativ beim Anlegen oben die Gruppe auswaehlen (2.1). Eine leere Gruppe zeigt einen Hinweis, wie sie gefuellt wird.
- **Zuordnen:** Vorhandene Projekte in der Liste ankreuzen, in der Auswahlleiste unter **"In Gruppe verschieben"** eine Gruppe oder **"Neue Gruppe …"** waehlen und **"Zuordnen"**. **"Aus der Gruppe nehmen"** loest die Zuordnung.
- **Eine Ebene:** Eine Gruppe enthaelt Projekte, aber keine weiteren Gruppen – wie die Gruppen, die die KI-Anforderungs-Analyse anlegt.
- **Ansicht:** Die Projektliste zeigt zuerst die Gruppen (alphabetisch) mit ihren Projekten, darunter **"Ohne Gruppe"**. Der Pfeil klappt eine Gruppe zu. Die Suche findet Projekte auch ueber den Gruppennamen.
- **Umbenennen** und **Aufloesen** stehen in der Zeile der Gruppe. Beim Aufloesen entfaellt nur die Gruppe; ihre Projekte bleiben unveraendert erhalten.

**Rechte:** Eine Gruppe hat keine eigenen Freigaben; jedes Projekt behaelt seine. Sie sehen eine Gruppe, wenn Sie mindestens eines ihrer Projekte sehen (Admins und der Ersteller immer), und darin nur Ihre Projekte. Zuordnen darf, wer Schreibrecht auf das Projekt hat; Umbenennen und Aufloesen der Ersteller, ein Admin oder wer alle Projekte der Gruppe bearbeiten darf. Archivdatei und Datensicherung merken sich den Gruppennamen; beim Import wird die Gruppe bei Bedarf angelegt.

### 2.8 Rueckgaengig und Wiederholen

Aenderungen am Testmodell lassen sich zuruecknehmen. Jedes Projekt hat **eine gemeinsame Historie** fuer alle Reiter: **Strg+Z** (Mac: Cmd+Z) oder **↩ Rueckgaengig** rechts neben „Testmodell / Projektinformationen“ nimmt die letzte Aenderung im Projekt zurueck, egal in welchem Reiter sie war. **Strg+Y** (oder Strg+Umschalt+Z) bzw. **↪ Wiederholen** fuehrt sie erneut aus. Der Tooltip der Knoepfe nennt, was zurueckgenommen wird, z. B. „Rueckgaengig: Regel geloescht“.

| Bereich | Rueckgaengig moeglich fuer |
|---------|----------------------------|
| Kategorien | Anlegen, Loeschen (samt Werten und den dabei geloeschten Regeln), Umbenennen, Sortieren, Typ, Kategoriegewicht |
| Werte | Anlegen, Loeschen (samt den dabei geloeschten Regeln), Umbenennen, Sortieren, Risiko, Datentyp, Fehlerwert, Default-Wert, Werteliste einfuegen, Massenbearbeitung (3.4), Grenzwertanalyse (3.9), Datenklasse uebernehmen |
| Klassische Regeln | Anlegen, Bearbeiten, Loeschen (5.1) |
| Logische Constraints | Anlegen, Bearbeiten, Loeschen (5.7) |
| Orakel-Regeln | Anlegen, Bearbeiten, Loeschen, Reihenfolge, Umwandeln einer klassischen Regel (5.8) |
| Seed-Saetze | Anlegen, CSV-Import, Aendern, Loeschen (6.10), Speichern als Seed-Satz im Klassifikationsbaum |
| Entscheidungstabelle | Zellen aendern, Tabelle erzeugen, Zusammenfassen (4.3); kurz hintereinander geaenderte Zellen bilden einen Schritt |
| Generierungen | Umbenennen, Loeschen samt Testfaellen und Ergebniswerten |

- Nach dem Loeschen erscheint unten rechts ein Hinweis mit **Rueckgaengig**; ein Klick nimmt genau dieses Loeschen zurueck, solange danach nichts anderes geaendert wurde.
- In einem Eingabefeld wirken Strg+Z und Strg+Y nur auf den getippten Text, nicht auf das Modell.
- Die Historie gilt fuer die Sitzung im geoeffneten Projekt (bis zu 100 Schritte). Nach dem Neuladen der Seite oder beim Wechsel in ein anderes Projekt beginnt sie leer.
- Wird ein geloeschter Wert oder eine geloeschte Kategorie zurueckgeholt, zeigen logische Constraints und Orakel-Regeln, die dadurch ungueltig wurden, wieder darauf und sind wieder gueltig. Orakel-Regeln, die mit ihrer Ergebniskategorie entfallen sind, kommen an ihrer alten Stelle zurueck.
- Eine geloeschte Generierung kehrt mit Namen, Testfaellen und Ergebniswerten zurueck; die Rueckgabe ist bis zu 12 Stunden nach dem Loeschen moeglich. Auf der Seite „Generierungen“ (ausserhalb eines Projekts) geht das nur ueber den Hinweis direkt nach dem Loeschen.
- Ein wiederhergestellter Seed-Satz ist nicht mehr mit den Generierungen verknuepft, die ihn verwendet haben.
- Hat sich der Stand inzwischen anders geaendert (z. B. durch eine andere Person), meldet G.R.E.A.T., dass Rueckgaengig nicht moeglich war, und leert die Historie.

## 3. Kategorien & Werte

Kategorien sind die Grundbausteine eines Testprojekts. Jede Kategorie entspricht einem Testparameter (z. B. "Betriebssystem", "Browser", "Datenbank").

### 3.1 Kategorien anlegen

![Kategorie anlegen](./screenshots/03-01-kategorie-anlegen.png)

1. Oeffnen Sie ein Projekt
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

### 3.2 Kategorien umbenennen & loeschen

| Aktion | Wie |
|--------|-----|
| **Umbenennen** | Rechtsklick → "Umbenennen" oder **F2** auf ausgewaehlter Kategorie |
| **Loeschen** | Rechtsklick → "Loeschen" (mit Bestatigung) |
| **Typ aendern** | Rechtsklick → "Typ: Normal/Ursache/Wirkung" |

### 3.3 Kategorie-Typen im Detail

**Ergebnis-Kategorien (`is_result=True`):**
- Werden **nicht** bei der automatischen Testfall-Generierung beruecksichtigt
- Werden aus den **Orakel-Regeln** automatisch gefuellt (5.8) oder nach der Generierung von Hand in der Testfalltabelle eingetragen
- Erkennbar am **E**-Badge im Kategoriebaum

### 3.4 Werte verwalten

Jede Kategorie kann beliebig viele Werte enthalten. Werte stellen die moeglichen Eingabewerte fuer einen Testparameter.

![Werte verwalten](./screenshots/03-04-werte-verwalten.png)

| Aktion | Wie |
|--------|-----|
| **Wert hinzufuegen** | Klick auf "+" neben der Kategorie |
| **Wert umbenennen** | Rechtsklick → "Umbenennen" oder **F2** |
| **Wert loeschen** | Rechtsklick → "Loeschen" |
| **Werte sortieren** | Drag & Drop im Wertelistenbereich |
| **Werteliste einfuegen** | Liste kopieren (eine Zeile je Wert, auch Spalte oder Zeile aus einer Tabelle) und ins Feld „Neuer Wert“ einfuegen |
| **Mehrere Werte auswaehlen** | **Strg**-Klick (Mac: **Cmd**) auf einzelne Werte, **Umschalt**-Klick fuer einen Bereich, Rechtsklick auf die Kategorie → „Alle Werte auswaehlen“ |

**Werteliste einfuegen:** Enthaelt die Zwischenablage mehrere Zeilen oder Tabellenzellen, legt G.R.E.A.T. jeden Eintrag als eigenen Wert an. Leere Zeilen werden ignoriert, Leerzeichen am Rand entfernt. Werte, die es in der Kategorie schon gibt, werden uebersprungen; die Meldung nennt, wie viele. Ein einzelner Wert wird wie gewohnt ins Feld eingefuegt.

**Massenbearbeitung:** Sobald mehrere Werte ausgewaehlt sind (auch aus verschiedenen Kategorien), erscheint ueber dem Baum eine Leiste:

| Aktion | Wirkung |
|--------|---------|
| **Risiko** | setzt die Risiko-Gewichtung (1–10, siehe 3.7) fuer alle ausgewaehlten Werte |
| **Als Fehlerwert** / **Als gueltig** | markiert alle ausgewaehlten Werte als Fehlerwert bzw. wieder als gueltig (3.5) |
| **Loeschen** (oder Taste **Entf**) | loescht alle ausgewaehlten Werte nach Rueckfrage; Regeln mit diesen Werten werden mitgeloescht, verweisende Constraints nach einer weiteren Rueckfrage als ungueltig markiert |
| **Auswahl aufheben** | beendet die Mehrfachauswahl (ebenso ein normaler Klick auf einen Wert) |

Jede Sammelaktion und das Einfuegen einer Werteliste ist **ein** Schritt fuer Rueckgaengig/Wiederholen (Strg+Z / Strg+Y).

**Werte-Zaehler:** Rechts neben jeder Kategorie zeigt ein Badge die Anzahl der Werte an. Ist die Kategorie noch nicht geoeffnet, erscheint "…" — ein Klick laedt die Werte.

### 3.5 Fehlerwerte markieren

Fehlerwerte (auch "Ungueltige Werte" genannt) sind Eingaben, die **nicht erlaubt** sind und die das System ablehnen soll. Sie sind wichtig fuer negative Tests.

![Fehlerwert markieren](./screenshots/03-05-fehlerwert.png)

**Markierung als Fehlerwert:**
1. Rechtsklick auf den Wert
2. **"Als Fehlerwert markieren"** anklicken
3. Der Wert wird mit einem **✕**-Symbol (rot) gekennzeichnet

**Verhalten bei Generierung:**
- Fehlerwerte werden in die Testfallgenerierung einbezogen; standardmaessig mit **hoechstens einem Fehlerwert je Testfall** (6.9)
- Testfaelle mit Fehlerwerten werden **ans Ende der Liste** sortiert
- Im Export erscheint eine Spalte "Fehlerwert" (JA/NEIN)

### 3.6 Default-Wert (Lineare Expansion)

Die Strategie **"Lineare Expansion"** benoetigt pro Kategorie einen **Default-Wert**. Die Default-Werte aller Kategorien bilden zusammen den **Basistestfall (TF_1)**. In jedem weiteren Testfall weicht genau eine Kategorie davon ab; alle anderen Kategorien behalten ihren Default-Wert.

Waehlen Sie als Default den **ueblichen, gueltigen Normalfall** (z. B. die haeufigste Eingabe), nicht den riskantesten Wert: Der Basistestfall ist die Referenz, gegen die jede Abweichung geprueft wird. Ein **Fehlerwert** wird nie als Basis verwendet. Hat eine Kategorie keinen Default, gilt ihr gueltiger Wert mit dem **hoechsten Risikogewicht**; haben alle gueltigen Werte dasselbe Gewicht (z. B. alle 1), ihr erster gueltiger Wert. Die Generierung weist in beiden Faellen darauf hin.

**MC/DC** (6.7) bildet seinen Basistestfall nach denselben Regeln. Bei **Risk-Based** (6.8) entscheidet der Default nur bei gleichem Risiko ueber das Umfeld der Fokus-Testfaelle.

![Default-Wert](./screenshots/03-06-default-wert.png)

**Default-Wert setzen:**
1. Rechtsklick auf den Wert
2. **"★ Als Default markieren"** anklicken
3. Der Wert wird mit einem **★**-Symbol (gold) gekennzeichnet

**Per Tastatur:** Wert anklicken und **D** druecken. Die Taste schaltet den Default ein und aus.

**Default-Wert entfernen:**
1. Rechtsklick auf den Default-Wert
2. **"✕ Default entfernen"** anklicken (oder Wert anklicken und **D** druecken)

> **Wichtig:** Pro Kategorie kann nur **ein** Default-Wert existieren. Setzen Sie einen neuen Default, wird der alte automatisch entfernt.

**Symbolueberblick:**

| Symbol | Bedeutung | Farbe |
|--------|-----------|-------|
| ★ | Default-Wert (Lineare Expansion) | Gold/Amber |
| ✕ | Fehlerwert (nicht erlaubt) | Rot |
| R1–R10 | Risiko-Gewichtung | Orange |

### 3.7 Risiko-Gewichtung

Risiko-Gewichte (1–10) steuern die Strategie **"Risikobasiert"** (6.8). Es gibt zwei Ebenen:

- **Wertgewicht:** Eingabefeld neben jedem Wert (Standard 1). Werte mit Gewicht ueber 2 tragen das Badge **R{n}**.
- **Kategoriegewicht:** Eingabefeld "Kategoriegewicht" oben in der aufgeklappten Kategorie (Standard 1). Ein Gewicht ueber 1 zeigt die Kopfzeile als **×{n}**.

![Risiko-Gewichtung](./screenshots/03-07-risiko.png)

**So wird verteilt:** Jede Kategorie erhaelt ihren Anteil am Gesamtgewicht aller Kategorien; dieser Anteil wird nach den Wertgewichten auf ihre Werte verteilt. Kategorien ohne eigenes Gewicht zaehlen mit 1.

> **Beispiel:** Kategorie "Gewicht" hat das Gewicht 3, "Zone" das Gewicht 1. "Gewicht" erhaelt damit 3/4, "Zone" 1/4. Die Werte "leicht" (1) und "schwer" (3) teilen sich die 3/4 im Verhaeltnis 1 : 3: "leicht" = 3/16, "schwer" = 9/16. "EU" und "Welt" (je 1) erhalten je 1/8.

Die Gewichte gehen mit Modelldatei und Datensicherung mit. Die Risikospalte der Testfalltabelle und die Risikoabdeckung (Kapitel 7) verwenden weiterhin die Wertgewichte.

### 3.8 Drag & Drop Sortierung

Kategorien und Werte koennen per **Drag & Drop** sortiert werden:

- **Kategorien:** Ziehen Sie eine Kategorie im Baum nach oben/unten
- **Werte:** Ziehen Sie einen Wert in der Werteliste um. Werte lassen sich nur innerhalb ihrer Kategorie verschieben.

Beide Aktionen lassen sich mit **Strg+Z** rueckgaengig machen (2.8). Waehrend der Eingabe in einem Feld wirken Strg+Z und Strg+Y nur auf den getippten Text, nicht auf das Modell.

Die Sortierung bestimmt die Reihenfolge in generierten Testfaellen und Exporten.

### 3.9 BVA (Grenzwertanalyse)

**Boundary Value Analysis (BVA)** generiert automatisch Testwerte an den Grenzen von Wertebereichen. Sie ist direkt in der Kategorieverwaltung integriert.

![BVA-Dialog](./screenshots/03-09-bva.png)

**Einstieg:**
1. Rechtsklick auf eine Kategorie oder Klick auf das **BVA-Symbol** (↗↘) neben der Kategorie
2. Der BVA-Dialog oeffnet sich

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
| Untere Grenze | 10 | Gueltig |
| Innerhalb | 11 | Gueltig |
| Innerhalb | 99 | Gueltig |
| Obere Grenze | 100 | Gueltig |
| Oberhalb | 101 | Fehlerwert (✕) |

**Multi-Range BVA (mehrere Bereiche):**
Fuer komplexe Szenarien mit mehreren erlaubten/verbotenen Bereichen:
1. Im BVA-Dialog auf **"Mehrere Bereiche"** umschalten
2. Pro Bereich Minimum, Maximum und erlaubten/verbotenen Status definieren
3. BVA generiert Werte an allen Grenzen aller Bereiche

**Ergebnis:**
- Gueltige Werte werden als normale Werte angelegt
- Ungueltige Werte (außerhalb der Bereiche) werden automatisch als **Fehlerwerte** (✕) markiert
- Die Werte erscheinen in der Kategorie und koennen sofort fuer die Generierung verwendet werden

---

### 3.10 Klassifikationsbaum

Der Reiter **Klassifikationsbaum** zeigt das Testmodell als Baum nach der Klassifikationsbaum-Methode: Wurzel, darunter die Kategorien (Klassifikationen), darunter deren Werte (Klassen). Unter dem Baum steht die Testfallmatrix mit einer Spalte je Klasse; ein Punkt (●) markiert die Klasse, die der Testfall verwendet.

![Klassifikationsbaum](./screenshots/03-10-klassifikationsbaum.png)

| Aktion | Bedienung |
|--------|-----------|
| Klassifikation oder Klasse hinzufuegen | "+ Klassifikation" bzw. "+ Klasse" |
| Umbenennen | Doppelklick oder F2 |
| Loeschen | Entf (mit Rueckfrage) |
| Reihenfolge aendern | Ziehen oder Alt+Pfeiltaste |
| Rueckgaengig / Wiederholen | Strg+Z / Strg+Y |
| Zoomen | Strg+Mausrad, "+" und "−", "Einpassen" |
| Testfall umbenennen | Doppelklick auf den Namen in der Testfallmatrix (6.12) |
| Manuellen Testfall anlegen | "+ Testfall", dann je Klassifikation eine Klasse anklicken; Regelverstoesse werden sofort markiert |
| Exportieren | SVG oder PNG, wahlweise mit Matrix |

Symbole: ★ Ergebnis-Kategorie, ⚠ Fehlerwert, ◆ Standardwert. Manuell angelegte Testfaelle lassen sich als Seed-Satz speichern (6.10).

---

## 4. Entscheidungstabelle

Die **Entscheidungstabelle** (Cause-Effect-Table) ist eine systematische Testdesign-Technik nach ISTQB. Sie modelliert die logischen Zusammenhaenge zwischen **Ursachen** (Eingaben) und **Wirkungen** (Ergebnisse) und generiert daraus minimale, vollstaendige Testsaetze.

### 4.1 Ueberblick & Einstieg

![Entscheidungstabelle Ueberblick](./screenshots/04-01-uebersicht.png)

**Einstieg:**
1. Oeffnen Sie ein Projekt
2. Klicken Sie auf den **"Entscheidungstabelle"** Button im Bereich "Kategorien & Werte"
3. Die Entscheidungstabelle-Ansicht oeffnet sich in einem neuen Karteireiter

**Wichtige Regel:**
- Sobald die Entscheidungstabelle aktiv ist, werden die klassischen Kombinatorik-Strategien (All Combinations, Pairwise, etc.) **ausgegraut**
- Die Generierung erfolgt ausschliesslich ueber die Entscheidungstabelle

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
- Der Typ kann jederzeit nachtraeglich geaendert werden

### 4.3 Entscheidungstabelle-Ansicht

![Entscheidungstabelle Ansicht](./screenshots/04-03-tabelle.png)

Die Tabelle besteht aus drei Bereichen:

**Obere Halfte — Ursachen (Conditions):**
| Spalte | Bedeutung |
|--------|-----------|
| Ursache-Name | Kategoriename der Ursache |
| Ja/Nein/— | Wertzuordnung fuer diese Regel (Spalte) |

**Trennlinie:** Visuelle Trennung zwischen Ursachen und Wirkungen

**Untere Halfte — Wirkungen (Effects):**
| Spalte | Bedeutung |
|--------|-----------|
| Wirkung-Name | Kategoriename der Wirkung |
| Ja/Nein/Text/— | Ergebnis fuer diese Regel (Spalte) |

**Rechte Spalte — Constraints:**
- Constraints pro Ursache (E, O, I, R, M, siehe 4.5)

**Jede vertikale Spalte** repraesentiert eine **Regel** (ein Testfall).

### 4.4 Automatische Regelgenerierung

Bei Aktivierung der Entscheidungstabelle generiert G.R.E.A.T. **automatisch** alle gueltigen Kombinationen der Ursachen:

- Bei 2 Ursachen: 2 × 2 = **4 Regeln** (Ja/Ja, Ja/Nein, Nein/Ja, Nein/Nein)
- Bei 3 Ursachen: 2 × 2 × 2 = **8 Regeln**
- Bei n Ursachen: **2^n Regeln**

**Ablauf:**
1. Tabelle wird mit allen Ursache-Kombinationen befuellt
2. Wirkungen sind initial leer (—)
3. Sie fueullen die Wirkungen manuell oder halb-automatisch
4. Mit **"Regeln zusammenfassen"** fassen Sie gleichwertige Regeln zusammen (Collapsing, siehe 4.7)

> **Erneut generieren:** Sind bereits Wirkungen eingetragen, fragt "Regeln generieren" nach: **Wirkungen uebernehmen** (fuer Regeln mit denselben Ursachen), **Alle Wirkungen verwerfen** oder **Abbrechen**.

> **Hinweis:** Die Anzahl der Regeln wird durch die Maximale-Testfaelle-Einstellung begrenzt (Default 1000).

### 4.5 Constraints (E, O, I, R, M)

**Constraints** (Einschraenkungen) definieren logische Zusammenhaenge zwischen Ursachen. Sie reduzieren die Anzahl der gueltigen Kombinationen und damit der Testfaelle.

| Constraint | Abkuerzung | Bedeutung | Beispiel |
|------------|-----------|-----------|----------|
| **Exclusive** | E | Maximal eine Ursache kann "Ja" sein | Nur ein Format kann ausgewaehlt sein |
| **One-and-Only-One** | O | Genau eine Ursache muss "Ja" sein | Genau eine Zahlungsart muss gewaehlt werden |
| **Inclusive** | I | Mindestens eine Ursache muss "Ja" sein | Mindestens eine Kontaktmoeglichkeit muss angegeben werden |
| **Requires** | R | Wenn A="Ja", dann B="Ja" | Wenn "Premium", dann "Login erforderlich" |
| **Mask** | M | Wenn Wirkung A gesetzt ist (X), wird Wirkung B geleert | Wenn "Versandkostenfrei liefern", dann keine "Versandkosten berechnen" |

**Anwendung:**
- E, O und I gelten fuer eine Gruppe von Ursachen, R fuer zwei Ursachen, M fuer zwei Wirkungen.
- Beim Erzeugen der Tabelle werden Kombinationen entfernt, die E, O, I oder R verletzen.
- M wirkt beim Eintragen der Wirkungen: Setzen Sie Wirkung A auf X (im Text-Modus: ein beliebiger Text), wird Wirkung B in dieser Regel geleert.
- Aendern Sie Constraints, wird eine vorhandene Tabelle beim Schliessen des Dialogs neu erzeugt. Bereits eingetragene Wirkungen bleiben fuer gleiche Ursachen-Kombinationen erhalten.
- Constraints werden mit der Modelldatei und der Datensicherung gespeichert (ueber die Kategorienamen).

> **Beispiel:** Das Beispielprojekt "Versandoptionen – Entscheidungstabelle mit Constraints" nutzt alle fuenf Typen.

### 4.6 Constraint-Dialog

![Constraint-Dialog](./screenshots/04-06-constraint-dialog.png)

**Oeffnen:** Im Reiter **Entscheidungstabelle** auf **"Constraint hinzufuegen"** klicken.

**Im Dialog:**
1. **Constraint-Typ** auswahlen (E, O, I, R, M)
2. **Betroffene Ursachen** markieren (mehrere auswahlbar)
3. Bei **Requires (R)**: Ursache A (Ausloeser) und Ursache B (Anforderung) waehlen
4. Bei **Mask (M)**: Wirkung A (Ausloeser) und Wirkung B (wird geleert) waehlen
5. **"Anwenden"** → Der Constraint wird gespeichert und unten im Dialog aufgelistet; dort laesst er sich auch loeschen
6. **Dialog schliessen** → Eine vorhandene Tabelle wird mit den geaenderten Constraints neu erzeugt

**Erklaerung im Dialog:** Unten im Dialog erklaert ein Kasten den gewaehlten Constraint-Typ mit einem Beispiel. Ueber das Haekchen **"Erklaerung zum Constraint-Typ anzeigen"** blenden Sie ihn aus und ein; die Einstellung bleibt im Browser gespeichert.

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
- Die Anzahl der Regeln (Testfaelle) wird reduziert
- Die Vollstaendigkeit bleibt gewaehrleistet
- Collapsing starten Sie mit dem Knopf **"Regeln zusammenfassen"**; die Anzahl zusammengefasster Regeln steht danach am Knopf

### 4.8 Don't Care (—)

**"—" (Don't Care / Irrelevant)** bedeutet: "Der Wert dieser Ursache ist fuer diese Regel unerheblich."

**Entsteht durch:**
- Collapsing ("Regeln zusammenfassen", siehe 4.7)
- Manuelle Auswahl von **"—"** in der Auswahlliste einer Ursachen-Zelle

**Bei der Generierung:**
- Don't Care bedeutet: "Beide Werte (Ja und Nein) sind moeglich"
- Daraus werden **zwei Testfaelle** generiert (einer mit Ja, einer mit Nein)
- Dies gewaehrleistet, dass keine Kombination uebersehen wird

**Beispiel:**
| Ursache A | Ursache B | Wirkung |
|-----------|-----------|---------|
| — | Ja | X=Ja |

→ Generiert: (A=Ja, B=Ja → X=Ja) **und** (A=Nein, B=Ja → X=Ja)

### 4.9 Extended Entry (multiple Werte pro Ursache)

Klassische Entscheidungstabellen verwenden nur **Ja/Nein** (binar). G.R.E.A.T. unterstuetzt **Extended Entry**: multiple Werte pro Ursache in einer Regel.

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

Neben binaren Wirkungen (Ja/Nein) koennen Wirkungen als **freier Text** definiert werden.

**Einstellung:**
- Rechtsklick auf Wirkungskategorie → **"Wirkungen als Text"** aktivieren
- Ab jetzt koennen in der Tabelle beliebige Textwerte eingetragen werden

**Beispiel:**
| Ursache: Login | Wirkung: Nachricht |
|---------------|-------------------|
| Ja | "Willkommen" |
| Nein | "Bitte melden Sie sich an" |

**Vorteil:**
- Direkt die erwarteten Testergebnisse als Text
- Bessere Nachvollziehbarkeit der Testfaelle

### 4.11 Checksum-Validierung

Die **Checksum-Validierung** prueft, ob die Tabelle konsistent ist:

**Pruefung:**
- Jede Regel hat eine eindeutige Kombination von Ursache-Werten
- Keine zwei Regeln haben identische Ursache-Werte (Duplikat)
- Alle Wirkungen sind fuer jede Regel definiert (oder explizit Don't Care)

**Anzeige:**
- **Gruen:** Tabelle ist konsistent ✓
- **Rot:** Widerspruch oder Luecke erkannt ✕
- Hover zeigt Details zur Fehlermeldung

**Aktivierung:**
- In der Tabelle-Toolbar auf **"Checksum pruefen"** klicken

### 4.12 Widerspruchserkennung

G.R.E.A.T. erkennt automatisch **Widersprueche** in der Entscheidungstabelle:

| Typ | Beschreibung | Beispiel |
|-----|-------------|----------|
| **Duplikat** | Zwei Regeln mit gleichen Ursachen | Regel 1 und 3 haben beide A=Ja, B=Ja |
| **Konflikt** | Gleiche Ursachen, unterschiedliche Wirkungen | Regel 1: A=Ja → X=Ja; Regel 2: A=Ja → X=Nein |
| **Unmoeglich** | Constraint wird verletzt | E-Constraint, aber zwei Ursachen sind "Ja" |

**Anzeige:**
- Betroffene Zellen/Regeln werden **rot markiert**
- Toast-Nachricht mit Beschreibung des Widerspruchs
- **"Widersprueche anzeigen"** Button in der Toolbar

### 4.13 Vollstaendigkeitspruefung (Luecken)

Die **Vollstaendigkeitspruefung** identifiziert **fehlende Kombinationen** der Ursachen:

**Prinzip:**
- Alle moeglichen Ursache-Kombinationen werden mit der Tabelle verglichen
- Fehlende Kombinationen werden als **Luecken** markiert

**Anzeige:**
- **Vollstaendig:** Alle Kombinationen abgedeckt ✓
- **Luecken:** n Kombinationen nicht abgedeckt (Details aufklappbar)

**Beispiel:**
- 2 Ursachen (A, B) → 4 moegliche Kombinationen
- Tabelle hat nur 3 Regeln → 1 Luecke
- Luecke: "A=Nein, B=Nein" ist nicht in der Tabelle

**Aktion:**
- **"Luecken auffuellen"** → fehlende Regeln werden automatisch hinzugefuegt
- Oder manuell: neue Regel mit den fehlenden Werten hinzufuegen

### 4.14 Ursache-Wirkungs-Graph

Unter der Entscheidungstabelle fasst der **Ursache-Wirkungs-Graph** die Tabelle zusammen. Er beantwortet zwei Fragen: Welche Ursachen bestimmen welche Wirkung? Und welche Constraints gelten?

![Ursache-Wirkungs-Graph](./screenshots/04-14-graph.png)

| Element | Bedeutung |
|---------|-----------|
| Rechteck links (blau) | Ursache |
| Rechteck rechts (gruen) | Wirkung |
| Pfeil Ursache → Wirkung | Die Ursache bestimmt den Wert der Wirkung mit |
| Kreis **E**, **O**, **I** | Constraint ueber eine Gruppe von Ursachen (hoechstens eine, genau eine, mindestens eine) |
| Kreis **R** mit Pfeil | Ursache 1 erfordert Ursache 2 |
| Kreis **M**, gestrichelt | Wirkung 1 maskiert Wirkung 2 |

**Woher kommen die Pfeile?** Aus den eingetragenen Wirkungen: Fuer jede Wirkung sucht G.R.E.A.T. die kleinste Gruppe von Ursachen, die ihren Wert in allen Regeln eindeutig festlegt. Solange keine Wirkungen eingetragen sind, zeigt der Graph nur die Ursachen, die Wirkungen und die Constraints. Bei Constraints wie O kann eine Ursache stellvertretend fuer eine andere stehen: Ist genau eine von "Standardversand", "Expressversand" und "Abholung im Shop" gewaehlt, legt "Abholung im Shop = Nein" bereits fest, dass versendet wird.

**Bedienung:** Der Graph aktualisiert sich bei jeder Aenderung der Tabelle oder der Constraints. Mit **−**, **+** und **Zuruecksetzen** zoomen Sie. Fahren Sie mit der Maus ueber einen Knoten, werden die uebrigen abgeblendet; der Tooltip zeigt den vollstaendigen Namen bzw. Typ und Beschreibung des Constraints.

> **Beispiel:** Oeffnen Sie das Beispielprojekt "Versandoptionen – Entscheidungstabelle mit Constraints". Der Graph zeigt alle fuenf Constraint-Typen, zum Beispiel den Kreis **O** an den drei Versandarten und den gestrichelten Kreis **M** von "Versandkostenfrei liefern" zu "Versandkosten berechnen".

### 4.15 Testfaelle und Export aus der Entscheidungstabelle

Die Entscheidungstabelle wird je Projekt **automatisch gespeichert**: nach "Regeln generieren", "Regeln zusammenfassen" und jeder Aenderung einer Zelle (Anzeige "Gespeichert" neben den Knoepfen). Beim naechsten Oeffnen ist sie wieder da; sie ist auch in Datensicherung und Modelldatei enthalten.

**In Testfaelle uebernehmen**

1. Ursachen und Wirkungen ausfuellen.
2. Auf **"In Testfaelle uebernehmen"** klicken.
3. G.R.E.A.T. legt eine neue Generierung "Entscheidungstabelle" an, mit **einem Testfall je Regel**:
   - Ursachen werden zu Eingabewerten. Y/N wird auf die ersten beiden Werte der Kategorie abgebildet (z. B. "ja"/"nein"), sonst auf "ja"/"nein".
   - Wirkungen werden zum **erwarteten Ergebnis**. Im Binaer-Modus wird X zum ersten Wert der Kategorie, eine leere Zelle zum zweiten; im Text-Modus wird der eingetragene Text uebernommen.
   - Don't Care (—) wird als **"beliebig"** uebernommen: ein Testfall je Regel, die Testerin oder der Tester waehlt einen passenden Wert.
4. Die Testfaelle stehen im Reiter **"Generierte Testfaelle"** und lassen sich in **allen Formaten** exportieren (CSV, Excel, JSON, JSON data-driven, Gherkin, pytest, Robot, Markdown, Xray, TestRail, Azure DevOps). In den Testmanagement-Formaten stehen die Wirkungen unter "Expected Result", in Gherkin als "Dann"-Schritte.

Haben sich die Ursachen seit dem Speichern geaendert (Kategorie hinzugefuegt oder entfernt), zeigt G.R.E.A.T. einen Hinweis; die Uebernahme ist dann erst nach "Regeln generieren" moeglich.

**Tabelle exportieren**

**"Tabelle exportieren"** speichert die Entscheidungstabelle in der klassischen Darstellung (Bedingungen und Aktionen als Zeilen, Regeln R1 … Rn als Spalten) als **CSV**, **Excel** oder **Markdown**, z. B. fuer Reviews mit der Fachseite oder die Testdokumentation.

> **Beispiel:** Im Beispielprojekt "Retourenabwicklung – Entscheidungstabelle" ist eine vollstaendig ausgefuellte Tabelle mit 8 Regeln gespeichert.

---

## 5. Regeln (klassisch)

Regeln definieren Zusammenhaenge zwischen Werten verschiedener Kategorien. Sie reduzieren den Testraum auf relevante Kombinationen.

### 5.1 Regeltypen ueberblick

| Typ | Symbol | Bedeutung | Farbe |
|-----|--------|-----------|-------|
| **Verboten** (Forbidden) | ✕ | Wenn A=X, dann B!=Y | Rot |
| **Abhaengig** (Dependency) | → | Wenn A=X, dann B=Y | Violett |
| **Kombinieren** (Combine) | ⊂ | Wenn A=X, dann B in [Y,Z,...] | Gruen |

**Benennen und bearbeiten:** Jede Regel kann einen frei waehlbaren **Namen** tragen (optional, z. B. „Kein Bargeld bei Auslandsversand“); er steht in der Regel-Liste ueber der Regel. Mit dem Stift-Symbol an einer Regel laden Sie sie ins Formular und aendern Name, Regeltyp, Wenn und Dann; **„Aenderungen speichern“** uebernimmt sie, **„Abbrechen“** verwirft sie. Die Regel behaelt ihre Nummer. Beim Speichern gelten dieselben Pruefungen wie beim Anlegen (5.6). Name und Aenderungen gehen in Modell-Export, Datensicherung und den Modellstand der Generierungen ein (6.15).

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

### 5.3 Abhaengigkeiten (Dependency)

Eine Abhaengigkeit sagt: "Wenn Kategorie A den Wert X hat, **muss** Kategorie B den Wert Y haben."

![Dependency-Regel](./screenshots/05-03-dependency.png)

**Beispiel:**
- Wenn **Datenbank = Oracle**, dann **Treiber = JDBC**
- Bei der Generierung mit Regeln entstehen nur Testfaelle, in denen die Abhaengigkeit erfuellt ist; die Generierung waehlt die uebrigen Werte so, dass alle anderen Regeln und Constraints ebenfalls eingehalten werden.

### 5.4 Kombinieren (Combine)

Eine Combine-Regel sagt: "Wenn Kategorie A den Wert X hat, darf Kategorie B **nur** einen der Werte aus der Liste [Y, Z, ...] haben."

![Combine-Regel](./screenshots/05-04-combine.png)

**Beispiel:**
- Wenn **Betriebssystem = Linux**, dann **Webserver in [Apache, Nginx]**
- Andere Webserver (IIS, Tomcat) werden fuer Linux ausgeschlossen

### 5.5 Regelvisualisierung

![Regelvisualisierung](./screenshots/05-05-visualisierung.png)

Im Reiter **Regeln** stehen unter der Regel-Liste die **Regel-Verbindungen**: G.R.E.A.T. zeigt Regeln als **SVG-basierte Verbindungslinien** zwischen den Werten verschiedener Kategorien. Nach dem Anlegen oder Loeschen einer Regel aktualisiert sich die Darstellung von selbst.

| Regeltyp | Linienstil | Farbe |
|----------|-----------|-------|
| Verboten | Gestrichelt + ✕ | Rot |
| Abhaengig | Durchgehend + → | Violett |
| Kombinieren | Punktiert + ⊂ | Gruen |

**Interaktion:**
- **Hover:** Mauszeiger ueber Linie zeigt Tooltip mit Regeldetails
- **Refresh:** ↻-Button aktualisiert die Visualisierung
- **Hoehe anpassen:** Resize-Handle zum Vergrößern/Verkleinern

### 5.6 Regelwidersprueche erkennen

G.R.E.A.T. prueft Regeln an diesen Stellen:

- **Duplikate:** Beim Anlegen wird eine Regel, die es schon gibt, abgelehnt. Die Regel wird nicht gespeichert, und es erscheint eine Fehlermeldung.
- **Widersprueche:** Erzwingt eine neue Regel einen anderen Wert als eine bestehende, erscheint beim Speichern der Hinweis „Regelwiderspruch mit Regel #…“. Die betroffenen Regeln bleiben in der Liste markiert.
- **Tote Werte:** Werte, die durch die Regeln in keinem Testfall mehr vorkommen koennen, nennt G.R.E.A.T. sofort beim Anlegen oder Bearbeiten einer klassischen Regel und beim Speichern eines logischen Constraints (5.7), z. B. „Diese Werte koennen durch die Regeln in keinem Testfall mehr vorkommen: Zahlart = Bar.“ Erfuellt keine Wertekombination mehr alle Regeln, weist G.R.E.A.T. ebenfalls darauf hin. Die Regel wird trotzdem gespeichert. Nach der Generierung meldet G.R.E.A.T. tote Werte zusaetzlich (6.9).

---

### 5.7 Logische Constraints (mehrere Bedingungen)

Klassische Regeln verbinden genau zwei Kategorien. **Logische Constraints** (Reiter **Constraints**) beschreiben Bedingungen ueber beliebig viele Kategorien:

| Art | Bedeutung | Beispiel aus "Versandkosten – Constraints" |
|-----|-----------|---------------------------------------------|
| **Verbieten** (forbid) | Diese Kombination darf in keinem Testfall vorkommen | Versandart = Spedition **und** Gewicht = bis 2 kg |
| **Wenn-Dann** (implies) | Wenn die Bedingung gilt, muss auch die Folge gelten | **Wenn** Gewicht = ueber 10 kg, **dann** Versandart = Spedition |

Bausteine einer Bedingung:

- **=** / **!=**: Kategorie hat (nicht) einen bestimmten Wert
- **IN** / **NOT IN**: Kategorie hat einen bzw. keinen von mehreren Werten (z. B. Zielland NOT IN Deutschland, EU)
- **UND-Gruppe**, **ODER-Gruppe** fuer mehrere Bedingungen; **NICHT** verneint eine Bedingung oder Gruppe (bis zu 5 Ebenen tief)

Beim Speichern prueft G.R.E.A.T. den Constraint und nennt Werte, die danach in keinem gueltigen Testfall mehr vorkommen koennen. Wird eine verwendete Kategorie oder ein Wert geloescht, fragt G.R.E.A.T. vorher nach; betroffene Constraints werden als **ungueltig** markiert und bei der Generierung nicht angewendet, bis Sie sie bearbeiten. Die Generierung meldet nicht angewendete Constraints als Hinweis.


**Bedienung (Reiter "Constraints"):**
1. Typ waehlen: **Verbot** oder **Implikation** (Wenn-Dann), Namen vergeben.
2. Bedingung aufbauen: **"Bedingung hinzufuegen"** (Kategorie, Operator, Wert bzw. Werte) und bei Bedarf **"Gruppe hinzufuegen"** (UND/ODER, mit NICHT verneinbar). Bei einer Implikation folgt die **Folge** genauso.
3. Die **Textdarstellung** zeigt den Constraint als Satz (z. B. "WENN Gewicht = ueber 10 kg DANN Versandart = Spedition"); **"Kopieren"** uebernimmt sie, z. B. fuer Reviews.
4. **"Constraint speichern"**. Gespeicherte Constraints stehen in der Liste darunter; **"Bearbeiten"** laedt einen Constraint zurueck in den Editor, das Papierkorb-Symbol loescht ihn nach Rueckfrage.

**Regel, logischer Constraint oder Constraint der Entscheidungstabelle?**

| | Klassische Regel (5.1-5.4) | Logischer Constraint (5.7) | Constraint der Entscheidungstabelle (4.5) |
|---|---|---|---|
| Reiter | Regeln | Constraints | Entscheidungstabelle |
| Umfang | genau zwei Kategorien | beliebig viele Kategorien, UND/ODER/NICHT | Ursachen und Wirkungen der Entscheidungstabelle |
| Wirkt auf | alle Generierungsstrategien (Option "Mit Regeln generieren") | alle Generierungsstrategien (wie Regeln) | nur die Regeln der Entscheidungstabelle |
| Typisch fuer | einfache Verbote, Abhaengigkeiten, erlaubte Wertemengen | fachliche Bedingungen ueber mehrere Parameter | E, O, I, R, M nach der Ursache-Wirkungs-Graph-Methode |

> **Tipp:** Beginnen Sie mit klassischen Regeln. Reicht eine Regel mit zwei Kategorien nicht aus (z. B. "Spedition nur bei Gewicht ueber 10 kg **und** Zielland Deutschland"), formulieren Sie einen logischen Constraint.

### 5.8 Orakel-Regeln (erwartete Ergebnisse)

Ein Testfall ist erst vollstaendig, wenn sein **erwartetes Ergebnis** feststeht (das „Testorakel“). Orakel-Regeln fuellen die Ergebniskategorien (3.3) jedes Testfalls automatisch, statt sie Zeile fuer Zeile von Hand einzutragen:

> **WENN** Gewicht = "ueber 10 kg" **UND** Ziel = "EU" **DANN** Porto = "16,49"

Sie stehen im Reiter **„Orakel-Regeln“** der Projektansicht. Voraussetzung ist mindestens eine Ergebniskategorie.

**Regel anlegen:**
1. **„Neue Orakel-Regel“**, Namen eingeben.
2. Die **WENN**-Bedingung bauen Sie wie bei den logischen Constraints (5.7): Bedingungen und Gruppen mit UND/ODER/NICHT, nur ueber Eingabekategorien. Mehrere Bedingungen untereinander sind UND-verknuepft. Bedingungen mit Oberwerten gelten auch fuer deren Unterklassen.
3. **„Ohne Bedingung“** macht eine Regel, die immer gilt, typischerweise als letzte Regel fuer „sonst“.
4. **DANN**: Ergebniskategorie waehlen und den Wert aus der Liste nehmen oder frei eingeben (z. B. ein Betrag oder eine Fehlermeldung).

**Reihenfolge:** Je Testfall und Ergebniskategorie gilt die **erste passende Regel von oben**. Mit den Pfeilen aendern Sie die Reihenfolge; spezielle Regeln gehoeren nach oben, die „Sonst“-Regel ans Ende. Passt keine Regel, bleibt die Zelle leer.

**Wann wird gefuellt?**
- Bei **jeder neuen Generierung** automatisch, unabhaengig von „Regeln anwenden“. Auch der Lueckenschluss fuellt die ergaenzten Testfaelle.
- Fuer **bestehende Generierungen**: **„Ergebnisse neu berechnen“** ueber der Testfalltabelle, z. B. nachdem Sie Regeln geaendert haben. Werte, die eine Regel gesetzt hat und zu denen keine Regel mehr passt, werden dabei geleert.
- **Von Hand eingetragene Ergebnisse werden nie ueberschrieben.** Das gilt fuer jeden Wert, den nicht eine Orakel-Regel gesetzt hat, auch fuer Ergebnisse aus aelteren Versionen und aus klassischen Abhaengigkeitsregeln. Ein Zauberstab-Symbol in der Zelle zeigt einen Wert aus einer Regel (Tooltip mit dem Regelnamen), eine Hand einen Handeintrag. Leeren Sie eine Zelle, darf sie beim naechsten Neuberechnen wieder aus den Regeln gefuellt werden.
- Generierungen aus der **Entscheidungstabelle** haben eigene Wirkungen und werden nicht veraendert.

**Ergebnisse pruefen:** Der Knopf **„Ergebnisse pruefen“** ueber der Testfalltabelle prueft die angezeigte Generierung, ohne etwas zu aendern. Die Uebersicht zaehlt die Befunde, ein Ausrufezeichen in der Zelle nennt sie im Tooltip, und der Filter **„Mit Befund der Ergebnispruefung“** zeigt nur die betroffenen Testfaelle:

| Befund | Bedeutung | Was tun? |
|--------|-----------|----------|
| **Ohne Ergebnis** | Die Ergebniszelle ist leer. Der Tooltip sagt, ob eine Regel passt. | Regel ergaenzen oder „Ergebnisse neu berechnen“ |
| **Widerspruechliche Regeln** | Mehrere Regeln **mit Bedingung** passen und liefern verschiedene Werte; es gilt die erste. Die Regel ohne Bedingung zaehlt nicht mit, sie ist bewusst der Rest-Fall. | Bedingungen schaerfer fassen oder Reihenfolge pruefen |
| **Handeintrag weicht ab** | Der Wert stammt nicht aus einer Orakel-Regel (von Hand, aus einer aelteren Version oder einer Abhaengigkeitsregel), die erste passende Regel ergibt etwas anderes. | Handeintrag oder Regel korrigieren |
| **Veraltet** | Der Wert stammt aus einer Regel, die Regeln ergeben inzwischen etwas anderes. | „Ergebnisse neu berechnen“ |

Ungueltige Regeln (siehe unten) nennt die Pruefung ebenfalls. Die Uebersicht aktualisiert sich, solange sie offen ist, nach jeder Aenderung in der Tabelle.

**Exporte:** Alle Formate uebernehmen die Ergebnisse: Gherkin als „Dann“-Schritte, pytest als `expected_...` mit Pruefung (8.6), Robot Framework als „Expected …“, Xray, TestRail und Azure DevOps als „Expected Result“.

**Klassische Abhaengigkeitsregeln** mit einer Ergebniskategorie im DANN setzen ebenfalls ein Ergebnis, aber nur mit „Regeln anwenden“ und nur mit einer Bedingung. Sie wirken weiter wie bisher; der Reiter „Orakel-Regeln“ listet sie und wandelt sie per **„In Orakel-Regel umwandeln“** um (die klassische Regel entfaellt dabei).

**Loeschen:** Wird eine Kategorie oder ein Wert geloescht, den eine Bedingung nennt, wird die Regel als **ungueltig** markiert und nicht mehr angewendet, bis Sie sie bearbeiten. Wird die Ergebniskategorie geloescht, entfallen ihre Regeln. Orakel-Regeln sind Teil der Datensicherung und der Modelldatei.

---

## 6. Testfall-Generierung

### 6.1 Generierungsstrategien ueberblick

| Strategie | Abkuerzung | Beschreibung | Wann verwenden |
|-----------|-----------|-------------|----------------|
| **All Combinations** | All | Vollstaendige kartesische Produkt | Kleine Projekte, Referenz |
| **Pairwise** | Pair | Jede Wertepaar-Kombination mindestens einmal | Standard, guter Coverage/Aufwand |
| **Each Choice** | Each | Jeder Wert mindestens einmal | Minimaler Testsatz |
| **Lineare Expansion** | Linear | Basistestfall aus Defaults, je weiterer Wert ein Test mit genau einer Abweichung | Geringer Aufwand |
| **T-Wise** | T-Wise | T-weise Kombinationen (t=2–5) | Konfigurierbare Tiefe |
| **MC/DC** | MC/DC | Modified Condition/Decision Coverage | Sicherheitskritisch (DO-178C) |
| **Risk-Based** | Risk | Risikogewichtete Auswahl | Risikofokus |
| **BVA** | BVA | Boundary Value Analysis | Numerische Bereiche |

**Unterklassen (Verfeinerung):** Hat ein Wert Unterklassen (z. B. aus der KI-Uebernahme, "bis 20 kg" -> "bis 5 kg", "5 bis 20 kg"), kombinieren alle Strategien nur die **Blattklassen**, nicht den Oberwert selbst. Ein Oberwert steht fuer "eine seiner Blattklassen": Regeln und Constraints mit einem Oberwert gelten fuer alle seine Blattklassen (bei Abhaengig im Dann-Teil: "dann eine seiner Blattklassen"); ein als Fehlerwert markierter Oberwert macht seine Blattklassen zu Fehlerwerten; ein Default auf einem Oberwert gilt fuer seine gueltige Blattklasse mit dem hoechsten Risiko (Hinweis). **Risiko:** Eine Blattklasse erhaelt das hoehere Gewicht von ihr selbst und allen ihren Oberwerten, ein hohes Risiko am Oberwert geht also nicht verloren (Oberwert 5, Blattklasse 1 -> 5; Blattklasse 7, Oberwert 5 -> 7).

### 6.2 All Combinations

Generiert **alle moeglichen Kombinationen** aller Werte aller Kategorien.

**Formel:** `Anzahl Testfaelle = W1 × W2 × ... × Wn` (W = Werte pro Kategorie)

**Beispiel:** 3 Kategorien mit je 3 Werten → 3 × 3 × 3 = **27 Testfaelle**

> **Achtung:** Bei vielen Kategorien/Werten explodiert die Anzahl schnell. Standardlimit: 1000 Testfaelle pro Generierung.

**Eigenschaften:**
- 100%ige kombinatorische Abdeckung
- Theoretisches Maximum fuer Risikoabdeckung
- Gut als Referenz fuer andere Strategien

### 6.3 Pairwise

**Pairwise (All Pairs):** Testet jede **Paar-Kombination** von Werten mindestens einmal. Bei 3 Kategorien mit je 3 Werten: statt 27 nur ca. 9 Testfaelle.

**Hinweis zu „Orthogonal“:** Echte orthogonale Arrays bietet G.R.E.A.T. nicht an. Aeltere Projekte und API-Aufrufe mit der Strategie `orthogonal` funktionieren weiter. Sie werden genauso wie **Pairwise** erzeugt.

**Wann verwenden:**
- Paarweise Fehler sind am haeufigsten (Studien: 95%+ der Fehler entstehen durch Interaktionen von 1–2 Parametern)
- Gutes Verhaeltnis von Abdeckung zu Aufwand

### 6.4 Each Choice

Stellt sicher, dass **jeder Wert** in mindestens einem Testfall vorkommt. Liefert den **minimal moeglichen** Testsatz.

**Beispiel:** 3 Kategorien mit 3, 4, 2 Werten → mindestens 4 Testfaelle (determiniert durch die groesste Kategorie)

**Wann verwenden:**
- Schneller Ueberblick
- Sehr grosse Testraeme
- Kombination mit anderen Strategien

**Negativtests:** Mit der Option "Hoechstens ein Fehlerwert je Testfall" (6.9) erhaelt jeder Fehlerwert einen eigenen Testfall, und zuletzt folgt ein Sammel-Negativtestfall mit allen Fehlerwerten zugleich.

### 6.5 Lineare Expansion

Die Lineare Expansion (auch *Base Choice*) beginnt mit einem **Basistestfall** und erzeugt dann fuer **jeden weiteren Wert** jeder Kategorie einen Testfall, der **genau in dieser einen Kategorie** vom Basistestfall abweicht. Alle anderen Kategorien behalten ihren Default-Wert. Ergebnis-Kategorien werden nicht variiert.

**Basistestfall (TF_1):** Der **Default-Wert** jeder Kategorie (markiert mit ★, siehe 3.6). Er steht immer an erster Stelle. Die Sortierung nach Risiko ordnet nur die folgenden Testfaelle, Testfaelle mit Fehlerwerten stehen am Ende.

**Ohne Default:** Es gilt der gueltige Wert mit dem hoechsten Risikogewicht (bei Gleichstand an der Spitze der erste davon). Haben alle gueltigen Werte dasselbe Gewicht, gilt der erste gueltige Wert. Ein Hinweis nennt je Kategorie den gewaehlten Wert und den Grund. Ein als Default markierter **Fehlerwert** wird nicht als Basis verwendet (ebenfalls mit Hinweis); Fehlerwerte erscheinen je einzeln in einem eigenen Testfall.

**Mit Regeln:** Verbieten die Regeln die Default-Kombination, ist TF_1 die **naechstgelegene gueltige** Kombination (so wenige Abweichungen vom Default wie moeglich); ein Hinweis nennt die Abweichung. Ist eine einzelne Abweichung verboten, wird der Wert in einem Testfall geprueft, der so wenig wie moeglich vom Basistestfall abweicht.

**Seeds:** Bei einer Generierung mit Seeds ergaenzt die Lineare Expansion nur die Werte, die in den Seeds noch fehlen (ohne eigenen Basistestfall).

**Anzahl:** 1 + Summe (Werte je Kategorie − 1). **Beispiel:** Gewicht (4 Werte), Groesse (4), Transportart (3), Zielland (3) → 1 + 3 + 3 + 2 + 2 = **11 Testfaelle**.

**Wann verwenden:**
- Minimaler Testaufwand
- Smoke Tests
- Schnelle Regression

### 6.6 T-Wise

Verallgemeinerung von Pairwise: Testet alle **T-fachen Kombinationen**. Standard: t=2 (identisch mit Pairwise). Konfigurierbar bis t=5.

**Formel:** Hoeheres t → bessere Abdeckung, aber exponentiell mehr Testfaelle

**Einstellung:** In der Generierungs-UI waehlen Sie die T-Staerke (2–5).

**Abdeckung:** Jede Wertekombination von je t Kategorien kommt mindestens einmal vor. Ist t so gross wie die Anzahl der Kategorien, entspricht das All Combinations. Mit Regeln zaehlen nur Kombinationen, die in einem gueltigen Testfall vorkommen koennen, auch wenn sie erst ueber mehrere verkettete Regeln unmoeglich werden. Gleiche Eingaben ergeben immer dieselben Testfaelle, auch bei grossen Modellen.

### 6.7 MC/DC

**Modified Condition/Decision Coverage** ist ein Testkriterium aus der Luft- und Raumfahrt (DO-178C). Es stellt sicher, dass jede Bedingung in einer booleschen Formel unabhaengig von den anderen Bedingungen den Ausgang beeinflusst.

In G.R.E.A.T. ist jede Kategorie eine Bedingung. Der Nachweis ist ein **Testfallpaar, das sich nur in dieser Kategorie unterscheidet** (Unique-Cause). Ausgangspunkt ist ein **Basistestfall (TF_1) wie bei der Linearen Expansion (6.5)**: der Default-Wert jeder Kategorie, ohne Default der gueltige Wert mit dem hoechsten Risikogewicht (bei Gleichstand der erste gueltige), nie ein Fehlerwert; Hinweise nennen fehlende Defaults und Abweichungen durch Regeln. Je weiterem Wert entsteht ein Testfall, der nur in diesem Wert abweicht. Bei n Kategorien mit je zwei Werten sind das n+1 Testfaelle.

**Mit Regeln:** Verbieten die Regeln den Basistestfall, gilt die naechstgelegene gueltige Kombination. Ist eine Abweichung verboten, bildet G.R.E.A.T. das Paar in einem Umfeld, das so wenig wie moeglich vom Basistestfall abweicht. Gibt es fuer einen Wert unter den Regeln gar kein solches Paar, wird er in einem gueltigen Testfall geprueft, und ein Hinweis nennt ihn ("MC/DC: Fuer Wert ... gibt es unter den Regeln kein Testfallpaar ...").

**Wann verwenden:**
- Sicherheitskritische Software (Avionics, Medizintechnik, Automotive)
- Zertifizierungsanforderungen (DO-178C, ISO 26262)

### 6.8 Risk-Based

Erzeugt **Fokus-Testfaelle** nach den Risiko-Gewichten (3.7): Jeder Testfall prueft gezielt einen Wert. Wie viele Testfaelle einen Wert pruefen, richtet sich nach seinem Anteil am Gesamtrisiko; jeder Wert wird mindestens einmal geprueft.

- Auch das **Umfeld** richtet sich nach dem Risiko: Im ersten Fokus-Testfall eines Werts stehen die uebrigen Kategorien auf ihrem **riskantesten Wert** (bei gleichem Risiko auf dem Default, 3.6). Weitere Fokus-Testfaelle desselben Werts pruefen ihn in anderem Umfeld; riskante Werte kommen dabei entsprechend ihrem Anteil haeufiger vor. So entstehen keine identischen Testfaelle, und riskante Werte werden insgesamt am haeufigsten geprueft.
- **Anzahl Testfaelle:** Eingabefeld neben der Strategie. Leer gelassen gilt der **Vorschlag**: die kleinste Anzahl, bei der jeder Wert nach seinem Anteil mindestens einmal drankommt. Eine groessere Anzahl verteilt die zusaetzlichen Testfaelle nach den Anteilen.
- **"Verteilung anzeigen"** listet je Wert den Anteil und die Zahl der Fokus-Testfaelle fuer die gewaehlte Anzahl.
- Regeln und Constraints werden eingehalten. Gibt es weniger verschiedene gueltige Testfaelle als gewuenscht (kleines Modell oder viele Regeln), entstehen entsprechend weniger.

> **Beispiel (aus 3.7):** Fuer 16 Testfaelle zeigt "Verteilung anzeigen": 9 Fokus-Testfaelle fuer "schwer", 3 fuer "leicht" und je 2 fuer "EU" und "Welt". Der Vorschlag ist 8, denn der kleinste Anteil betraegt 1/8. Da dieses kleine Modell nur 4 verschiedene Kombinationen hat, entstehen tatsaechlich hoechstens 4 Testfaelle; in groesseren Modellen wird die Verteilung erreicht.

**Wann verwenden:**
- Fokus auf hochriskante Bereiche
- Begrenzter Testzeitrahmen

### 6.9 Regeln bei Generierung anwenden

In der Generierungs-UI finden Sie die Option **"Regeln anwenden"** (Checkbox). Sie ist voreingestellt, sobald das Projekt Regeln oder Constraints hat. Wenn aktiviert:

1. Die Regel-Engine wird vor der Generierung geladen
2. Generate Testfaelle werden nach Regeln gefiltert
3. Verbotene Kombinationen werden entfernt
4. Abhaengigkeiten werden erzwungen
5. Combine-Regeln beschraenken erlaubte Werte

> **Hinweis:** Regeln koennen die Anzahl der generierten Testfaelle deutlich reduzieren. Das Abdeckungsziel der Methode (z. B. jedes Wertepaar bei Pairwise) gilt fuer alle Kombinationen, die unter den Regeln moeglich sind.

**Reihenfolge:** (1) Regeln und gueltige Constraints werden zu einer Regel-Engine zusammengefasst. (2) Die Methode erzeugt die Testfaelle bereits regelkonform: Sie waehlt nur Werte, die keine Regel und keinen Constraint verletzen, setzt Abhaengigkeiten und prueft danach erneut. So bleibt die Abdeckung unter den Regeln vollstaendig (nachtraegliches Loeschen verbotener Testfaelle wuerde gueltige Kombinationen mit entfernen). (3) Testfaelle fuer Fehlerwerte werden ergaenzt. (4) Eine abschliessende Pruefung entfernt verbleibende Verstoesse (Kombinieren, Verboten, Abhaengig, Constraints) und Duplikate und meldet Werte, die in keinem gueltigen Testfall vorkommen koennen. (5) Sortierung nach Risiko und Fehlerwerten, (6) Limit. All Combinations erzeugt zuerst alle Kombinationen; Schritt 4 laesst genau die gueltigen uebrig. Widersprechen sich Regeln oder Constraints, entsteht kein Testfall.

Ohne Haken werden weder Regeln noch Constraints angewendet; ein Hinweis nennt, wie viele es im Projekt gibt.


**Hoechstens ein Fehlerwert je Testfall (Negativtests)**

Die Option **"Hoechstens ein Fehlerwert je Testfall"** (Checkbox, standardmaessig an) sorgt fuer saubere Negativtests: Treffen mehrere Fehlerwerte in einem Testfall zusammen, verdeckt der erste Fehler die weiteren, weil das System beim ersten abbricht.

- Die gewaehlte Strategie arbeitet nur mit den **gueltigen** Werten (z. B. alle gueltigen Paare bei Pairwise).
- **Jeder Fehlerwert** erhaelt einen **eigenen Testfall**; die uebrigen Kategorien stehen auf ihrem Default-Wert (3.6), sonst auf dem ersten gueltigen Wert. Verbietet eine Regel diese Kombination, nimmt G.R.E.A.T. einen passenden Testfall der Generierung als Grundlage; ist der Fehlerwert gar nicht pruefbar, erscheint ein Hinweis.
- **Each Choice:** Zuletzt folgt ein **Sammel-Negativtestfall** mit allen Fehlerwerten zugleich (hat eine Kategorie mehrere Fehlerwerte, entstehen so viele, bis jeder einmal dabei war).
- Die **Paar-Abdeckung** (6.11) zaehlt fuer solche Generierungen nur gueltige Werte; die 1-wise-Abdeckung zeigt, dass jeder Fehlerwert geprueft wird. "Luecken schliessen" ergaenzt ebenfalls nur gueltige Kombinationen.
- Ohne Haken werden Fehlerwerte wie alle anderen Werte kombiniert (frueheres Verhalten). Per API steuert `single_error` (Standard `true`) die Option; Seed-Generierungen sind nicht betroffen.

---

### 6.10 Pflicht-Testfaelle (Seeds) und Lueckenschluss

**Seeds** sind Testfaelle, die in jeder Generierung enthalten sein muessen, z. B. aus Fehlerberichten oder Abnahmetests. Im Reiter **Seeds** legen Sie Seed-Saetze an, bearbeiten sie oder importieren sie aus einer CSV-Datei (Spaltenkoepfe = Kategorienamen). Ein leeres Feld bedeutet "beliebig": Die Generierung fuellt es passend auf; in der Testfalltabelle sind solche Felder *kursiv* markiert.

Bei der Generierung waehlen Sie einen Seed-Satz aus. G.R.E.A.T. uebernimmt alle Seeds und ergaenzt nur die noch fehlenden Kombinationen der gewaehlten Staerke. Das Limit fuer die Testfallanzahl kuerzt nie Seeds, sondern nur die Ergaenzung (mit Hinweis).

**Lueckenschluss:** Zu einer vorhandenen Generierung erzeugt "Luecken schliessen" eine neue Generierung, die die bisherigen Testfaelle behaelt und nur fehlende Kombinationen ergaenzt. Dabei gelten Strategie und Staerke der Generierung: Eine 3-wise-Generierung wird auf alle Dreierkombinationen ergaenzt, Each Choice auf jeden Wert einmal. Generierungen aus der Entscheidungstabelle werden paarweise ergaenzt.

### 6.11 Abdeckungsanzeige

Die Generierungsuebersicht zeigt je Generierung die **2-wise-Abdeckung** in Prozent. Kombinationen, die durch Regeln oder Constraints unmoeglich sind, zaehlen nicht als "moeglich".

**Abdeckungsmatrix oeffnen:** Klicken Sie in der Zeile einer Generierung auf **"Abdeckung"**, entweder im Projekt im Reiter **"Generierte Testfaelle"** oder in der Seitenleiste unter **"Generierungen"** (dort die Generierungen aller Projekte). Darunter klappt die Abdeckungsmatrix auf:

- oben die **1-wise-** und **2-wise-Abdeckung** in Prozent (abgedeckt / moeglich),
- darunter **eine Kachel je Kategorienpaar** mit Prozent und Anzahl der abgedeckten Wertepaare; die Farbe zeigt, wie gut das Paar abgedeckt ist,
- bei Luecken die Knoepfe **"… nicht abgedeckt"** (Liste der fehlenden Wertepaare) und **"Als CSV exportieren"**.

![Abdeckungsmatrix mit Kacheln](./screenshots/06-11-abdeckung-kacheln.png)

**Heatmap eines Kategorienpaars:** Ein Klick auf eine Kachel oeffnet die Heatmap fuer dieses Paar. Die Zeilen sind die Werte der ersten, die Spalten die Werte der zweiten Kategorie; jede Zelle zeigt, in wie vielen Testfaellen das Wertepaar vorkommt:

- **gruen bzw. blaugruen**: abgedeckt (je kraeftiger, desto haeufiger),
- **✕ auf dunkelrotem Grund**: nicht abgedeckt; ein Klick darauf erinnert an **"Luecken schliessen"**,
- **⊘ grau**: durch eine Regel oder ein Constraint ausgeschlossen.

Ueber **"Kategorie A"** und **"Kategorie B"** waehlen Sie ein anderes Paar, ohne zur Uebersicht zurueckzukehren; **"← Zurueck zur Uebersicht"** fuehrt zu den Kacheln. Fehlende Paare ergaenzt **"Luecken schliessen"** in der Zeile der Generierung (6.10).

![Heatmap eines Kategorienpaars](./screenshots/06-11-heatmap.png)

**Abdeckungskurve:** Unter der Abdeckungsmatrix zeigt eine Kurve, wie viel Prozent der Paare die ersten N Testfaelle abdecken (in der Reihenfolge der Generierung, also hohe Risiken zuerst). Darueber steht, nach wie vielen Testfaellen 80 % und 100 % erreicht sind; die gestrichelte Linie markiert 80 %. Fahren Sie mit der Maus ueber die Kurve, um den Wert fuer einen bestimmten Testfall zu sehen; **"Als Tabelle anzeigen"** listet alle Werte. Bei knapper Testzeit sehen Sie so, ab welchem Testfall sich weitere Tests kaum noch lohnen.

![Abdeckungskurve](./screenshots/06-11-abdeckungskurve.png)

### 6.12 Testfaelle benennen

Neue Testfaelle heissen TC_1, TC_2 usw. Aussagekraeftige Namen vergeben Sie direkt in der Oberflaeche:

| Aktion | Bedienung |
|--------|-----------|
| Einen Testfall umbenennen (Testfalltabelle) | **Doppelklick** auf den Namen in der Spalte "Name" (oder Name anwaehlen und **F2**), Namen eingeben, **Enter**; **Esc** bricht ab |
| Einen Testfall umbenennen (Klassifikationsbaum) | **Doppelklick** auf den Namen links in der Testfallmatrix |
| Alle Testfaelle einer Generierung benennen | **"Testfaelle benennen ..."** ueber der Tabelle: Namen (z. B. "Portotestfall") und erste Nummer eingeben, Vorschau pruefen, **"Benennen"**. Ergebnis: Portotestfall 1, Portotestfall 2, ... |

- Namen sind je Generierung **eindeutig** (Gross-/Kleinschreibung wird nicht unterschieden); ein doppelter Name wird abgelehnt.
- Die Gruppenumbenennung nummeriert in der Reihenfolge der Erzeugung und **ersetzt alle bisherigen Namen** der Generierung. Haben Testfaelle bereits eigene Namen (nicht TC_n), fragt G.R.E.A.T. vorher nach.
- Die Namen erscheinen in **allen Exporten** (CSV und Excel in der ersten Spalte "Testfall", JSON, Markdown, Gherkin, Testmanagement- und Automatisierungsformate). Die Reihenfolge der Testfaelle in den Exporten bleibt die der Erzeugung (absteigend nach Risiko, Fehlerwerte am Ende; siehe 7.1).
- Beim **Lueckenschluss** behalten die uebernommenen Testfaelle ihre Namen; ergaenzte Testfaelle heissen TC_n.

### 6.13 Testfalltabelle filtern

Ueber der Testfalltabelle stehen ein Auswahlfeld **"Anzeigen"** und ein Suchfeld:

| Filter | Zeigt |
|--------|-------|
| Alle Testfaelle | alle (Standard) |
| Nur Negativtests | Testfaelle mit einem Fehlerwert (8.4) |
| Nur Positivtests | Testfaelle ohne Fehlerwert |
| Nur Pflicht-Testfaelle (Seeds) | aus einem Seed-Satz uebernommene Testfaelle (nur wenn es welche gibt; 6.10) |
| Nur ergaenzte Testfaelle | beim Lueckenschluss ergaenzte Testfaelle (nur wenn es welche gibt) |

Das **Suchfeld** findet Testfaelle, deren Name oder einer ihrer Werte den Text enthaelt (Gross-/Kleinschreibung egal) und wirkt zusaetzlich zur Auswahl. Bei aktivem Filter steht daneben "x von y angezeigt" und **"Filter zuruecksetzen"**. Der Filter gilt nur fuer die Ansicht und den Knopf **"CSV (Tabelle)"**: Dieser exportiert genau die angezeigten Zeilen in der angezeigten Sortierung. Die uebrigen Exporte (JSON, Excel, CSV (API) und die Formate unter "Export") enthalten immer alle Testfaelle der Generierung.

### 6.14 Generierungen wiederholen

Jede neue Generierung speichert ihre **Parameter**: Strategie, "Regeln anwenden", Limit, Staerke t (T-Wise), gewuenschte Anzahl (Risk-Based), "Hoechstens ein Fehlerwert je Testfall" und die Seeds. In der Liste der Generierungen (Reiter **"Generierte Testfaelle"**) stehen sie unter dem Namen, zusammen mit dem Benutzer, der die Generierung erstellt hat.

**"Neu generieren"** erzeugt mit genau diesen Parametern eine neue Generierung, z. B. nachdem Sie Werte oder Regeln geaendert haben. Die bisherige Generierung bleibt erhalten, sodass Sie beide vergleichen koennen. Generierungen aus aelteren Versionen und Lueckenschluss-Generierungen haben keine gespeicherten Parameter; bei ihnen fehlt der Knopf. Wurde ein verwendeter Seed-Satz inzwischen geloescht, meldet G.R.E.A.T. das beim Neu-Generieren.

### 6.15 Modell seit der Generierung geaendert

Jede neue Generierung merkt sich den **Stand des Testmodells**, aus dem sie entstanden ist: Kategorien und Werte (mit Risiko, Fehlerwert, Typ und Standardwert), klassische Regeln, logische Constraints und Orakel-Regeln.

Aendern Sie danach etwas davon, erscheint an der Generierung der Hinweis **"Modell geaendert"**, in der Liste im Projekt und auf der Seite **Generierungen**. Ein Klick darauf klappt die Unterschiede auf, nach Bereichen getrennt, z. B.:

- Kategorie "Versandart" heisst jetzt "Versand"
- Werte: "Express" neu, "Brief" entfernt, Risiko von "Paket" 1 → 5
- Klassische Regel neu: Verboten, wenn Gewicht = 0 kg, dann Versandart = Express

Die Testfaelle passen dann eventuell nicht mehr zum Modell. Mit **"Neu generieren"** (6.14) erzeugen Sie eine aktuelle Generierung.

Gut zu wissen:

- Nur die **Reihenfolge** von Kategorien und Werten zu aendern, gilt nicht als Aenderung. Bei Orakel-Regeln zaehlt die Reihenfolge, weil die erste passende Regel gilt.
- Machen Sie eine Aenderung rueckgaengig, verschwindet der Hinweis wieder.
- Projektinfos, Anhaenge und Seed-Saetze gehoeren nicht zum Modellstand.
- Generierungen aus aelteren Versionen haben keinen gespeicherten Modellstand und zeigen keinen Hinweis.
- Datensicherungen enthalten den Modellstand. Nach dem Wiederherstellen ordnet G.R.E.A.T. Kategorien und Werte ueber ihre Namen zu; ein umbenannter Wert erscheint dann als "neu" und "entfernt".

Mit **"Stabil neu generieren"** (6.16) bringen Sie die Testfaelle auf den neuen Stand, ohne ihre IDs zu verlieren.

### 6.16 Stabil neu generieren (Delta)

**"Neu generieren"** (6.14) erzeugt eine komplett neue Testmenge. Haben Sie Ihre Testfaelle aber schon in ein Testmanagement-Werkzeug uebernommen, sollen sie moeglichst gleich bleiben. Dafuer gibt es **"Stabil neu generieren"** an jeder Generierung (ausser Entscheidungstabellen; die erzeugen Sie in der Entscheidungstabelle neu). Hat sich das Modell geaendert (6.15), ist der Knopf hervorgehoben.

G.R.E.A.T. legt eine **neue Generierung** an; die bisherige bleibt unveraendert. Dabei gilt:

1. Jeder bisherige Testfall wird uebernommen und **behaelt seinen Namen** (TC-ID).
2. Ein umbenannter Wert wird mitgefuehrt.
3. Fehlt ein Wert (Wert entfernt, Kategorie neu) oder verbietet eine Regel jetzt die alte Kombination, ersetzt G.R.E.A.T. nur diesen Wert. Der Testfall gilt als **geaendert**.
4. Laesst sich ein Testfall nicht reparieren oder ist er danach gleich wie ein anderer, **entfaellt** er.
5. Zum Schluss ergaenzt G.R.E.A.T. nur die Testfaelle, die fuer die Abdeckung der Strategie noch fehlen. Sie sind **neu** und setzen die Nummerierung fort (z. B. TC_13, TC_14).

Strategie, Staerke t, "Regeln anwenden", "Hoechstens ein Fehlerwert" und das Limit uebernimmt G.R.E.A.T. von der bisherigen Generierung.

**Erwartete Ergebnisse:** Von Hand eingetragene Ergebnisse bleiben nur bei Testfaellen erhalten, deren Eingaben gleich geblieben sind (auch bei nur umbenannten Werten). Bei inhaltlich geaenderten Testfaellen ist die Ergebniszelle wieder leer; Orakel-Regeln (5.8) fuellen sie neu.

**Delta ansehen:** Unter der neuen Generierung steht die Basis und die Zahl der unveraenderten, geaenderten, neuen und entfallenen Testfaelle. **"Delta"** klappt die Einzelheiten auf: welche Werte sich je Testfall geaendert haben und warum, welche Testfaelle neu sind und welche entfallen. In der Testfalltabelle sind geaenderte und neue Testfaelle markiert (Tooltip mit den Aenderungen); der Filter bietet **"Geaendert (Delta)"** und **"Neu (Delta)"**.

**Delta exportieren:** In den Delta-Einzelheiten:

| Knopf | Inhalt |
|---|---|
| **Nur Delta (CSV)** | neue, geaenderte und entfallene Testfaelle mit Spalte "Status" und "Aenderungen" |
| **Alle mit Status (CSV)** | alle Testfaelle, auch unveraenderte |
| **JSON** | alle Testfaelle mit Status und Aenderungen, dazu Basis und Zahlen |

So pflegen Sie im Testmanagement nur, was sich geaendert hat: neue Testfaelle anlegen, geaenderte anpassen, entfallene schliessen.

---

## 7. Risikoabdeckung

### 7.1 Risikoabdeckung pro Testfall

Jeder Testfall erhaelt einen **risk_coverage**-Wert: die **Summe der Risiko-Gewichte** aller zugewiesenen Werte.

**Beispiel:**
| Testfall | Browser (R3) | OS (R5) | DB (R2) | risk_coverage |
|----------|-------------|---------|---------|--------------|
| TC_1 | Chrome | Linux | MySQL | 3 + 5 + 2 = **10** |
| TC_2 | Firefox | Windows | Oracle | 3 + 1 + 5 = **9** |

Testfaelle werden **absteigend nach risk_coverage** sortiert (hohe Risiken zuerst). Testfaelle mit Fehlerwerten kommen trotzdem ans Ende.

### 7.2 Risikoabdeckungs-Prozentsatz

Der **risk_coverage_percent** gibt an, wie gross der Anteil der erfassten Risiken am theoretischen Maximum (All Combinations) ist:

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
| **testcase_count** | Anzahl generierter Testfaelle |

---

## 8. Export

### 8.1 CSV-Export

Exportiert Testfaelle als CSV-Datei (semikolon-getrennt, UTF-8 mit BOM fuer Excel-Kompatibilitaet).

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
| `status` | `false` | Regel-Status-Spalte hinzufuegen |

> **Sicherheit:** Werte, die mit `=`, `+`, `-` oder `@` beginnen, werden beim CSV-Export mit einem Apostroph geschuetzt, damit Excel/LibreOffice sie nicht als Formel ausfuehrt (Formel-Injection-Schutz).

### 8.2 JSON-Export

Exportiert Testfaelle als strukturiertes JSON mit Projekt-, Kategorie- und Testfall-Hierarchie.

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

Exportiert Testfaelle als `.xlsx`-Datei (openpyxl). Gleiche Spalten wie CSV, aber als native Excel-Tabelle mit fettgedruckten Ueberschriften.

> **Sicherheit:** Alle Textzellen werden als String-Typ markiert, sodass Excel keine Werte als Formeln interpretiert (Formel-Injection-Schutz). Numerische IDs (TC-ID, Generierungs-ID) bleiben als Zahlen.

### 8.4 Fehlerwert-Kennzeichnung im Export

Alle Export-Formate enthalten eine Spalte/Field `Fehlerwert` (bzw. `has_error_value`), die **JA/NEIN** (bzw. `true/false`) angibt, ob der Testfall mindestens einen Fehlerwert enthaelt.

In den Testmanagement-Formaten steht die Kennzeichnung so, dass sie beim Import erhalten bleibt; dort steht auch die Herkunft (Seed, Lueckenschluss):

| Format | Fehlerwert | Herkunft |
|--------|-----------|----------|
| Xray (Jira) | Spalte `Labels`: `error-value` | `Labels`: `seed` bzw. `gap-fill` |
| TestRail | Spalte `Error Value`: Yes/No | Spalte `Origin`: generated, seed, supplemented |
| Azure DevOps | Spalte `Tags`: `error-value` (erste Zeile des Testfalls) | `Tags`: `seed` bzw. `gap-fill` |
| JSON (data-driven) | `has_error_value` | `origin` |

Im JSON-Format "data-driven" behalten `id`, `has_error_value` und `origin` ihre Bedeutung; eine Kategorie mit einem dieser Namen erscheint als `id (2)` usw.

### 8.5 Sprache und lange Werte im Export

- Spaltenkoepfe folgen der Sprache der Oberflaeche. Per API waehlt `?lang=de|en` die Sprache; ohne Angabe gilt der Header `Accept-Language`, sonst Deutsch.
- Sehr lange Werte aus der Grenzwertanalyse (Stringlaenge ueber 500 Zeichen) speichert G.R.E.A.T. als Platzhalter, z. B. `<STR len=1001 charset=alnum>`. Beim Export der Testfaelle wird daraus eine echte Zeichenkette der angegebenen Laenge; derselbe Platzhalter ergibt immer dieselbe Zeichenkette. In der Oberflaeche und in der Modelldatei bleibt der Platzhalter stehen.

### 8.6 Weitere Exportformate

Ueber **"Export"** in der Generierungsuebersicht stehen neben CSV, Excel und JSON weitere Formate bereit, gruppiert nach Zweck:

| Gruppe | Format | Inhalt |
|---|---|---|
| Automatisierung | **Gherkin (DE/EN)** | `.feature`-Datei mit Szenariogrundriss und Beispieltabelle; Schritte mit Platzhaltern, Ergebniskategorien als "Dann"-Schritte |
| Automatisierung | **pytest** | `.py`-Datei mit `@pytest.mark.parametrize`; Ergebniskategorien als `expected_...` mit Pruefung, Negativtests mit Marker `negative` (siehe unten) |
| Automatisierung | **Robot Framework** | `.robot`-Datei als datengetriebener Test (`Test Template`, eine Zeile je Testfall) |
| Automatisierung | **JSON (data-driven)** | Liste von Objekten, eins je Testfall, z. B. fuer `test.each` oder JUnit 5 |
| Testmanagement | **Xray (Jira)** | CSV nach dem Xray-Testimport, ein Testfall je Zeile |
| Testmanagement | **TestRail** | CSV, ein Testfall je Zeile |
| Testmanagement | **Azure DevOps** | CSV nach "Bulk import" der Azure Test Plans, jeder Schritt eine Zeile; die Spalte ID bleibt leer (neue Testfaelle) |
| Dokumentation | **Markdown** | Tabelle fuer Wikis und Pull Requests |

Alle Formate verwenden die Testfallnamen (6.12), kennzeichnen Fehlerwerte (8.4) und schuetzen Tabellenformate gegen Formel-Injektion.

**pytest-Datei:** Eingabekategorien werden zu Parametern, Ergebniskategorien zu `expected_<Kategorie>`. Die einzige Stelle zum Ausfuellen ist die Funktion `run_system_under_test(...)`: Sie ruft das System unter Test mit den Eingaben auf und gibt die tatsaechlichen Ergebnisse als Dictionary `{Ergebniskategorie: Wert}` zurueck. Der Test vergleicht jedes Ergebnis mit dem erwarteten Wert; ist fuer einen Testfall kein Ergebnis eingetragen, entfaellt dieser Vergleich. Solange die Funktion nicht ausgefuellt ist, werden die Tests uebersprungen. Testfaelle mit Fehlerwert tragen den Marker `negative`: `pytest -m negative` fuehrt nur die Negativtests aus, `pytest -m "not negative"` nur die positiven. Registrieren Sie den Marker in der `pytest.ini` (`markers = negative: Test mit Fehlerwert`), sonst gibt pytest eine Warnung aus.

---

## 9. Datenklassen

### 9.1 System-Datenklassen

G.R.E.A.T. liefert vordefinierte Datenklassen (Aequivalenzklassen) fuer haeufige Testparameter:

| Datenklasse | Inhalt |
|-------------|-------|
| **Text – Grenzwerte & Sonderzeichen** | Leerer Text, Leerzeichen, sehr lange Texte, Sonderzeichen, Umlaute und Zeichen, die Systeme oft zum Absturz bringen |
| **Zahlen – Grenzwerte & Sonderwerte** | 0, -1, 1, Extremwerte wie -2147483648, Gleitkomma- und Sonderwerte |
| **Datum – Grenzwerte** | Schaltjahr, ungueltige Daten, sehr alte und sehr ferne Daten |
| **E-Mail – Gueltige Beispiele** | Gueltige Adressen fuer Positivtests, z. B. mit Plus-Zeichen oder Subdomain |
| **E-Mail – Ungueltige Beispiele** | Ungueltige Adressen fuer Negativtests, z. B. ohne Domain oder ohne @ |
| **Wahrheitswerte – Alle Varianten** | Uebliche Schreibweisen von wahr/falsch inklusive Randfaelle |
| **URLs – Grenzwerte** | URL-Eingaben fuer Sicherheits- und Validierungstests |
| **Passwoerter – Schwache Beispiele** | Haeufige schwache Passwoerter und Randfaelle fuer Passwortfelder |

Die Werte uebernehmen Sie mit **"Datenklasse anwenden"** in eine Kategorie (9.3).

System-Datenklassen und die Knoten eines importierten System-Katalogs (z. B. BugMagnet) aendern und loeschen nur Admins; Editoren nutzen sie lesend. Eigene Datenklassen und Datenknoten importieren Sie als JSON-Datei bis 5 MB.

### 9.2 Eigene Datenklassen

Erstellen Sie eigene Datenklassen in der **Datenklassen-Ansicht** (`/dataclasses`). Eine Datenklasse ist eine benannte Menge von Werten, die in mehreren Projekten wiederverwendbar ist.

### 9.3 Datenklassen in Projekten verwenden

Beim Anlegen einer Kategorie koennen Sie eine bestehende Datenklasse als Vorlage verwenden. Alle Werte der Datenklasse werden automatisch als Werte der Kategorie angelegt.

---

## 10. Einstellungen

### 10.1 Erscheinungsbild (Themes)

![Theme-Auswahl](./screenshots/09-01-themes.png)

G.R.E.A.T. unterstuetzt mehrere Themes. Alle haben dieselbe Gestaltung (Seitenleiste, Karten, Icon-Kacheln) und sind in allen Menues und Dialogen gut lesbar (Kontrast nach WCAG AA, automatisch geprueft):

| Theme | Beschreibung |
|-------|-------------|
| **Normal (Graphit)** | Standard: dunkler Graphit-Hintergrund, helle Schrift, blauer Akzent |
| **Hell** | Heller Hintergrund, weisse Karten, dunkle Schrift, blauer Akzent |
| **Dunkel** | Tiefschwarzer Hintergrund, blauer Akzent |
| **Steampunk** | Braun/Gold in Steampunk-Aesthetik |
| **Regenbogen** | Helles Theme mit pinken/lila Akzenten |
| **Heavy Metal** | Schwarz/Rot |
| **System (OS)** | Folgt der Betriebssystem-Einstellung: Hell bei Light-Mode, Dunkel bei Dark-Mode |

Die Auswahl wird automatisch im Browser gespeichert (localStorage).

**System (OS):** Nutzt `prefers-color-scheme` des Browsers/Betriebssystems. Aendert sich die Systemeinstellung, passt sich G.R.E.A.T. automatisch an.

### 10.2 Maximale Anzahl Testfaelle

Standardmaessig werden maximal **1000 Testfaelle** pro Generierung erzeugt. Dies verhindert unbeabsichtigte Ressourcen-Explosion bei grossen Testraemen.

**Konfiguration:**
- In den Einstellungen als Karte einsehbar und aenderbar
- Backend: Umgebungsvariable `GREAT_MAX_TESTCASES`
- Ein expliziter `limit`-Parameter in der Generierungsanfrage kann den Wert nur verkleinern; ein groesseres `limit` wird auf die Obergrenze begrenzt (mit Warnung)

### 10.3 Datensicherung

In den Einstellungen finden Sie die Option zur **Datenbank-Sicherung**. Dies erstellt einen JSON-Export aller Projekte, Kategorien, Werte, Regeln und Testfaelle.

> **Nur fuer Administratoren:** Sicherung, Wiederherstellung und das Zuruecksetzen der Datenbank betreffen alle Projekte. Editoren und Leser sehen in den Einstellungen stattdessen einen Hinweis; einzelne Projekte geben sie ueber **"Modell exportieren"** weiter (2.4).

**Sicherungsoptionen:**
- **Unverschlusselt:** Herunterladen ohne Passwort (schnell, fuer lokale Sicherung)
- **Verschluesselt:** Passwort eingeben fuer AES-128-Verschluesselung (empfohlen fuer externe Speicherung); das Passwort muss mindestens 8 Zeichen haben

**Bestaetigung mit dem Anmeldepasswort:** Wiederherstellen und Zuruecksetzen ersetzen alle Daten. Beides fuehrt G.R.E.A.T. erst aus, wenn Sie Ihr eigenes Anmeldepasswort eingeben (Feld unter der Dateiauswahl bzw. im Dialog "Datenbank zuruecksetzen"). Per API: Formularfeld `current_password` bei `POST /backup/restore`, JSON `{"current_password": "..."}` bei `POST /backup/reset`; ohne oder mit falschem Passwort antwortet der Server mit 403.

**Was wird gesichert:**
- Alle Projekte, Kategorien, Werte (inkl. Risiko-Gewichtung, Default-Markierung, Fehlerwerte)
- Alle Regeln (Abhaengigkeiten, Verbote, Kombinieren)
- Alle Generierungen und Testfaelle
- Benutzerdefinierte Datenklassen
- Hierarchische Datenknoten
- Entscheidungstabelle-Constraints
- Projektinformationen und Dateianhaenge (2.5)

**Was wird NICHT gesichert:**
- **Benutzer und Passwörter:** Aus Sicherheitsgründen werden keine Benutzerdaten oder Passwörter gesichert. Nach dem Wiederherstellen müssen Sie sich mit bestehenden Accounts anmelden.
- **System-Datenklassen:** Vordefinierte System-Datenklassen (Grenzwerte fuer Text, Zahlen, Datum usw.) werden nicht gesichert. Sie werden automatisch beim nächsten Start neu angelegt.
- **System-Datenknoten:** Vordefinierte System-Datenknoten werden nicht gesichert.

> **Tipp:** Vor dem Zurücksetzen der Datenbank (s. 2.3) immer eine Sicherung erstellen.
> **Hinweis:** Verschlüsselte Sicherungen können nur mit dem korrekten Passwort wiederhergestellt. Bei Verlust des Passworts sind die Daten nicht wiederherstellbar.

### 10.4 Updates

Unter **Einstellungen → Updates** (nur Admins) legst du fest, ob und wie G.R.E.A.T. nach neuen Versionen sucht:

| Einstellung | Wirkung |
|-------------|---------|
| **Aus** | Es wird nicht nach Updates gesucht. |
| **Nur pruefen und melden** (Standard) | Neue Versionen werden angezeigt (Seitenleiste: Punkt an "Einstellungen"); installiert wird erst, wenn du es ausloest. |
| **Automatisch installieren** | Neue Versionen werden beim Start geladen, mit automatischer Sicherung, und beim naechsten Start eingespielt. |
| **Beim Start auf Updates pruefen** | Pruefung bei jedem Start im Hintergrund. |
| **Vorabversionen anbieten** | Auch Pre-Releases werden angeboten. |

**Ablauf einer Installation**

1. **"Version … installieren"** waehlen.
2. G.R.E.A.T. fragt, ob vorher eine **Sicherung** erstellt werden soll (empfohlen). Sie landet im Ordner `backups/` des Programmverzeichnisses: eine Datensicherung (wie 10.3) und bei SQLite zusaetzlich eine Kopie der Datenbankdatei. Beide sind **unverschluesselt**; unter Linux/macOS sind sie nur fuer den Besitzer lesbar, unter Windows gelten die Rechte des Programmordners. Bewahren Sie den Ordner `backups/` entsprechend geschuetzt auf und loeschen Sie alte Sicherungen, die Sie nicht mehr brauchen.
3. Das Update wird geladen und seine **Signatur** geprueft. Nur Pakete, die mit dem Schluessel des Projekts signiert sind, werden installiert.
4. **"Jetzt neu starten"**: G.R.E.A.T. beendet sich, `Start.bat` bzw. `start.sh` spielt das Update ein, aktualisiert die Pakete und startet neu. Die Seite laedt danach von selbst neu.

**Deine Daten bleiben erhalten:** Datenbanken (`*.db`), Sitzungsschluessel (`jwt_secrets.json`), der Schluessel fuer gespeicherte API-Keys (`great_secret.key`), `.env`, die Ordner `backups/` und `updates/` werden nie ueberschrieben. Die vorherigen Programmdateien liegen unter `updates/previous/`; schlaegt das Einspielen fehl, wird automatisch die alte Version wiederhergestellt.

**Git-Klon:** Ist G.R.E.A.T. per `git clone` installiert, zeigt der Updater neue Versionen nur an. Aktualisieren mit `git pull` und G.R.E.A.T. neu starten.

> **Fuer Release-Verantwortliche:** Ein Release ist nur installierbar, wenn es die Dateien `great-<version>.zip` und `great-<version>.zip.sig` enthaelt. Einmalig `python tools/make_release.py keygen` ausfuehren (der private Schluessel liegt danach unter `~/.great/` und gehoert nicht ins Repository), dann je Release `python tools/make_release.py build <version>` und die beiden Dateien mit `gh release upload` an das Release haengen.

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

**Anbieter:** OpenAI, Azure OpenAI, Anthropic (Claude), Google Gemini, Mistral sowie **Lokal / OpenAI-kompatibel** (z. B. Ollama, LM Studio, vLLM im eigenen Netz). Je Anbieter tragen Sie einen Anzeigenamen, das Modell (bei Azure den Deployment-Namen), bei Bedarf eine URL und den API-Key ein. Bei Azure und lokalen Servern ist die URL Pflicht, bei lokalen Servern ist der Key optional. **Ziel-URL:** Lokale Modelle auf demselben Rechner erreichen Sie ueber `localhost` (z. B. `http://localhost:11434/v1`). Adressen im internen Netz (z. B. `192.168.x.x`, `10.x.x.x`, Link-Local) sowie `localhost` fuer Cloud-Anbieter lehnt G.R.E.A.T. ab, bis ein Admin sie mit der Umgebungsvariable `GREAT_AI_ALLOW_PRIVATE_URLS=1` freigibt (z. B. fuer Ollama auf einem Server im LAN). Aendern Sie URL oder Anbieter, geben Sie den API-Key erneut ein; der gespeicherte Key geht nicht ungefragt an ein neues Ziel.

**Temperatur:** Bestimmt, wie stark die Antworten der KI streuen. Standard ist **0,2**: niedrig, damit wiederholte Läufe möglichst ähnlich ausfallen. Erlaubt sind 0 bis 2, bei Anthropic 0 bis 1. Ein **leeres Feld** schickt keine Temperatur mit, dann gilt der Standard des Anbieters. Das ist nötig, wenn ein Modell keine Temperatur annimmt (manche Reasoning-Modelle melden sonst einen Fehler; „Verbindung testen“ zeigt das). Die Temperatur gilt für alle Aufrufe dieses Anbieters und geht in den Fingerabdruck der Kette ein (siehe „Wiederholbarkeit“ in 11.5).

**API-Keys:** Der Key wird verschluesselt gespeichert und danach nie wieder angezeigt, nur ein Hinweis auf die letzten vier Zeichen (z. B. `Key …WXYZ`). Beim Bearbeiten bleibt ein leeres Key-Feld unveraendert; "Gespeicherten Key entfernen" loescht ihn. Der Schluessel liegt in der Datei `great_secret.key` neben der Datenbank (oder in der Umgebungsvariable `GREAT_SECRET_KEY`). Geht diese Datei verloren, muessen die Keys neu eingegeben werden. Die Datensicherung enthaelt die KI-Anbindung nicht; "Datenbank zuruecksetzen" entfernt sie.

**Datenschutz-Freigabe:** Ein Anbieter wird erst fuer Analysen genutzt, wenn Sie **"Fuer Analysen freigeben"** ankreuzen. Bei Cloud-Anbietern weist der Dialog darauf hin, dass Anforderungstexte die Installation verlassen. "Verbindung testen" funktioniert auch ohne Freigabe; dabei wird nur ein kurzer Testtext gesendet.

**Wer darf was nutzen:** "Alle Benutzer" macht den Anbieter fuer alle Editoren und Viewer verfuegbar. Ohne diesen Haken waehlen Sie die Benutzer einzeln aus. Admins duerfen jeden freigegebenen Anbieter nutzen. Benutzer hinterlegen keine eigenen Keys.

**Verbindung testen:** Schickt eine kurze Anfrage und zeigt das Ergebnis mit Token-Verbrauch oder eine verstaendliche Fehlermeldung (z. B. "API-Key pruefen", "Modell oder URL nicht gefunden", "Anbieter nicht erreichbar").

**Kostenbremse:** Hoechstzahl an Tokens je Analyse und je Monat (alle Benutzer zusammen); `0` bedeutet keine Grenze. Darunter steht der Verbrauch im laufenden Monat.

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
| **Admin** | Alles: Benutzer verwalten, Projekte anlegen/loeschen, Datenbank resetten |
| **Editor** | Projekte bearbeiten, Kategorien/Werte/Regeln anlegen, generieren, exportieren |
| **Viewer** | Nur lesen: Projekte ansehen, Testfaelle exportieren |

### 13.2 Projekt-Freigabe

![Freigaben](./screenshots/11-02-freigaben.png)

Jeder sieht nur die Projekte, die fuer ihn freigegeben sind. **Admins sehen alle Projekte.**

- Wer ein Projekt anlegt oder als Modelldatei importiert, erhaelt automatisch die Freigabe **"Bearbeiten"**.
- **"Freigaben"** im Kopf der Projektansicht zeigt, wer Zugriff hat. Admins und Editoren mit der Freigabe "Bearbeiten" koennen dort Personen hinzufuegen, ihre Rolle aendern oder die Freigabe entfernen. Einer anderen Person die Freigabe "Bearbeiten" entziehen oder sie auf "Lesen" herabstufen duerfen nur der Ersteller des Projekts (die aelteste Freigabe "Bearbeiten") und Admins; die eigene Freigabe kann jeder entfernen.
- **"Bearbeiten"** erlaubt Aenderungen, sofern die Person Editor ist; **"Lesen"** nur das Ansehen und Exportieren. Ein Leser (Rolle Viewer) kann auch mit "Bearbeiten" nichts aendern.
- Die **Beispielprojekte** sind fuer alle Benutzer freigegeben, auch fuer spaeter angelegte.
- Technische Benutzer (API-Tokens) brauchen ebenfalls eine Freigabe fuer die Projekte, auf die ihre Pipeline zugreift.

> **Umstellung:** Beim ersten Start mit dieser Version werden alle vorhandenen Projekte einmalig allen bisherigen Benutzern freigegeben (Editoren mit "Bearbeiten", alle anderen mit "Lesen"), damit niemand den Zugriff verliert. Danach steuern Sie die Freigaben gezielt.

### 13.3 Benutzer verwalten

Admins koennen ueber die Einstellungen neue Benutzer anlegen, Rollen zuweisen und bestehende Benutzer bearbeiten oder deaktivieren.

### 13.4 Wer hat zuletzt geaendert?

Wurde eine Kategorie, ein Wert oder ein Testfall geaendert (z. B. umbenannt, Risiko oder Fehlerwert geaendert, Wert in einem Testfall angepasst), zeigt G.R.E.A.T. daneben ein kleines **Uhr-Symbol**. Mit dem Mauszeiger darueber (oder per Screenreader) steht dort, **wer** zuletzt geaendert hat und **wann**. Elemente, die seit dem Anlegen nicht geaendert wurden, haben kein Symbol. In der Liste der Generierungen steht zusaetzlich, wer die Generierung erstellt hat (6.14). Wird ein Benutzer geloescht, bleiben seine Aenderungen erhalten; das Symbol nennt dann nur noch den Zeitpunkt.

---

## 14. Tastaturnavigation & Shortcuts

| Tastenkombination | Aktion |
|------------------|--------|
| **F1** | Hilfe oeffnen/schliessen |
| **Strg+K** | Suche in der Seitenleiste (Projekte nach Namen filtern) |
| **F2** | Ausgewaehltes Element umbenennen |
| **Enter** | Bestatigen / Kategorie expandieren |
| **Escape** | Schliessen / Abbrechen |
| **Rechtsklick** | Kontextmenue oeffnen |
| **Tab** | Zwischen Elementen navigieren |
| **Pfeiltasten** | Im Export-Menue zwischen den Formaten wechseln |

---

## 15. Glossar

| Begriff | Definition |
|---------|-----------|
| **Bad-Word** | Wort oder Wendung, die oft missverstanden wird, z. B. „üblich“ oder „so wie bisher“ (12.5) |
| **Aequivalenzklasse** | Menge von Eingabewerten, die vom System gleich behandelt werden (ISTQB) |
| **Agenten-Kette** | Folge von KI-Rollen (Analyst, Kritiker, Zusammenführer), die eine Anforderung im Dialog analysieren (11.3) |
| **All Combinations** | Vollstaendige kartesische Produkt aller Werte |
| **Belegstelle** | Textstelle der Anforderung, auf die sich ein KI-Vorschlag stützt (11.5) |
| **Constraint (Entscheidungstabelle)** | Bedingung zwischen Ursachen bzw. Wirkungen der Entscheidungstabelle (E, O, I, R, M; Kapitel 4.5) |
| **Constraint (logisch)** | Verbot oder Wenn-Dann-Bedingung ueber beliebig viele Kategorien (Kapitel 5.7) |
| **Boundary Value Analysis (BVA)** | Testtechnik, die die Grenzen von Wertebereichen untersucht |
| **Default-Wert** | Standardwert fuer Lineare Expansion; pro Kategorie genau einer |
| **Fehlerwert** | Wert mit `allowed=False`; repraesentiert ungueltige Eingabe |
| **Herkunft** | Verknüpfung eines Projektelements mit Anforderung und Textstelle, aus der es übernommen wurde (11.8) |
| **Kategorie** | Testparameter; enthaelt eine Menge moeglicher Werte |
| **Kombinatorisches Testing** | Testtechnik, die systematisch Kombinationen von Eingabeparametern untersucht |
| **Lineare Expansion** | Generierungsstrategie (Base Choice): Basistestfall aus den Defaults, je weiterer Wert ein Testfall mit genau einer Abweichung |
| **MC/DC** | Modified Condition/Decision Coverage; Testkriterium fuer Sicherheitskritische Software |
| **Orakel-Regel** | Regel „WENN Eingaben … DANN Ergebnis = Wert“, die das erwartete Ergebnis jedes Testfalls automatisch fuellt (5.8) |
| **Orthogonales Array** | Mathematische Struktur fuer gleichverteilte Testsaetze mit Paar-Abdeckung; in G.R.E.A.T. nicht als eigene Strategie umgesetzt (6.3) |
| **Negativtest** | Testfall mit einem Fehlerwert; prueft, dass das System ungueltige Eingaben ablehnt (6.9) |
| **Pairwise Testing** | Testung aller moeglichen Paare von Werten (T=2) |
| **Regel** | Beziehung zwischen genau zwei Kategorien: Verbot, Abhaengigkeit oder Kombinieren (Kapitel 5) |
| **Regel-Lauf** | KI-Lauf, der aus den angenommenen Werten eines Werte-Laufs Constraints und eine Entscheidungstabelle ableitet (11.6) |
| **Review (statischer Test)** | Prüfung einer Anforderung ohne Ausführung, bevor daraus Testfälle entstehen (Kapitel 12) |
| **Risiko-Gewicht** | Wert 1–10 pro Wert; hoeher = risikoreicher |
| **Risk-Based Testing** | Teststrategie, die den Fokus auf hochriskante Bereiche legt |
| **Testfall** | Eine konkrete Kombination von Werten aller Kategorien |
| **T-Wise** | Verallgemeinerung von Pairwise auf T-fache Kombinationen |
| **Wert** | Moegliche Eingabe fuer eine Kategorie |
| **Werte-Lauf** | KI-Lauf, der aus einer Anforderung Kategorien, Werte und Unterklassen vorschlägt (11.5) |

---

## 16. Haeufige Fragen (FAQ)

**Warum erscheinen bei All Combinations mehr als 1000 Testfaelle nicht?**
Standardmaessig greift ein Limit von 1000 Testfaellen pro Generierung. Aendern Sie dies in den Einstellungen oder uebergeben Sie einen expliziten `limit`-Parameter.

**Warum ist meine Risikoabdeckung nur 30% bei Pairwise?**
Das ist normal. Pairwise testet nur ~30–50% aller moeglichen Kombinationen, deckt aber >95% der paarenweise Fehler ab. Der Prozentsatz bezieht sich auf das All-Combinations-Maximum.

**Wie entferne ich einen Default-Wert?**
Rechtsklick auf den Wert mit ★-Symbol → "✕ Default entfernen".

**Kann ich nach der Generierung noch Werte aendern?**
Nein. Die generierten Testfaelle sind fest. Aendern Sie die Werte vor der Generierung oder legen Sie eine neue Generierung an.

**Was bedeutet das ✕-Symbol bei einem Wert?**
Der Wert ist als Fehlerwert markiert (`allowed=False`). Testfaelle mit diesem Wert werden ans Ende sortiert und im Export als "Fehlerwert: JA" gekennzeichnet.

**Warum erscheinen Ergebnis-Kategorien nicht in generierten Testfaellen?**
Ergebnis-Kategorien (`is_result=True`) sind nicht an der automatischen Generierung beteiligt. Sie dienen der manuellen Eingabe von Erwartungswerten nach der Generierung.

**Wie wechsle ich vom Standardpasswort?**
Nach der Erstanmeldung werden Sie automatisch zur Passwortwechsel-Seite weitergeleitet. Spaeter: Seitenleiste → "Passwort aendern".

**Werden meine Anforderungen an einen Cloud-Dienst geschickt?**
Nur, wenn Sie einen Cloud-Anbieter wählen; G.R.E.A.T. fragt vor jedem Lauf nach. Mit einem lokalen Modell bleiben alle Daten im eigenen Netz (11.9).

**Warum kann ich keine KI-Analyse starten?**
Das Funkel-Symbol erscheint nur für Editoren und Admins bei Anforderungen mit Text oder Unterpunkten. Meldet der Startdialog, dass kein KI-Anbieter für Sie freigegeben ist, muss ein Admin einen Anbieter freigeben und Ihnen zuweisen (11.2).

**Ich habe einen Vorschlag versehentlich übernommen. Was nun?**
Löschen Sie das Element im Projekt wie gewohnt. In der Ansicht **Herkunft** bleibt es durchgestrichen sichtbar, damit nachvollziehbar ist, was übernommen wurde.

---

## 17. API-Einbindung (fuer Entwickler)

G.R.E.A.T. bietet eine **RESTful API** mit OpenAPI-Dokumentation, die es ermoelicht, das Programm in andere Werkzeuge und Prozesse zu integrieren (z. B. CI/CD-Pipelines, Testmanagement-Systeme, eigene Skripte).

### 17.1 Grundlegendes

| Eigenschaft | Wert |
|-------------|------|
| **Basis-URL** | `http://localhost:8000/api/v1` (empfohlen; `/api/...` bleibt als gleichwertiger Alias) |
| **Anmeldung** | `/auth/*` (ohne `/api`) |
| **OpenAPI-Docs** | `http://localhost:8000/docs` (Swagger UI), `http://localhost:8000/redoc` |
| **Authentifizierung** | API-Token (`Authorization: Bearer great_pat_...`) fuer Skripte und CI; Sitzungs-Cookie in der Oberflaeche |
| **Content-Type** | `application/json` |
| **Sprache der Meldungen** | Header `Accept-Language: de` oder `en` |

Die Pfade in 16.3 sind relativ zur Basis-URL angegeben, z. B. `/projects` = `http://localhost:8000/api/v1/projects`.

### 17.2 Authentifizierung

**Empfohlen fuer Skripte und CI: API-Token.** Unter **Einstellungen → API-Tokens** legen Sie ein Token an (Name, Ablaufdatum, Berechtigungen). Der Klartext wird **nur einmal** angezeigt; speichern Sie ihn als Geheimnis Ihrer CI (z. B. `GREAT_TOKEN`).

| Berechtigung (Scope) | Erlaubt |
|----------------------|---------|
| `projects:read` | Projekte, Kategorien, Generierungen lesen |
| `projects:write` | Projekte und Modelle aendern |
| `generate` | Testfaelle generieren, Luecken schliessen |
| `export` | Testfaelle exportieren |
| `models:read` / `models:write` | Modelldatei exportieren / importieren |

Es gilt immer die Schnittmenge aus Rolle des Token-Besitzers und Scopes. Fehlt ein Scope, antwortet die API mit 403 `insufficient_scope`. Fuer Benutzerverwaltung, Passwortaenderung, Token-Verwaltung, Sicherung/Wiederherstellung, KI-Anbindung, Anforderungs-Analyse, Reviews und Story-Splitting sind Tokens gesperrt. Leser koennen keine Tokens mit schreibenden Scopes (`projects:write`, `models:write`, `generate`) anlegen. Technische Nutzer (Rolle `api_user`) koennen sich nicht an der Oberflaeche anmelden; ein Admin legt ihre Tokens an.

```bash
export GREAT_URL=http://localhost:8000
export GREAT_TOKEN=great_pat_...   # aus Einstellungen → API-Tokens

curl -H "Authorization: Bearer $GREAT_TOKEN" "$GREAT_URL/api/v1/projects"
```

**Alternativ: Anmeldung mit Benutzername und Passwort** (Sitzungs-Cookie, z. B. fuer schnelle Versuche):

```bash
curl -X POST "$GREAT_URL/auth/login" -d "username=admin&password=IHR-PASSWORT" -c cookies.txt
curl -b cookies.txt "$GREAT_URL/auth/me"
```

> **Hinweis:** Das Passwort gehoert nie in die URL. Anfragen mit `?password=` werden abgewiesen; im Zugriffslog erscheinen solche Werte nur als `***`.

### 17.3 API-Endpunkte nach Kategorien

#### Authentifizierung (`/auth/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `POST` | `/auth/login` | Login mit Username/Password | — |
| `POST` | `/auth/logout` | Logout, Tokens invalidate | — |
| `POST` | `/auth/refresh` | Access-Token erneuern | — |
| `GET` | `/auth/me` | Eigene Benutzerinfo | Alle |
| `POST` | `/auth/change-password` | Passwort aendern | Alle |
| `GET` | `/auth/first-start-hint` | Erststart-Hinweis anzeigen | — |

#### Projekte (`/projects/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/projects` | Alle Projekte listen | Alle |
| `POST` | `/projects` | Neues Projekt anlegen | Writer |
| `GET` | `/projects/{pid}/categories` | Kategorien eines Projekts | Alle |
| `POST` | `/projects/{pid}/categories` | Kategorie anlegen | Writer |
| `DELETE` | `/categories/{cid}` | Kategorie loeschen | Writer |
| `PATCH` | `/categories/{cid}/rename` | Kategorie umbenennen; mit `version` (aus der Kategorie) meldet ein zwischenzeitlich geaenderter Stand 409 `version_conflict` | Writer |
| `PATCH` | `/categories/{cid}/properties` | Kategorie-Eigenschaften aendern | Writer |
| `PATCH` | `/projects/{pid}/categories/reorder` | Kategorien sortieren | Writer |
| `DELETE` | `/projects/{pid}` | Projekt loeschen | Writer |
| `PUT` | `/projects/{pid}` | Projekt aktualisieren | Writer |
| `POST` | `/projects/bulk-delete` | Mehrere Projekte loeschen | Writer |
| `GET` | `/projects?archived=true` | Archivierte Projekte | Alle |
| `POST` | `/projects/{pid}/archive` | Projekt archivieren (ausgeblendet, schreibgeschuetzt) | Writer |
| `POST` | `/projects/{pid}/unarchive` | Archiviertes Projekt wiederherstellen | Writer |
| `GET` | `/projects/{pid}/archive-file` | Archivdatei (ZIP) herunterladen | Writer |
| `POST` | `/projects/import-archive` | Archivdatei als neues Projekt importieren (multipart, Feld `file`) | Writer |

#### Werte (`/categories/{cid}/values/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/categories/{cid}/values` | Werte einer Kategorie | Alle |
| `POST` | `/categories/{cid}/values` | Wert anlegen | Writer |
| `DELETE` | `/values/{vid}` | Wert loeschen | Writer |
| `PATCH` | `/values/{vid}/rename` | Wert umbenennen | Writer |
| `PATCH` | `/values/{vid}/properties` | Wert-Eigenschaften aendern | Writer |
| `PATCH` | `/values/{vid}/set-default` | Als Default-Wert markieren | Writer |
| `PATCH` | `/values/{vid}/unset-default` | Default-Markierung entfernen | Writer |
| `POST` | `/categories/{cid}/values/bulk` | Werteliste anlegen (`values`); Antwort `created`, `skipped` (schon vorhanden) | Writer |
| `PATCH` | `/projects/{pid}/values/properties` | Risiko/Fehlerwert fuer mehrere Werte (`items` mit `id`, `risk_weight`, `allowed`) | Writer |
| `POST` | `/projects/{pid}/values/delete` | Mehrere Werte loeschen (`value_ids`, `force` wie beim einzelnen Loeschen) | Writer |
| `POST` | `/categories/{cid}/bva` | BVA fuer Kategorie (Grenzwertanalyse); vertauschte Grenzen werden getauscht und mit `swapped` und `warnings` gemeldet | Writer |
| `POST` | `/categories/{cid}/bva/ranges` | BVA mit mehreren Bereichen | Writer |

#### Regeln (`/projects/{pid}/rules/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/projects/{pid}/rules` | Alle Regeln eines Projekts | Alle |
| `POST` | `/projects/{pid}/rules` | Neue Regel anlegen (optional mit `name`); Antwort mit `conflict_with`, `unreachable_values`, `unsatisfiable` | Writer |
| `PUT` | `/projects/{pid}/rules/{rid}` | Regel bearbeiten (gleiche Felder und Pruefungen wie beim Anlegen) | Writer |
| `DELETE` | `/projects/{pid}/rules/{rid}` | Regel loeschen | Writer |

**Regeltypen:** `exclude` (verboten), `dependency`, `combine`

**Logische Constraints** (Prefix `/api/v1/projects/{project_id}/constraints`):

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/api/v1/projects/{project_id}/constraints` | Alle logischen Constraints eines Projekts | Alle |
| `POST` | `/api/v1/projects/{project_id}/constraints` | Constraint anlegen (`name`, `kind`: `forbid`/`implies`, `expression`) | Writer |
| `PUT` | `/api/v1/projects/{project_id}/constraints/{constraint_id}` | Constraint aendern | Writer |
| `DELETE` | `/api/v1/projects/{project_id}/constraints/{constraint_id}` | Constraint loeschen | Writer |
| `POST` | `/api/v1/projects/{project_id}/constraints/validate` | Constraint pruefen, ohne zu speichern | Alle |
| `POST` | `/api/v1/projects/{project_id}/constraints/convert-from-rule/{rule_id}` | Klassische Regel in einen logischen Constraint umwandeln | Writer |

**Orakel-Regeln** (Prefix `/api/v1/projects/{project_id}`, Kapitel 5.8):

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/oracle-rules` | Orakel-Regeln in Prioritaetsreihenfolge | Alle |
| `POST` | `/oracle-rules` | Regel anlegen (`name`, `condition` wie `expression` oder `null` = immer, `result_category_id`, `result_value`) | Writer |
| `PUT` | `/oracle-rules/{rule_id}` | Regel aendern | Writer |
| `DELETE` | `/oracle-rules/{rule_id}` | Regel loeschen | Writer |
| `PUT` | `/oracle-rules/order` | Reihenfolge setzen (`ids`: alle Regel-IDs) | Writer |
| `POST` | `/oracle-rules/from-rule/{rule_id}` | Abhaengigkeitsregel mit Ergebnis umwandeln | Writer |
| `POST` | `/generations/{generation_id}/apply-oracle` | Ergebnisse einer Generierung neu berechnen (Handeintraege bleiben) | Writer |
| `GET` | `/generations/{generation_id}/oracle-check` | Ergebnisse pruefen: `missing`, `conflict`, `manual_differs`, `stale` je Testfall und Ergebniskategorie, dazu ungueltige Regeln | Alle |

#### Generierung (`/projects/{pid}/generate`, `/generations/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `POST` | `/projects/{pid}/generate` | Testfaelle generieren; Kategorien ohne Werte meldet der Fehler `category_without_values` mit ihren Namen, eine t-Staerke ueber der Anzahl der Kategorien eine Warnung | Writer |
| `POST` | `/projects/{pid}/generate?export=csv&persist=false` | Testfaelle direkt im Exportformat liefern (csv, json, xlsx oder ein Testmanagement-Format); `persist=false` speichert keine Generierung. Per Token zusaetzlich Scope `export` | Writer |
| `GET` | `/projects/{pid}/generations` | Alle Generierungen eines Projekts | Alle |
| `GET` | `/generations/{gid}/testcases` | Testfaelle einer Generierung | Alle |
| `PATCH` | `/testcases/{tcid}/assignments` | Testfall-Assignments aendern | Writer |
| `PATCH` | `/testcases/{tcid}/name` | Testfall umbenennen (`{"name": "..."}`; 409 bei doppeltem Namen) | Writer |
| `POST` | `/generations/{gid}/testcases/rename` | Alle Testfaelle benennen (`{"prefix": "Portotestfall", "start": 1}`) | Writer |
| `DELETE` | `/generations/{gid}` | Generierung loeschen; mit `?undo=true` enthaelt die Antwort einen signierten Schnappschuss fuer Rueckgaengig | Writer |
| `POST` | `/projects/{pid}/generations/restore` | Geloeschte Generierung aus dem Schnappschuss wiederherstellen (2.8) | Writer |
| `PATCH` | `/generations/{gid}/rename` | Generierung umbenennen | Writer |
| `POST` | `/generations/{gid}/regenerate` | Stabil neu generieren (neue Generierung; Antwort mit `generation_id`, `counts`, `warnings`) | Writer |
| `GET` | `/generations/{gid}/delta` | Delta einer stabil neu generierten Generierung (Basis, Zahlen, entfallene Testfaelle) | Alle |
| `GET` | `/generations/{gid}/delta/export` | Delta-Export (`format=csv\|json`, `scope=delta\|all`, `lang=de\|en`) | Alle |
| `GET` | `/generations/{gid}/model-diff` | Aenderungen am Testmodell seit der Generierung (`available`, `changed`, `changes` nach Bereichen); die Liste der Generierungen enthaelt dazu `model_changed` | Alle |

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
| `all` | Vollstaendige kartesische Produkt |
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
| `GET` | `/decision-table/categories/{project_id}` | Kategorien fuer Entscheidungstabelle | Alle |
| `GET` | `/decision-table/graph/{project_id}` | Cause-Effect-Graph | Alle |
| `GET` | `/decision-table/constraints/{project_id}` | Constraints listen | Alle |
| `POST` | `/decision-table/constraints` | Constraint anlegen | Writer |
| `DELETE` | `/decision-table/constraints/{id}` | Constraint loeschen | Writer |
| `POST` | `/decision-table/collapse` | Collapsing (Reduktion) | Writer |
| `POST` | `/decision-table/validate` | Validierung (Checksum, Luecken) | Writer |
| `GET` | `/decision-table/state/{project_id}` | Gespeicherte Tabelle laden | Alle |
| `PUT` | `/decision-table/state/{project_id}` | Tabelle speichern (Regeln, Ursachen, Wirkungen) | Writer |
| `POST` | `/decision-table/testcases/{project_id}` | In Testfaelle uebernehmen (ein Testfall je Regel) | Writer |
| `GET` | `/decision-table/export/{project_id}/{csv\|xlsx\|markdown}` | Tabelle als Datei | Alle |

#### Datenklassen (`/dataclasses/*`)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/dataclasses` | Alle Datenklassen | Alle |
| `POST` | `/dataclasses` | Neue Datenklasse | Writer |
| `DELETE` | `/dataclasses/{dcid}` | Datenklasse loeschen | Writer |
| `PUT` | `/dataclasses/{dcid}` | Datenklasse aktualisieren | Writer |
| `GET` | `/dataclasses/{dcid}/values` | Werte einer Datenklasse | Alle |
| `POST` | `/dataclasses/{dcid}/values` | Wert anlegen | Writer |
| `DELETE` | `/dataclasses/values/{vid}` | Wert loeschen | Writer |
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
| `DELETE` | `/users/{user_id}` | Benutzer loeschen | Admin |
| `GET` | `/project/{project_id}/members` | Projektmitglieder | Alle |
| `POST` | `/project/{project_id}/members` | Mitglied hinzufuegen | Admin/Owner |

#### KI-Anbindung (`/ai/*`, nur in der Oberflaeche, nicht per API-Token)

| Methode | Endpoint | Beschreibung | Rolle |
|---------|----------|-------------|-------|
| `GET` | `/ai/providers` | KI-Anbieter mit Freigaben (ohne Keys) | Admin |
| `POST` | `/ai/providers` | KI-Anbieter anlegen | Admin |
| `PUT` | `/ai/providers/{provider_id}` | KI-Anbieter aendern (leerer Key = unveraendert) | Admin |
| `DELETE` | `/ai/providers/{provider_id}` | KI-Anbieter loeschen | Admin |
| `POST` | `/ai/providers/{provider_id}/test` | Verbindung testen | Admin |
| `GET` / `PUT` | `/ai/settings` | Kostenbremse und Monatsverbrauch | Admin |
| `GET` | `/ai/log` | Aufrufprotokoll (ohne Inhalte) | Admin |
| `GET` / `PUT` / `DELETE` | `/ai/chain?chain=values\|rules` | Agenten-Kette lesen, speichern, auf Standard zuruecksetzen | Admin |
| `GET` | `/ai/chain/defaults?chain=values\|rules` | Standard-Prompts je Rolle | Admin |
| `POST` | `/ai/chain/trial` | Probelauf der Kette mit Beispieltext | Admin |
| `GET` / `POST` | `/ai/analyses` | Anforderungs-Analysen auflisten / anlegen | Alle / Editor |
| `GET` / `PUT` / `DELETE` | `/ai/analyses/{analysis_id}` | Analyse mit Anforderungsbaum lesen, aendern, loeschen | Alle / Ersteller oder Admin / Ersteller oder Admin |
| `POST` | `/ai/analyses/{analysis_id}/import/text` | Eingefuegten Text uebernehmen | Editor |
| `POST` | `/ai/analyses/{analysis_id}/import/file` | Datei importieren (txt, md, feature, docx, pdf, csv, xlsx) | Editor |
| `PUT` / `DELETE` | `/ai/analyses/{analysis_id}/requirements/{req_id}` | Anforderung aendern / mit Unterpunkten loeschen | Editor |
| `POST` | `/ai/analyses/{analysis_id}/requirements/merge` | Anforderungen zu einer Story zusammenfassen | Editor |
| `POST` | `/ai/analyses/{analysis_id}/requirements/{req_id}/split` / `ungroup` / `move` | Zerlegen, Gruppe aufloesen, verschieben | Editor |
| `GET` / `POST` | `/ai/analyses/{analysis_id}/runs` | KI-Laeufe auflisten / KI-Analyse einer Anforderung starten (202, laeuft im Hintergrund) | Alle / Editor |
| `GET` / `DELETE` | `/ai/analyses/{analysis_id}/runs/{run_id}` | Lauf mit Text, Dialog, Fragen und Vorschlaegen lesen / loeschen | Alle / Editor |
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
| `GET` | `/health` | Health-Check | — |
| `GET` | `/strategies` | Verfuegbare Generierungsstrategien | — |
| `GET` | `/docs` | OpenAPI-Dokumentation (Swagger) | Admin/Editor oder gueltiges API-Token |
| `GET` | `/redoc` | ReDoc-Dokumentation | Admin/Editor oder gueltiges API-Token |

### 17.4 Rollen und Berechtigungen

| Rolle | API-Zugriff |
|-------|------------|
| **Admin** | Vollstaendiger Zugriff auf alle Endpoints |
| **Editor** | Lese- und Schreibzugriff auf Projekte, Kategorien, Werte, Regeln, Generierung |
| **Viewer** | Nur Lesezugriff (GET-Requests), Export |
| **api_user** | Technischer Nutzer fuer CI/Testwerkzeuge: kein Login an der Oberflaeche, Zugriff nur per API-Token. Ein Admin legt das Token unter Einstellungen > API-Tokens an und waehlt den technischen Nutzer als Besitzer. Keine Passwortwechsel-Pflicht. |

**Writer = Admin + Editor** (alle Endpoints, die `require_writer` als Dependency haben)

### 17.5 Beispiel: Kompletter Workflow per API

Projekt anlegen, Kategorien und Werte hinzufuegen, generieren und exportieren (Token mit `projects:read`, `projects:write`, `generate`, `export`):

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

Ein Projekt per Namen finden: `GET /projects?name=Browser-Matrix` (exakt, ohne Gross-/Kleinschreibung).

### 17.6 Fehlerbehandlung

Die API verwendet standardmaessige HTTP-Statuscodes:

| Code | Bedeutung |
|------|----------|
| `200` | Erfolg |
| `201` | Erzeugt |
| `400` | Ungueltige Anfrage (z. B. fehlendes Feld) |
| `401` | Nicht authentifiziert |
| `403` | Keine Berechtigung |
| `404` | Nicht gefunden |
| `409` | Konflikt (z. B. doppelter Name) |
| `422` | Validierungsfehler |
| `429` | Zu viele Anfragen (Rate Limiting) |
| `500` | Interner Serverfehler |

Fehlerantworten enthalten ein `detail`-Feld mit Beschreibung und fuer feste Meldungen einen sprachneutralen `code`, auf den Skripte reagieren koennen:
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

Die vollstaendige OpenAPI-Spezifikation (Swagger) ist unter `http://localhost:8000/docs` verfuegbar (Authentifizierung erforderlich). Dort koennen Sie:

- Alle Endpunkte durchsuchen
- Requests direkt im Browser testen
- Request/Response-Schemas einsehen
- Die OpenAPI-Spezifikation als JSON/YAML herunterladen (`/openapi.json`)

Mit **Authorize** tragen Sie ein API-Token ein (`great_pat_...`); alle `/api`-Aufrufe aus der Swagger-Oberflaeche senden es dann als `Authorization: Bearer`. Auch `/openapi.json` laesst sich mit einem beliebigen gueltigen API-Token abrufen.

> **Tipp fuer CI/CD:** Laden Sie `/openapi.json` herunter und verwenden Sie Tools wie `openapi-generator`, um Client-Bibliotheken in verschiedenen Programmiersprachen zu generieren.

---

*Ende des Benutzerhandbuchs*

### 17.9 Einbindung in CI/CD

Die Beispiele erzeugen bei jedem Lauf frische Testfaelle aus einem Projekt und legen sie als Artefakt ab. Hinterlegen Sie dafuer `GREAT_URL` und `GREAT_TOKEN` (Token mit `projects:read`, `generate`, `export`) als Geheimnisse.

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

Verfuegbare Formate fuer `export=`: `csv`, `json`, `xlsx`, `json-data-driven`, `gherkin`, `pytest`, `robot`, `markdown`, `xray-csv`, `testrail-csv`, `azuredevops-csv`.
