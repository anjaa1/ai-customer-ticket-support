# Business Case · Rechenweg

Stand 2026-12-17 · Status `vorläufig` (hängt an W2, W25, W26, W30). Skript: `nachrechnung/business_case.py`, Ergebnis: `nachrechnung/business_case.json`. Zahlen-IDs verweisen auf `zahlen.md`, Quellen-Nummern auf `quellen.md`.

## Ergebnis

Die drei Quick Wins sparen 0,91 € je Ticket. Die laufenden Kosten liegen bei 1.284 € im Monat. Damit lohnen sich die Quick Wins ab 1.416 Tickets im Monat (BC-BREAKEVEN). Das Volumen liegt bei 1.106 (IST-VOLUMEN). Bei diesem Volumen fehlen 281 € im Monat.

Mit dem Komponenten-Pilot sinkt der Break-even auf 527 Tickets im Monat, wenn der Pilot sein Go-Kriterium erreicht (BC-BREAKEVEN-KOMP). Der alte Wert 711 (BC-ALT-BREAKEVEN) setzte unbelegte Automatisierungsquoten auf alle Eingriffe an.

## 1 · Eingangsgrößen

### Gemessene Quoten (nur auf ihr Feld)

| Größe | Wert | ID |
|---|---|---|
| Volumen | 1.106 Tickets/Monat | IST-VOLUMEN |
| Anteil Bugs | 47,1 % | IST-BUG-ANTEIL |
| Bugs mit Severity-Label (Test 2021) | 4.020 von 5.103 = 78,8 % | SEV-TRAIN, PRIO-LOW-VOLL (n) |
| Familienwechsel | 3,88 je 100 Tickets | IST-FAMILIE |
| Grobes Routing automatisch | 77,5 % | ROUT-GROB-AUTO |
| davon richtig | 87,6 % | ROUT-GROB-AUTO-RICHTIG |
| Duplikate | 3,9 je 100 Tickets | IST-DUPLIKAT |
| Original unter den Top 5 | 55,2 % | DUP-TOP5 |
| Severity: Ersparnis K4 gegen „immer Minor“ | 29,5 KE je 100 Bugs (62,6 → 33,1) | SEV-S-ERSPARNIS, SEV-K4-VOLL |

### Euro-Sätze und Annahmen

| Größe | Basis | Spanne | Herkunft |
|---|---|---|---|
| Stundensatz | 58,5 €/h | 29,25–117 (halb/doppelt) | Destatis, Arbeitskosten je geleistete Stunde, Abschnitt J, 2025 (Q3). Keine Vollkosten: Arbeitsplatz und Overhead fehlen. |
| Minuten je Triage-Eingriff | 6 min | 3–12 | `Annahme` (Notebook 12, Spanne dort 3–15). Die Literaturrecherche fand keinen Messwert, nur Einzelberichte (`quellen.md`, Hinweise). |
| Minuten je Duplikat | 10 min | 5–20 | `Annahme` (Notebook 12) |
| Minuten, um Top-5-Vorschläge anzusehen | 0,1 min je Ticket | 0–0,3 | `Annahme`: Die Vorschläge erscheinen bei jedem neuen Ticket; 6 s Blick. |
| 1 KE | 6 min × 58,5 €/h = 5,85 € | mit Minuten und Satz | `Annahme`: Anker c_H = 1 KE = eine menschliche Prüfung (C1 Abschn. 3, Arbeitsplan Schritt 5.3). Die Gewichte der Kostenmatrix bleiben unverändert. |
| Betrieb | 35,99 €/Monat | halb/doppelt | Hetzner CPX32, 4 vCPU, 8 GB, zzgl. USt., abgerufen 2026-12-17 (Q19). Alle Quick Wins laufen auf CPU. |
| Wartung, Monitoring, Nachtraining | 8 h/Monat | 4–16 | `Annahme` |
| Einführung (Integration, Schattenbetrieb, Schulung) | 60 PT = 28.080 € | 30–120 PT | `Annahme`; über 36 Monate abgeschrieben (Notebook 12) |
| Variable Kosten je Ticket | 0 € | – | CPU-Modelle auf eigener VM; keine API-Kosten |

## 2 · Nutzen je Ticket

Jeder Hebel wirkt nur auf sein Feld. Kein Hebel zählt doppelt.

| Hebel | Rechnung | €/Ticket |
|---|---|---|
| Grobes Routing | 0,0388 × 0,775 × 0,876 × 6 min × 0,975 €/min | 0,154 |
| Ähnliche Tickets | (0,039 × 0,552 × 10 min − 0,1 min) × 0,975 €/min | 0,112 |
| Severity-Prüfliste | 0,471 × 0,788 × 0,295 KE × 5,85 €/KE | 0,640 |
| **Summe** | | **0,907** |

