# language: de
Funktionalität: Anmeldung mit Kontosperre
  Als Nutzerin oder Nutzer des Kundenportals
  möchte ich mich mit E-Mail-Adresse und Passwort anmelden,
  damit ich auf meine Verträge zugreifen kann.
  Nach wiederholten Fehlversuchen wird das Konto zum Schutz vor Angriffen vorübergehend gesperrt.

  Grundlage:
    Angenommen es gibt ein aktives Konto "anna@example.org" mit dem Passwort "Sommer2026!"

  Szenario: Erfolgreiche Anmeldung
    Wenn ich mich mit "anna@example.org" und "Sommer2026!" anmelde
    Dann sehe ich die Startseite "Meine Verträge"
    Und der Zähler für Fehlversuche steht auf 0

  Szenario: Falsches Passwort
    Wenn ich mich mit "anna@example.org" und "Winter2025!" anmelde
    Dann sehe ich die Meldung "E-Mail-Adresse oder Passwort falsch"
    Und der Zähler für Fehlversuche erhöht sich um 1

  Szenario: Unbekannte E-Mail-Adresse
    Wenn ich mich mit "bernd@example.org" und "Sommer2026!" anmelde
    Dann sehe ich die Meldung "E-Mail-Adresse oder Passwort falsch"
    Und es wird kein Konto gesperrt

  Szenariogrundriss: Sperre nach Fehlversuchen
    Angenommen für das Konto wurden bereits <vorher> Fehlversuche gezählt
    Wenn ich mich mit einem falschen Passwort anmelde
    Dann ist das Konto <zustand>
    Und ich sehe die Meldung "<meldung>"

    Beispiele:
      | vorher | zustand                    | meldung                                                  |
      | 0      | nicht gesperrt             | E-Mail-Adresse oder Passwort falsch                      |
      | 3      | nicht gesperrt             | E-Mail-Adresse oder Passwort falsch. Noch 1 Versuch      |
      | 4      | für 15 Minuten gesperrt    | Konto für 15 Minuten gesperrt                            |

  Szenario: Anmeldung während der Sperre
    Angenommen das Konto wurde vor 10 Minuten gesperrt
    Wenn ich mich mit "anna@example.org" und "Sommer2026!" anmelde
    Dann sehe ich die Meldung "Konto gesperrt. Bitte in 5 Minuten erneut versuchen"
    Und die Sperre verlängert sich nicht

  Szenario: Anmeldung nach Ablauf der Sperre
    Angenommen das Konto wurde vor 15 Minuten gesperrt
    Wenn ich mich mit "anna@example.org" und "Sommer2026!" anmelde
    Dann sehe ich die Startseite "Meine Verträge"
    Und der Zähler für Fehlversuche steht auf 0

  Szenario: Abgelaufenes Passwort
    Angenommen das Passwort wurde vor mehr als 90 Tagen zuletzt geändert
    Wenn ich mich mit "anna@example.org" und "Sommer2026!" anmelde
    Dann werde ich zur Seite "Passwort ändern" weitergeleitet
    Und ich kann erst nach der Änderung auf meine Verträge zugreifen

  Szenario: Deaktiviertes Konto
    Angenommen das Konto "anna@example.org" wurde von der Verwaltung deaktiviert
    Wenn ich mich mit "anna@example.org" und "Sommer2026!" anmelde
    Dann sehe ich die Meldung "Konto deaktiviert. Bitte wenden Sie sich an den Kundendienst"
    Und der Zähler für Fehlversuche bleibt unverändert
