# Vertiefung Priorität

## Ergebnis
Die Priorität hängt fast nur an einem Signal außerhalb des Tickets: der Zahl verknüpfter Support-Fälle. Mit den Signalen der ersten 48 Stunden sinken die Fehlerkosten von 52,5 (nur Text) auf 38,5 je 100 Bugs (KI95 35,6–41,7), im Testjahr 2020 um 17,6 Punkte. Der Impact-Score (UIS) bringt zusätzlich nichts. Das Kriterium für den Piloten sollte relativ formuliert sein, weil sich die Verteilung der Priorität ab 2020 stark Richtung „Low“ verschiebt.

## Problemstellung
Die Priorität entscheidet, was zuerst bearbeitet wird. Von 2015 bis 2021 stehen 30 % der kritischen Fehler (Symptom Severity „Critical“) auf „Low“. Die Priorität richtet sich nach Dingen, die nicht im Ticket stehen: Atlassian definiert sie seit 2016 als relative Priorität nach der Auswirkung auf alle Kunden, nicht mehr als Schwere im Einzelfall (siehe Quellen).

## Ziel
Wir zeigen, ab welchem Zeitpunkt und mit welchen Signalen aus anderen Systemen die Priorität vorhersagbar wird. Daraus leiten wir einen Integrationspiloten mit messbarem Kriterium ab. Erfolg messen wir an den Fehlerkosten je 100 Bugs und an der Erkennung „dringend“ (Highest, High) als AUROC.

## Ausgangspunkt
Spike, Aufgabe D1:

- Nur aus dem Text (1.000 Test-Bugs): kein Verfahren besser als „immer Low“ (Fehlerkosten 49,8 je 100 Bugs).
- Mit Kontext (V14, V17; ganzer Test-Split 2021, LightGBM): nur Text 52,5; mit Signalen beim Anlegen 41,0; nach 7 Tagen 33,8; Endstand 29,7. Laut Spike stärkste Signale: verknüpfte Support-Fälle und Impact-Score (UIS).

## Methoden
Alle Werte: Fehlerkosten je 100 Bugs, kostenoptimal (niedriger ist besser). 01 auf der Stichprobe (1.000 Bugs), 02–04 auf dem ganzen Test-Split 2021 (5.103 Bugs) wie V14/V17.

| Nr. | Methode | Was | Warum | Ergebnis |
|---|---|---|---|---|
| 01 | Baseline | R, K1, K4 aus dem Text nachgerechnet; V14 und V17 aus dem Spike eingelesen | Vergleichswert | R 49,8 und K4 52,8 wie im Spike; K1 52,6 (Spike 51,7, siehe Hinweis in `vertiefung/README.md`) |
| 02 | Frühsignale nach 48 h | V17 parametrisiert (`signale.py`), Zeitpunkte 0, 24, 48, 168 h | Der Pilot braucht einen Zeitpunkt, an dem die Priorität noch etwas nützt | Nur Kontext: 42,3 / 40,3 / 39,3 / 35,1 (0/24/168 h exakt wie V17). Text + Kontext: 42,3 / 39,6 / **38,5** / 33,0 |
| 03 | Welche Signale tragen? | Ablation nach 48 h: Text + je ein Signal; Text + alle ohne je eines | Die LightGBM-Wichtigkeit (Anzahl Splits) im Spike ist kein Maß für den Nutzen | Support-Fälle allein: 40,1; ohne Support-Fälle: 44,0. UIS, Severity und Aktivität (Links, Anhänge, Kommentare) bringen neben den Support-Fällen nichts (38,5 / 38,7 / 37,5 ohne sie) |
| 04 | Robustheit | Bootstrap (2.000×) mit gepaarten Differenzen; 5 Seeds; zweiter Testzeitraum (Training 2015–2018, Kalibrierung 2019, Test 2020) | Ist die Verbesserung echt, und gilt sie auch in einem anderen Jahr? | 48 h gegen nur Text: −14,0 (KI95 −16,9 bis −11,3); 48 h gegen 0 h: −3,7 (−5,5 bis −2,0). Test 2020: nur Text 67,7, Text + Kontext 50,1, Differenz −17,6 (−20,6 bis −14,7) |

