# Changelog

Alle wesentlichen Änderungen an diesem Projekt werden in dieser Datei dokumentiert.

## [Unreleased]

## [2.5.0] – 2026-12-23 – Wertreferenzierung

### 🔗 Wertreferenzierung
- Werte in Testfällen sind jetzt mit den Werten in Kategorien & Werte verknüpft. Vorhandene Generierungen werden beim Start automatisch verknüpft.
- Umbenennen eines Werts zieht neben den Regeln jetzt auch Orakel-Ergebnisse, Seed-Sätze und die gespeicherte Entscheidungstabelle mit.
- Testfälle werden nie ungefragt geändert: Nach dem Umbenennen fragt G.R.E.A.T., ob die Testfälle angepasst werden sollen. Bei mehreren offenen Änderungen gibt es eine Auswahl, je Änderung auch nach Generierung. Die Übernahme lässt sich rückgängig machen.
- Generierungen mit noch nicht übernommenen Änderungen zeigen den Hinweis „Wertänderungen offen“.
- Neue Schnittstelle: `GET /api/projects/{pid}/value-updates`, `POST …/value-updates/apply`, `POST …/value-updates/change-sets/{id}/revert`.

### ⚡ Geändert
- Datenklassen aus dem alten, flachen System erscheinen nach dem Update einmalig als Datenklassen im Baum; auch ältere Datensicherungen mit solchen Datenklassen werden so eingelesen. Die alte Schnittstelle `/api/dataclasses` ist als veraltet markiert.

## [2.4.4] – 2026-12-23 – Korrektur beim ersten Passwortwechsel

### 🔧 Korrekturen
- Die Seite „Passwort ändern“ lädt beim ersten Anmelden auch dann nicht mehr endlos neu, wenn die Adresse auf einen Schrägstrich endet (z. B. hinter einem Reverse-Proxy).
- Solange der Passwortwechsel aussteht, fragt die Oberfläche keine gesperrten Daten mehr im Hintergrund ab. Update-Hinweis und Lernpfad werden direkt nach dem Wechsel geladen.

**Hinweis für die Versionen 1.12.0 bis 2.0.2:** Dort lädt die Seite „Passwort ändern“ bei einer Neuinstallation immer endlos neu. Der eingebaute Updater ist dann nicht erreichbar. Aktualisieren Sie mit `git pull` oder laden Sie die aktuelle Version herunter und starten Sie G.R.E.A.T. neu.

## [2.4.3] – 2026-12-18 – Sicherheit und Stabilität

Sicherheitsrelease. Das Update wird allen Installationen empfohlen.

### 🔒 Sicherheit
- Projektfreigaben: IDs in Adressen und Anfragen werden strenger geprüft; nicht eindeutig lesbare IDs werden mit „Ungültige ID“ abgewiesen.
- Textimport der Anforderungsanalyse: Sehr lange Leerzeichenfolgen verlangsamen den Server nicht mehr.
- Testfall-Export: Lange Werte werden nur bis 1 Million Zeichen ausgeschrieben, längere bleiben als Platzhalter stehen. Ein Export mit mehr als 50 Millionen Zeichen an Langwerten bricht mit einer Meldung ab. Ungültige Platzhalter führen nicht mehr zu einem Fehler.

**Empfehlung nach dem Update:** Prüfen Sie die Mitgliederlisten Ihrer Projekte auf unerwartete Einträge.

## [2.4.2] – 2026-12-16 – Kompatibilität, Grenzwertanalyse und Korrekturen

Wartungsrelease: Jede Version wird jetzt automatisch gegen alle Releases ab 1.12.0 geprüft, die Grenzwertanalyse rechnet nur noch an einer Stelle, und die Abdeckung steht direkt nach der Generierung bereit.

### 🔁 Kompatibilität
- Jede neue Version wird automatisch gegen alle Releases ab 1.12.0 geprüft: Die Datenbank älterer Installationen wird beim Start aktualisiert, und Datensicherungen, Modelldateien und Projektarchive älterer Versionen lassen sich einspielen. Ablauf und Kompatibilitätsfenster: `docs/RELEASE_CHECKLISTE.md`.

### 🔧 Korrekturen
- Nach einem Sprachwechsel erscheinen alle Meldungen und geladenen Texte sofort in der neuen Sprache.

### ⚡ Geändert
- Die Abdeckung einer Generierung wird beim Erzeugen berechnet und gespeichert (Generierung, stabile Neugenerierung, Lückenschluss, Entscheidungstabelle, Rückgängig nach dem Löschen). Die Generierungsübersicht zeigt sie sofort; Abdeckungsmatrix und -übersicht öffnen schneller. Ändert sich ein Testfall oder das Modell, wird sie bei Bedarf neu berechnet; ältere Generierungen funktionieren wie bisher.
- Wiederherstellen einer Sicherung: Datenklassen werden wie Datenknoten zusammengeführt. Eine vorhandene Datenklasse mit gleichem Namen erhält fehlende Werte, statt unverändert zu bleiben; auch ältere Sicherungen mit Datenklassen je Projekt werden so eingelesen.

### 📏 Grenzwertanalyse
- Vorschau und Prüfung im Grenzwertanalyse-Dialog kommen vom Server (neuer Endpunkt `POST /api/categories/{cid}/bva/preview`). Es gibt nur noch eine Berechnung; die Vorschau zeigt genau die Werte, die beim Anwenden entstehen, z. B. 1,49 und 2,51 bei 1,50 bis 2,50.
- Die Vorschau gibt es jetzt für alle Datentypen; Zahlen zeigen die Position (min-1, min, …) statt des Werts doppelt.
- Ein Bereich ganz ohne Grenzen, Uhrzeiten mit Vorzeichen (z. B. -00:01) und Zeitzonen außerhalb von -14:00 bis +14:00 werden abgelehnt. Fehlermeldungen nennen den betroffenen Bereich und erscheinen in der eingestellten Sprache.

## [2.4.1] – 2026-12-16 – Sicherheit, Barrierefreiheit und Korrekturen

Wartungsrelease mit gehärteter Anmeldung, vollständiger Tastaturbedienung und zahlreichen Korrekturen aus Tests und Code-Review.

**Wichtig beim Update**
- Nach dem Update ist eine neue Anmeldung nötig.
- Wer G.R.E.A.T. unter einem zusätzlichen Namen aufruft (DNS-Alias, Reverse-Proxy), trägt diesen in `GREAT_ALLOWED_HOSTS` ein.
- Manueller Start: `python -m uvicorn app.main:app --app-dir src` (Start.bat, Start.sh und start-dev.bat sind angepasst; der bisherige Befehl funktioniert weiter).
- Das automatische Update aus älteren Versionen (ab 1.12) startet danach zuverlässig mit dem neuen Startskript.
- Wiederherstellen und Zurücksetzen der Datenbank verlangen das eigene Anmeldepasswort.

### 🔒 Anmeldung und Sitzungen
- Anmeldung, Sitzungen und Herkunftsprüfung überarbeitet: Angaben eines Reverse-Proxys zählen nur noch von dort eingetragenen Adressen (`GREAT_TRUSTED_PROXIES`), die Instanz antwortet nur unter bekannten Host-Namen (`GREAT_ALLOWED_HOSTS`; Rechnername und eigene Adressen sind automatisch erlaubt).
- Grenzen für Fehlversuche je Konto und je Adresse (einstellbar über `GREAT_LOGIN_*`); wer die richtigen Anmeldedaten hat, wird durch das Adress-Limit nicht ausgesperrt.
- Abmelden gilt auch nach einem Neustart; Refresh-Tokens werden nur noch als Hash gespeichert. Cookies erhalten bei HTTPS automatisch das Secure-Flag, dazu kommt Strict-Transport-Security.
- `/health` meldet ohne Anmeldung nur den Zustand; Version und Details sehen angemeldete Admins.
- Startbefehl vereinheitlicht: `python -m uvicorn app.main:app --app-dir src` (Start.bat und start-dev.bat angepasst).
- Hinweis zum Update: Nach dem Update ist eine neue Anmeldung nötig. Wer G.R.E.A.T. unter einem zusätzlichen Namen aufruft, trägt diesen in `GREAT_ALLOWED_HOSTS` ein.

### 🛡️ Rechte und Importe
- Reviews, KI-Analysen und Story-Splits ändern nur Ersteller oder Admins; System-Datenknoten verwalten nur Admins.
- Projektfreigaben: Editor-Rechte anderer entziehen nur der Ersteller des Projekts oder Admins; Beispielprojekte verwalten (umbenennen, archivieren, Freigaben) nur Admins.
- API-Tokens: für Reviews und Story-Splits gesperrt, Schreib-Scopes nur passend zur Rolle.
- Wiederherstellen und Zurücksetzen der Datenbank verlangen das eigene Anmeldepasswort; Passwörter für verschlüsselte Sicherungen haben mindestens 8 Zeichen.
- Importe (Datenklassen, Datenknoten, Seeds) sind auf 5 MB begrenzt; Word-Import prüft Dateien strenger; Export und Import eigener Datenknoten funktionieren wieder.
- KI-Anbieter: Ziel-URLs im internen Netz nur nach Freigabe (`GREAT_AI_ALLOW_PRIVATE_URLS=1`; lokale Modelle auf localhost bleiben erlaubt). Bei geänderter URL ist der API-Key neu einzugeben.
- Fehlermeldungen enthalten keine internen Details mehr; Einspielen von Updates prüft Version und Ablageort.

### 🧮 Generierung und Pflege
- Kategorien ohne Werte werden vor dem Generieren gemeldet; `limit` kann die Obergrenze nur verkleinern; Warnung bei t-Stärke über der Kategorienzahl.
- Gleichzeitig angelegte Werte erzeugen keine Dubletten mehr; Umbenennen einer Kategorie erkennt zwischenzeitliche Änderungen (409).
- BVA meldet vertauschte Grenzen als Warnung.

### ♿ Bedienung und Barrierefreiheit
- Kategorienbaum, Kontextmenü, Abdeckungs-Matrix und Review-Befunde vollständig per Tastatur bedienbar; neue Kürzel Alt+N, Menütaste/Umschalt+F10, Alt+Pfeiltasten.
- Dialoge mit Fokusfalle, Escape und Fokus-Rückgabe; Hinweise mit Aktion schließen nicht mehr von selbst.
- Beschriftete Felder und Knöpfe, Tabellen mit Kopfzellen, sichtbarer Fokus, Seitentitel je Ansicht, Landmarks und Favicon.
- Leser erhalten eine Nur-Lesen-Ansicht; Fehlermeldungen nennen die Ursache.
- Seitenleiste klappt in schmalen Fenstern und bei starkem Zoom automatisch ein.
- Schnelleres Laden durch Aufteilung der Seiten (Start-Bundle deutlich kleiner); Laden ohne Wettläufe.

### 🔧 Korrekturen aus dem Code-Review
- Grenzwertanalyse: korrekte Werte bei vielen Nachkommastellen (keine E-Notation) und bei Bereichen mit nur einer Grenze, in Backend und Vorschau.
- Constraints: Umwandeln einer Ausschlussregel verbietet nur die Kombination statt des ganzen Werts; Wechsel der Constraint-Art wird geprüft.
- Generierung: Abhängigkeitsregeln bis zum Fixpunkt, leere Kategorien ohne Absturz, unvollständige Seeds nach echter Paarabdeckung aufgefüllt.
- Sicherung: Datenklassen und Datenknoten werden einmal gesichert und beim Wiederherstellen zusammengeführt (ältere Sicherungen bleiben lesbar).
- Abdeckungsabfrage schreibt nicht mehr in die Datenbank; Zeitangaben einheitlich in UTC; verständliche Fehlermeldungen statt Serverfehler bei Export-Kodierung, Steuerzeichen und beschädigten KI-Vorschlägen.
- Gleichzeitige Änderungen werden zuverlässig als Konflikt erkannt.
- Oberfläche: Autosave der Entscheidungstabelle beim Projektwechsel korrekt, NICHT im Constraint-Editor wieder aufhebbar, natürliche Sortierung in Tabellen, Fehler beim Laden und Speichern werden angezeigt, keine veralteten Antworten nach schnellem Wechsel.
- Aufgeräumt: ungenutzter Code, doppelte Hilfsfunktionen, schnellere Exporte.

### 📚 Dokumentation und Betrieb
- Neue Betriebsanleitung `docs/BETRIEB.md` (Reverse-Proxy, HTTPS, Variablen, Sicherung, Updates).
- README, Installation, Schnellstart, Testleitfaden und Architektur überarbeitet; Handbuch mit Kapitelnavigation aus den Überschriften und korrigierten Verweisen.
- Startskripte lesen Port und Adresse aus `.env`; Mindestversionen Python 3.11 und Node.js 22.12.
- Server-Log wird auch bei Umleitung in eine Datei als UTF-8 geschrieben.
- JSON-Schema des Modellformats wird aus dem Datenmodell erzeugt; ungenutztes Alembic-Setup entfernt; PostgreSQL als experimentell gekennzeichnet.

### 🎓 Lernpfad
- Neue Aufgabe „Stabil neu generieren“ im Kapitel „Für Fortgeschrittene“ (2 Lernpunkte, insgesamt 38).

## [2.4.0] – 2026-12-14 – Pflegbar im Projekt: Modellstand, stabile Neugenerierung, Rückgängig im ganzen Projekt

Testfälle wachsen mit dem Modell: Jede Generierung merkt sich, aus welchem Testmodell sie entstand, und zeigt an, wenn sich das Modell seitdem geändert hat. **„Stabil neu generieren“** bringt die Testfälle auf den neuen Stand, ohne ihre IDs zu verlieren. Ins Testmanagement geht nur das Delta: neue, geänderte und entfallene Testfälle.

**Höhepunkte**
- Hinweis „Modell geändert“ an jeder Generierung, mit den Unterschieden nach Bereichen
- Stabil neu generieren: TC-IDs bleiben, ungültige Testfälle werden repariert, nur fehlende Abdeckung wird ergänzt
- Status je Testfall (unverändert, geändert, neu, entfallen) mit Grund
- Delta-Export als CSV oder JSON für den Abgleich im Testmanagement
- Klassische Regeln bearbeiten und benennen, mit sofortigem Hinweis auf tote Werte
- Massenbearbeitung: viele Werte auf einmal auswählen, ändern oder löschen; Wertelisten aus der Zwischenablage einfügen
- Rückgängig und Wiederholen im ganzen Projekt mit einer gemeinsamen Historie, auch für Constraints, Orakel-Regeln, Seed-Sätze, Entscheidungstabelle und Generierungen

### 🔁 Hinweis „Modell geändert“
- Jede neue Generierung speichert den **Stand des Testmodells**: Kategorien und Werte (mit Risiko, Fehlerwert, Typ und Standardwert), klassische Regeln, logische Constraints und Orakel-Regeln.
- Wird das Modell danach geändert, zeigt die Generierung den Hinweis **„Modell geändert“**, im Projekt und auf der Seite „Generierungen“. Ein Klick klappt die Unterschiede auf, z. B. „Versandart: ‚Brief‘ heißt jetzt ‚Großbrief‘“ oder „Neu: Verboten, wenn Gewicht = 0 kg, dann Versandart = Express“.
- Nur umsortieren gilt nicht als Änderung; wird eine Änderung zurückgenommen, verschwindet der Hinweis wieder.
- Handbuch 6.15.

