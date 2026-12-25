# Teil 7 · Backup · Folienkern Rolle A

Stand 2026-12-17. Folien `backup`, `b_routing`, `b_aehnlich`, `b_komponente`, `b_rueckfrage`, `b_bearbeiter`, `b_relevanz`. Nur bei Rückfragen zeigen. Alle Werte aus dem Spike (S1000), wenn nicht anders angegeben.

## Folie `backup`

**Kernsatz:** Die sechs übrigen Teilaufgaben

**Inhalt:**
- Für Rückfragen: was das Screening zu jeder nicht vertieften Idee ergeben hat
- Daher: Jede Einordnung hat eine Zahl oder einen benannten Grund.

**Grafik-Idee:** Trennfolie.

**Sprechernotiz:** Trennfolie. Danach je eine Folie zu den sechs Teilaufgaben, die wir nicht vertieft haben.

**Zahlen-IDs:** keine · **Quellen:** keine

## Folie `b_routing` · Quick Win

**Kernsatz:** Grobes Routing: 78 % der Tickets laufen automatisch

**Inhalt:**
- 81 % richtig bei der Grobzuordnung (Jira-Familie oder anderes Produkt)
- 78 % automatisch, davon 88 % richtig; unsichere Fälle gehen an einen Menschen
- Fehlerkosten mit Mensch 16,2 je 100 Tickets
- Feinzuordnung innerhalb der Familie: 63 %; nur als Vorschlag
- Fußnote: TF-IDF + logistische Regression, Training 2015–2019, Test 2021, Text beim Anlegen; Schwelle auf der Kalibrierung 2020 bestätigt. Messungen über 2018–2021 mit Endtext ergeben 84–89 %.
- Daher: Routing nur dort automatisieren, wo heute niemand vorsortiert.

**Grafik-Idee:** Balken „automatisch richtig / automatisch falsch / an Mensch“.

**Sprechernotiz:** Die Grobzuordnung trifft 81 %, die Feinzuordnung nur 63 %, weil Firmenwissen über Produktgrenzen fehlt. Ab einer Konfidenz von 0,725 entscheidet das Modell 78 % allein. Andere Messungen im Team kommen auf 84 bis 89 %, testen aber auf 2018 bis 2021 mit dem Endtext. Heute wählen die Meldenden die Familie zu 96 % richtig; das Modell lohnt daher im Kundenkanal ohne Vorsortierung.

**Zahlen-IDs:** ROUT-GROB, ROUT-GROB-AUTO, ROUT-GROB-AUTO-RICHTIG, ROUT-GROB-FK, ROUT-FEIN, ROUT-OLI-GROB, ROUT-MARC, IST-FAMILIE

**Quellen:** Geifman & El-Yaniv (2017), Q13 (selektive Klassifikation); Kaufman et al. (2012), Q10 (Leakage durch Endtext)

## Folie `b_aehnlich` · Quick Win

**Kernsatz:** Ähnliche Tickets: kleiner Hebel, ab dem ersten Tag nutzbar

**Inhalt:**
- 55 % Top 5: Das Original steht unter den fünf ähnlichsten Tickets
- 65 % Top 10
- Heute im Median 15,3 Tage, bis ein Duplikat erkannt ist; nur 21 % am ersten Tag
- Nutzen 124 € pro Monat bei 1.106 Tickets
- Daher: Das System schlägt vor, die Bearbeiter entscheiden.

**Grafik-Idee:** Zeitachse „heute 15 Tage“ gegen „Vorschlag beim Eingang“.

**Sprechernotiz:** Ein nachtrainierter Cross-Encoder findet das Original in 55 % der Fälle unter den ersten fünf Vorschlägen. Heute dauert es im Median 15 Tage, bis ein Duplikat auffällt. Der Hebel ist klein, weil nur 3,9 von 100 Tickets Duplikate sind. Ein LLM mit 8 Mrd. Parametern ist kaum besser (56 %).

**Zahlen-IDs:** DUP-TOP5, DUP-TOP10, DUP-LLM, IST-DUP-TAGE, IST-DUP-TAG1, IST-DUPLIKAT, BC-HEBEL-DUP

**Quellen:** `spike/work/results/zusammenfassung.md` E3 (`llm@qwen3-8b` R@5 0,563)

## Folie `b_komponente` · Pilot

**Kernsatz:** Komponente: aus dem Text nur Vorschläge, mit Kontext doppelt so gut

