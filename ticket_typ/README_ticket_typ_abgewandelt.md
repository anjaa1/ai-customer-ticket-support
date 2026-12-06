# Vertiefung Ticket-Typ

> ABGEWANDELT von `vertiefung/ticket_typ/README.md` aus dem Spike-Repository: Gliederung (Problemstellung, Ziel, Ausgangspunkt) aus der Vorlage, Ergebnis, Methoden 01–07 und Grenzen neu. Skriptnamen beziehen sich auf diesen Ordner (`01_baseline_spike_kopie.py` = Kopie der Vorlage).

## Ergebnis
„Bug oder Wunsch?“ (E1) sieht mit 0,94 Macro-F1 sehr gut aus. Gemessen wird aber nur, ob die KI die Einordnung des Verfassers wiedererkennt: Der Typ wird gewählt, bevor der Text entsteht, und danach kaum noch geändert (Test 2021: 1,8 % der Tickets). Die eigentliche Frage „echter Fehler oder nicht?“ (E1b) bleibt auch mit Herkunft des Melders, jüngerem Training und ModernBERT auf dem Niveau der Mehrheitsregel (Fehlerkosten 7,9 gegen 8,0). Das Ranking wird mit jüngerem Training bei TF-IDF messbar besser (AUROC 0,61 → 0,67), bei ModernBERT nicht (0,64). Für eine Automatisierung reicht beides nicht.

Datengrundlage: eigener Export aus MongoDB (gleiche Daten wie der Spike, andere Zeilenreihenfolge; einen gemeinsamen Team-Export gibt es nicht). Die Werte der Stichprobe weichen deshalb vom Spike ab; die Kernaussagen stehen auf der vollen Testmenge und hängen nicht davon ab.

## Problemstellung
Nicht jede Meldung ist ein echter Fehler. Support-Fälle und Wünsche, die als Bug gemeldet werden, binden Zeit in der Entwicklung. Im Training (2015–2019) war fast jeder vierte gelöste Bug „kein Bug“ (22,8 %), im Test 2021 nur noch 8,0 %.

## Ziel
Wir zeigen, warum die Unterscheidung „Bug oder Wunsch“ im Spike sehr gut aussieht und trotzdem nicht trägt, und was die Daten über den Weg vom Kunden zum Ticket verraten. Erfolg messen wir daran, ob wir die Frage „echter Fehler oder nicht?“ besser als die Mehrheitsregel beantworten oder begründen können, warum das mit diesen Daten nicht geht.

## Ausgangspunkt
Spike, 1.000 Test-Tickets aus 2021:

- E1 „Bug oder Wunsch?“: Regel (Bug-Vorlage im Text) Macro-F1 0,91; ModernBERT 0,95.
- V15: Die Aufgabe ist zu leicht, weil der Support die Tickets aufbereitet. 69 % der Tickets stammen von Bearbeiterkonten, 43 % nutzen die Bug-Vorlage.
- E1b „echter Fehler?“: kein Verfahren besser als die Mehrheitsregel.

## Methoden
Alle Werte auf der vollen Testmenge 2021 (E1: 10.971 Tickets, E1b: 1.143 Tickets mit 91 „kein Bug“), sofern nicht anders angegeben. Fehlerkosten je 100 Tickets, kostenoptimale Entscheidung.