### 🧬 Stabil neu generieren mit Delta
- Neuer Knopf **„Stabil neu generieren“** an jeder Generierung (außer Entscheidungstabellen), hervorgehoben bei „Modell geändert“. Es entsteht eine neue Generierung; die bisherige bleibt unverändert.
- Bisherige Testfälle **behalten ihre Namen (TC-IDs)**. Umbenannte Werte werden mitgeführt; fehlende Werte und Werte, die eine Regel jetzt verbietet, werden einzeln ersetzt. Lässt sich ein Testfall nicht reparieren oder ist er danach doppelt, entfällt er.
- Ergänzt wird **nur die fehlende Abdeckung** der Strategie; neue Testfälle setzen die Nummerierung fort (z. B. TC_13, TC_14). Strategie, Stärke, Regeln, „Höchstens ein Fehlerwert“ und Limit werden übernommen.
- Von Hand eingetragene erwartete Ergebnisse bleiben erhalten, wenn die Eingaben gleich geblieben sind; sonst füllen die Orakel-Regeln neu.
- **Delta-Ansicht** zur Basis: geänderte Testfälle mit den Änderungen und dem Grund, neue und entfallene Testfälle. In der Testfalltabelle sind geänderte und neue Testfälle markiert und filterbar.
- **Export** „Nur Delta“ oder „Alle mit Status“ als CSV sowie JSON.
- Handbuch 6.16.

### ✏️ Klassische Regeln bearbeiten und benennen
- Klassische Regeln lassen sich jetzt **bearbeiten**: Stift-Symbol in der Regel-Liste, dann Name, Regeltyp, Wenn und Dann ändern. Die Regel behält ihre Nummer; es gelten dieselben Prüfungen wie beim Anlegen (Duplikat, Widerspruch).
- Optionaler **Name** je Regel (z. B. „Kein Bargeld bei Auslandsversand“), sichtbar in der Regel-Liste und enthalten in Modell-Export, Datensicherung und Modellstand der Generierungen.
- **Tote Werte sofort sehen:** Beim Anlegen und Bearbeiten nennt G.R.E.A.T. Werte, die durch die Regeln in keinem Testfall mehr vorkommen können, und weist auf ein unerfüllbares Modell hin. Bisher gab es diesen Hinweis nur bei logischen Constraints und nach der Generierung.
- Handbuch 5.1 und 5.6.

### 🗂️ Massenbearbeitung von Werten
- **Mehrere Werte auswählen** im Kategoriebaum: Strg-Klick (Mac: Cmd) auf einzelne Werte, Umschalt-Klick für einen Bereich oder „Alle Werte auswählen“ im Kontextmenü der Kategorie, auch über Kategorien hinweg.
- Eine Leiste über dem Baum setzt für alle ausgewählten Werte das **Risiko**, markiert sie **als Fehlerwert** oder **als gültig** oder **löscht** sie (auch mit Entf), mit derselben Rückfrage zu Constraints wie beim einzelnen Löschen.
- **Werteliste aus der Zwischenablage:** Eine kopierte Liste (eine Zeile je Wert, auch Spalte oder Zeile aus Excel) ins Feld „Neuer Wert“ einfügen legt alle Werte auf einmal an; vorhandene werden übersprungen und gezählt.
- Jede Sammelaktion ist ein Schritt für Rückgängig und Wiederholen.
- Handbuch 3.4.

### ↩️ Rückgängig und Wiederholen im ganzen Projekt
- **Eine Historie je Projekt:** Strg+Z (Mac: Cmd+Z) und Strg+Y oder die Knöpfe oben neben „Testmodell / Projektinformationen“ nehmen die letzte Änderung im Projekt zurück bzw. wiederholen sie, egal in welchem Reiter sie war. Der Tooltip nennt, was zurückgenommen wird.
- **Neu rückgängig zu machen:** Eigenschaften von Werten (Risiko, Datentyp, Fehlerwert, Default-Wert) und Kategorien (Typ, Gewicht), Grenzwertanalyse, Datenklasse übernehmen, Massenbearbeitung und klassische Regeln (anlegen, bearbeiten, löschen).
- **Gelöschtes zurückholen:** Wird ein gelöschter Wert oder eine gelöschte Kategorie wiederhergestellt, kommen auch die dabei gelöschten Regeln zurück. Nach jedem Löschen bietet der Hinweis unten rechts „Rückgängig“ an.
- **Auch für:** logische Constraints, Orakel-Regeln (inkl. Reihenfolge und Umwandeln einer klassischen Regel), Seed-Sätze, die Entscheidungstabelle (kurz hintereinander geänderte Zellen sind ein Schritt) sowie Umbenennen und Löschen von Generierungen.
- **Generierung zurückholen:** Eine gelöschte Generierung kommt mit Namen, Testfällen und Ergebniswerten zurück (bis 12 Stunden nach dem Löschen).
- **Verweise bleiben gültig:** Wird ein gelöschter Wert oder eine Kategorie zurückgeholt, sind Constraints und Orakel-Regeln, die darauf verwiesen, wieder gültig.
- Handbuch 2.8.

### 🔌 API
- `GET /api/generations/{gid}/model-diff`, Feld `model_changed` in der Liste der Generierungen
- `POST /api/generations/{gid}/regenerate`, `GET /api/generations/{gid}/delta`, `GET /api/generations/{gid}/delta/export`
- `PUT /api/projects/{pid}/rules/{rid}`; `POST` und `PUT` auf Regeln liefern `unreachable_values`, `unsatisfiable`, `check_incomplete`; Feld `name` an Regeln und im Modellformat
- `POST /api/categories/{cid}/values/bulk`, `PATCH /api/projects/{pid}/values/properties`, `POST /api/projects/{pid}/values/delete`
- `DELETE /api/generations/{gid}?undo=true` (signierter Schnappschuss), `POST /api/projects/{pid}/generations/restore`
- Liste der Generierungen zusätzlich mit `base_generation_id`, `base_generation_name`, `delta_counts`; Testfälle mit `delta_status` und `delta_changes`

### ⚠️ Hinweis zum Update
- Die Datenbank wird beim ersten Start von 2.4.0 automatisch um die neuen Spalten erweitert; vorhandene Projekte und Generierungen bleiben unverändert.
- Generierungen aus älteren Versionen haben keinen gespeicherten Modellstand und zeigen daher keinen Hinweis „Modell geändert“. „Stabil neu generieren“ funktioniert trotzdem; umbenannte Werte werden dann über den Namen zugeordnet.
- Datensicherungen enthalten Modellstand, Status, Delta und Basis. Nach dem Wiederherstellen werden Kategorien und Werte über ihre Namen zugeordnet.

## [2.3.0] – 2026-12-11 – Reviews (statischer Test), KI-Review und Story-Splitting

Anforderungen prüfen, bevor Testfälle entstehen: Der neue Bereich **„Reviews (statischer Test)“** findet missverständliche Formulierungen ohne KI, lässt Anforderungen von einer Agenten-Kette nach ISO 29148 und INVEST bewerten und zerlegt zu große User Stories in kleinere. Alle Vorschläge der KI prüfen Sie selbst; nachvollziehbar ist, wer wann was angenommen oder abgelehnt hat.

**Höhepunkte**
- Schnellprüfung mit Bad-Word-Liste und Checkliste – ohne KI, der Text verlässt die Installation nicht
- KI-Review mit Bewertung 1–5, Befunden mit Zitat und Vorschlag sowie Bericht als Markdown oder CSV
- Story-Splitting nach bekannten Mustern mit INVEST vorher und je Teil, Übernahme in Review oder Analyse und Export für Jira
- Neues Lernpfad-Kapitel „Reviews und Story-Splitting“
- Temperatur je KI-Anbieter und Prüfnachweis für alle KI-Vorschläge

### 📋 Neuer Bereich: Reviews (statischer Test)
- Eigener Bereich **„Reviews (statischer Test)“** in der Seitenleiste, um Anforderungen zu prüfen, bevor daraus Testfälle entstehen.
- **Schnellprüfung ohne KI:** Text einfügen, Wörter und Wendungen aus der Bad-Word-Liste werden markiert und mit einem Hinweis erklärt. Der Text verlässt die Installation nicht.
- **Bad-Word-Liste** missverständlicher Wörter („üblich“, „ähnlich“, „so wie bisher“, „vergleichsweise“, „modern“ …) und **Checkliste typischer Schwachstellen** (fehlende Fehlerfälle, unklare Grenzen, nicht prüfbare Formulierungen …), je auf Deutsch und Englisch, mitgeliefert und pflegbar. Ein * am Ende trifft jede Wortendung.
- Handbuch Kapitel 12; die folgenden Kapitel rücken um eins nach hinten.

### 📋 Reviews: Anforderungen sammeln und importieren
- Neuer Reiter **„Reviews“** im Bereich „Reviews (statischer Test)“: Reviews anlegen und Anforderungen per Text oder Datei (Text, Markdown, Gherkin, Word, PDF, CSV, Excel) importieren.
- Je Anforderung werden **Bad-Words markiert** (ohne KI), und der **Typ** wird erkannt: User Story („Als … möchte ich …“) oder Anforderung; von Hand änderbar.

### 🤖 KI-Review von Anforderungen
- Neue Agenten-Kette **„Review“** (Prüfer → Kritiker → Zusammenführer), wie die anderen Ketten in den Einstellungen anpassbar und im Probelauf testbar; neue Platzhalter `{kriterien}`, `{badwords}`, `{checkliste}`.
- Im Review „KI-Review starten“ für alle oder einzelne Anforderungen; je Anforderung ein Lauf, nacheinander abgearbeitet, Stand je Anforderung sichtbar.
- Ergebnis je Anforderung: **Bewertung 1–5** je Kriterium nach ISO 29148 (bei User Stories zusätzlich INVEST), **Befunde** mit Schweregrad (kritisch, hoch, mittel, niedrig), Zitat und Verbesserungsvorschlag, Vorschläge für die Listen und der Dialog der Agenten.
- Befunde annehmen oder ablehnen (mit Grund und Prüfnachweis) wie bei der Anforderungs-Analyse; der Anforderungstext bleibt unverändert.

### 📄 Review-Bericht und Listen-Vorschläge
- **Bericht** eines Reviews als Markdown oder CSV: je Anforderung Bewertung und angenommene Befunde des jüngsten KI-Reviews (Schweregrad, Zitat, Vorschlag, Prüfnachweis); offene Befunde werden gezählt.
- **Vorschläge der KI für Bad-Word-Liste und Checkliste** übernehmen (vorher anpassbar) oder verwerfen; übernommene Einträge tragen die Herkunft „KI-Vorschlag“ und wirken sofort.

### ✂️ Story-Splitting
- Neue Agenten-Kette **„Zerlegen“** (Zerleger → Kritiker → Zusammenführer), wie die anderen Ketten anpassbar und im Probelauf testbar; neue Platzhalter `{muster}` und `{invest}`.
- Die Kette bewertet eine User Story nach INVEST, empfiehlt, ob sie zerlegt werden sollte, und liefert Teil-Stories mit Muster (Workflow-Schritte, Operationen, Geschäftsregeln, Daten, Schnittstellen, einfacher Kern zuerst, größter Aufwand zuerst, nichtfunktionale Anteile später, Spike), Begründung, INVEST-Bewertung und Abhängigkeiten; höchstens zwei Ebenen unter der Ausgangs-Story.
- Neuer Reiter **„Story-Splitting“** im Bereich Reviews: Zerlegungen aus eingefügtem Text anlegen, optional mit vorgegebenen Mustern; aus einem Review (User Story) oder der Anforderungs-Analyse direkt über das Baum-Symbol.
- Ergebnisseite mit Empfehlung, INVEST vorher und dem Baum der Teil-Stories (Muster, Begründung, INVEST, Abhängigkeiten). Teil-Stories annehmen oder ablehnen (mit Prüfnachweis), bearbeiten, verschieben, ergänzen und löschen. Handbuch 12.7.
- Angenommene Teil-Stories in ein bestehendes oder neues Review (als User Stories) oder eine Analyse (als Baum) übernehmen; Export als Markdown, CSV für den Jira-Import und JSON.

### 🎓 Lernpfad und Rundgang
- Neues Kapitel **„Reviews und Story-Splitting“** im Lernpfad mit sechs Aufgaben: Schnellprüfung, Review anlegen und befüllen, KI-Review prüfen, Bericht herunterladen, User Story zerlegen, Teil-Stories weiterverwenden. Insgesamt 36 Lernpunkte.
- Der Rundgang zeigt zusätzlich die Bereiche Anforderungs-Analyse und Reviews.

### 🌡️ Temperatur je KI-Anbieter
- Neues Feld **Temperatur** im KI-Anbieter (Einstellungen → KI-Anbindung). Standard **0,2** für gleichbleibendere Ergebnisse; leer = Standard des Anbieters (z. B. für Modelle ohne Temperatur). Anthropic erlaubt höchstens 1.
- Die Temperatur wird bei jedem Aufruf mitgeschickt, auch beim Verbindungstest, und geht in den Fingerabdruck der Agenten-Kette ein.
- Hinweis: Bestehende Anbieter erhalten 0,2. Läufe aus älteren Versionen zeigen daher „seitdem geändert“, weil bisher keine Temperatur gesendet wurde.

### ✅ Prüfung der KI-Vorschläge nachvollziehbar
- Jeder angenommene oder abgelehnte Vorschlag merkt sich, **wer ihn wann geprüft** hat.
- **Optionaler Ablehnungsgrund** mit Schnellwahl (falsch, doppelt, nicht relevant, Quelle fehlt) und Notiz.
- **„Alle annehmen“ fragt nach**, wenn Vorschläge keinen Beleg im Anforderungstext haben: nur belegte annehmen oder trotzdem alle.
- **Annahmequote** und Häufigkeit der Ablehnungsgründe je Lauf.

### 🔧 Qualität
- Zwei gelegentlich fehlschlagende Oberflächen-Tests stabilisiert (API-Tokens, Regeleditor); die Verwaltung der API-Tokens setzt nach dem Schließen keinen Zustand mehr.
- Ein Verbindungstest des Servers läuft jetzt auch mit neueren uvicorn-Versionen.

### ⚠️ Hinweis zum Update
- Die Datenbank wird beim ersten Start von 2.3.0 automatisch um die neuen Tabellen erweitert; vorhandene Projekte, Generierungen und Analysen bleiben unverändert.
- Bestehende KI-Anbieter erhalten die Temperatur 0,2. KI-Läufe aus älteren Versionen zeigen daher „seitdem geändert“.
- Wer Agenten-Ketten angepasst hat: Die neuen Ketten „Review“ und „Zerlegen“ starten mit den mitgelieferten Prompts.
- Handbuch: Kapitel 12 ist neu, die folgenden Kapitel rücken um eins nach hinten.

## [2.1.0] – 2026-12-09 – Orakel-Regeln, Ergebnisprüfung, Generierungen wiederholen

### 🔍 Ergebnisprüfung für Orakel-Regeln
- Neuer Knopf **„Ergebnisse prüfen“** über der Testfalltabelle: findet Testfälle ohne Ergebnis, widersprüchliche Regeln (mehrere passende Regeln mit verschiedenen Werten), Handeinträge, die von den Regeln abweichen, und veraltete Werte nach Regeländerungen. Ungültige Regeln werden mit genannt.
- Befunde erscheinen als Übersicht, als Markierung in der Zelle und als Tabellenfilter. Die Prüfung ändert nichts. Handbuch 5.8.

### 🔮 Orakel-Regeln: erwartete Ergebnisse automatisch
- Neuer Reiter **„Orakel-Regeln“**: „WENN Bedingung über Eingaben DANN Ergebniskategorie = Wert“, mit UND/ODER/NICHT wie bei den logischen Constraints und einer Regel ohne Bedingung für „sonst“. Je Ergebniskategorie gilt die erste passende Regel von oben; die Reihenfolge ist einstellbar.
- Neue Generierungen und der Lückenschluss füllen die Ergebniskategorien automatisch; „Ergebnisse neu berechnen“ aktualisiert bestehende Generierungen. Von Hand eingetragene Ergebnisse werden nie überschrieben, ebenso Ergebnisse aus älteren Versionen und aus klassischen Abhängigkeitsregeln; die Tabelle zeigt, ob ein Wert aus einer Regel oder von Hand stammt.
- Alle Exporte übernehmen die Ergebnisse (Gherkin „Dann“, pytest-Prüfung, Robot, Xray, TestRail, Azure DevOps).
- Klassische Abhängigkeitsregeln mit Ergebnis lassen sich in Orakel-Regeln umwandeln. Orakel-Regeln sind Teil von Datensicherung und Modelldatei. Handbuch 5.8.

