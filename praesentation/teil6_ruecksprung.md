# Teil 6 · Rücksprung · Folienkern Rolle A

Stand 2026-12-17. Folie `ruecksprung`. Beantwortet die fünf Canvas-Fragen und Canvas-H1–H3 einzeln. Hypothesen der Vertiefung Severity heißen C1-H1 bis C1-H3 (W11).

## Folie `ruecksprung` (~1 Min.)

**Kernsatz:** Was KI kann, hängt am Kontext, den man ihr gibt

**Inhalt:**
- Priorität: Support-Fälle senken die Fehlerkosten nach 7 Tagen um 36 % (53,1 → 34,2 je 100 Bugs)
- Komponente: LLM trifft ohne / mit ähnlichen alten Tickets 24 → 49 %
- Canvas-H1 teilweise · H2 bestätigt · H3 teilweise (Tabelle unten, Backup)
- Annahme „Daten sind zuverlässig gelabelt“: teilweise widerlegt
- Nächster Durchlauf: Business Understanding für ein Integrationsprojekt mit Support-System, CRM und Doku
- Daher: Der Kunde investiert zuerst in Datenanbindung, dann in Modelle.

**Grafik-Idee:** CRISP-DM-Leiste steht wieder auf Business Understanding; Stufen-Symbol wieder oben; Kreis beginnt von vorn.

**Sprechernotiz:** Aus dem Text allein gelingen nur die Aufgaben, deren Antwort im Ticket steht. Wo Information im Support-System oder in der Historie liegt, bringt Kontext −36 % Fehlerkosten bei der Priorität und eine doppelte Trefferquote bei der Komponente. Die Labels des Trackers sind teils Näherungen; das begrenzt jede Messung. Deshalb führt der nächste Durchlauf zurück zum Business Understanding, diesmal als Integrationsprojekt.

**Zahlen-IDs:** PRIO-168H-REL, PRIO-168H-TK, PRIO-TEXT, KOMP-LLM

**Quellen:** Martínez-Plumed et al. (2021), Q6 (Rücksprung in CRISP-DM); Brynjolfsson et al. (2025), Q18 (nur mit Einschränkung: Assistent im Kundensupport, keine Triage)

## Canvas-Fragen (Sprechernotiz-Backup, Tabelle für Rückfragen)

| Canvas-Frage | Antwort | Beleg |
|---|---|---|
| Wie genau können Tickets automatisch klassifiziert werden? | Ticket-Typ Macro-F1 0,94; grobes Routing 81 %, fein 63 %; Komponente Top-3 80 %. Je feiner die Klasse, desto mehr fehlt Firmenwissen. | TYP-F1, ROUT-GROB, ROUT-FEIN, KOMP-TOP3 |
| Welche Datenmerkmale verbessern die Vorhersage? | Support-Fälle aus dem Support-System; mit ihnen sinken die Fehlerkosten der Priorität nach 48 h um 14,1 Punkte. UIS allein bringt nichts. | PRIO-48H-DIFF, PRIO-48H-ABL, PRIO-48H-SUP-VS-ALLE |
| Wie stark kann manueller Aufwand reduziert werden? | Routing und ähnliche Tickets sparen 5,0 h pro Monat; die Severity-Prüfliste senkt die Fehlerkosten um 47 %. | BC-STUNDEN, SEV-REL-VOLL |
| Welche Limitationen gibt es? | Information fehlt beim Eingang (Priorität beim Eingang nur −5,1); Labels sind Näherungen (Rückfrage 13 von 40); Drift der Priorität („Low“ 61 % → 87 %). | PRIO-0H-GEWINN, RUECK-PRAEZ, PRIO-LOW-DRIFT |
| Ab welchem Volumen lohnt sich das Investment? | Quick Wins ab 1.416 Tickets pro Monat (60 PT Einführung), ab 986 bei 30 PT, mit Komponenten-Pilot ab 527; heute 1.106. | BC-BREAKEVEN, BC-BREAKEVEN-SCHLANK, BC-BREAKEVEN-KOMP, IST-VOLUMEN |

## Canvas-Hypothesen

| Hypothese | Urteil | Beleg |
|---|---|---|
| Canvas-H1: KI kann Support-Tickets zuverlässig klassifizieren. | teilweise | Ticket-Typ F1 0,94 (TYP-F1), aber die Antwort steht schon im Ticket (DATA-KONTO 60 %); „echter Fehler?“ nur AUROC 0,64 (TYP-E1B-AUROC); Produkt fein 63 % (ROUT-FEIN). TF-IDF + logistische Regression, Test 2021. |
| Canvas-H2: Datenmerkmal X verbessert die Vorhersage gegenüber Y. | bestätigt für X = Support-Fälle nach 48 h, Y = nur Text | −14,1 Fehlerkosten, KI95 −17,2 bis −11,2; gepaarter Bootstrap (2.000), LightGBM, Test 2021 (PRIO-48H-DIFF). Beim Eingang nur −5,1 (PRIO-0H-GEWINN). |
| Canvas-H3: KI-gestützte Zuordnung kann den Ticketprozess optimieren. | teilweise | Grobes Routing entscheidet 78 % automatisch bei 88 % richtig (ROUT-GROB-AUTO, ROUT-GROB-AUTO-RICHTIG); die Meldenden wählen die Familie aber zu 96 % richtig (IST-FAMILIE, W25). Break-even der Quick Wins über dem Volumen (BC-BREAKEVEN). |

## Canvas-Annahme „Daten sind zuverlässig gelabelt“

**Urteil:** teilweise widerlegt.
- Rückfrage: Das abgeleitete Label trifft in 13 von 40 Fällen (RUECK-PRAEZ; K3).
- Ticket-Typ: Der Anteil „kein Bug“ fällt von 22,8 % (Training) auf 8,0 % (Test); das Label driftet (TYP-KEINBUG; K7).
- Herkunft: 60 % der neuen Tickets legen Bearbeiter an, nicht Kunden (DATA-KONTO; W4). Die Labels spiegeln damit den Prozess der Bearbeiter.
- Severity und Produkt sind als Label nutzbar; sie stammen aus dem Endzustand und sind von Bearbeitern gesetzt.
- Literatur: In fünf Projekten waren 33,8 % der Bug-Reports falsch klassifiziert (Herzig et al., 2013, Q17).
