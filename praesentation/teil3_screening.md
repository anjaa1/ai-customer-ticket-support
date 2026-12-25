# Teil 1/3 · Teilaufgaben und Screening · Folienkern Rolle A

Stand 2026-12-17. Folien `teilaufgaben`, `screening`. Die Einordnung 3 + 2 + 4 bleibt wie in der Vorlage; abweichende Befunde stehen in `widersprueche.md` (W25, W30).

## Folie `teilaufgaben` (~1 Min.)

**Kernsatz:** Aus drei Zielen werden neun prüfbare Teilaufgaben

**Inhalt:**
- Klassifizieren: E1 Ticket-Typ · E2 Rückfrage · E3 Duplikat
- Priorisieren: D1 Priorität · D2 Severity · D3 Relevanz
- Routen: R1 Produkt · R2 Komponente · R3 Bearbeiter
- Jede Teilaufgabe hat ein Label im Datensatz und dieselbe Bewertung: Training 2015–2019, Kalibrierung 2020, Test 2021.
- Daher: Jede Idee ist an denselben Daten mit derselben Kostenmatrix vergleichbar.

**Grafik-Idee:** Die drei Karten der Folie `idee`, jetzt je in drei Teilaufgaben aufgeteilt.

**Sprechernotiz:** Wir haben jedes Ziel in drei Fragen zerlegt, für die der Datensatz eine Antwort enthält. Damit ist jede Teilaufgabe ein Klassifikationsproblem mit Label. Alle neun bewerten wir gleich: zeitlicher Split und Fehlerkosten je 100 Tickets. Bevor wir prüfen, welche davon KI kann, ein Blick auf die Daten.

**Zahlen-IDs:** SPLIT

**Quellen:** `docs/plan_teilaufgaben.md` Abschn. 2; Kaufman et al. (2012), Q10 (zeitlicher Split gegen Leakage); Guo et al. (2017), Q9 (Temperature Scaling auf der Kalibrierung 2020)

## Folie `screening` (~4 Min.)

**Kernsatz:** Drei Prüffragen trennen: 3 Quick Wins, 2 Piloten, 4 verworfen

**Inhalt:**

| Teilaufgabe | Antwort im Ticket? | Verlässliches Label? | Lohnt der Aufwand? | Ergebnis |
|---|---|---|---|---|
| Severity (D2) | ja: FK 62,6 → 33,1 | ja | ja | Quick Win · Vertiefung |
| Grobes Routing (R1) | ja: 81 % richtig | ja | ja | Quick Win |
| Ähnliche Tickets (E3) | teilweise: 55 % Top 5 | ja | ja, kleiner Hebel | Quick Win |
| Priorität (D1) | nein: Text 53,1 ≈ „immer Low“ 50,9 | ja | ja | Pilot · Vertiefung |
| Komponente (R2) | teilweise: 80 % Top 3 | ja | ja: 40,2 Korrekturen je 100 | Pilot |
| Ticket-Typ (E1) | steht schon drin: 60 % von Bearbeitern | ja | nein | verworfen · Vertiefung |
| Rückfrage (E2) | teilweise: AUROC 0,63 | nein: 13 von 40 | – | verworfen |
| Bearbeiter (R3) | nein: 40 % richtig | – | – | verworfen |
| Relevanz (D3) | nein: kein Modell schlägt die Mehrheit | nein | – | verworfen |

- Daher: Wir vertiefen je Ergebnis eine Teilaufgabe: Severity, Priorität, Ticket-Typ.

**Grafik-Idee:** Tabelle mit Ampelfarben je Zelle; die drei Vertiefungen hervorgehoben. „–“ = nicht weiter geprüft.

**Sprechernotiz:** Die erste Frage prüft, ob die Antwort beim Eingang im Ticket steht. Die zweite, ob das Label im Datensatz stimmt; bei Rückfragen trifft das nur in 13 von 40 Fällen zu. Die dritte, ob der Hebel den Aufwand trägt; beim Ticket-Typ nicht, weil 60 % der Tickets von Bearbeitern selbst stammen. Daraus ergeben sich 3 Quick Wins, 2 Piloten und 4 verworfene Ideen. Diese drei sehen wir uns genauer an.

**Zahlen-IDs:** SEV-K4-VOLL, ROUT-GROB, DUP-TOP5, PRIO-TEXT, PRIO-LOW-VOLL, KOMP-TOP3, IST-KOMP, DATA-KONTO, RUECK-AUROC, RUECK-PRAEZ, BEARB-K1, REL-FK

**Quellen:** Elkan (2001), Q8 (kostensensitive Bewertung); Herzig et al. (2013), Q17 (Tracker-Labels sind Näherungen); `spike/BEFUNDE.md`

**Begründung je Kategorie (für Rückfragen):**
- Quick Win: Die Information steht beim Eingang im Text, das Label ist geprüft, und ein Fehler kostet wenig, weil ein Mensch nachsteuert. Beleg: SEV-K4-VOLL, ROUT-GROB-AUTO, DUP-TOP5.
- Pilot: Das Label taugt, aber die Information fehlt im Text; sie liegt in angebundenen Systemen (Support-Fälle, Ticket-Historie). Beleg: PRIO-48H-DIFF, KOMP-LLM.
- Verworfen: Entweder fehlt ein verlässliches Label (E2, D3), oder die Antwort steht schon im Ticket (E1), oder die Entscheidung hängt an Daten außerhalb des Trackers (R3, D3). Beleg: RUECK-PRAEZ, DATA-KONTO, BEARB-K1, REL-FK.