**Inhalt:**
- 80 % Top 3 aus dem Text
- LLM ohne / mit 10 ähnlichen alten Tickets: 24 → 49 %
- 40,2 Korrekturen der Komponente je 100 Tickets, der größte Posten der Handarbeit
- Go: Top-1 ≥ 65 %, Top-3 ≥ 90 % · No-Go: Top-3 < 85 %
- Daher: Zuständigkeitsregeln und Ticket-Historie gehören in den Pilot.

**Grafik-Idee:** Zwei Balken 24 % und 49 %; Linie bei 65 %.

**Sprechernotiz:** Die Komponente ist der größte manuelle Posten mit 40 Korrekturen je 100 Tickets. Aus dem Text allein liegt die richtige Komponente in 80 % der Fälle unter den ersten drei. Ähnliche alte Tickets verdoppeln die Trefferquote eines LLM. Zuständigkeitsregeln und interne Doku konnten wir nicht testen; sie sind Teil des Piloten.

**Zahlen-IDs:** KOMP-TOP3, KOMP-LLM, IST-KOMP, PILOT-KOMP-GO, BC-POT-KOMP

**Quellen:** `spike/work/results/zusammenfassung.md` R2; D `teil5_pilot_design.md` Folie 2

## Folie `b_rueckfrage` · verworfen

**Kernsatz:** Rückfrage-Bedarf: Es fehlt ein verlässliches Label

**Inhalt:**
- AUROC 0,63 aus dem Text
- Handprüfung: nur 13 von 40 markierten Fällen sind echte Rückfragen
- 9,6 Rückfragen je 100 Tickets
- Daher: Vor jedem Modell braucht es ein von Hand bewertetes Label.

**Grafik-Idee:** 40 Punkte, 13 davon hervorgehoben.

**Sprechernotiz:** Ob nachgefragt wird, leiten wir aus Kommentaren ab. Die Handprüfung zeigt: Zwei Drittel dieser Labels sind keine echten Rückfragen. Mit diesem Label ist keine faire Messung möglich. Ein LLM-Vollständigkeitscheck setzt eine Handbewertung voraus.

**Zahlen-IDs:** RUECK-AUROC, RUECK-PRAEZ, IST-RUECKFRAGE

**Quellen:** B `KORREKTURLISTE.md` K3

## Folie `b_bearbeiter` · verworfen

**Kernsatz:** Zuweisung an Personen braucht Daten, die nicht im Ticket stehen

**Inhalt:**
- Aus dem Text: 40 % richtig, 64 % unter den Top 3
- Es fehlen Kapazität, Urlaub und Fähigkeiten der Personen
- Alternative: Zuweisung auf Team-Ebene über die Komponente
- Daher: Wenn überhaupt, dann als Vorschlag auf Team-Ebene.

**Grafik-Idee:** drei Symbole für fehlende Daten (Kalender, Auslastung, Skills).

**Sprechernotiz:** Der Spike hat die Zuweisung gemessen: Das Text-Modell trifft 40 %. Wer ein Ticket übernimmt, hängt an Auslastung und Erfahrung, nicht am Text. Diese Daten liegen nicht im Tracker. Die Komponente ist der bessere Hebel, weil sie das Team bestimmt.

**Zahlen-IDs:** BEARB-K1, BEARB-FK

**Quellen:** Anvik et al. (2006), Q16 (Zuweisung aus der Historie)

## Folie `b_relevanz` · verworfen

**Kernsatz:** Relevanz von Wünschen braucht Kunden- und Nutzungsdaten

**Inhalt:**
- Kein Modell schlägt die Mehrheitsregel (11,8 Fehlerkosten je 100)
- Votes und Watches zeigen nur die lauten Nutzer
- Es fehlt, wer den Wunsch hat: Kundenzahl, Vertragsstufe, Nutzung
- Alternative für einen späteren Durchlauf: Wünsche bündeln und mit CRM-Daten gewichten
- Daher: Relevanz bleibt eine Entscheidung des Produktmanagements.

**Grafik-Idee:** Balken Mehrheitsregel gegen bestes Modell, gleich hoch.

**Sprechernotiz:** Der Spike hat die Relevanz gemessen; kein Verfahren ist besser als „immer nicht relevant“. Wie wichtig ein Wunsch ist, entscheidet sich an Kunden und Produktstrategie. Diese Daten stehen nicht im Ticket. Ähnliche Wünsche zu bündeln, ist eine Idee für den nächsten Durchlauf.

**Zahlen-IDs:** REL-FK

**Quellen:** `spike/work/results/zusammenfassung.md` D3
