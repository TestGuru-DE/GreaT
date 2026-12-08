**User Story SHOP-142: Rabattcode im Warenkorb einlösen**

Als registrierte Kundin oder registrierter Kunde möchte ich im Warenkorb einen Rabattcode eingeben, damit ich beim Kauf den beworbenen Preisnachlass erhalte.

**Akzeptanzkriterien**

AK1: Ein Rabattcode besteht aus 8 bis 12 Zeichen (nur Großbuchstaben und Ziffern). Andere Eingaben werden mit der Meldung „Ungültiger Code“ abgelehnt.

AK2: Der Code gilt nur bei einem Warenwert ab 50,00 € (Summe der Artikel ohne Versandkosten). Darunter erscheint „Mindestbestellwert 50,00 € nicht erreicht“.

AK3: Es gibt zwei Arten von Codes: Prozent-Codes gewähren 10 % auf den Warenwert, höchstens jedoch 30,00 €. Betrags-Codes ziehen 15,00 € vom Warenwert ab.

AK4: Ein Code ist nur bis einschließlich seinem Ablaufdatum gültig. Ein abgelaufener Code wird mit „Code abgelaufen“ abgelehnt.

AK5: Jeder Code kann pro Kundenkonto nur einmal eingelöst werden. Beim zweiten Versuch erscheint „Code bereits eingelöst“.

AK6: Artikel, die bereits reduziert sind (Sale-Artikel), werden nicht rabattiert und zählen nicht zum Mindestbestellwert.

AK7: Pro Bestellung ist genau ein Rabattcode möglich. Ein zweiter Code ersetzt den ersten nicht, sondern wird mit „Es ist bereits ein Code aktiv“ abgelehnt.

AK8: Gäste ohne Kundenkonto können keine Rabattcodes einlösen; das Eingabefeld ist für sie ausgeblendet.