| Nr. | Methode | Was | Warum | Ergebnis |
|---|---|---|---|---|
| 01 | Baseline | R und K1 für E1 und E1b nachgerechnet | Vergleichswert | E1 R: Macro-F1 0,911, K1: 0,935 (Kosten 8,8 / 6,4); E1b R: 8,0, K1: 8,2. Stichprobe: E1 R 0,910, K1 0,944 |
| 02 | Herkunft | Melder beim Anlegen Bearbeiter oder Kunde (zeitlich korrekt), Vorlage, Textmarker | Woher kommt die Leichtigkeit? | Test: 60,0 % von Bearbeiterkonten (EDA-Definition mit Zukunftswissen: 68,3 %). Bug-Vorlage: Training 20,4 %, Test 42,9 %. Vorlage bei Bugs: Bearbeiter 97 %, Kunden 70 %; bei Wünschen 8 % bzw. 6 % |
| 03 | Vorlage maskiert | K1 auf Text ohne Vorlagen-Überschriften (Training und Test), Gruppen | Erkennt das Modell nur die Vorlage? | Nein: Macro-F1 0,935 → 0,922 (Kosten 6,4 → 7,7). Kunden ohne Vorlage: 0,855 → 0,845. Die Regel R ist dagegen reine Vorlagenerkennung (innerhalb der Gruppen AUROC 0,50) |
| 04 | E1b Konto und Drift | K1 + Herkunftsmerkmal; Training nur 2018–2019 | Hilft die Herkunft? Schadet die Label-Drift? | Konto: kein Effekt (AUROC 0,612 → 0,615). Jüngeres Training: AUROC 0,667, Kosten 8,0 (Mehrheit 8,0). Kunden-Tickets: AUROC 0,745, 10 % markiert = 36 % berechtigt (Basis 11 %), n = 277 |
| 05 | Bootstrap E1b | Gepaarter Bootstrap, 2.000 Ziehungen | Ist der Gewinn aus 04 Zufall? | AUROC +0,056 [0,009; 0,103], in 98,7 % der Ziehungen positiv. Basis 0,612 [0,551; 0,672], jung 0,667 [0,608; 0,730] |
| 06 | Datenklassifikation | Felder beim Anlegen gefüllt / später gesetzt, Training gegen Test | Welche Daten hätte eine KI beim Eingang? | Beim Anlegen da: Titel, Typ, Projekt, Beschreibung (Test 100 %), Komponente (Test 89 %, Training 42 %), Priorität (44 %), Severity (42 %). Später: Lösung, Bearbeiter, Fix-Version, Support-Fälle, UIS, Votes, Kommentare |
| 07 | E1b ModernBERT | E2 (ModernBERT-base, Fine-Tuning wie im Spike) mit Training 2015–2019 und 2018–2019, je 3 Startwerte; gepaarter Bootstrap gegen K1 | Ändert ein stärkeres Sprachmodell die Aussage? | Nein. Fehlerkosten 8,2 (Basis) / 8,1 (jung) gegen Mehrheit 8,0. AUROC (Mittel der Startwerte) 0,640 / 0,637, Streuung je Startwert 0,61–0,65. Kein signifikanter Unterschied: E2 − K1 Basis +0,027 [−0,03; 0,09], E2 jung − E2 Basis −0,002 [−0,05; 0,04]. Jüngeres Training hilft hier nicht, anders als bei K1. Kunden-Tickets: AUROC 0,754, 10 % markiert = 39 % berechtigt (n = 277). Laufzeit RTX 4070 SUPER: 4,4 Min. (Basis) / 1,5 Min. (jung) je Training |

## Grenzen und offene Punkte
- Das Label von E1b ist eine Näherung aus dem Lösungsfeld (siehe `spike/DATEN.md` im Spike-Repository und `datenpruefung/PRUEFERGEBNISSE.md`). „Won't Fix“ zählt als echter Bug (Training 11,3 %, Test 4,5 %).
- Label-Drift E1b: „Support Request“, „Handled by Support“ und „Answered“ verschwinden nach 2019 aus dem öffentlichen Tracker; solche Fälle filtert der Kanal inzwischen vorher.
- Die ursprüngliche Kundenanfrage fehlt im Datensatz.
- Bearbeiterkonto ist eine Näherung: Konto hat vor dem Anlegen an einem fremden Ticket Status, Lösung, Komponente, Priorität, Bearbeiter oder Typ geändert.
- Ergebnis für Kunden-Tickets in 04 beruht auf 277 Tickets mit 30 „kein Bug“ und ist ein Hinweis, kein Beleg.
- ModernBERT (07) braucht eine Grafikkarte und läuft im Docker-Worker des Spikes (Aufruf im Haupt-README dieses Ordners). `TORCHDYNAMO_DISABLE=1` ist nötig, weil im Image ein C-Compiler fehlt (siehe `datenpruefung/KORREKTURLISTE.md`, K8). Das Fine-Tuning streut; berichtet wird das Mittel aus 3 Startwerten.
- Datenklassifikation 06: Für Mengenfelder (Komponente, Labels, Versionen) ist „beim Anlegen gefüllt“ eine Näherung über den ersten Historieneintrag. „Lösung beim Anlegen“ im Training (8,7 %) stammt aus wiedereröffneten oder migrierten Tickets.
- Ergebnisse in `ergebnisse/*.json` tragen die Datenquelle im Feld `daten`. Neu rechnen: `alle_rechnen.ps1` (01–06, optional mit `-Datensaetze` und `-Stichprobe`). Für vergleichbare Stichprobenwerte die gemeinsame Stichprobe übernehmen (siehe `datenpruefung/STICHPROBE.md`).