### ✨ Verbesserungen für den Projektalltag
- **Generierungen wiederholen:** Jede Generierung speichert ihre Parameter (Strategie, Regeln, Limit, Stärke t, gewünschte Anzahl, „Höchstens ein Fehlerwert“, Seeds) und ihren Ersteller. Die Liste der Generierungen zeigt beides; **„Neu generieren“** erzeugt mit denselben Parametern eine neue Generierung. Die Parameter sind Teil der Datensicherung. Handbuch 6.14.
- **Wer hat zuletzt geändert:** Kategorien, Werte und Testfälle zeigen ein Uhr-Symbol mit Bearbeiter und Zeitpunkt der letzten Änderung. Auch das Ändern eines Werts in einem Testfall wird jetzt erfasst. Handbuch 12.4.
- **Testfalltabelle filtern:** nur Negativ- oder Positivtests, nur Seeds oder ergänzte Testfälle, Suche nach Name oder Wert. „CSV (Tabelle)“ exportiert die gefilterte Ansicht. Handbuch 6.13.
- **pytest-Export mit Prüfung:** Ergebniskategorien werden zu `expected_…`-Parametern, die der Test mit den tatsächlichen Ergebnissen vergleicht. Anzubinden ist nur noch die Funktion `run_system_under_test`. Negativtests tragen den Marker `negative`. Statt `pytest.skip("TODO")` wird erst übersprungen, solange die Anbindung fehlt. Handbuch 8.6.
- **KI-Läufe nachvollziehbar:** Jeder Lauf speichert einen Fingerabdruck der Agenten-Kette, jeder Schritt einen Fingerabdruck seines Prompts. Die Laufseite zeigt die Kette und meldet, wenn sie seit dem Lauf geändert wurde. Handbuch 11.5.

### 🐛 Logische Constraints: ODER-Bedingung beim Bearbeiten
- **Behoben:** Wurde ein Constraint bearbeitet, dessen Bedingung oben eine ODER-Gruppe war, speicherte der Editor sie als UND-Verknüpfung. Die ODER-Gruppe bleibt jetzt erhalten.

### 🐛 Passwortänderung beim ersten Anmelden
- **Behoben:** Musste das Passwort nach der Anmeldung geändert werden, lud die Passwortseite ununterbrochen neu, weil nebenbei geladene Daten dort ebenfalls abgewiesen wurden. Die Seite bleibt jetzt stehen.

### 🐛 Benutzer löschen
- **Behoben:** Benutzer, die schon etwas geändert, eine Generierung erstellt oder ein API-Token hatten, ließen sich nicht löschen (Serverfehler). Jetzt bleiben ihre Änderungen erhalten, nur der Verweis auf den Benutzer wird geleert; seine Tokens, Projektfreigaben und KI-Freigaben werden entfernt.

## [2.0.2] – 2026-12-08 – KI-Regeln vollständig übernehmen, Beispiel-Analysen

### 🐛 KI-Anforderungs-Analyse: Regeln und Constraints vollständig übernehmen
- **Behoben:** Angenommene Constraints eines Regel-Laufs kamen oft nicht im Projekt an. Die KI übernahm die Art aus der Werteliste in den Wertenamen („bis 2 kg (gültig)“), sodass der Wert bei der Übernahme nicht gefunden und der Constraint übersprungen wurde. Der Regel-Prompt listet die Werte jetzt nach gültig/ungültig gruppiert ohne Zusatz am Namen; ein angehängtes „(gültig)“, „(ungültig)“, „(valid)“ oder „(invalid)“ wird beim Auswerten und bei der Übernahme ignoriert. Bereits angenommene Vorschläge älterer Läufe lassen sich dadurch erneut übernehmen.
- **Behoben:** Verschiedene Constraints mit gleichem Namen (z. B. je Maß „Kein Tarif Maße überschritten“) galten als doppelt; nur der erste wurde angelegt. Doppelt ist jetzt nur ein Constraint mit gleichem Inhalt; gleichnamige erhalten eine Nummer („… (2)“).
- Der Hinweis zu nicht übernommenen Constraints nennt den Grund (Kategorie oder Wert fehlt im Projekt, z. B. von der KI ergänzt).

### 🧪 Beispiel-Analysen
- Beim ersten Start und nach dem Zurücksetzen der Datenbank legt G.R.E.A.T. drei Beispiel-Analysen an: eine **User Story mit Akzeptanzkriterien** („Rabattcode einlösen“), eine **Given/When/Then-Feature-Datei** („Anmeldung mit Kontosperre“) und einen **Prosatext mit ATDD-Tabelle** („Eintrittspreise Freizeitbad“). Sie enthalten nur die Anforderungen; die KI-Analyse startet der Nutzer selbst. Gelöschte Beispiele kommen erst nach dem Zurücksetzen wieder. Handbuch 1.5 und 11.4.

### 🔧 Entwicklung
- Die CI baut vor den Backend-Tests das Frontend; die Tests zur Auslieferung der Oberfläche (SPA-Fallback, Cache-Header, Weiterleitung von „/“) laufen damit auch in der CI.

## [2.0.1] – 2026-12-08 – Kombinatorik geprüft, Lineare Expansion mit Default-Testfall, Projektgruppen direkt anlegen

### 🐛 Lineare Expansion: TF_1 ist der Default-Testfall
- **Behoben:** Bei der Linearen Expansion sortierte die Risiko-Sortierung auch den Basistestfall um; TF_1 war dann der Testfall mit dem höchsten Risiko statt der Default-Kombination (z. B. „Päckchen“ im Beispielprojekt Portoberechnung). Jetzt steht der Basistestfall aus den Default-Werten immer an erster Stelle, nach Risiko sortiert werden nur die Abweichungen, Testfälle mit Fehlerwerten stehen am Ende.
- Ohne Default ist die Basis der gültige Wert mit dem höchsten Risikogewicht; haben alle gültigen Werte dasselbe Gewicht, der erste gültige Wert. Ein als Default markierter Fehlerwert wird nicht als Basis verwendet, ein Fehlerwert ist nie Basis. Fehlende Defaults (mit gewähltem Wert und Grund) und eine durch Regeln ausgeschlossene Default-Kombination werden als Hinweis gemeldet.
- Ist eine Abweichung durch Regeln verboten, wird der Wert in einem Testfall geprüft, der so wenig wie möglich vom Basistestfall abweicht.
- Handbuch 3.6 und 6.5 präzisiert (Base Choice, Anzahl der Testfälle, Verhalten mit Regeln und Fehlerwerten).

### 🧮 Testfall-Kombinatorik geprüft und abgesichert
- **Behoben (T-Wise):** Kombinationen, die erst über verkettete Regeln oder Constraints unmöglich werden, blieben im Abdeckungsziel. Die Generierung hängte dann Testfälle ohne Abdeckungsgewinn an (z. B. über 1000 statt rund 50 bei 2-wise) und lief bei 3-wise ins Zeitlimit. Jetzt zählen nur machbare Kombinationen, fehlende werden gezielt ergänzt.
- **Behoben (T-Wise):** Bei großen Modellen war die Auswahl zufällig; jede Generierung lieferte andere Testfälle. Jetzt ist sie reproduzierbar, und die volle Abdeckung ist garantiert.
- **Behoben (MC/DC):** Lag die erste gültige Kombination hinter den ersten 100, lieferte MC/DC keinen einzigen Testfall. Je Wert wird jetzt ein Testfallpaar gebildet, das sich nur in dieser Kategorie unterscheidet, notfalls in einem anderen gültigen Umfeld. Werte, für die die Regeln kein solches Paar zulassen, nennt ein Hinweis.
- **Behoben (Lineare Expansion):** Kam ein Wert nur in einem Ersatztestfall eines anderen Werts vor, erhielt er keinen eigenen Testfall, obwohl einer mit weniger Abweichungen vom Basistestfall möglich war.
- **Behoben:** Ohne „Regeln anwenden“ fehlte der Hinweis, wenn das Projekt nur Constraints (keine klassischen Regeln) hat; der Hinweis nennt jetzt Regeln und Constraints.
- **Regressionstests** für alle Methoden (Each Choice, Pairwise, 3-/4-wise, All Combinations, MC/DC, Risikobasiert, Lineare Expansion) gegen die fachliche Definition: jeder erreichbare Wert, jedes gültige Paar bzw. Tupel, jedes mögliche MC/DC-Paar; dazu alle Varianten von Regeln (Verboten, Abhängig, Kombinieren) und Constraints (UND, ODER, NICHT, IN, NOT IN, Wenn-Dann mit mehreren Bedingungen, Widersprüche) und echte Generierungsläufe mit und ohne „Regeln anwenden“.
- **Geändert (MC/DC):** Der Basistestfall (TF_1) entsteht wie bei der Linearen Expansion aus den Default-Werten; ohne Default gilt der gültige Wert mit dem höchsten Risikogewicht (bei Gleichstand der erste gültige), ein Fehlerwert ist nie Basis. Hinweise nennen fehlende Defaults und Abweichungen durch Regeln.
- **Geändert (Risikobasiert):** Auch das Umfeld der Fokus-Testfälle wird nach Risiko gewählt statt nach den Default-Werten; riskante Werte kommen insgesamt am häufigsten vor.
- **Geändert (Unterklassen):** Hat ein Wert Unterklassen, kombinieren alle Strategien nur die Blattklassen. Regeln und Constraints mit einem Oberwert gelten für seine Blattklassen, ein Fehlerwert vererbt sich auf sie, ein Default auf einem Oberwert gilt für die gültige Blattklasse mit dem höchsten Risiko (mit Hinweis). Eine Blattklasse erhält das höhere Risikogewicht von ihr selbst und ihren Oberwerten.
- Handbuch 6.1, 6.6 bis 6.9: Abdeckung unter Regeln, MC/DC-Paare und Basis, Umfeld bei Risikobasiert, Unterklassen und Reihenfolge von Methode, Regeln und Constraints beschrieben.

### 🗂️ Projektgruppen direkt anlegen
- **„Neue Projektgruppe“** neben „Anlegen“ legt eine leere Gruppe an; **„+ Projekt“** in der Zeile einer Gruppe legt ein Projekt direkt darin an, und beim Anlegen eines Projekts lässt sich die Gruppe gleich wählen. Leere Gruppen zeigen einen Hinweis (Handbuch 2.7).

### 🎓 Lernpfad
- Neues Kapitel **„5. KI-Anforderungs-Analyse“** mit den Lektionen Anforderungen sammeln, KI-Vorschläge prüfen und ins Projekt übernehmen, dazu eine Lektion „Projektgruppe anlegen“ (jetzt 27 Lernpunkte).

### 📚 Dokumentation
- README auf den Stand 2.0 gebracht (Funktionsübersicht mit KI-Anforderungs-Analyse und Projektgruppen); Handbuch mit Versionsangabe 2.0.
- Altbestände und interne Planungsunterlagen aus dem Repository genommen (Ordner `archive/`, alte Release-Notes, Planungsdateien); die Versionsgeschichte steht im CHANGELOG und unter GitHub Releases.

## [2.0.0] – 2026-12-08 – KI-Anforderungs-Analyse und Projektgruppen

Mit 2.0 kann G.R.E.A.T. Anforderungen (User Storys, Akzeptanzkriterien, Tabellen, Dokumente) mit einer KI analysieren: Die KI schlägt Kategorien, Äquivalenzklassen, Grenzwerte, Constraints und eine Entscheidungstabelle vor, jeder Vorschlag mit Belegstelle im Text. Nach der fachlichen Prüfung werden daraus bis zu drei Arten von Projekten (fachliche Kombinationen, Grenzwerte je Wertebereich, Entscheidungstabelle), zusammengehalten durch die neuen Projektgruppen. Die KI ist optional: Ohne eingerichteten und freigegebenen Anbieter verlässt kein Text die Installation, alle bisherigen Funktionen bleiben unverändert.

### 🤖 KI-Anbindung (Einstellungen)
- **KI-Anbieter anbinden** (nur Admin): OpenAI, Azure OpenAI, Anthropic (Claude), Google Gemini, Mistral und lokale bzw. OpenAI-kompatible Server (Ollama, LM Studio, vLLM). Modell, URL und API-Key je Anbieter, **"Verbindung testen"** mit verstaendlichen Fehlermeldungen.
- **API-Keys verschluesselt gespeichert** und nie wieder angezeigt (nur `…abcd`); Schluessel in `great_secret.key` neben der Datenbank oder in `GREAT_SECRET_KEY`. Der Updater laesst die Datei unangetastet.
- **Datenschutz:** Ein Anbieter wird erst nach ausdruecklicher Freigabe genutzt; Hinweis, wenn Texte die Installation verlassen. **Nutzung je Benutzer** einschraenkbar.
- **Kostenbremse** (Tokens je Analyse und je Monat) mit Monatsverbrauch und **Aufrufprotokoll** ohne Inhalte.
- API: `/api/ai/*` (nur in der Oberflaeche, nicht per API-Token).

### 🤖 Agenten-Kette und Prompts
- **Agenten-Kette** (nur Admin): Analyst → Kritiker → Zusammenfuehrer als Standard; Schritte hinzufuegen, verschieben, entfernen, je Schritt eigener Anbieter und Antwortlaenge. Regeln: Start mit Analyst, mindestens ein Kritiker, Ende mit Zusammenfuehrer.
- **Prompts DE/EN** je Schritt editierbar, Standard-Prompt einsetzen, ganze Kette zuruecksetzen. Platzhalter `{anforderung}`, `{datenklassen}`, `{entwurf}`, `{kritik}`, `{verlauf}`, `{sprache}`; unbekannte Platzhalter werden beim Speichern gemeldet.
- **Probelauf** mit Beispieltext: Antwort jedes Schritts, Token-Verbrauch und JSON-Ergebnis; Token-Grenze je Analyse gilt fuer die ganze Kette.

### 📄 Anforderungs-Analyse: Anforderungen sammeln
- **Neuer Bereich „Anforderungs-Analyse“**: Analysen anlegen (Admin, Editor), Viewer lesen mit; Analysen werden dauerhaft gespeichert.
- **Import**: Text einfügen (ganz, je Absatz, nach Überschriften) und Dateien `.txt`, `.md` (nach Überschriften), `.feature` (Feature → Regel → Szenarien), `.docx` (nach Überschriften, mit Tabellen), `.pdf` (Text-PDFs), `.csv`/`.xlsx` (je Zeile; Spalten ID, Titel, Beschreibung, Epic werden erkannt). Herkunft (Datei und Stelle) bleibt erhalten.
- **Zusammenfassen** mehrerer Anforderungen zu einer Story, **Zerlegen** großer Storys an Trennlinien oder Absätzen, **Gruppe auflösen**, Reihenfolge und Texte bearbeiten – ohne dass Text verloren geht.
- API: `/api/ai/analyses/*` (nur in der Oberfläche).
- Neue Abhängigkeit **pypdf** (BSD-Lizenz) für den PDF-Import; `Start.bat` installiert sie beim nächsten Start automatisch.

### 🔍 Anforderungs-Analyse: Kategorien und Werte mit der KI
- **KI-Analyse je Anforderung** (Admin, Editor): Anbieter wählen, bei Cloud-Anbietern Datenschutz-Hinweis bestätigen; der Lauf arbeitet im Hintergrund über die Agenten-Kette und zeigt seinen Fortschritt.
- **Zwei-Spalten-Ansicht:** links der analysierte Text mit markierten Belegstellen, rechts Kategorien und Werte (gültig, ungültig, Grenzwert) zum einzelnen **Annehmen, Ablehnen, Bearbeiten**. Vorschläge, deren Zitat nicht im Text steht, sind als **„Beleg nicht gefunden“** gekennzeichnet.
- **Offene Fragen** der KI und der vollständige **Agenten-Dialog** je Lauf; Läufe bleiben mit dem analysierten Text gespeichert, auch wenn die Anforderung später geändert wird.
- API: `/api/ai/analyses/{id}/runs`, `/api/ai/analyses/{id}/suggestions/{id}` (nur in der Oberfläche).

