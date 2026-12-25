# Vertiefung Ticket-Typ

## Ergebnis
Offen.

## Problemstellung
Nicht jede Meldung ist ein echter Fehler. Support-Fälle und Wünsche, die als Bug gemeldet werden, binden Zeit in der Entwicklung.

## Ziel
Wir zeigen, warum die Unterscheidung „Bug oder Wunsch“ im Spike sehr gut aussieht und trotzdem nicht trägt, und was die Daten über den Weg vom Kunden zum Ticket verraten. Erfolg messen wir daran, ob wir die Frage „echter Fehler oder nicht?“ besser als die Mehrheitsregel beantworten oder begründen können, warum das mit diesen Daten nicht geht.

## Ausgangspunkt
Spike, 1.000 Test-Tickets aus 2021:

- E1 „Bug oder Wunsch?“: Regel (Bug-Vorlage im Text) Macro-F1 0,91; ModernBERT 0,95.
- V15: Die Aufgabe ist zu leicht, weil der Support die Tickets aufbereitet. 69 % der Tickets stammen von Bearbeiterkonten, 43 % nutzen die Bug-Vorlage.
- E1b „echter Fehler?“: kein Verfahren besser als die Mehrheitsregel.

## Methoden
| Nr. | Methode | Was | Warum | Ergebnis |
|---|---|---|---|---|
| 01 | Baseline | R und K1 für E1 und E1b nachgerechnet; E2 aus dem Spike übernommen | Vergleichswert | E1 R: Macro-F1 0,91 |

## Grenzen und offene Punkte
- Das Label von E1b ist eine Näherung aus dem Lösungsfeld (siehe [spike/DATEN.md](../../spike/DATEN.md)).
- Die ursprüngliche Kundenanfrage fehlt im Datensatz.
- Ideen: Klassifikator mit und ohne verräterische Merkmale (Vorlage, Konto), Datenklassifikation (welche Felder beim Anlegen vorliegen).
