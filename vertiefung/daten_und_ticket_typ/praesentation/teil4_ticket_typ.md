# B3 · Vertiefung Ticket-Typ / echter Fehler? – Folienkern (Teil 4, ~7 Min.)

Zahlen auf eigenem Export (einen gemeinsamen Team-Export gibt es nicht); Werte der vollen Testmenge 2021, unabhängig von der Zeilenreihenfolge. Neu rechnen bei Bedarf: `ticket_typ/alle_rechnen.ps1`; Ergebnisse und Methoden: `ticket_typ/README_ticket_typ_abgewandelt.md`.

## Folie 1 · 95 % – und trotzdem kein Nutzen

**Kernsatz:** Die KI erkennt sehr gut, ob ein Ticket ein Bug oder ein Wunsch ist. Diese Entscheidung ist beim Kunden aber schon gefallen, bevor das Ticket entsteht.

- Macro-F1 „Bug oder Wunsch?“: Regel 0,91 · TF-IDF 0,94 · ModernBERT (Spike) 0,95
- Typ wird nach dem Anlegen kaum geändert: Test 2021 **1,8 %** (Training 2015–2019: 10,6 %)
- 60 % der Tickets legen Konten an, die schon Bearbeiterrollen haben; 43 % nutzen die Bug-Vorlage (Training: 20 %)

**Sprechernotiz:** Hohe Trefferquote misst hier „Erkennt die KI die Wahl des Verfassers wieder?“. Der Nutzen beim Kunden entsteht nur, wenn jemand die Wahl *nicht* schon getroffen hat. Die 69 % aus dem EDA-Bericht enthalten Zukunftswissen (Bearbeiterrolle irgendwann); beim Anlegen sind es 60 %.

## Folie 2 · Liegt es nur an der Vorlage? Nein.

| | Macro-F1 | Fehlerkosten |
|---|---|---|
| Regel „Bug-Vorlage im Text“ | 0,91 | 8,8 |
| TF-IDF, Originaltext | 0,94 | 6,4 |
| TF-IDF, Vorlagen-Überschriften entfernt | 0,92 | 7,7 |
| … nur Kunden-Tickets ohne Vorlage | 0,85 | 8,5 |

**Kernsatz:** Die Vorlage erklärt, warum die einfache Regel so stark ist. Das Modell erkennt aber die Sprache: Ein Fehler wird anders beschrieben als ein Wunsch. Die Aufgabe ist leicht, weil der Text schon mit dem Typ im Kopf geschrieben wurde.

## Folie 3 · Die eigentliche Frage: echter Fehler oder Support-Fall?

- Training: 22,8 % „kein Bug“ → Test 2021: **8,0 %**. „Support Request“, „Handled by Support“, „Answered“ verschwinden nach 2019 aus dem öffentlichen Tracker.
- Kein Verfahren schlägt „immer echter Bug“ bei den Fehlerkosten (7,9 gegen 8,0).
- Stärkeres Sprachmodell (ModernBERT, 3 Startwerte): Fehlerkosten 8,2 / 8,1, AUROC 0,64, kein signifikanter Unterschied zu TF-IDF. **Es liegt nicht am Modell.**
- Jüngeres Training (2018–2019) hilft nur TF-IDF (AUROC 0,61 → 0,67, signifikant), ModernBERT nicht (0,64 → 0,64). An den Fehlerkosten ändert keine Variante etwas.
- Herkunft des Melders als Merkmal: kein Effekt.
- Hinweis: Bei Kunden-Tickets ist das Signal stärker, mit beiden Modellen (AUROC 0,75; 10 % markiert = 36–39 % berechtigt statt 11 %), aber nur 277 Tickets.

**Sprechernotiz:** Unterschiede von wenigen Hundertsteln im AUROC sind nicht deutbar. Allein der Startwert verschiebt ModernBERT zwischen 0,61 und 0,65.

**Kernsatz:** Mit Tracker-Daten lässt sich „echter Fehler?“ nicht automatisieren. Der Filter sitzt heute schon vor dem Tracker – dort, im Kundenkanal, gehört eine KI hin, wenn überhaupt.

**Backup · Datenklassifikation (was beim Eingang vorliegt):**

| beim Anlegen | erst später |
|---|---|
| Titel, Typ, Projekt, Beschreibung (100 %), Komponente (89 %), Priorität (44 %), Severity (42 %) | Lösung, Bearbeiter, Fix-Version, Support-Fälle (33 %), Impact-Score (13 %), Votes, Kommentare, Links |

## Lessons Learned (für Z1 / A1)

1. **Erst prüfen, ob die Aufgabe richtig gestellt ist.** 95 % Trefferquote können eine Frage beantworten, die beim Kunden niemand stellt.
2. **Auch die eigene Analyse kann Zukunftswissen enthalten.** „Bearbeiterkonto“ über die ganze Historie: 68 %; zeitlich korrekt: 60 %. In B1 gefunden: Frühsignale „beim Anlegen“ enthielten spätere Werte (41,0 → 47,8).
3. **Daten verändern sich mit dem Prozess.** Label-Anteile, Vorlagennutzung und Pflichtfelder haben sich 2019/2020 verschoben. Ob jüngere Trainingsdaten helfen, hängt vom Modell ab (TF-IDF ja, ModernBERT nein), und kleine Unterschiede streuen schon mit dem Startwert. Deshalb mehrere Läufe und Konfidenzintervalle.

## Übergabe an A2 (Empfehlung)

- Ticket-Typ: **verwerfen** als KI-Anwendung im Tracker (bestätigt, jetzt mit Begründung über Prozess und Datenklassifikation).
- „Echter Fehler?“: **nicht automatisieren**; Idee für die Roadmap: KI im Kundenkanal, wo die ursprüngliche Anfrage vorliegt.