### 🌳 Anforderungs-Analyse: Unterklassen, Baum, Regeln und Entscheidungstabelle
- **Unterklassen:** Die KI schlägt Verfeinerungen eines Werts vor (z. B. „bis 20 kg“ → „bis 5 kg“); Annehmen und Ablehnen wirken über alle Ebenen.
- **Klassifikationsbaum-Vorschau** der Vorschläge im Lauf (angenommen durchgezogen, offen gestrichelt).
- **Regeln ableiten** als zweiter Schritt: Die KI erhält nur die angenommenen Kategorien und Werte und schlägt **Constraints** (Verbot, Wenn-dann) und eine **Entscheidungstabelle** (Ursachen, Wirkungen, Regelzeilen) vor, jeweils mit Belegstelle und einzeln prüfbar. Verweise auf nicht geprüfte Werte werden markiert.
- **Zweite Agenten-Kette** „Regeln und Entscheidungstabelle“ mit eigenen Prompts DE/EN in den Einstellungen; neuer Platzhalter `{kategorien}`.
- Liefert der letzte Schritt gültiges JSON, das kein Objekt ist, gilt der Lauf jetzt als fehlgeschlagen statt als leer.
- API: `/api/ai/analyses/{id}/runs/{id}/rules`, `/api/ai/chain?chain=rules`.

### 📥 Anforderungs-Analyse: Übernahme ins Projekt und Herkunft
- **Ins Projekt übernehmen:** angenommene Kategorien, Werte und Unterklassen eines Werte-Laufs, wahlweise mit den Constraints eines Regel-Laufs, in ein bestehendes oder neues Projekt; mit Vorschau. Gleichnamige Kategorien und Werte werden weiterverwendet; eine wiederholte Übernahme legt nichts doppelt an.
- **Herkunft (Rückverfolgbarkeit):** Symbol an übernommenen Kategorien, Werten und Constraints mit Anforderung, Textstelle und Link zum Analyselauf; neue Ansicht **Herkunft** im Projekt.
- Die Laufseite zeigt, in welche Projekte ein Lauf schon übernommen wurde.
- Entscheidungstabelle: Ursachen-Zellen mit einem Wert der Kategorie (Extended Entry) werden jetzt mit diesem Wert angezeigt statt als „Y“.
- API: `/api/ai/analyses/{id}/runs/{id}/transfer`, `/api/projects/{id}/ai-traces` (nur in der Oberfläche).

### 📖 Handbuch: eigenes Kapitel zur KI-Anforderungs-Analyse
- Neues **Kapitel 11 „KI-Anforderungs-Analyse“** (DE/EN): Überblick und Ablauf, KI-Anbindung, Agenten-Kette und Prompts, Anforderungen sammeln, Kategorien und Werte, Regeln und Entscheidungstabelle, Übernahme ins Projekt, Herkunft, Datenschutz und Grenzen, Tipps für gute Ergebnisse.
- Glossar und FAQ um die KI-Begriffe ergänzt; 10.5 verweist auf das neue Kapitel.
- Die bisherigen Kapitel 11 bis 15 heißen jetzt 12 bis 16.

### 🔧 Anforderungs-Analyse: Verbesserungen aus dem Praxistest
- **Belegstellen robuster:** Zitate werden auch gefunden, wenn die KI Markdown-Zeichen weglässt, einen Verweis wie „AK2:“ voranstellt oder mit „…“ kürzt; sonst wird der Wert selbst markiert. Hinweis jetzt „Textstelle nicht wörtlich gefunden“.
- **Fortschrittsbalken** je Schritt mit Laufzeit und Tokens; Laufzeit je Schritt im Agenten-Dialog.
- **Abgeschnittene Antworten** (Token-Grenze) werden erkannt und mit eigenem Hinweis gemeldet statt als „kein gültiges JSON“; der Zusammenführer darf standardmäßig 8192 Tokens antworten.
- **Schneller:** Die Standard-Prompts verlangen knappe Antworten und kompaktes JSON.
- **Äquivalenzklassen und Grenzwerte getrennt:** Die KI liefert je Kategorie fachliche Äquivalenzklassen und, nur wenn die Anforderung Bereiche nennt, Grenzwerte (innerhalb/außerhalb). Beide stehen getrennt, haben je eine eigene Baum-Vorschau und werden **in getrennte Projekte** übernommen; Regeln und Entscheidungstabelle bauen nur auf den Äquivalenzklassen auf. Beim Bearbeiten lässt sich die Art eines Werts umstellen.

### 🧭 Anforderungs-Analyse: Laufseite in Schritten
- **Schrittleiste oben** (Prüfen, Baum, Regeln, Übernehmen, KI-Dialog) statt einer langen Seite; erledigte Schritte bekommen einen Haken, lange Spalten scrollen in sich.
- **Sammel-Prüfung:** „Alle annehmen“, „Alle ablehnen“ und „Zurücksetzen“ für Kategorien und Werte sowie getrennt für Constraints und Entscheidungstabelle. Eine angenommene Kategorie nimmt ihre offenen Werte mit an. Kategorien lassen sich zuklappen.
- **Baum zum Anklicken:** Knoten schalten per Klick an oder aus; ausgeschaltete erscheinen grau.
- **Lesbarer KI-Dialog:** Markdown-Antworten der Agenten werden formatiert (Überschriften, Tabellen, Fettdruck), JSON eingerückt; Rohtext auf Wunsch.
- **Von den Regeln zur Übernahme:** Ein fertiger Regel-Lauf führt mit „Weiter zur Übernahme“ direkt zum Übernehmen-Schritt, mit dem Regel-Lauf bereits ausgewählt.

### 🧩 Anforderungs-Analyse: mehrere Anforderungen in einem Lauf
- **KI-Analyse der Auswahl:** Angekreuzte Anforderungen (z. B. Story, Akzeptanzkriterien, Tariftabelle) gehen gemeinsam mit ihren Überschriften in einen Lauf. So erkennt die KI auch Bereiche und Grenzwerte, die nur in einem Teil stehen.

### 🗂️ Projektgruppen
- **Neue Ebene über Projekten:** Projekte lassen sich in der Projektliste über „In Gruppe verschieben“ einer Gruppe zuordnen (z. B. alle Projekte einer User Story). Gruppen sind aufklappbar, umbenennbar und auflösbar; Projekte und ihre Freigaben bleiben unverändert. Archivdatei und Datensicherung merken sich die Gruppe (Handbuch 2.7).

### 📏 Anforderungs-Analyse: Grenzwerte je Wertebereich und Projektgruppe
- **Ein Grenzwert-Projekt je Kategorie:** Gewicht, Größe, Lieferdauer usw. werden getrennt übernommen, jede Kategorie mit eigenem Ziel.
- **Projektgruppe bei der Übernahme:** Alle Projekte eines Laufs kommen auf Wunsch in eine Projektgruppe (vorbelegt mit dem Titel der Anforderung).

### 🧮 Anforderungs-Analyse: Entscheidungstabelle als eigenes Projekt
- **Bedingungen mit eigenen Namen:** Ursachen sind Ja/Nein-Bedingungen, Wirkungen Ergebnisse – unabhängig von den Kategorien und Werten.
- **Constraints E, O, I, R, M:** Der Regel-Lauf schlägt sie mit Textstelle vor; sie werden wie Regelzeilen geprüft.
- **Eigenes Ziel bei der Übernahme:** Constraints gehen mit den Äquivalenzklassen ins Projekt, die Entscheidungstabelle mit Regelzeilen und Constraints in ein eigenes Projekt (auf Wunsch in der Projektgruppe).

## [1.15.1] – 2026-12-06 – Einheitliches Zeitlimit, Abdeckung im Projekt

### ⏱️ Zeitlimit
- **Einheitliches Zeitlimit** (`GREAT_GENERATION_TIMEOUT_S`, Standard 60 s) jetzt auch fuer Abdeckung, Heatmap, Abdeckungskurve und Lueckenliste. Bei Ueberschreitung antwortet die API mit 422 und dem Code `coverage_timeout` (Meldung auf Deutsch und Englisch).
- **Luecken schliessen** folgt dem eingestellten Zeitlimit; die bisher fest eingebaute Grenze von 60 s entfaellt. Bei Ueberschreitung kommt wie bei der Generierung 422 `generation_timeout` statt 408.
- **Widerspruchspruefung nach dem Speichern eines Constraints:** Bei Ueberschreitung erscheint der Hinweis "Widerspruchspruefung unvollstaendig"; das Speichern selbst ist nicht betroffen. Die Testfallpruefung meldet in diesem Fall vorsichtig "vervollstaendigbar".
- Die Machbarkeitspruefung beachtet das Zeitlimit auch bei vielen kleinen Pruefungen (z. B. je Tupel der Abdeckung).

### 🐛 Fehlerbehebung
- **Luecken schliessen und Generierung mit Seeds** brachen in Projekten mit Ergebnis-Kategorie (z. B. "Portopreis" im Beispiel Portoberechnung) mit "Interner Serverfehler" ab. Behoben.

### 📊 Abdeckung im Projekt
- Der Reiter **"Generierte Testfaelle"** im Projekt bietet jetzt wie die Seite "Generierungen" die Knoepfe **"Abdeckung"** (Kacheln, Heatmap, Abdeckungskurve) und **"Luecken schliessen"** und zeigt die gespeicherte 2-wise-Abdeckung je Generierung. Handbuch 6.11 nennt beide Wege.

## [1.15.0] – 2026-12-02 – Projekte archivieren, Archivdatei und Import

### 🗄️ Projekte archivieren
- **Archivieren statt loeschen:** Die Rueckfrage beim Loeschen bietet "Archivieren statt loeschen" an. Das Projekt bleibt erhalten, ist aus der Projektliste ausgeblendet und schreibgeschuetzt; mehrere markierte Projekte ueber "Archivieren" in der Auswahlleiste.
- **Als Archivdatei speichern und loeschen:** vollstaendige Datei `<Projekt>.great-archiv.zip` mit Modell, Generierungen und Testfaellen, Seed-Saetzen, Entscheidungstabelle, Projektinformationen und Anhaengen; geloescht wird erst nach erfolgreichem Download.
- **Bereich "Archiv"** unter der Projektliste: wiederherstellen, Archivdatei herunterladen, endgueltig loeschen.
- **Archivdatei importieren** auf der Projektseite: legt das Projekt vollstaendig als aktives Projekt an, bei gleichem Namen als "Name (wiederhergestellt)".
- Rechte wie beim Loeschen. API: `POST /api/projects/{id}/archive`, `.../unarchive`, `GET .../archive-file`, `POST /api/projects/import-archive`, `GET /api/projects?archived=true`. Aendernde Anfragen an archivierte Projekte werden mit 409 abgewiesen.

### 📚 Handbuch
- **Heatmaps auffindbar beschrieben (6.11):** Weg ueber "Generierungen" → "Abdeckung" → Klick auf eine Kachel, Bedeutung der Farben und Symbole, Wechsel des Kategorienpaars; mit Bildschirmfotos. Englischer Hinweis in der Heatmap nennt jetzt wie der Knopf "Fill gaps".

### 💾 Datensicherung
- Die Komplettsicherung enthaelt jetzt auch Seed-Saetze (samt Verknuepfung zur Generierung), den Archivstatus und die Herkunft der Testfaelle; Testfallwerte geloeschter Kategorien behalten ihren Kategorienamen.

## [1.14.0] – 2026-12-02 – Negativtests mit einem Fehlerwert je Testfall, Abdeckungskurve

### 🧪 Negativtests und Abdeckungskurve
- **Hoechstens ein Fehlerwert je Testfall** (Option bei der Generierung, standardmaessig an): Die Strategie arbeitet mit den gueltigen Werten, jeder Fehlerwert erhaelt einen eigenen Testfall mit sonst gueltigen Werten (Default-Wert bevorzugt, Regeln eingehalten). So verdecken sich Fehler nicht gegenseitig.
- **Each Choice:** zuletzt Sammel-Negativtestfaelle mit allen Fehlerwerten zugleich (bei mehreren Fehlerwerten je Kategorie entsprechend mehrere).
- Paar-Abdeckung und "Luecken schliessen" zaehlen bei solchen Generierungen nur gueltige Werte; die 1-wise-Abdeckung umfasst alle Werte. Die Einstellung wird an der Generierung gespeichert (auch in der Datensicherung).
- **Abdeckungskurve** in der Generierungsuebersicht: Paarabdeckung nach den ersten N Testfaellen mit Markierung bei 80 % und Tabellenansicht (API `GET /api/generations/{id}/coverage/curve`).
- **API-Hinweis:** `POST /api/projects/{id}/generate` hat das neue Feld `single_error` (Standard `true`). Fuer das fruehere Verhalten `"single_error": false` senden.

### 📚 Handbuch
- **Constraints ausfuehrlicher:** Bedienung des Reiters "Constraints", Vergleich Regel / logischer Constraint / Constraint der Entscheidungstabelle, Glossar-Eintraege, API-Endpunkte der logischen Constraints. Regeltyp in der API-Tabelle korrigiert (`exclude` statt `forbidden`).

## [1.13.0] – 2026-11-30 – Einsteiger-Tour mit Lernpunkten, Porto-Beispiel mit Projektinformationen

### 🎓 Einsteiger-Tour mit Lernpunkten
- **Willkommen beim ersten Anmelden** (und nach "Datenbank zuruecksetzen"): kurzer Rundgang durch die Seitenleiste; "Spaeter" oder "Nicht mehr anzeigen".
- **Lernpfad** in der Seitenleiste mit Punktestand: 14 Aufgaben in 4 Kapiteln, zusammen 20 Lernpunkte (Leser: 5). Punkte gibt es nur fuer tatsaechlich ausgefuehrte Aktionen; "Zeig mir wo" hebt die passende Stelle hervor.
- **Fortschritt je Benutzer** gespeichert (API `GET/PUT /auth/me/tour`, `POST /auth/me/tour/complete`, `POST /auth/me/tour/reset`); in den Einstellungen Lernpfad oeffnen oder Tour neu starten.
- Hervorhebung mit driver.js (MIT-Lizenz), im Stil des aktiven Themes, mit Tastaturbedienung und reduzierter Animation bei entsprechender Systemeinstellung.

### 📚 Beispiele und Handbuch
- **Porto-Beispiel mit Projektinformationen:** Beschreibung, Testobjekt, Testziele, Testumfang, Anforderungen (mit Links auf die Deutsche Post und das Handbuch statt Jira), Testumgebung, Beteiligte, Kriterien und Projektrisiken. Bestehende Installationen erhalten die Angaben beim naechsten Start, sofern das Beispiel noch keine eigenen hat.
- **Handbuch an das tatsaechliche Verhalten angepasst:** System-Datenklassen (9.1), Collapsing ueber "Regeln zusammenfassen" statt automatisch (4.4, 4.7), Don't Care ueber die Auswahl "—" (4.8), Reihenfolge der Exporte (6.12), neuer Abschnitt 8.6 zu den weiteren Exportformaten (Gherkin, pytest, Robot, JSON data-driven, Xray, TestRail, Azure DevOps, Markdown), Pfeiltasten (Tastenkuerzel).
- **Neue und aktualisierte Bildschirmfotos:** Projektliste, Projektinformationen, Freigaben, Regel-Verbindungen im Reiter "Regeln".

