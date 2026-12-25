# Teil 5 · Empfehlung und Roadmap · Folienkern Rolle A

Stand 2026-12-17 · Status `vorläufig` (W25, W26 offen beim Team). Empfehlung zu W30 von Rolle A vorgeschlagen und von Anja angenommen (2026-12-17); Abstimmung im Team offen. Einordnung 3 + 2 + 4 wie in der Vorlage. Go/No-Go der Piloten aus D3 (Marc), nach W1 mit korrigierten Werten geprüft.

## Folie `empfehlung` (~1 Min.)

**Kernsatz:** Schlank starten, im Schattenbetrieb messen, mit Kontext ausbauen

**Inhalt:**
- 3 Quick Wins aus dem Text: Severity-Prüfliste (Fehlerkosten −47 %) · Grobes Routing (78 % automatisch) · Ähnliche Tickets (Original bei 55 % unter Top 5)
- Einführung auf 30 Personentage begrenzen: Break-even **986** Tickets pro Monat, heute 1.106
- 2 Integrationspiloten: Priorität mit Support-Fällen (−36 % nach 7 Tagen) · Komponente mit Ticket-Historie (LLM 24 → 49 %)
- 4 verworfen: Ticket-Typ · Rückfrage · Bearbeiter · Relevanz; es fehlen Information oder ein verlässliches Label
- Stakeholder: Support-Leitung entscheidet, Triage-Team bewertet im Schattenbetrieb, IT betreibt die VM
- Daher: Aus dem Text allein trägt sich KI knapp; den Wert bringt der Kontext.

**Grafik-Idee:** Drei Spalten (Quick Wins grün, Piloten gelb, verworfen grau), je Eintrag eine Kennzahl; über den Quick Wins ein Band „Budget 30 PT · Break-even 986“.

**Sprechernotiz:** Drei Aufgaben lassen sich aus dem Ticket-Text lösen; sie tragen sich aber nur, wenn die Einführung schlank bleibt. Mit 30 statt 60 Personentagen liegt der Break-even bei 986 Tickets, also unter dem heutigen Volumen. Der Schattenbetrieb misst, ob ein Eingriff wirklich mindestens 5,4 Minuten kostet; davon hängt die Rechnung ab. Den größeren Hebel haben die Piloten mit Kontext; mit der Komponente sinkt der Break-even auf 527. Vier Ideen verwerfen wir, weil Information oder ein verlässliches Label fehlt.

**Zahlen-IDs:** SEV-REL-VOLL, ROUT-GROB-AUTO, DUP-TOP5, BC-BREAKEVEN-SCHLANK, IST-VOLUMEN, BC-GO-MINUTEN, PRIO-168H-REL, KOMP-LLM, BC-BREAKEVEN-KOMP

**Quellen:** Waldhör (2026), Q2, Folie 25 (KI-Consulting-Projekt endet mit umsetzbarer Empfehlung), Folie 35 (Gesamtaufwand); Paleyes et al. (2022), Q15 (Integration als Hürde beim Deployment)

## Folie `roadmap` (~1 Min.)

**Kernsatz:** Jede Phase endet mit einem messbaren Go/No-Go

**Inhalt:**
- Phase 1 (Woche 1–6): Quick Wins im Schattenbetrieb, Budget 30 PT; Minuten je Eingriff und Severity gegen die heutige Einstufung messen
- Go Phase 1: Qualität (Tabelle unten) und mindestens 5,4 Minuten je Eingriff
- Phase 2 (ab Woche 7): Piloten mit Support-System (Priorität) und Ticket-Historie (Komponente)
- Phase 3: Betrieb nur bei erreichtem Go; Kaskade billig → Encoder → Mensch; Nachtraining bei Drift („Low“ 61 % → 87 %)
- DSGVO und AI Act prüft der Datenschutz vor Phase 2, weil Support-Fälle Kundendaten enthalten.
- Daher: Jede Ausbaustufe hat eine messbare Abbruchgrenze, fachlich und wirtschaftlich.

