# Teil 4: Vertiefung Priorität (Paket D2)

Entwurf, ca. 7 Minuten, 3 Folien. Alle Zahlen: Fehlerkosten je 100 Bugs (niedriger ist besser), ganzer Test-Split 2021 (5.103 Bugs). Code und Details: `vertiefung/prioritaet/`.

---

## Folie 1: Aus dem Text allein geht es nicht

**Titel:** Die Priorität steht nicht im Ticket

**Inhalt:**
- Kein Verfahren aus dem Spike schlägt „immer Low“ (TF-IDF, ordinales Modell, Sprachmodelle).
- 30 % der kritischen Fehler (2015–2021) stehen auf „Low“.
- Atlassian definiert die Priorität seit 2016 als **relative Priorität nach Auswirkung auf alle Kunden**, die Schwere des Fehlers steht in einem eigenen Feld.

**Grafik:** Balken „immer Low“ 50,9 · „nur Text“ 52,5.

**Sprechertext:**
> Die Priorität entscheidet, was zuerst bearbeitet wird. Wir haben jedes Verfahren aus dem Methodenvergleich darauf angesetzt, und keines war besser als die simple Regel „immer Low“. Der Grund steht in Atlassians eigener Definition: Die Priorität misst, wie viele Kunden betroffen sind. Das steht in keinem Ticket-Text.

---

## Folie 2: Mit Signalen aus dem Support-System wird sie vorhersagbar

**Titel:** Nach 48 Stunden ist ein Großteil erreichbar

**Grafik (Linie oder Balken über die Zeit), Text + Kontext:**

| Zeitpunkt | Fehlerkosten | KI95 |
|---|---|---|
| nur Text | 52,5 | 48,4–56,7 |
| beim Eingang | 42,3 | 39,0–45,7 |
| nach 24 h | 39,6 | |
| **nach 48 h** | **38,5** | **35,6–41,7** |
| nach 7 Tagen | 33,0 | 30,5–35,7 |

„Dringend“ (Highest, High) erkennen: AUROC 0,66 → 0,81 nach 48 h.

**Kernaussage:** −14 Punkte gegenüber nur Text (KI95 −16,9 bis −11,3). Im Testjahr 2020 −17,6.

**Sprechertext:**
> Wir haben rekonstruiert, was das Support-System zu jedem Zeitpunkt über ein Ticket wusste. Schon beim Eingang sinken die Fehlerkosten um zehn Punkte, nach 48 Stunden um vierzehn. Das ist statistisch abgesichert und gilt auch, wenn wir ein anderes Jahr als Test nehmen.

---

## Folie 3: Ein Signal reicht fast

**Titel:** Entscheidend sind die verknüpften Support-Fälle

**Grafik (Balken, nach 48 h):**

| Modell | Fehlerkosten |
|---|---|
| nur Text | 52,5 |
| Text + Impact-Score (UIS) | 49,4 |
| Text + Aktivität (Links, Anhänge, Kommentare) | 49,4 |
| Text + Severity | 47,7 |
| **Text + Support-Fälle** | **40,1** |
| Text + alle Signale | 38,5 |

**Inhalt:**
- Nach 48 Stunden haben 71 % der Bugs mindestens einen verknüpften Support-Fall (beim Eingang 29 %).
- Der Impact-Score hilft neben den Support-Fällen nicht, obwohl der Methodenvergleich ihn als wichtig ausgewiesen hatte.

**Kernaussage:** Für einen Piloten genügt zunächst die Anbindung des Support-Systems.

**Sprechertext:**
> Welche Signale tragen? Wir haben jedes einzeln weggelassen und einzeln hinzugenommen. Fast der ganze Gewinn kommt aus einer einzigen Zahl: Wie viele Support-Fälle sind mit dem Bug verknüpft. Das ist eine gute Nachricht für den Kunden, denn diese Zahl hat jedes Support-System.

---

## Backup-Folie: Warum wir kein absolutes Ziel setzen

- Anteil „Low“: 2015–2018 rund 61 %, 2020 86 %, 2021 87 %.
- Dasselbe Modell erreicht 38,5 im Test 2021 und 50,1 im Test 2020. Die Verbesserung gegenüber „nur Text“ ist in beiden Jahren stabil.
- Deshalb messen wir den Piloten relativ zum Text-Modell (Teil 5).

## Quellen
- `vertiefung/prioritaet/ergebnisse/02_fruehsignale_48h.json`, `03_signal_wichtigkeit.json`, `04_robustheit.json`
- Atlassian Blog (26.08.2016): Realigning priority categorization in our public bug repository
