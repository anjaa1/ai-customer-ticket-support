# Vertiefung Severity

## Ergebnis
Offen.

## Problemstellung
Kritische Fehler wie Ausfälle oder Datenverlust gehen in der Masse neuer Tickets unter und werden zu spät bearbeitet.

## Ziel
Wir zeigen, wie gut sich die Severity eines Bugs aus Titel und Beschreibung beim Anlegen vorhersagen lässt. Daraus entsteht eine Prüfliste: Mutmaßlich kritische Bugs stehen oben, ein Mensch entscheidet. Erfolg messen wir an den Fehlerkosten je 100 Bugs und am Anteil erkannter kritischer Bugs, wenn 5 % der Tickets markiert werden.

## Ausgangspunkt
Spike, Aufgabe D2, 1.000 Test-Bugs aus 2021:

- Ohne KI (Mehrheitsklasse): Fehlerkosten 63,2 je 100 Bugs.
- K4 (ordinal): Fehlerkosten 31,6; „kritisch“ AUROC 0,94; 57 % der kritischen Bugs erkannt bei 5 % markiert.
- Lokale LLMs: Fehlerkosten 88,7 (Qwen3 14B).

## Methoden
| Nr. | Methode | Was | Warum | Ergebnis |
|---|---|---|---|---|
| 01 | Baseline | R, K1, K4 nachgerechnet; E2 und S1 aus dem Spike übernommen | Vergleichswert | K4: Fehlerkosten 31,6 |

## Grenzen und offene Punkte
- Die Kostenmatrix ist eine Annahme (Severity zu niedrig: 5 bzw. 2 je Stufe; zu hoch: 0,5).
- Ideen: Konfidenzintervalle (V9 als Vorlage), Schwelle der Prüfliste, Fehleranalyse übersehener kritischer Bugs, Prototyp.