## [1.12.3] – 2026-11-30 – Mehr Platz in der Projektansicht, aktuelle Entwicklungswerkzeuge

### 🎨 Oberflaeche
- **Mehr Platz in der Projektansicht:** Die Regel-Verbindungen stehen jetzt im Reiter "Regeln" unter der Regel-Liste statt in einer eigenen Spalte; die Ansicht ist zweispaltig. Nach dem Anlegen oder Loeschen einer Regel aktualisieren sich die Verbindungen von selbst.

### 🔧 Entwicklung
- **Frontend-Entwicklungswerkzeuge aktualisiert:** Vite 8, Vitest 5, @vitejs/plugin-react 6 (betrifft nur Entwicklung, Tests und Build, nicht die ausgelieferte Oberflaeche). Node.js ab 22.12 fuer die Frontend-Entwicklung noetig.

### 🐛 Bugfixes
- **Pruefung auf feste Texte in der Oberflaeche:** `// i18n-ignore` nimmt jetzt wie dokumentiert die naechste Zeile aus (bisher nur die Kommentarzeile selbst); mit Test abgesichert.

## [1.12.2] – 2026-11-30 – Projektfreigaben, Sicherheit, Rückfragen vor riskanten Aktionen

### 🔒 Sicherheit
- **Projektfreigaben werden durchgesetzt:** Nicht-Admins sehen und bearbeiten nur freigegebene Projekte; wer ein Projekt anlegt oder importiert, erhaelt die Freigabe automatisch. Neuer Dialog "Freigaben" im Projektkopf (Personen auswaehlen, Rolle "Bearbeiten"/"Lesen", entfernen). Beispielprojekte sind fuer alle Benutzer freigegeben. Beim ersten Start werden vorhandene Projekte einmalig allen bisherigen Benutzern freigegeben.
- **Sicherer Start:** standardmaessig nur am eigenen Rechner erreichbar (`GREAT_HOST=127.0.0.1`; Netzwerkbetrieb ausdruecklich ueber `GREAT_HOST=0.0.0.0`, auch per `.env`). Das bekannte Erst-Passwort gilt nur am eigenen Rechner.
- **Datensicherung, Wiederherstellung und Zuruecksetzen nur fuer Admins.**
- **Schutz gegen Anfragen von fremden Seiten (CSRF)** ueber eine Herkunftspruefung und **Security-Header** (Content-Security-Policy, Schutz vor Einbetten in fremde Seiten u. a.).
- **Anmeldung:** Begrenzung von Fehlversuchen je Rechner ueber alle Benutzernamen, gleiche Antwortzeit fuer unbekannte Benutzernamen, Abmelden sperrt die Sitzung sofort.
- **Weitere Haertung:** Formelschutz auch im CSV der fehlenden Kombinationen, robuste Download-Dateinamen, Grenzen fuer entpackte Sicherungen, Modell-Import und Constraint-Ausdruecke, Entwicklungsmodus (`reload`) beim direkten Start abgeschaltet.
- **Abhaengigkeiten aktualisiert:** starlette 1.10, anyio 4.16, certifi 2026.11, axios 1.21, react-router 6.30.6; neue Datei `requirements.lock` mit den getesteten Versionen.
- **Feste Testsuite fuer Rechte, CSRF und Header:** jede neue Route muss dort eingeordnet werden.

### 🐛 Bugfixes
- **Projektnamen mit Umlauten oder Sonderzeichen:** Modell-Export (Fehler 500 bei z. B. "–" oder "✓") und doppelte Namen mit Umlaut (Fehler 500 statt Hinweis) korrigiert.
- **Projekt umbenennen auf einen vorhandenen Namen** meldet jetzt "existiert bereits" statt Fehler 500; auch bei anderer Gross-/Kleinschreibung.
- **Benutzerverwaltung:** Der Loeschen-Knopf beim eigenen Konto ist wieder ausgeblendet (die ID des angemeldeten Nutzers wurde im Frontend unter falschem Namen gelesen).

### 🛡️ Bedienung sicherer
- **Rueckfrage vor jedem Projektloeschen:** Auch Projekte ohne Generierungen werden erst nach "Wirklich loeschen?" geloescht; Fokus auf "Abbrechen", Esc bricht ab.
- **Strg+Z/Strg+Y beim Tippen** wirken nur auf den Text im Feld; bisher machten sie die letzte Modellaenderung auf dem Server rueckgaengig.
- **"Regeln generieren" in der Entscheidungstabelle** fragt nach, wenn schon Wirkungen eingetragen sind: uebernehmen, verwerfen oder abbrechen (bisher gingen sie ohne Rueckfrage verloren).
- **Gruppenumbenennung** fragt nach, bevor eigene Testfallnamen ersetzt werden.

### 🐛 Bugfixes
- **Beispielprojekte in der Windows-EXE:** `GREAT.spec` liefert den Ordner `examples/` mit, und der Pfad stimmt in der gepackten EXE. Bisher fehlten dort die Beispiele beim ersten Start und nach "Datenbank zuruecksetzen".
- **"Luecken schliessen" mit Strategie und Staerke der Generierung:** bisher immer Pairwise (t=2), eine 3-wise-Generierung wurde nur auf Paare ergaenzt. Die Staerke t wird dafuer an der Generierung gespeichert (auch in der Datensicherung). API: `strategy` und `t_strength` von `POST /api/generations/{id}/gap-fill` sind optional.

## [1.12.1] – 2026-11-30 – Signierte Update-Pakete

### ⬆️ Updater
- **Oeffentlicher Signaturschluessel eingetragen:** Ab dieser Version kann der eingebaute Updater signierte Release-Pakete pruefen und installieren. Das Release enthaelt das Paket `great-1.12.1.zip` mit Signatur.

## [1.12.0] – 2026-11-30 – Projektinformationen, Risikogewicht, Testfallnamen, Entscheidungstabelle, Updater

### 🔒 Sicherheit
- **Scopes von API-Tokens gelten fuer alle Endpunkte (A-03):** Bisher nur bei `generate` geprueft. Zuordnung fuer `/api/*`: Modell-Datei lesen/schreiben `models:read`/`models:write`, Testfall-Exporte `export`, Generierung und Lueckenschluss `generate`, sonst lesend `projects:read` und aendernd `projects:write`. Fehlender Scope: 403 mit `X-Error-Code: insufficient_scope`.
- **Rate-Limit nicht mehr ueber den Token-Praefix missbrauchbar (A-07):** Gezaehlt wird je Token erst nach erfolgreicher Pruefung. Fehlgeschlagene Token-Pruefungen sind je Client-IP begrenzt (20/Minute) und werden vor der aufwendigen Hash-Pruefung abgewiesen.
- **Constraints nur mit Kategorien und Werten des eigenen Projekts (K-05):** Fremde oder unbekannte IDs liefern 422 `constraint_reference_invalid`; `/constraints/validate` meldet sie als Fehler.

### 📋 Projektinformationen
- **Neue Ansicht "Projektinformationen"** (Umschalter unter dem Projekttitel), angelehnt an ISTQB-Testplan und ISO/IEC/IEEE 29119-3: Beschreibung (Markdown mit Vorschau), Testobjekt und Version, Testziele, Testumfang, Annahmen; Anforderungen mit ID, Titel und Link (z. B. Jira); Testumgebung; Beteiligte; Eingangs- und Endekriterien; Projektrisiken mit Stufe und Massnahme.
- **Dateianhaenge** je Projekt (hoechstens 10 MB je Datei, `GREAT_MAX_ATTACHMENT_MB`; bis zu 50 je Projekt), Download immer als Datei.
- **Weitergabe:** Angaben in Modelldatei (`projectInfo`) und Datensicherung; Anhaenge nur in der Datensicherung (eigene ZIP-Eintraege, bei verschluesselter Sicherung verschluesselt), die Modelldatei listet sie nur auf. Auch die Sicherung vor einem Update enthaelt die Anhaenge.
- **API:** `GET/PUT /api/projects/{id}/info`, `POST /api/projects/{id}/attachments`, `GET/DELETE /api/projects/{id}/attachments/{aid}`.

### ⚖️ Risikogewicht fuer Kategorien
- **Kategoriegewicht 1-10** zusaetzlich zum Wertgewicht (Kategoriebaum, Modelldatei, Datensicherung, API `PATCH /api/categories/{id}/properties`). Anteil eines Werts am Gesamtrisiko = Kategorieanteil x Wertanteil.
- **Risikobasierte Generierung als Fokus-Testfaelle:** Jeder Testfall prueft gezielt einen Wert; die Zahl der Fokus-Testfaelle je Wert folgt seinem Anteil, jeder Wert mindestens einmal; Umfeld zuerst auf Default, weitere Fokus-Testfaelle in anderem Umfeld. Fehlerwerte werden wie bei den anderen Strategien einbezogen.
- **Anzahl Testfaelle waehlbar** mit Vorschlag und Anzeige der Verteilung (API `GET /api/projects/{id}/risk-distribution`, Generierung mit `testcase_count`).

### ✏️ Testfaelle benennen
- **Umbenennen per Doppelklick** in der Testfalltabelle (neue Spalte "Name", auch per F2) und in der Testfallmatrix des Klassifikationsbaums; Namen sind je Generierung eindeutig.
- **Gruppenumbenennung:** "Testfaelle benennen ..." vergibt fortlaufende Namen (z. B. Portotestfall 1, 2, ...) mit Vorschau und waehlbarer Startnummer.
- **Namen in allen Exporten:** CSV und Excel erhalten vorne die Spalte "Testfall" (bisher nur eine interne ID); die Exporte behalten die Reihenfolge der Erzeugung statt nach Namen zu sortieren. Beim Lueckenschluss behalten uebernommene Testfaelle ihre Namen.
- API: `PATCH /api/testcases/{id}/name`, `POST /api/generations/{id}/testcases/rename`.

### 🐛 Bugfixes
- **Vollstaendige Generierung mit Abhaengigkeitsregeln:** Abhaengigkeiten ("Wenn A = x, muss B = y sein") wurden erst nach der Gueltigkeitspruefung gesetzt. Dadurch entstanden Testfaelle, die danach andere Regeln oder Constraints verletzten und verworfen wurden; bei Pairwise, T-Wise und MC/DC fehlten so erreichbare Wertepaare bzw. Werte. Abhaengigkeiten gelten jetzt waehrend der Generierung als Bedingung, verkettete Abhaengigkeiten werden vollstaendig angewendet. Eine neue automatische Pruefung generiert fuer zufaellige Projekte mit allen Methoden und prueft Gueltigkeit und Abdeckung unabhaengig nach.
- **Lineare Expansion ohne Testfaelle:** War der Basisfall ungueltig und erst eine Belegung mit mehreren Abweichungen gueltig, entstand kein einziger Testfall. Jetzt wird der naechstgelegene gueltige Basisfall gesucht.
- **"Regeln anwenden" auch bei reinen Constraints voreingestellt:** Projekte, die nur Constraints und keine Regeln haben, generierten bisher standardmaessig ohne Constraints.
- **Entscheidungstabelle: Modelldatei-Export mit Constraints E, O, I schlug fehl;** Modelldatei und Datensicherung speicherten die Ziele der Constraints als interne IDs, die nach Import oder Wiederherstellung ins Leere zeigten. Jetzt ueber Kategorienamen; aeltere Dateien werden weiter gelesen.
- **Entscheidungstabelle: Constraint M (Maskierung) wirkte nicht;** jetzt wird Wirkung B geleert, sobald Wirkung A gesetzt ist. Nach Aenderungen im Constraint-Dialog wird die Tabelle neu erzeugt, eingetragene Wirkungen bleiben erhalten.
- **Default-Wert wieder setzbar:** Beim Rechtsklick auf einen Wert erschien das Menue der Kategorie, "Als Default markieren" war nicht erreichbar. Neu: Taste **D** schaltet den Default des gewaehlten Werts um (wichtig fuer die Lineare Expansion).
- **Lineare Expansion nutzt den Default-Wert:** Der Generator wertete die Default-Markierung nicht aus; Basisfall war immer der erste Wert jeder Kategorie. Jetzt ist der markierte Default der Basisfall (ohne Default weiterhin der erste Wert), auch bei Generierung ueber einen leeren Seed-Satz.
- **Werte per Drag & Drop sortierbar:** Beim Ziehen eines Werts wurde bisher die ganze Kategorie gezogen. Werte lassen sich jetzt innerhalb ihrer Kategorie verschieben, mit Rueckgaengig.
- **Kuerzel nicht mehr beim Tippen:** Entf und D loesen in Eingabefeldern keine Aktionen im Kategoriebaum mehr aus.
- **Projekte loeschen:** Der Loeschen-Knopf rief eine nicht vorhandene Server-Route auf; das Projekt blieb bestehen.
- **Angemeldet bleiben nach eigenem Passwortwechsel (B-06):** Die aendernde Sitzung erhaelt neue Tokens; alle anderen Sitzungen des Nutzers enden weiterhin.
- **Kein Abmelden mehr beim Neuladen nach 15 Minuten (B-43):** Auch Aufrufe unter `/auth` (z. B. `/auth/me` beim Seitenstart) erneuern ein abgelaufenes Access-Token per Refresh. Scheitert der Refresh, wird die Anfrage nicht endlos wiederholt.
- **Verstaendliche Fehlermeldungen beim Passwortwechsel (N-01):** Statt "Request failed with status code 400" erscheinen uebersetzte Meldungen, auch fuer zu verbreitete Passwoerter und zu wenig verschiedene Zeichen. Die Login-Seite zeigt ebenfalls die Meldung des Servers.
- **Gherkin-Export gueltig (A-05):** Deutsches Schluesselwort `Funktionalität`; Schritte verwenden Platzhalter (`<Spalte>`) statt der Werte des ersten Testfalls; Tabellenzellen werden nach Gherkin-Regeln maskiert und nicht mehr in Anfuehrungszeichen gesetzt; kein Fehler 500 bei Generierungen ohne Testfaelle.
- **Robot-Export lauffaehig (A-06):** `Test Template` in `*** Settings ***`, eingerueckte `[Arguments]`; Werte werden exakt uebergeben (Variablen, `#`, `=`, mehrfache Leerzeichen, leere Werte als `${EMPTY}`). Die immer fehlschlagende Pruefung gegen "Expected Result" entfaellt.
- **Exporte folgen der Generierung (A-10):** Spalten sind die Kategorien der jeweiligen Generierung; geloeschte Kategorien bleiben erhalten, spaeter angelegte erscheinen nicht.
- **Testmanagement-CSV importierbar (A-11):** Erste Zeile ist der Spaltenkopf (keine Kommentarzeile); Titel/Summary beginnen mit der TC-ID. Azure DevOps: Spalte `ID` leer (neue Testfaelle statt Ueberschreiben vorhandener Work Items), Komma als Trennzeichen, State `Design`.
- **Namen und Reihenfolge (A-12):** Eindeutige Bezeichner bei kollidierenden Kategorienamen (z. B. `a b`/`a-b`), Umlaute bleiben in Gherkin und Robot erhalten, Testfaelle in natuerlicher Reihenfolge (TC_1, TC_2, …, TC_10).
- **Grenzwertanalyse ohne Serverfehler (C-04):** Monatsenden ueber Dezember, Kalendergrenzen 0001/9999, gemischte Zeitzonen, `extras` als Liste, `NaN`, sehr grosse Zahlen und Datumsangaben an `/bva/ranges` liefern Werte bzw. 400 mit Meldung statt 500.
- **Mehrere Bereiche gemeinsam (C-05):** Datum, Uhrzeit, Datum+Uhrzeit und Stringlaenge werden wie Zahlen ueber alle Bereiche berechnet: gueltig/ungueltig je Bereich, keine doppelten Werte mit widerspruechlicher Einstufung, Ueberschneidung und Min > Max werden gemeldet (auch im Dialog). Uhrzeiten mit Min > Max gelten als Bereich ueber Mitternacht.
- **Zusatzwerte nur im Bereich (C-07):** 29.02. im Nicht-Schaltjahr und ungueltiges Datum (31. eines 30-Tage-Monats) entstehen nur, wenn der Monat im Bereich liegt; die Jahreszahl bleibt unveraendert.
- **Datum, Uhrzeit, Zeitzone (C-08 bis C-10):** Monatsenden inkl. Startmonat; im Format TT.MM.JJJJ chronologisch sortiert; nur gueltige Uhrzeiten (00:00 minus 1 Minute = 23:59, kein `-00:01`), `24:00:00` beim Format mit Sekunden, Sekundenschritte immer mit Sekunden. Neue Option Zeitzone (ISO-8601-Offset) fuer Datum+Uhrzeit.
- **Stringlaenge (C-11, C-12):** Keine negative Laenge bei Min 0; Werte durchlaufen den Zeichenvorrat (z. B. Umlaute bei „inkl. Umlaute“), Unicode enthaelt Emoji und Zeichen ausserhalb der BMP; fuehrende und abschliessende Leerzeichen gehen nicht mehr verloren.
- **Nicht angewendete Constraints werden gemeldet (R-05):** Ungueltige oder nicht auswertbare Constraints erscheinen als Hinweis in der Generierung (API `warnings` und Oberflaeche), statt nur im Log.
- **Abdeckung korrekt und schnell (K-04, K-06, K-08):** "Moeglich" heisst jetzt: es gibt einen vollstaendigen gueltigen Testfall mit diesem Tupel (auch ueber verkettete Constraints und Abhaengigkeitsregeln unmoegliche Tupel zaehlen nicht mit). 3-wise-Groessenpruefung ueber die echte Tripelanzahl; `/coverage/missing?t=3` liefert bei Ueberschreitung 422 statt 500. Ergebnis wird in der Generierung gespeichert und bei jeder Aenderung an Kategorien, Werten, Regeln oder Constraints neu berechnet (auch nach Neustart verfuegbar). Laden und Zaehlen ohne N+1-Abfragen.
- **Warnungen zu unerreichbaren Werten (K-06, K-07, REQ-6001 AK-8):** Beim Speichern eines Constraints wird jeder Wert genannt, der in keinem gueltigen Testfall mehr vorkommen kann. Die Generierung meldet "in keinem Testfall erreichbar" nur noch fuer tatsaechlich unerreichbare Werte.
- **Risikobasierte Strategie regelbewusst (K-07):** `risk_based` erzeugt nur regelkonforme Testfaelle und deckt jeden erreichbaren Wert ab, statt regelwidrige Faelle nachtraeglich zu verwerfen.
- **Seeds und Lueckenschluss ergaenzen gezielt (K-10 bis K-12):** Nur noch fehlende, erreichbare Tupel der gewaehlten Staerke werden ergaenzt (keine volle Neugenerierung); `t_wise` nutzt `t_strength`; unbekannte Strategien liefern 422. Der Bericht nennt die durch Regeln unmoeglichen Tupel. `limit` kuerzt keine Seeds (Hinweis statt stiller Kuerzung); Seeds mit unbekannten Werten werden nicht uebernommen.
- **Oberflaeche eingebunden (K-09):** Generierungsuebersicht mit Spalte "2-wise %", Abdeckungsmatrix mit Heatmap und Aktion "Luecken schliessen"; Projektansicht mit Reiter "Seeds" (Seed-Saetze anlegen, bearbeiten, CSV-Import) und Auswahl eines Seed-Satzes bei der Generierung.
- **Klassifikationsbaum ueberarbeitet (C-15 bis C-23):**
  - Alle Klassen werden angezeigt, ohne vorheriges Aufklappen in der Kategorien-Ansicht (C-15).
  - Klassen stehen nebeneinander unter ihrer Klassifikation; die Testfallmatrix hat eine Spalte je Klasse mit Punkt (●), exakt darunter (C-16).
  - Bearbeiten im Baum: hinzufuegen, umbenennen (Doppelklick/F2), loeschen (Entf, mit Rueckfrage), Reihenfolge per Ziehen oder Alt+Pfeil (C-17).
  - Undo/Redo (Strg+Z/Strg+Y) wirkt auf dem Server, auch in der Kategorien-Ansicht (Umbenennen und Sortieren sind jetzt ebenfalls rueckgaengig zu machen) (C-18).
  - Manuelle Testfaelle in der Matrix per Klick, Regelverstoesse sofort markiert, Speichern als Seed-Satz (C-19). Neuer Endpunkt `POST /api/projects/{id}/testcases/check`.
  - Export als SVG (gueltiges, eigenstaendiges Bild) und PNG, wahlweise mit oder ohne Matrix (C-20).
  - Kontrast >= 4,5:1 in allen Themes, Ergebnis/Fehlerwert/Standard mit Symbol und Beschriftung, Legende (C-21, C-22).
  - Strg+Mausrad zoomt nur den Baum; "Einpassen" passt an die verfuegbare Flaeche an (C-23).
  - Reihenfolge der Werte ist aenderbar (`PATCH /api/categories/{id}/values/reorder`) und gilt fuer Anzeige und Generierung.
