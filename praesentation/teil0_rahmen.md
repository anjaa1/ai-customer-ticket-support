# Teil 0 · Rahmen · Folienkern Rolle A

Stand 2026-12-17. Folien `cover`, `landkarte`, `idee`. Zahlen-IDs: `zahlen.md`. Quellen: `quellen.md`.

## Folie `cover` (~0,5 Min.)

**Kernsatz:** Support-Ticket-Optimierung: Was KI in der Ticket-Triage leisten kann

**Inhalt:**
- Untertitel: Von der Idee zur Empfehlung
- Datengrundlage: 274.535 Tickets der Instanz Jira (Public Jira Dataset)
- Team: Sarah · Anja · Marc · Oliver · KI-Consulting-Projekt, Master, 3. Semester · [Datum]
- Daher: Die Präsentation beantwortet, welche Triage-Aufgaben KI übernehmen kann und ab welchem Volumen sich das lohnt.

**Grafik-Idee:** Vier Stufen rechts (9 Teilaufgaben, Screening, 3 Vertiefungen, Empfehlung) als wiederkehrendes Bild; ohne Beschriftung der Verengung.

**Sprechernotiz:** Wir haben untersucht, welche Schritte der Ticket-Triage KI übernehmen kann. Grundlage sind 274.535 öffentliche Tickets von Atlassian. Die vier Stufen rechts zeigen den Weg der Präsentation. Am Ende steht eine Empfehlung mit Business Case.

**Zahlen-IDs:** DATA-TICKETS

**Quellen:** Montgomery et al. (2022), Q1

## Folie `landkarte` (~1 Min., Vorlage 1,5)

**Kernsatz:** CRISP-DM gibt die Kapitel vor, die Stufen zeigen den Weg

**Inhalt:**
- Business Understanding: ursprüngliche Idee (Teil 1)
- Data Understanding und Data Preparation: Datensatz, Anfangszustand, zeitlicher Test (Teil 2)
- Modeling: 9 Teilaufgaben × 3 Prüffragen, dann 3 Vertiefungen (Teil 3, 4)
- Evaluation und Deployment: Kostenmatrix, Business Case, 3 + 2 + 4 (Teil 5)
- Daher: Der Rücksprung am Ende führt zurück zum Business Understanding.

**Grafik-Idee:** CRISP-DM-Phasen als Leiste, darunter das schmaler werdende Band mit den vier Stufen; gestrichelter Pfeil von „Empfehlung“ zurück zu „Business Understanding“. Aufgabenverteilung als Farbcode je Teil (A, B, C, D).

**Sprechernotiz:** Wir folgen CRISP-DM, weil das Modell Rücksprünge zwischen Phasen ausdrücklich vorsieht. Die Stufen zeigen, wie aus drei Zielen neun Teilaufgaben, dann drei Vertiefungen und eine Empfehlung werden. Die Farben zeigen, wer welchen Teil verantwortet. Der gestrichelte Pfeil ist der Rücksprung am Schluss.

**Zahlen-IDs:** keine

**Quellen:** Chapman et al. (2000), Q4; Wirth & Hipp (2000), Q5; Schröer et al. (2021), Q7 (Anwendung in der Praxis); Martínez-Plumed et al. (2021), Q6 (Rücksprünge und Iteration); Waldhör (2026), Q2, Folie 13 (Aufgabenverteilung)

## Folie `idee` (~1,5 Min., spricht Rolle D)

**Kernsatz:** Die ursprüngliche Idee: KI übernimmt die Triage von Support-Tickets

**Inhalt:**
- Klassifizieren: Was für ein Ticket ist das?
- Priorisieren: Wie dringend ist es?
- Routen: Wer ist zuständig?
- Canvas-H1: KI kann Support-Tickets zuverlässig klassifizieren. · H2: Datenmerkmal X verbessert die Vorhersage gegenüber Y. · H3: KI-gestützte Zuordnung kann den Ticketprozess optimieren.
- Kundenfrage: „Was kann KI mit unseren Tickets, und lohnt es sich?“
- Daher: Wir prüfen jede der drei Ideen an Daten, bevor wir eine Lösung empfehlen.

**Grafik-Idee:** Drei Karten (Klassifizieren, Priorisieren, Routen); H1–H3 als Fußzeile. Diese Folie zeigt die Idee genau einmal.

**Sprechernotiz:** Die drei Ziele und die Hypothesen stammen aus unserem Projekt-Canvas vom 2026-10-07. Dazu kam die Frage nach der Wirtschaftlichkeit: Ab welchem Volumen lohnt sich KI im Ticketsystem? Die Hypothesen nennen wir im Vortrag Canvas-H1 bis H3. Am Schluss beantworten wir jede einzeln.

**Zahlen-IDs:** keine

**Quellen:** Projekt-Canvas „Support Ticket Optimierung“ (2026-10-07), Kompaktforschungs-Canvas nach Waldhör & Müller (2018)