Weitere Werte aus 02 (Text + Kontext, AUROC „dringend“): 0 h 0,777; 24 h 0,802; 48 h 0,810; 168 h 0,853; nur Text 0,664.

## Befunde

1. **Ein Signal reicht fast.** Die Zahl der verknüpften Support-Fälle trägt den Großteil. Text + Support-Fälle (40,1) ist nicht signifikant schlechter als Text + alle Signale (38,5; Differenz 1,6, KI95 −0,3 bis 3,5). Für den Piloten heißt das: Zuerst das Support-System anbinden, CRM und Monitoring sind zweitrangig.
2. **Der UIS hilft nicht zusätzlich.** Im Spike hatte er die meisten Splits, doch ohne ihn bleibt das Ergebnis gleich (38,5). Atlassian berechnet den UIS unter anderem aus der Zahl betroffener Nutzer und den gemeldeten Support-Tickets. Er enthält also großteils dieselbe Information wie die Support-Fälle.
3. **48 Stunden sind ein guter Kompromiss.** Gegenüber dem Eingang (0 h) sinken die Kosten signifikant um 3,7 Punkte; nach 7 Tagen um weitere 5,6, aber dann ist die Woche vorbei.
4. **Das Ziel verschiebt sich.** Anteil „Low“ an den Bugs: 2015–2018 rund 61 %, 2019 70 %, 2020 86 %, 2021 87 %. Absolute Fehlerkosten sind deshalb zwischen Jahren nicht vergleichbar: Dasselbe Modell erreicht 38,5 im Test 2021 und 50,1 im Test 2020. Die Verbesserung gegenüber „nur Text“ ist dagegen in beiden Jahren stabil (−14,0 und −17,6).
5. **Folge für das Go/No-Go:** „Fehlerkosten unter 40“ ist zu knapp (KI95 bis 41,7) und hängt vom Jahr ab. Robuster ist ein relatives Kriterium, z. B. mindestens 10 Punkte unter dem Text-Modell auf denselben Tickets.

## Grenzen und offene Punkte
- Die Frühsignale sind aus der Änderungshistorie rekonstruiert (`signale.py`, übernommen aus `spike/src/triage/s07_folgeversuche_2.py`, Funktion `v17`). Ungeprüft gegen echte Zeitreihen.
- Wie Atlassian den UIS genau berechnet, ist nicht veröffentlicht; die Faktoren stehen in der Bug-Fixing-Policy (Quellen).
- Warum der Anteil „Low“ ab 2020 steigt, ist ungeklärt. Mögliche Ursache: geänderte Praxis bei Atlassian. Prüfen, wenn Zeit bleibt.
- Text + Kontext weicht bei 0 und 24 h um bis zu 1,3 Punkte von V17 ab (nur Kontext stimmt exakt). Vermutlich dieselbe Ursache wie bei K1 (Textmerkmale je nach Bibliotheksversion).
- Die Seeds streuen nicht, weil LightGBM hier ohne Zufallsstichproben trainiert. Der Seed-Test sagt also nichts über Robustheit; aussagekräftig sind Bootstrap und der zweite Testzeitraum.
- Support-Fälle im öffentlichen Tracker sind Verweise auf Atlassians eigenes Support-System. Beim Kunden muss es ein vergleichbares Feld geben (Pilot-Design, Paket D3).

## Ausführen
Wie in `vertiefung/README.md`. Laufzeit: 01 ca. 30 s, 02 ca. 2 min, 03 ca. 3 min, 04 ca. 4 min.

## Quellen
- Atlassian Blog (26.08.2016): [Realigning priority categorization in our public bug repository](https://www.atlassian.com/blog/development/realigning-priority-categorization-public-bug-repository). Priorität = relative Priorität nach Auswirkung auf alle Kunden; neues Feld Symptom Severity.
- Atlassian Bug-Fixing-Policy, z. B. [Bitbucket Server](https://confluence.atlassian.com/bitbucketserver090/bug-fixing-policy-1431769978.html): UIS „takes into account the number of affected users, the severity of the issue, recent interest, and the percentage of users affected per instance“.
- [Atlassian Community: JIRA UIS](https://community.atlassian.com/t5/Jira-Software-questions/JIRA-UIS/qaq-p/701201): Atlassian veröffentlicht die Gewichtung nicht.