- **Englische Oberflaeche vollstaendig (A-14):** Testfall-Generierung, Entscheidungstabelle, Grenzwertanalyse, Regelvisualisierung, Constraint-Dialog, Abdeckungsansicht, Fehlerseite, Info-Seite und Pruefmeldungen sind uebersetzt; keine rohen HTML-Entities mehr (`&ndash;`, `&amp;`, `&middot;`); die Versionsangabe auf der Startseite kommt aus `package.json` (bisher fest "v1.8.0"). Der Schutztest gegen fest codierte Texte gilt jetzt ohne Ausnahmeliste, ein weiterer Test prueft gleiche Schluessel in DE und EN.
- **Sprache (A-15):** Die gespeicherte Sprache des Nutzers gilt nach dem Login und beim Neuladen; Browsersprache `en-*` ergibt Englisch; aktive Sprache im Umschalter gut lesbar.
- **Serverfehler mit Code und in der gewaehlten Sprache (A-16):** Feste Fehlermeldungen erhalten einen sprachneutralen `code` und werden nach `Accept-Language` deutsch oder englisch geliefert (ohne Header: deutsch).
- **Keine doppelte Spalte nach Umbenennen einer Kategorie (B-18):** Testfallansicht sowie CSV-/XLSX-Export ordnen umbenannte Kategorien ueber ihre ID zu; nur geloeschte Kategorien behalten ihren gespeicherten Namen als eigene Spalte.
- **Generierungsuebersicht meldet Fehler (B-47)** beim Laden, Loeschen und Umbenennen statt sie zu verschlucken.
- **Lesbare Knoepfe in der Projektliste (B-34):** "Oeffnen" und "Loeschen" mit ausreichendem Kontrast.
- **Geloeschte Werte wirken nicht mehr still in Constraints weiter (K-02, REQ-6001 AK-10):** Loeschen einer referenzierten Kategorie bzw. eines referenzierten Werts liefert zuerst 409 `constraint_reference` mit den betroffenen Constraints; die Oberflaeche fragt nach. Nach Bestaetigung (`force=true`) werden die Constraints als ungueltig markiert, in der Liste angezeigt und bei der Generierung nicht angewendet, bis sie bearbeitet werden.
- **OpenAPI per API-Token (A-08):** `/openapi.json`, `/docs` und `/redoc` sind auch mit einem gueltigen API-Token (`Authorization: Bearer ...`) abrufbar; alle `/api`-Operationen deklarieren `security` (Bearer oder Sitzungs-Cookie), "Authorize" in Swagger UI wirkt.
- **Komfort-Endpunkt `generate?export=...&persist=...` (A-09):** Mit `export` (csv, json, xlsx oder ein Format aus REQ-6011) kommt das Ergebnis direkt im Exportformat; mit `persist=false` wird nichts gespeichert. Unbekanntes Format: 422 `invalid_export_format`; `persist=false` ohne `export`: 422 `persist_requires_export`; per Token ist zusaetzlich der Scope `export` noetig.
- **Modell-Import prueft Referenzen und Schluessel (A-13):** Constraints mit unbekannten Kategorien/Werten (oder Zahlen-IDs) werden als ungueltig importiert und in `warnings` gemeldet; Kategorienamen, die sich nur in Gross-/Kleinschreibung unterscheiden, und unbekannte Schluessel (z. B. `categoriez`) werden abgelehnt; `PUT .../model` auf den Namen eines anderen Projekts liefert 409 `project_name_exists`. Seed-Saetze sind jetzt Teil der Modelldatei (`seedSets`).

### ⬆️ Updater
- **Einstellungen → Updates** (nur Admins): Aus, nur pruefen und melden (Standard) oder automatisch installieren; Pruefung beim Start, Vorabversionen waehlbar; Hinweis an "Einstellungen" in der Seitenleiste.
- **Sichere Installation:** Nur signierte Release-Pakete (Ed25519, oeffentlicher Schluessel in `src/app/updater/release_public_key.txt`); vor der Installation Abfrage einer Sicherung (Datensicherung und Kopie der SQLite-Datei in `backups/`, im Automatikmodus immer).
- **Einspielen beim Start** durch `tools/apply_update.py` (aus `Start.bat`/`start.sh`); "Jetzt neu starten" startet ueber die Startskripte neu. Nutzerdaten (`*.db`, `jwt_secrets.json`, `.env`, `backups/`, `updates/`) werden nie ueberschrieben; alte Programmdateien in `updates/previous/`, bei Fehlern automatisches Zurueckrollen. Git-Klone erhalten nur einen Hinweis (`git pull`).
- **Release-Skript** `tools/make_release.py` (Schluessel erzeugen, signiertes Paket mit Dateiliste bauen).

### 🧾 Entscheidungstabelle nutzbar
- **Ursache-Wirkungs-Graph ueberarbeitet:** Pfeile zeigen, welche Ursachen eine Wirkung bestimmen (abgeleitet aus den eingetragenen Wirkungen); Constraints erscheinen als Kreise E, O, I, R, M mit Erklaerung im Tooltip und in der Legende. Der Graph aktualisiert sich bei jeder Aenderung, passt sich der verfuegbaren Breite an, nutzt die Theme-Farben und ist uebersetzt. Bisher zeigte er ohne Constraints nur die Namen der Ursachen und Wirkungen.
- **Erklaerung der Constraint-Typen im Dialog:** Unten im Dialog erklaert ein Kasten den gewaehlten Typ mit Beispiel; ueber ein Haekchen ein- und ausblendbar.
- **Wird gespeichert:** Regeln, Ursachen und eingetragene Wirkungen bleiben je Projekt erhalten (bisher nur im Browser, nach dem Neuladen verloren); auch in Datensicherung und Modelldatei (`decisionTable`).
- **In Testfaelle uebernehmen:** Ein Testfall je Regel als neue Generierung; Ursachen werden Eingabewerte, Wirkungen das erwartete Ergebnis, Don't Care wird "beliebig". Damit stehen alle Exportformate zur Verfuegung; in Xray, TestRail und Azure DevOps stehen die Wirkungen unter "Expected Result", in Gherkin als "Dann"-Schritte.
- **Tabelle exportieren:** Die Tabelle selbst (Bedingungen/Aktionen als Zeilen, Regeln als Spalten) als CSV, Excel oder Markdown.
- Das Beispiel "Retourenabwicklung" enthaelt eine ausgefuellte Tabelle mit 8 Regeln. Neue Endpunkte: `GET/PUT /api/decision-table/state/{id}`, `POST /api/decision-table/testcases/{id}`, `GET /api/decision-table/export/{id}/{csv|xlsx|markdown}`.
- Restliche fest codierte Texte (Modus-Umschalter, Hilfe-Knopf, Platzhalter, Projektmitglieder, Grenzwertanalyse-Eingabe, Graph-Zoom, Hinweise) uebersetzt; ein zusaetzlicher Test prueft auch Attribute und mehrzeiliges JSX.

### ⏸️ Zurueckgestellt
- **REQ-6016 Hierarchische Klassen:** Das nicht angebundene Geruest (Endpunkte `/categories/{id}/refine` und `/hierarchy`, Hierarchie-Module, Feld `parent_value_id` in der Werte-API) ist entfernt, der Menuepunkt "Verfeinern" im Klassifikationsbaum ausgeblendet. Er legte bisher nur eine flache Kategorie ohne Bezug an. Die Funktion wird spaeter vollstaendig umgesetzt; bis dahin lassen sich abhaengige Parameter mit Regeln und Constraints abbilden.

### 📚 Beispiele und Handbuch
- **Neues Beispielprojekt "Versandoptionen – Entscheidungstabelle mit Constraints":** Alle Constraint-Typen E, O, I, R und M; von 128 Kombinationen bleiben 21 gueltige Regeln mit ausgefuellten Wirkungen. Bestehende Installationen erhalten es beim naechsten Start.
- **Vier Beispielprojekte:** Neben der Portoberechnung (jetzt mit echter Ergebnis-Kategorie "Portopreis") gibt es "Lieferbedingungen – Regeln" (5 Regeln aller drei Typen), "Versandkosten – Constraints" (5 logische Constraints mit und/oder/nicht, "ist keiner von", Wenn-Dann) und "Retourenabwicklung – Entscheidungstabelle" (3 Ursachen, 3 Wirkungen). Quelle sind die Modelldateien unter `examples/`.
- **Beispiele beim ersten Start und nach dem Zuruecksetzen:** Geloeschte Beispiele kommen nicht mehr bei jedem Neustart wieder (bisher wurde das Porto-Beispiel immer neu angelegt), sondern erst nach "Datenbank zuruecksetzen". Bestehende Installationen erhalten die neuen Beispiele einmalig; die Porto-Ergebnis-Kategorie wird dabei korrigiert.
- **Handbuch:** Neue Kapitel Beispielprojekte, Modelldatei, Klassifikationsbaum, logische Constraints, Seeds/Lueckenschluss, Abdeckung; API-Kapitel mit API-Tokens, `/api/v1`, Fehlercodes und Beispielen fuer GitHub Actions, GitLab CI und Jenkins; alle Bildschirmfotos im neuen Design; englische Fassung (`handbuch.en.md`), die Hilfe zeigt das Handbuch in der gewaehlten Sprache.

### 🔧 Restbefunde
- **Zugriffslog ohne Geheimnisse (N-06):** Werte von `password`, `token` u. ae. in der URL werden im Log geschwaerzt.
- **Login:** Ein deaktiviertes Konto erhaelt "Konto ist deaktiviert", ohne die Rolle `api_user` zu verraten.
- **`/api/v1` fuer alle Pfade:** Auch Sicherung, Entscheidungstabelle, Freigaben, Seed-Saetze, Lueckenschluss und Benutzerverwaltung sind unter `/api/v1/...` erreichbar; die Sperre fuer API-Tokens gilt fuer beide Pfade.
- **Modelldatei:** `schemaVersion` ist Pflicht und muss eine Zahl sein; nicht UTF-8-kodierte Dateien ergeben 400 statt 500; Fehlermeldungen nennen den Pfad mit Index (`$.categories[2].name`). Neues Beispiel `examples/portoberechnung.great.yaml`.
- **Exporte:** Xray, TestRail und Azure DevOps enthalten Fehlerwert und Herkunft; JSON "data-driven" enthaelt `origin`, eine Kategorie namens `id` ueberschreibt die Testfall-ID nicht mehr; Spaltenkoepfe folgen der Sprache der Oberflaeche; symbolische Langwerte (`<STR len=...>`) werden beim Export aufgeloest.
- **Constraints:** `/validate` meldet die Tiefe so, wie sie geprueft wird (gueltig bis 5).
- **Seeds:** Der CSV-Import lehnt einen vorhandenen Satznamen ab (409); von der Generierung aufgefuellte Seed-Felder sind in der Testfalltabelle kursiv markiert (API: `filled_categories`).
- **Grenzwertanalyse (C-13, C-14):** `/bva/ranges` lehnt `type` ungleich `number` ab; abweichende Bereichstypen und unbekannte Optionen werden mit 4xx gemeldet statt ignoriert.
- **Einstellungen (B-49):** Die Karte "Bevorzugter Port" ist entfernt, sie wirkte nur im Browser. Stattdessen Hinweis auf `GREAT_PORT` beim Start.
- **Repository:** CI-Workflow fuer Backend- und Frontend-Tests (`.github/workflows/`), `.env.example` mit allen Umgebungsvariablen, aktueller Kommentar in `requirements.txt`, doppelte Typdefinitionen entfernt, ESLint ohne Warnungen.

