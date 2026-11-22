# Vertiefung Priorität

## Ergebnis
Offen.

## Problemstellung
Die Priorität entscheidet, was zuerst bearbeitet wird. Im Datensatz stehen 30 % der kritischen Fehler auf „Low“. Die Priorität richtet sich nach Dingen, die nicht im Ticket stehen: betroffene Kunden, Verträge, Roadmap.

## Ziel
Wir zeigen, ab welchem Zeitpunkt und mit welchen Signalen aus anderen Systemen die Priorität vorhersagbar wird. Daraus leiten wir einen Integrationspiloten mit messbarem Kriterium ab. Erfolg messen wir an den Fehlerkosten je 100 Bugs und an der Erkennung „dringend“ (Highest, High) als AUROC.

## Ausgangspunkt
Spike, Aufgabe D1:

- Nur aus dem Text (1.000 Test-Bugs): kein Verfahren besser als „immer Low“ (Fehlerkosten 49,8 je 100 Bugs).
- Mit Kontext (V14, V17; ganzer Test-Split 2021, LightGBM): nur Text 52,5; mit Signalen beim Anlegen 41,0; nach 7 Tagen 33,8; Endstand 29,7. Stärkste Signale: verknüpfte Support-Fälle und Impact-Score (UIS).

## Methoden
| Nr. | Methode | Was | Warum | Ergebnis |
|---|---|---|---|---|
| 01 | Baseline | R, K1, K4 aus dem Text nachgerechnet; V14 und V17 aus dem Spike eingelesen | Vergleichswert | R: Fehlerkosten 49,8 |

## Grenzen und offene Punkte
- Die Frühsignale sind aus der Änderungshistorie rekonstruiert (`spike/src/triage/s07_folgeversuche_2.py`, Funktion `v17`). Wie Atlassian den UIS berechnet, ist nicht dokumentiert.
- Ideen: Signale nach 48 Stunden, Wichtigkeit der Signale, Robustheit über mehrere Jahre, Pilot-Design.
