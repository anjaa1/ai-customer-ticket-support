# Teil 5: Pilot-Design für die Integration (Paket D3)

Entwurf, eine Folie je Pilot, Teil der Empfehlung (Paket A2). Grundlage: Vertiefung Priorität (`vertiefung/prioritaet/`) und Spike R2 (`spike/BEFUNDE.md`, V16).

---

## Folie 1: Pilot Priorität

**Titel:** Priorität als Frühwarnung nach 48 Stunden

| | |
|---|---|
| **Frage** | Sagt das Modell die endgültige Priorität nach 48 Stunden gut genug voraus, um dringende Bugs früher zu erkennen? |
| **Systeme** | 1. **Support-System** (Pflicht): Zahl der mit dem Bug verknüpften Support-Fälle. 2. CRM (optional): Vertragsstufe der betroffenen Kunden. 3. Monitoring (optional): betroffene Instanzen. |
| **Felder und Zeitpunkt** | Ticket-Text beim Eingang; Support-Fälle, Severity zum Zeitpunkt Eingang + 48 h. Einstufung einmal nach 48 h, danach täglich aktualisiert. |
| **Ablauf** | Schattenbetrieb 4–6 Wochen: Das Modell stuft ein, Menschen entscheiden wie bisher. Danach Vergleich mit der Priorität, die Bearbeiter am Ende setzen. |
| **Go** | Auf denselben Tickets: Fehlerkosten mindestens **10 Punkte unter dem Text-Modell** (Daten: −14,0, KI95 −16,9 bis −11,3) **und** AUROC „dringend“ mindestens 0,80 (Daten: 0,81). |
| **No-Go** | Verbesserung unter 5 Punkten oder weniger als 50 % der Bugs mit Support-Fall nach 48 h (Daten: 71 %). |

**Warum relativ statt „Fehlerkosten unter 40“:** Die Verteilung der Priorität verschiebt sich über die Jahre (Anteil „Low“ 61 % → 87 %). Dasselbe Modell kommt im Test 2021 auf 38,5, im Test 2020 auf 50,1. Die Verbesserung gegenüber dem Text-Modell ist in beiden Jahren stabil.

**Sprechertext:**
> Für die Priorität empfehlen wir einen Piloten mit dem Support-System. Mehr braucht es zunächst nicht, weil fast der ganze Gewinn aus den verknüpften Support-Fällen kommt. Wir messen nicht gegen eine feste Zahl, sondern gegen das reine Text-Modell auf denselben Tickets. So bleibt das Kriterium fair, auch wenn sich die Prioritäten beim Kunden verschieben.

---

## Folie 2: Pilot Komponente

**Titel:** Komponente mit Firmenwissen statt nur Ticket-Text

| | |
|---|---|
| **Frage** | Trifft das Modell die zuständige Komponente gut genug, um Tickets direkt richtig einzusortieren? |
| **Systeme** | 1. **Ticket-Historie**: bereits zugeordnete, ähnliche Tickets. 2. **Zuständigkeitsregeln**: welches Team welche Komponente betreut. 3. Interne Doku: Beschreibung je Komponente. |
| **Felder und Zeitpunkt** | Beim Eingang: Titel, Beschreibung, Produkt; dazu die 10 ähnlichsten zugeordneten Tickets und die Regeln als Kontext. |
| **Ablauf** | Schattenbetrieb 4–6 Wochen, Vorschlag der Top 3 an die Triage. Messung gegen die Komponente nach der letzten Korrektur. |
| **Go** | Top-1 mindestens 65 %, Top-3 mindestens 90 % (heute ohne Firmenwissen: Laya fine-getunt 52 % / 82 %; LLM mit ähnlichen Tickets 49 %). |
| **No-Go** | Top-3 unter 85 %: Dann bleibt es bei einer Vorschlagsliste ohne Automatik. |

**Sprechertext:**
> Bei der Komponente reicht der Text nicht, weil Zuständigkeiten Firmenwissen sind. Ähnliche alte Tickets helfen dem Sprachmodell, aber erst die Zuständigkeitsregeln und die interne Doku können die Lücke schließen. Die sind in unserem Datensatz nicht enthalten, deshalb ist das ein Pilot und kein Quick Win.

---

## Offene Punkte für das Team
- Go/No-Go Komponente (65 % / 90 %) stammt aus dem Arbeitsplan und ist nicht neu gerechnet. Die Daten enthalten keine Zuständigkeitsregeln, also ist es ein Zielwert, kein Messwert.
- Die Schwelle „10 Punkte“ für die Priorität ist eine Setzung mit Abstand zur unteren KI-Grenze (11,3). Mit dem Team abstimmen.
- In Euro übersetzen, sobald die Kostenmatrix (Paket C1) abgenommen ist.