### 🎨 Oberflaeche
- **Neues Design im Apple-Stil:** Linke Seitenleiste mit Suche (Strg+K), Abschnitten und farbigen Icon-Kacheln (einklappbar), grosse Seitentitel, Karten mit sichtbarem Rand, Segment-Reiter, gefuellte Eingabefelder, einheitliche Knoepfe, Hinweisbanner und Toasts mit Statussymbol; Linien-Icons statt Emojis.
- **Themes:** "Normal" ist jetzt Graphit (dunkel), neu waehlbar ist "Hell"; "Dunkel" ist tiefschwarz; Steampunk, Regenbogen und Heavy Metal bleiben. Theme-Auswahl mit Farbvorschau.
- **Lesbarkeit in allen Themes:** Alle festen Tailwind-Farben (887 Stellen) wurden durch Theme-Tokens ersetzt; jedes Text-/Flaechenpaar erreicht in jedem Theme mindestens 4,5:1 (WCAG AA). Ein Test prueft die Kontraste und verbietet feste Farbklassen.
- Restliche fest codierte Texte in Entscheidungstabelle, Testfallansicht und Fehlerseite uebersetzt; Suche aus der Seitenleiste filtert die Projektliste (`/projects?q=...`); API-Doku-Kachel oeffnet `/docs` auf demselben Server (bisher fest `localhost:8000`).

### 🧹 Aufraeumen
- Interne Arbeitsdokumente, Agentenkonfiguration und Planungsunterlagen aus dem Repository entfernt (R-07); Release-Notes zu v1.11.0 korrigiert (R-08).
- Doppelte Handbuchkopie `documentation/handbuch.md` entfernt (massgeblich: `frontend/src/docs/handbuch.md`), ungenutztes Modul `frontend/src/lib/bva-extended.ts` und eine alte Fehlerantwort `release-response.json` entfernt.

### ⚠️ Hinweise fuer API-Nutzer
- Modelldateien mit unbekannten Schluesseln werden abgelehnt (400) statt still ignoriert; `schemaVersion` ist Pflicht (Zahl).
- Exporte: neue Spalten `Labels` (Xray), `Error Value`/`Origin` (TestRail), `Tags` (Azure DevOps), Feld `origin` (JSON data-driven). CSV/XLSX/JSON-Spalten folgen ohne `lang` dem Header `Accept-Language`.
- `/bva/ranges` mit `type` ungleich `number` liefert 422; `/bva/extended` lehnt unbekannte Optionen mit 400 `bva_unknown_option` ab.
- Tokens brauchen jetzt fuer jeden Endpunkt den passenden Scope, z. B. `projects:read` zusaetzlich zu `export`, um Projekte und Generierungen aufzulisten.
- `DELETE /api/categories/{id}` und `DELETE /api/values/{id}` koennen 409 `constraint_reference` liefern; mit `?force=true` wird trotzdem geloescht.
- Exporte: Azure-DevOps-CSV nutzt Komma statt Semikolon; Xray-, TestRail- und Azure-CSV enthalten keine `#`-Kopfzeile mehr; Gherkin-, Robot- und pytest-Dateien sind anders aufgebaut (siehe oben).
- Grenzwertanalyse mit mehreren Bereichen (`/bva/ranges`, `/bva/extended`): Min > Max liefert 400 statt stiller Vertauschung. Die einfache Zahlen-BVA (`/bva`, REQ-0306) vertauscht weiterhin automatisch. Zahlen sind auf Betrag < 10^15 und 10 Nachkommastellen begrenzt.
- Fehlerantworten enthalten zusaetzlich das Feld `code` (z. B. `{"detail": "Projekt nicht gefunden", "code": "project_not_found"}`); mit `Accept-Language: en` ist `detail` englisch.
- 429-Antworten des Token-Rate-Limits haben das Format `{"detail": {"code": "rate_limit_exceeded", "detail": "..."}}`.

---

## [1.11.2] – 2026-11-25 – Bugfixes: Sicherheit, Stabilitaet, Pairwise, Grenzwertanalyse

### 🔒 Sicherheit
- **Code-Injection ueber Exporte verhindert (A-02):** Projekt-, Kategorie- und Seed-Namen mit Zeilenumbruechen oder Steuerzeichen werden abgelehnt (422). Alle Exporter (pytest, Robot, Gherkin, Markdown, CSV) schreiben Namen einzeilig und maskieren Werte; generierter Testcode kann keinen fremden Code mehr enthalten.
- **Server-Blockade verhindert (B-03, K-01, K-03, N-03):** Zeitbudget fuer alle Generierungsstrategien und die Constraint-Pruefung. Zu grosse Aufgaben liefern 422 `too_many_combinations` bzw. `generation_timeout`, statt CPU und Speicher zu blockieren. Obergrenze per `GREAT_MAX_TUPLES` (Default 1.000.000).

### 🐛 Bugfixes
- **Pairwise (B-02, K-03):** Neuer IPOG-Algorithmus erzeugt minimale Suiten mit 100 % Paarabdeckung (z. B. 3×3 → 9, 10×10 → 169, 20×10 → 223 statt 15.571 Testfaellen).
- **Rolle api_user nutzbar (A-01):** Admins legen API-Tokens fuer technische Nutzer an (`user_id`); fuer `api_user` gilt keine Passwortwechsel-Pflicht. Ungueltige Scopes liefern 422 statt 500.
- **Grenzwertanalyse Datum/Uhrzeit/Stringlaenge (C-02, C-06):** Dialog prueft passend zum Datentyp, bietet Format, Schrittweite, Zeichenvorrat und Zusatzwerte; Werte werden mit Typ `date`/`time` gespeichert.
- **Vertragsfehler Frontend/Backend (R-02, C-01, C-03, A-04):** Zahlen-BVA im Dialog, Stringlaengen-Ergebnis, API-Token-Pfade und Ablaufdatum.
- **Generierungshistorie (R-03):** `GET /api/projects/{id}/generations` liefert wieder eine Liste (wie dokumentiert).
- **Abdeckungsanzeige (R-06):** Texte uebersetzt (de/en).

### 🧪 Tests & Doku
- Backend- und Frontend-Testsuite vollstaendig gruen (CSV-Golden-Files mit CRLF, Test-DB-Isolation repariert); neue Tests fuer alle Fixes.
- REQ-4028 AK-11 (api_user-Ausnahme), Handbuch zur Rolle api_user.

### ⚠️ Hinweise fuer API-Nutzer
- `GET /api/projects/{id}/generations` liefert ein JSON-Array (in 1.11.1 kurzzeitig `{"generations": [...]}`).
- Neue 422-Codes: `too_many_combinations`, `generation_timeout`.
- Namen mit Zeilenumbruch/Tab/Steuerzeichen werden abgelehnt (Werte duerfen sie weiterhin enthalten).

---

## [1.11.1] – 2026-11-24 – Bugfixes Klassifikationsbaum und Migration

### 🐛 Bugfixes
- **REQ-6006:** Testfallmatrix im Klassifikationsbaum – Generierungsauswahl, Laden der Testfaelle, Fehlerbehandlung.
- **REQ-6009/6008/6016:** DB-Migration fuer `seed_set_id`, `coverage_meta`, `origin`, `parent_value_id`; Escaping der Tabelle `values` in SQLite.

---

## [1.11.0] – 2026-11-23 – Methodik: Constraints, Coverage, Seeds, BVA, Klassifikationsbaum, Hierarchie

> **Korrektur (R-08):** Diese Release-Notes meldeten Funktionen als fertig, die in v1.11.0 nicht nutzbar waren:
> - **REQ-6008 Heatmap** und **REQ-6009 Seeds/Lueckenschluss:** Die Oberflaeche war nicht eingebunden (nur per API nutzbar). Eingebunden ab der naechsten Version, siehe [Unreleased] (K-09).
> - **REQ-6016 Hierarchische Klassen:** Nur als Geruest vorhanden. Die Generierung wertet die Hierarchie nicht aus; "Verfeinern" legt eine flache Kategorie an. Die Funktion gilt als **nicht umgesetzt**; das Geruest ist ab der naechsten Version entfernt (siehe [Unreleased]).
> - Die Zahlenangaben zu Tests beziehen sich auf den damaligen Stand und schliessen diese Gerueste ein.

### ✨ Neue Features
- **REQ-6001**: **Logische Constraints** – ConstraintBuilder im Frontend, API CRUD+Validate, Live-Validierung, Edit-Fix fuer bestehende Constraints
- **REQ-6008**: **Abdeckungsanzeige als Heatmap** (Oberflaeche erst ab [Unreleased] eingebunden) – coverage.py erweitert, 3 API-Endpoints, CoverageHeatmap-Komponente, Okabe-Ito Farbschema, hierarchie-aware
- **REQ-6009**: **Pflicht-Testfaelle (Seeds) + Lueckenschluss** (Oberflaeche erst ab [Unreleased] eingebunden) – Backend: seed-Logik in combinatorics/, API-Endpunkte, 92 Tests; Frontend: Seed-Dialog, Lueckenschluss-UI, 62 Tests; Gesamt 154 Tests
- **REQ-6007**: **Grenzwertanalyse fuer Datum, Uhrzeit, Stringlaenge** – BVA erweitert: 2/3/4-Punkt-Methode fuer alle Typen, symbolische Werte (>500 Zeichen), Unicode-Codepoints, API mit type-Feld, 98 Tests
- **REQ-6006**: **Klassifikationsbaum-Ansicht** – SVG-Baum (Wurzel → Kategorien → Werte), Testfallmatrix darunter, Zoom (Strg+Mausrad/+/-/Einpassen), Bearbeiten (Doppelklick/F2, Entf, +Kategorie), Export SVG/PNG, 18 Tests
- **REQ-6016**: **Hierarchische Klassen (Verfeinerung)** (nicht umgesetzt, nur Geruest) – HierarchyDescriptor, max 3 Ebenen, enforce_hierarchy() Post-Processing, DependencyRule + ForbiddenRule Constraints, RefineDialog im Klassifikationsbaum, 15 Tests

### 🔧 Technical
- **Backend**: Neue Module `hierarchy.py`, `hierarchy_constraints.py`, `symbolic_values.py`; coverage.py erweitert; boundary_value.py erweitert (date/time/datetime/strlen)
- **Frontend**: Neue Komponenten `ClassificationTreeView`, `ClassificationTreeMatrix`, `ClassificationTreeTab`, `CoverageHeatmap`, `RefineDialog`; bva-extended.ts; i18n ~120 neue Keys
- **API**: Neue Endpunkte `/categories/{cid}/refine`, `/categories/{cid}/hierarchy`, `/categories/{cid}/bva/extended`, Coverage-Endpoints
- **Tests**: 308+ neue Tests (154 REQ-6009, 98 REQ-6007, 18 REQ-6006, 15 REQ-6016, 76 REQ-6008, 35 REQ-6001)

### 📊 Test-Coverage
- Backend: 489+ Tests (vorher ~340)
- Frontend: 729 Tests (vorher ~527)
- Build: TypeScript + Vite OK

---

## [1.10.0] – 2026-11-18 – i18n, Exporte, API-Tokens, Testmodell als Datei

### ✨ Neue Features
- **REQ-6005:** Oberflaeche auf Deutsch und Englisch, Sprachumschalter in der Navigation und auf der Login-Seite.
- **REQ-6011:** Exporte fuer Testmanagement und Automatisierung: Gherkin (de/en), pytest, Robot Framework, JSON, Xray, TestRail, Azure DevOps, Markdown.
- **REQ-6012:** API-Tokens (Bearer, Scopes, argon2id) fuer CI und Testwerkzeuge; Token-Verwaltung in den Einstellungen.
- **REQ-6013:** Testmodell als Datei (YAML/JSON) exportieren und importieren, mit Aenderungsvorschau.

---

## [1.9.0] – 2026-11-17 – Sicherheit, Validierung & Code-Archivierung

### ✨ Neue Features
- **REQ-3034**: Generierte Testfälle werden absteigend nach kumuliertem Risiko-Score sortiert (Summe der `risk_weight` aller zugewiesenen Werte je Testfall). Testfälle mit Fehlerwerten behalten weiterhin Vorrang (REQ-3018/BUG-5) und werden unabhängig von ihrem Risiko-Score ans Ende der Liste sortiert.
- **REQ-3063**: **Fehlerwert-Kennzeichnung in allen Export-Formaten** (CSV, JSON, Excel). Neue Spalte "Fehlerwert" (JA/NEIN) bzw. `has_error_value` (true/false) markiert Testfälle, die mindestens einen Wert mit `allowed=False` enthalten.
- **REQ-4018**: Neue Einstellung "Maximale Anzahl Testfälle" (Default 1000) begrenzt die Anzahl generierter Testfälle pro Kombination, wenn kein expliziter `limit`-Wert im Request angegeben ist. Konfigurierbar über `GREAT_MAX_TESTCASES` (Backend) sowie Einstellungen-Seite (Frontend, lokal gespeichert).
- **REQ-4027**: Erststart-Hinweis auf Login-Seite: Bei Erstanmeldung zeigt die Login-Seite das Standardpasswort des Default-Admin-Accounts.
- **REQ-4028**: Pflicht-Passwortwechsel nach Erstanmeldung fuer Default-Admin. Selbst-Passwortwechsel fuer alle Benutzerrollen (Admin/Editor/Viewer).

### 🐛 Bugfixes
- **B-01**: Projektliste zeigt allen Rollen alle Projekte
- **B-02**: `all` bei zu vielen Kombinationen → 422 `too_many_combinations`
- **B-03**: `limit` max. 100.000; `t_strength` < 1 → 422
- **B-04**: Doppelte Namen → 409, leere/zu lange Namen → 422
- **B-05**: CSV/XLSX-Export schützt Formeln mit Apostroph
- **B-06**: Sitzungen enden bei Passwortwechsel, Deaktivierung, Rollenwechsel
- **B-07**: Passwort ändern nur noch für Admins
- **B-08**: Login-Rate-Limit zählt nur Fehlversuche
- **B-09**: Backup-Passwort nicht mehr per URL; neues `POST /api/backup`; Backup-Format 2.0
- **B-13**: Ungültige IDs → 422, fehlende Eltern-Ressourcen → 404
- **B-15**: `risk_weight` 1–10 auch beim Anlegen
- **B-16**: `risk_weight` 1–10 auch beim Anlegen
- **B-17**: Neues Zeitlimit für Generierung
- **B-18**: Generierungshistorie unveränderlich (category_name-Schnappschuss)
- **B-19..B-26**: Regeln validieren (Wert-Existenz, gleiche Kategorie, Duplikate, unreachable values)
- **B-27..B-50**: Diverse Backend- und Frontend-Bugfixes

### ⚠️ Verhaltensänderungen (wichtig für API-Nutzer)
- `GenerateResponse` mit neuen Feldern: `total_possible`, `truncated`, `rules_applied`, `rule_count`, `warnings`
- `DELETE /api/projects/{pid}` mit Generierungen nur mit `?force=true`
- `/whoami` und `/auth/*-only` Debug-Endpunkte entfernt
- BugMagnet-Import: Dataclasses-Variante deprecated, Datanodes kanonisch
- Frontend: Alle API-Calls über einheitliche axios-Schicht (Token-Refresh überall)

