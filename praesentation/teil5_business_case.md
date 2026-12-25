# Teil 5 · Business Case · Folienkern Rolle A

Stand 2026-12-17 · Status `vorläufig` (W2, W25, W26); W30 mit Empfehlung „schlank starten“ beantwortet (Anja, 2026-12-17; Team-Abstimmung offen). Rechenweg: `business_case_rechnung.md`. Zahlen-IDs: `zahlen.md`.

## Folie `businesscase` (~1,5 Min.)

**Kernsatz:** Quick Wins tragen sich ab 1.416 Tickets, mit Kontext ab 527

**Inhalt:**

| Hebel | Gemessen | Nutzen pro Monat |
|---|---|---|
| Grobes Routing | 78 % automatisch, davon 88 % richtig | 170 € |
| Severity-Prüfliste | Fehlerkosten 62,6 → 33,1 je 100 Bugs | 708 € |
| Ähnliche Tickets | Original bei 55 % unter den Top 5 | 124 € |

- Nutzen **1.003 €** gegen Kosten 1.284 € pro Monat bei 1.106 Tickets (60 PT Einführung)
- Einführung auf 30 PT begrenzt: Kosten 894 €, Break-even 986
- Mit Komponenten-Pilot (Zielwert 65 %): Break-even 527
- Daher: Schlank einführen und die Minuten je Eingriff messen (Go ab 5,4 min).

**Grafik-Idee:** Linien „Nutzen“ und „Kosten“ über dem Volumen 0–3.000 Tickets pro Monat. Schnittpunkte bei 1.416 (Quick Wins, 60 PT), 986 (Quick Wins, 30 PT) und 527 (mit Pilot). Senkrechte Linie bei 1.106 (heute).

**Sprechernotiz:** Wir bewerten nur gemessene Quoten, jede auf ihrem Feld. Eine Kosteneinheit setzen wir gleich einer menschlichen Prüfung von 6 Minuten zu 58,5 € je Stunde. Die drei Quick Wins sparen 0,91 € je Ticket; Einführung, Wartung und Betrieb kosten 1.284 € im Monat. Bei 60 Personentagen Einführung fehlen damit 281 € im Monat; mit 30 Personentagen bleiben 109 € übrig, Break-even 986. Erreicht der Komponenten-Pilot sein Go-Kriterium, liegt der Break-even bei 527 Tickets.

**Zahlen-IDs:** BC-NUTZEN-TICKET, BC-HEBEL-ROUTING, BC-HEBEL-SEV, BC-HEBEL-DUP, BC-NUTZEN-MONAT, BC-KOSTEN-MONAT, BC-BREAKEVEN, BC-BREAKEVEN-SCHLANK, BC-NETTO-SCHLANK, BC-GO-MINUTEN, BC-BREAKEVEN-KOMP, IST-VOLUMEN, ROUT-GROB-AUTO, ROUT-GROB-AUTO-RICHTIG, SEV-K4-VOLL, DUP-TOP5, BC-STUNDENSATZ, BC-KE-EURO

**Quellen:** Destatis (2026), Q3; Hetzner (o. J.), Q19; Sculley et al. (2015), Q14 (Wartung gehört in die Gesamtkosten); Annahmen in `business_case_rechnung.md` Abschn. 1.

## Backup-Folie `b_businesscase` (Sensitivität, bei Rückfrage)

**Kernsatz:** Minuten und Einführungskosten bestimmen den Break-even, nicht der Stundensatz.

**Inhalt:**

| Fall | Break-even (Tickets/Monat) |
|---|---|
| Basis | 1.416 |
| Stundensatz halb / doppelt | 1.456 / 1.396 |
| Minuten halb / doppelt | 3.174 / 672 |
| Kosten halb / doppelt | 708 / 2.833 |
| nur Einführung 30 PT (Empfehlung) | 986 |
| C1-Szenario S1 (Schaden halbiert) | 2.693 |

- Daher: Im Schattenbetrieb die Minuten je Eingriff messen, bevor die Einführung startet.

**Grafik-Idee:** Tornado-Diagramm um 1.416, senkrechte Linie bei 1.106.

**Sprechernotiz:** Der Stundensatz wirkt auf Nutzen und Wartung gleich und verschiebt den Break-even kaum. Halbieren sich die Minuten je Eingriff, steigt er auf 3.174 Tickets. Halbieren sich die Einführungskosten, fällt er auf 708. Die Minuten je Eingriff sind nicht gemessen; die Literatur liefert keinen Wert. Deshalb misst der Schattenbetrieb sie zuerst.

**Zahlen-IDs:** BC-BREAKEVEN, BC-BREAKEVEN-SCHLANK, BC-SENS-SATZ, BC-SENS-MIN, BC-SENS-KOSTEN, BC-SENS-C1, IST-VOLUMEN

**Quellen:** `nachrechnung/business_case.json` · `sensitivitaet`; Q3

## Abweichung zur Vorlage

- Vorlage nennt „Fehlerkosten 63,2 → 31,6“ (S1000). Der Business Case rechnet mit der vollen Testmenge 62,6 → 33,1, weil das Volumen alle Bugs betrifft (W2).
- Vorlage nennt Break-even „~711“. Neu 1.416; Begründung in `business_case_rechnung.md` Abschn. 6.
- Der Befund „Quick Wins tragen sich bei 60 PT Einführung nicht allein“ ändert die Story (W30). Folgerung (von Anja angenommen, Team-Abstimmung offen): Einführung auf 30 PT begrenzen, Minuten im Schattenbetrieb messen, Wert über die Piloten mit Kontext.