Nicht enthalten: Verzögerung bis zur Bearbeitung, Rückfragen (E2 verworfen, W8), Komponente und Priorität (Piloten, Abschnitt 5).

## 3 · Kosten und Break-even

| Posten | €/Monat |
|---|---|
| Betrieb | 36 |
| Wartung 8 h × 58,5 € | 468 |
| Einführung 28.080 € / 36 | 780 |
| **Summe** | **1.284** |

Break-even = 1.284 € / 0,907 €/Ticket = **1.416 Tickets/Monat**. Netto bei 1.106 Tickets: 1.003 − 1.284 = −281 €/Monat.

## 4 · Sensitivität

| Fall | €/Ticket | Kosten/Monat | Break-even | unter 1.106? |
|---|---|---|---|---|
| Basis | 0,91 | 1.284 | 1.416 | nein |
| Stundensatz halb (29,25 €/h) | 0,45 | 660 | 1.456 | nein |
| Stundensatz doppelt (117 €/h) | 1,81 | 2.532 | 1.396 | nein |
| Minuten halb | 0,41 | 1.284 | 3.174 | nein |
| Minuten doppelt | 1,91 | 1.284 | 672 | ja |
| Kosten halb (4 h, 30 PT) | 0,91 | 642 | 708 | ja |
| Kosten doppelt (16 h, 120 PT) | 0,91 | 2.568 | 2.833 | nein |
| ungünstigstes C1-Szenario (S1, Schaden halbiert) | 0,48 | 1.284 | 2.693 | nein |
| Vorschläge ansehen 0,3 min | 0,71 | 1.284 | 1.804 | nein |
| ohne Severity | 0,27 | 1.284 | 4.818 | nein |

Der Stundensatz verschiebt den Break-even kaum, weil Nutzen und Wartung im selben Satz rechnen. Den Break-even bestimmen die Minuten je Eingriff und die Einführungskosten. Ohne Severity trägt sich der Business Case erst ab 4.818 Tickets.

## 5 · Piloten als Potenzial (nicht im Basisfall)

| Pilot | Rechnung | €/Ticket | Break-even mit Quick Wins |
|---|---|---|---|
| Komponente | 0,402 × 0,65 (Zielwert, `Annahme` D3) × 6 min × 0,975 €/min | 1,53 | 527 |
| Priorität | 0,471 × 0,141 KE × 5,85 €/KE (PRIO-48H-DIFF, gegen Text-Modell) | 0,39 | 455 (beide Piloten) |

`Annahme`: Die Piloten laufen auf derselben VM und mit derselben Wartung. Der Komponenten-Nutzen setzt das Go-Kriterium Top-1 ≥ 65 % voraus; gemessen sind bisher 52 % (KOMP-LAYA).

## 6 · Empfehlung zu W30 (2026-12-17)

Rolle A empfiehlt, Anja hat angenommen (Team-Abstimmung offen): Einführung auf 30 PT begrenzen. Laufende Kosten dann 36 + 468 + 390 = 894 €/Monat, Break-even 894 / 0,907 = **986 Tickets/Monat**, netto +109 €/Monat bei 1.106 Tickets. Wirtschaftliches Go nach dem Schattenbetrieb: gemessene Minuten je Eingriff ≥ 5,4 (Skript `go_mindestminuten_je_eingriff`). Bleibt der Severity-Nutzen gegen die heutige Einstufung unter dem Wert gegen „immer Minor“ (W26), steigt die Mindestzeit.

## 7 · Abweichung zum alten Break-even 711

Notebook 12 rechnet 3,30 € je Ticket und 2.333 € Fixkosten im Monat (Skript reproduziert: 711).

| Posten | Notebook 12 | hier | Grund |
|---|---|---|---|
| Triage | 2,62 €: 60 % aller 67,2 Eingriffe | 0,15 € Routing + 0,64 € Severity | 60 % ist nicht gemessen. Komponente (40,2) und Priorität (13,5) sind Piloten, nicht Quick Wins. |
| Rückfragen | 0,47 €: 30 % der 9,6 | 0 € | E2 verworfen; das Label ist zu ⅔ Rauschen (W8). |
| Duplikate | 0,21 €: 50 % von 3,9 | 0,11 € | gemessen 55,2 %, abzüglich Zeit für das Ansehen der Vorschläge |
| Stundensatz | 65 €/h | 58,5 €/h | Destatis statt Annahme |
| Fixkosten | 1.500 € + 833 € | 504 € + 780 € | VM-Preis statt Pauschale; Einführung in Personentagen |

Der Break-even steigt, weil der Nutzen je Ticket von 3,30 € auf 0,91 € fällt. Die niedrigeren Kosten gleichen das nicht aus.