### 🔒 Sicherheit
- Token-Versioning: Sitzungen enden bei Passwortwechsel, Deaktivierung, Rollenwechsel
- Striktere Passwortregeln (Min. 12 Zeichen, Variety-Check, Common-Passwords)
- Admin-angelegte Nutzer müssen Passwort beim ersten Login ändern
- Refresh-Token: `is_active` + `token_version` geprüft
- Login-Rate-Limiter: IP + username, nur Fehlversuche

### 📦 Entfernt / Archiviert
- Desktop-Altcode "TaNoS v5.4" (PySide6) und GeTeCaDe-Backend archiviert
- Debug-Auth-Endpunkte (`/auth/admin-only`, `/auth/editor-or-admin`, etc.) entfernt
- HTMX/Jinja2-Templates archiviert
- Port-Eingabe in Einstellungen entfernt (Konfiguration via `.env`)
- Totcode: DataNodePicker, ResultCellEditor, handlers.ts, dataclassApi, bulkDelete, clearError

### ⚙️ Neue Konfigurationsvariablen
- `JWT_SECRET_KEY` / `JWT_REFRESH_SECRET_KEY` (B-25, in Production zwingend)
- `GREAT_COOKIE_SECURE` (B-26, `true` bei HTTPS, `false` für lokale Entwicklung)
- `GREAT_MAX_TESTCASES` (REQ-4018, Default 1000)

---

## ✅ Release v1.8.0 – In-App-Hilfe & Bugfixes (2026-11-12)

### ✨ Neue Features
- **In-App-Hilfe (`/help`)**: Markdown-Handbuch mit 14 Kapiteln, 18 Screenshots, Sidebar-Navigation
- **TopNav "?"-Button**: Hover "Hilfe (F1)", Klick öffnet Hilfe
- **F1-Shortcut**: Global in der App — öffnet sofort die Hilfe
- **INFO-Section**: Lizenz (MIT), Haftungsausschluss, KI-Hinweis, GitHub-Projekt-Link
- **Lazy-Loading**: HelpPage wird nur bei Bedarf geladen (Chunk-Size 620 → 410 kB)

### 🐛 Bugfixes
- **Theme-Fix (REQ-3045 + REQ-3062)**: "Normal" und "System (OS)" klar getrennt: "Normal" = HSV-Farben (dunkelblau/weiss/rot) als `:root` Default, "System (OS)" = `.theme-light` (hell) oder `.theme-dark` (dunkel) je nach OS-Einstellung
- **Risikoabdeckung Bugfix (REQ-3051)**: Berechnung zeigt korrekte Werte ≤ 100% bei "All Combinations" — Ergebnis-Kategorien werden vom Maximum ausgeschlossen
- **Name korrigiert**: "Georg" → "Georgs" (README, Handbuch)
- **Screenshots sichtbar**: Bilder als ES-Module importiert, im Build korrekt resolved
- **Handbuch Kapitel 15**: API-Einbindung fuer Entwickler (alle REST-Endpoints, Auth, Beispiel-Workflow)

### 🔧 Technical
- **Dependencies**: `react-markdown`, `remark-gfm` hinzugefuegt
- **Vite**: Screenshots von `public/` nach `src/docs/screenshots/` verschoben (korrektes URL-Resolving)
- **TypeScript**: `*.png` Import-Deklarationen in `vite-env.d.ts`

### 🔧 Release v1.6.0 – Entscheidungstabelle & Multi-User
- **Entscheidungstabelle (REQ-5000-5021)**: Vollstaendige Ursache-Wirkung-Entscheidungstabelle mit Kategorie-Typen (Ursache/Wirkung/Ergebnis), Regelgenerierung, Constraints (E/O/I/R/M), Collapsing, Validierung (Checksum, Widersprueche, Luecken), Priorisierung mit Override-Modus
- **Authentifizierung & Multi-User (REQ-4006-4020)**: JWT-Auth, Login-Seite, User-Management, Rollen (Admin/Editor/Viewer), Passwort-Policy, Rate Limiting, Projekt-Freigabe
- **Frontend**: DecisionTable, CauseEffectGraph, ProtectedRoute, StaleDataWarning, ErrorBoundary, Theme-System (Dark Mode, Steampunk, Rainbow, Heavy Metal)
- **Backend**: Neue API-Endpunkte fuer Decision Table, Auth, Sharing; Models-Package; Middleware; Migrationen

### Fixed
- **Bugfix B1 – Testfalltabelle nach "Neu generieren" bzw. "Vorherige Generierung laden" nicht sichtbar:** Der API-Client (`frontend/src/api/client.ts`) sendet die Anmelde-Cookies jetzt mit (`withCredentials: true`). Seit der Umstellung auf JWT in httpOnly-Cookies (REQ-4001) wurden Generierungs-Anfragen ohne Cookies mit 401/403 abgewiesen, dadurch blieb die Tabelle leer. Bezug: REQ-4001, REQ-2001.
- **Bugfix B2 – Schwarzer Bildschirm mit "Minified React error #300"** bei "Neu generieren" (alle Strategien) und bei "Vorherige Generierung laden": In `frontend/src/components/TestCasePanel.tsx` wurde ein Zustands-Hook bedingt im JSX aufgerufen und verletzte damit die React-Hook-Regeln. Der Wert wird jetzt einmal am Anfang der Komponente gelesen. Regressionstests: Block "BUGFIX React #300 (Rules of Hooks)" in `frontend/src/components/__tests__/TestCasePanel.test.tsx`. Bezug: REQ-3052, REQ-5006.
- **Bugfix B3 – Ein Anzeigefehler beendet die gesamte Anwendung:** Neue Fehlergrenze `frontend/src/components/ErrorBoundary.tsx`, eingebunden in `frontend/src/App.tsx`. Bei Render-Fehlern erscheint jetzt eine Fehlermeldung mit Schaltflaeche zum Neuladen statt eines schwarzen Bildschirms. Bugfix-Scope ohne eigene REQ-ID.

## [1.5.2] - 2026-09-04

### 🔧 Release-Update
- Versionsnummer in Backend- und Frontend-Metadaten auf 1.5.2 synchronisiert.
- Changelog für das aktuelle Release ergänzt.

## [1.5.1] - 2026-09-01

### 🐛 Bugfixes – Sprintabschluss
- **REQ-3041 / REQ-3042**: Dezimaltrennzeichen mit Punkt oder Komma werden in der Grenzwertanalyse jetzt konsistent akzeptiert (`10.01`, `10,01`).
- BVA-Validierung erkennt numerische Eingaben korrekt und vermeidet unnötige Fehlermeldungen beim Dateneingang.
- Sprint-Release abgeschlossen und für den nächsten Sprint vorbereitet.

## [1.5.0] - 2026-08-19

### ✨ Neue Features – Sprint 9

#### REQ-4012: Datenklassen-Überarbeitung + BugMagnet-Import
- System-Datenklassen umbenannt in "Beispiele"
- Settings-Seite: Neuer "Datenklassen"-Bereich mit Import-Button
- Live-Import von BugMagnet GitHub (https://github.com/gojko/bugmagnet)
- Nach Import: Bezeichnung wechselt zu "Bug Magnet Import"
- Endpoints: `POST /api/dataclasses/bugmagnet-import`, `GET /api/dataclasses/bugmagnet-status`

#### REQ-4013: Eigene Datenklassen Import/Export JSON
- Export: eigene Datenklassen als JSON herunterladen
- Import: JSON-Datei hochladen (Merge-Strategie, Legacy-Format unterstützt)
- UI-Kasten oben in "Meine Datenklassen"
- Endpoints: `GET /api/dataclasses/export-user`, `POST /api/dataclasses/import-user`

#### REQ-4014: Kategorien & Werte – Tabellarische Ansicht + Drag & Drop
- Spalten-Header in Werte-Tabelle (Reihenfolge, Wert, Aktionen)
- Werte per Drag & Drop umsortierbar (Reihenfolge wird gespeichert)
- BVA-Symbol größer mit "BVA"-Label
- Default-Markierung als ★ (statt ?)
- Endpoint: `PUT /api/dataclasses/{id}/values/reorder`

#### REQ-4015: BVA-Visualisierung überarbeitet + Fehlerwert-Bug-Fix
- Symbolischer Zahlenstrahl: gleichmäßige Abstände (Lesbarkeit > Maßstab)
- Multi-Range: jede Äquivalenzklasse farbig unterschieden, Lücken ausgegraut
- `BVARange.is_valid`: erlaubte/unerlaubte Äquivalenzklassen explizit markierbar
- Fehlerwert-Bug behoben: `is_error` korrekt in Kategorien & Werte angezeigt

#### REQ-4016: Neuer Typ "Ergebnis" für Kategorien (ISTQB Expected Result)
- Kategorien als "Ergebnis-Kategorie" markierbar (`is_result` Flag)
- Ergebnis-Kategorien werden **nicht** automatisch in Kombinatorik einbezogen
- Nur durch Regeln oder manuelle Eingabe befüllbar (ISTQB-konform)
- Testfall-Tabelle: Ergebnis-Spalte immer sichtbar, leere Felder farblich markiert
- `ResultCellEditor`: Dropdown + Freitext nach Generierung editierbar

### 🔧 Qualität
- 340 Backend-Tests (+7 seit v1.4.0)
- 5 PRs (#36–#40) sauber gemergt

---

## [1.1.0] - 2026-07-02 – Sprint 5: UX, Risikoabdeckung, BVA-ISTQB

### Neue Features
- **REQ-3045–3049**: Theme-System (Normal, Dark, Steampunk, Rainbow, Heavy Metal)
- **REQ-3050**: Risikoabdeckung pro Testfall (Summe `risk_weight`)
- **REQ-3051**: Risikoabdeckung-Prozentsatz pro Generierung (farbiges Badge)
- **REQ-3052**: Tabellenansicht Testfälle – sortierbare Spalten, Sticky Header, CSV-Export
- **REQ-3053**: Undo/Redo (Strg+Z / Strg+Y, max. 50 Schritte)
- **REQ-3054**: Tastaturnavigation (Pfeiltasten, Enter, Delete, F2, Escape, ARIA)
- **REQ-3062**: Dark-Mode System-Sync (OS `prefers-color-scheme`)
- **REQ-3063**: Fehlerwert-Testfälle rot markiert in Tabelle
- **REQ-3064**: Multi-Range BVA (mehrere Äquivalenzklassen, erlaubt/nicht erlaubt)

### Bugfixes
- **BUG-2**: Start.bat Timeout erhöht – Backend startet vor Frontend-Proxy
- **BUG-4**: BVA ISTQB-konform korrigiert (2/3/4-Wert-Methode nach ISTQB-Standard)

### Chores
- `.gitignore` aktualisiert – `test_bugmagnet.py` lokal erhalten

---

## [1.0.0] – 2026-07-01 – Initial Public Release

**Erstes öffentliches Release nach kompletter Neuentwicklung.**

### Grundlegende Änderungen
- Vollständige Neuentwicklung als Web-App (vormals Desktop-Lösung „Tanos")
- Umbenennung: Tanos → G.R.E.A.T. (Georg Radikal Einfacher Automatisierter TestcaseDesigner)
- Neue Architektur: Python/FastAPI Backend + React/TypeScript Frontend
- Lizenzwechsel auf AGPL-3.0 mit Dual-Licensing (kommerzielle Nutzung genehmigungspflichtig – siehe NOTICE.md)

### Backend (Python/FastAPI/SQLite)
- Projekt-Management mit Kategorien und typisierten Werten
- Wert-Eigenschaften: Risiko, Datentyp, Fehlerwert, Default-Markierung
- Regellogik: Verboten (Paar), Abhängig (Wenn-Dann), Kombinieren (Fan-out)
- Widerspruchs-Erkennung bei Regeln
- Kombinatorik-Strategien: Each-Choice, Pairwise, Lineare Expansion, Manuell
- Grenzwertanalyse (BVA) als Backend-Endpoint
- System-Datenklassen (typisierte Äquivalenzklassen)
- User-Datenklassen (custom, mit Typ-Validierung)
- REST-API mit OpenAPI-Dokumentation

### Frontend (React/TypeScript/Vite)
- Office-ähnliche Bedienung mit Zwei-Pane-Layout
- Kategorie-Baumansicht mit Inline-Bearbeitung
- Regeleditor mit Live-Konflikt-Warnung
- Testfall-Generierung mit optionaler Regel-Anwendung
- Generierungs-Historie pro Projekt (mit editierbaren Namen)
- Datenklassen-Verwaltung (System + User)
- Export: CSV, JSON, Excel
- Einheitliche Top-Navigation

### Governance
- Requirements-Traceability (REQ-IDs)
- Test-Driven Development mit 179+ Tests
- Architecture Decision Records (ADRs)

### Bekannte Einschränkungen
- Single-User-App (kein Multi-User)
- Keine Authentifizierung (lokaler Betrieb)
- Nur SQLite (kein PostgreSQL)

### Roadmap
Geplante Features wurden damals in internen Release-Notes geführt; aktuelle Release-Notes stehen unter [Releases](https://github.com/TestGuru-DE/GreaT/releases).

---

## Ältere Einträge (Phase 0 bis Phase 1)

---

## [Phase 1 Sprint 3] – 2026-06-23

### Added
- E2E-Tests mit Playwright/Chromium (tests/e2e/)
- Start.sh – Startskript für Linux / Raspberry Pi (REQ-0010)
- INSTALLATION.md – Schritt-für-Schritt Installation (Windows + RPi)
- TESTING_GUIDE.md – TDD-Workflow, Coverage, Teststruktur
- requirements-rpi.txt – Abhängigkeiten ohne PySide6 für RPi
- pytest-playwright zu requirements.txt ergänzt

### Fixed
- boundary_value.py: Ganzzahlige Floats (18.0) als Integer formatiert

---

## [Phase 1 Sprint 2] – 2026-06-23

### Added
- Grenzwertanalyse / BVA (REQ-0306): src/combinatorics/boundary_value.py
  - API-Endpunkt: POST /categories/{cid}/bva
- Risikogewichtete Generierung (REQ-0805): src/combinatorics/risk_based.py
- JSON Export (REQ-1001): GET /generations/{id}/export/json
- Excel Export (REQ-1002): GET /generations/{id}/export/xlsx
- python-multipart in requirements.txt

### Fixed
- test_ui_crud.py: Projektname durch UUID eindeutig
- test_backend_mvp.py: CSV-Assertion korrigiert
- test_export_status.py: sep=-Zeile übersprungen

---

## [Phase 1 Sprint 1] – 2026-06-10 / 2026-06-23

### Added
- Router-Refactoring DEBT-001: main.py von ~1400 auf 80 Zeilen
  - services.py, ui_helpers.py, templates_config.py, routers/ (5 Module)
- Lineare Expansion (REQ-0803): src/combinatorics/linear_expansion.py
- RuleEngine (REQ-0700/0701/0702): src/core/rules/rule_engine.py
- Alembic-Migrationen: src/db/migrations/
- pytest-cov + .coveragerc

---

## [Phase 0] – 2026-06-10

### Added
- Bestandsanalyse der Codebasis
- requirements_v1.1.md (~60 REQs)
- project-assessment.md, risk-log.md, decision-log.md (ADRs 001-006)
- MIT-Lizenz (c) Georg Haupt
- Technologieentscheidung Python/FastAPI (ADR-001)
- Frontend-Entscheidung React/TypeScript (ADR-003)

---

## [5.8.1] – 2025-10-07 (Legacy/MVP)

### Added
- Vollständiges Datenmodell SQLite + SQLAlchemy
- HTMX-Weboberfläche (Projektverwaltung, Kategorien, Werte, Regeln)
- Pairwise/Orthogonal Generator
- CSV Export/Import
- FastAPI mit Swagger-Dokumentation