**Go/No-Go der Piloten (Tabelle auf der Folie, nach VL1):**

| | Priorität | Komponente |
|---|---|---|
| Kennzahl | Fehlerkosten je 100 Bugs nach 48 h | Top-1 / Top-3 der Komponente |
| Schwelle Go / No-Go | ≥ 10 Punkte unter Text-Modell / < 5 Punkte oder < 50 % Bugs mit Support-Fall | Top-1 ≥ 65 %, Top-3 ≥ 90 % / Top-3 < 85 % |
| Stand | −14,1 (KI95 −17,2 bis −11,2), korrigiert | Top-3 80 % aus dem Text, 82 % Laya |
| Testgrundlage | neue Bugs im Schattenbetrieb, 4–6 Wochen | neue Tickets Jira Server/Cloud, 4–6 Wochen |
| Prüfverfahren | gepaarter Bootstrap (2.000), Vergleich mit Text-Modell auf denselben Tickets | Trefferquote mit Wilson-KI95 |
| Geltungsbereich | Bugs mit Anbindung an das Support-System | Projekte JRASERVER und JRACLOUD |

**Grafik-Idee:** Zeitstrahl mit drei Phasen und einem Entscheidungspunkt (Raute) vor Phase 3; darunter die Go/No-Go-Tabelle.

**Sprechernotiz:** Phase 1 startet die Quick Wins ohne Eingriff in den Prozess; das Team sieht nur Vorschläge. Dabei messen wir die Minuten je Eingriff, weil die Quick Wins sich erst ab 5,4 Minuten tragen. Die Piloten bekommen je ein Go/No-Go mit Kennzahl, Schwelle, Testgrundlage, Prüfverfahren und Geltungsbereich. Die Priorität erreicht ihr Kriterium mit korrigierten Daten nach 48 h, beim Eingang nicht. Die Kaskade spart vor allem Rechenzeit: Am Beispiel Ticket-Typ entscheidet das billige Modell 64 % der Fälle.

**Zahlen-IDs:** PILOT-DAUER, BC-GO-MINUTEN, PILOT-PRIO-GO, PILOT-PRIO-NOGO, PRIO-48H-DIFF, PRIO-0H-GEWINN, PILOT-KOMP-GO, KOMP-TOP3, KOMP-LAYA, PRIO-LOW-DRIFT, KASK-E1, BC-SENS-MIN

**Quellen:** Waldhör (2026), Q2, Folien 30 und 39 (Go/No-Go), Folie 50 (Abnahmekriterien), Folie 35 (Gesamtaufwand, Parallelbetrieb); Mozannar & Sontag (2020), Q12, und Geifman & El-Yaniv (2017), Q13 (Abgabe an den Menschen); Gama et al. (2014), Q11 (Drift); Efron & Tibshirani (1993), Q20 (Bootstrap); Sculley et al. (2015), Q14 (Wartung)

**Abnahme der Quick Wins im Schattenbetrieb (Vorschlag, `Annahme`, mit Team abzustimmen):** fachlich nach Tabelle, wirtschaftlich mit gemessenen Minuten je Eingriff ≥ 5,4 (BC-GO-MINUTEN) und Severity-Nutzen gegen die heutige Einstufung (W26).

| Quick Win | Kennzahl | Schwelle | Stand Spike |
|---|---|---|---|
| Severity-Prüfliste | Anteil gefundener Critical bei 5 % markiert | ≥ 50 % | 56,3 % (SEV-PRUEF5) |
| Grobes Routing | richtig unter den automatisch entschiedenen | ≥ 85 % | 88,0 % (ROUT-GROB-AUTO-RICHTIG) |
| Ähnliche Tickets | Original unter Top 5 | ≥ 50 % | 55,2 % (DUP-TOP5) |

Prüfverfahren: Wilson-KI95 auf den Tickets des Schattenbetriebs; Go, wenn die untere Grenze nicht unter der Schwelle minus 5 Punkte liegt (`Annahme`).
