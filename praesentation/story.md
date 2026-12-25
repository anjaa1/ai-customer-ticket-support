# Story · Die Präsentation als durchgehender Text

Stand 2026-12-17 · Rolle A. Dieser Text erzählt die Präsentation von der ersten bis zur letzten Folie, mit den Zahlen, die auf den Folien stehen. Er dient einer Prüfung: Trägt der rote Faden, und passt jede Zahl an ihre Stelle? Die Folien entstehen aus `storyline.md` und den Folienkernen; dieser Text ersetzt sie nicht. Zahlen-IDs in Klammern verweisen auf `zahlen.md`. Werte von Teil 4 (Priorität) stehen hier korrigiert nach W1; die Entwürfe von Rolle D nennen noch die alten Werte.

## Vorab: Was den roten Faden gefährdet

Der Faden trägt. Er läuft von der Idee über die Daten und ein Screening zu drei Vertiefungen, dann zu Euro und Empfehlung, und endet mit dem Satz „Was KI kann, hängt am Kontext“. Jeder Teil liefert dem nächsten seine Frage. Drei Stellen müssen das Team vor dem Folienbau klären, weil sie die Aussage verschieben können:

1. **Zwei der drei Quick Wins sind nicht gegen den heutigen Prozess gemessen (W25, W26).** Die Severity-Prüfliste bringt 708 € der 1.003 € Monatsnutzen. Gemessen ist sie aber gegen die Regel „immer Minor“, nicht gegen die Einstufung, die das Triage-Team heute vornimmt. Das grobe Routing trifft 81 %; die Meldenden wählen die Produktfamilie heute zu 96 % richtig. Wenn der heutige Prozess so gut ist, schrumpft der Nutzen beider Hebel. Die Story fängt das auf: Phase 1 misst genau diese beiden Punkte. Die Folien dürfen den Nutzen aber nicht als gesichert zeigen. Vorschlag: auf `businesscase` die Zeile „gemessen gegen einfache Regel, nicht gegen den heutigen Prozess“.
2. **Die Prioritätsfolien von Rolle D nennen alte Werte (W1, W21, W27).** Beim Eingang bringt Kontext nur 5,1 Punkte statt 10, weil beim Anlegen erst 1,4 % der Bugs einen Support-Fall haben. Die Aussage „Schon beim Eingang sinken die Fehlerkosten um zehn Punkte“ ist damit falsch. Die Kernaussage „nach 48 Stunden −14“ bleibt. Außerdem ist „Ein Signal reicht fast“ jetzt stärker: Support-Fälle allein und alle Signale unterscheiden sich nicht signifikant (+0,7).
3. **Die Folien `v_severity`, `demo` und `lessons` fehlen (C2, C3, Z1).** Die Severity-Vertiefung ist der erste Beleg der Story und trägt den größten Euro-Hebel. Der Text unten beschreibt sie aus den nachgerechneten Zahlen. Die Folie muss Rolle C bauen.

Kleinere Abweichungen stehen am Ende des Textes.

---

## Teil 0 · Rahmen (1,5 Min.)

**Folie `cover`.** Wir haben untersucht, was KI in der Triage von Support-Tickets leisten kann. Grundlage sind 274.535 öffentliche Tickets aus dem Jira von Atlassian (DATA-TICKETS). Am Ende steht eine Empfehlung mit Business Case: welche Aufgaben KI übernehmen kann und ab welchem Volumen sich das lohnt.

**Folie `landkarte`.** Wir folgen CRISP-DM, weil das Modell Rücksprünge ausdrücklich vorsieht. Business Understanding ist unsere ursprüngliche Idee. Data Understanding und Data Preparation sind der Datensatz und die Rekonstruktion des Anfangszustands. Im Modeling prüfen wir neun Teilaufgaben und vertiefen drei. In Evaluation und Deployment bewerten wir in Euro und empfehlen. Ein gestrichelter Pfeil führt am Ende zurück an den Anfang. Die Farben zeigen, wer welchen Teil verantwortet.

## Teil 1 · Ausgangslage (4 Min.)

**Folie `idee`.** Die Idee war einfach: KI übernimmt die Triage. Sie klassifiziert ein Ticket, schätzt seine Dringlichkeit und leitet es an die richtige Stelle. Unser Canvas formuliert drei Hypothesen. Canvas-H1: KI kann Support-Tickets zuverlässig klassifizieren. Canvas-H2: Ein Datenmerkmal X verbessert die Vorhersage gegenüber Y. Canvas-H3: KI-gestützte Zuordnung kann den Ticketprozess optimieren. Dazu kommt die Frage des Kunden: Was kann KI mit unseren Tickets, und lohnt es sich?

**Folie `ist`.** So läuft die Triage heute. Jeden Monat kommen im Schnitt 1.106 neue Tickets (IST-VOLUMEN). Bei 28 % davon greift ein Mensch mindestens einmal korrigierend ein (IST-TRIAGE-ANTEIL). Je 100 Tickets sind das 67,2 Eingriffe (IST-EINGRIFFE). Am häufigsten stellt jemand die Komponente um, 40,2 Mal je 100 Tickets; danach folgen Priorität mit 13,5 und Projekt mit 6,2. Dazu kommen Rückfragen und Duplikate. Ein doppelt gemeldetes Problem fällt im Median erst nach gut zwei Wochen auf.

**Folie `teilaufgaben`.** Aus den drei Zielen machen wir neun Fragen, auf die der Datensatz eine Antwort hat. Klassifizieren heißt: Ticket-Typ, Rückfrage nötig, Duplikat. Priorisieren heißt: Priorität, Severity, Relevanz. Routen heißt: Produkt, Komponente, Bearbeiter. Alle neun bewerten wir gleich: Training 2015–2019, Kalibrierung 2020, Test 2021, Fehlerkosten je 100 Tickets. Bevor wir prüfen, was KI davon kann, ein Blick auf die Daten.

## Teil 2 · Daten und Vorgehen (5 Min.)

**Folie `daten`.** Unser Kunde ist der öffentliche Bug-Tracker von Atlassian aus dem Public Jira Dataset. Er enthält 274.545 Tickets mit 5,7 Mio. Änderungen; wir nutzen die Tickets ab 2015. Der Schatz ist die vollständige Änderungshistorie. Mit ihr sehen wir nicht nur das fertige Ticket, sondern auch, was beim Eingang bekannt war.

Der Datensatz hat Grenzen, und die erste ist die wichtigste. Er ist kein Posteingang eines Support-Teams. 60 % der Tickets aus 2021 legen Konten an, die schon eine Bearbeiterrolle haben (DATA-KONTO). Wir sehen also das Ergebnis einer Erst-Triage, nicht die ursprüngliche Anfrage. Die Texte sind englisch, Kunden- und Vertragsdaten fehlen. Der Prozess ändert sich 2019 und 2020. Einige Labels sind Näherungen.

**Folie `aufbereitung`.** Der wichtigste Schritt war, den Anfangszustand jedes Tickets aus der Historie zu rekonstruieren. Viele Felder ändern sich nach dem Anlegen. Der Endzustand würde dem Modell die Antwort verraten. Das Modell sieht deshalb nur, was beim Anlegen bekannt war. Rolle B hat die Aufbereitung unabhängig nachgebaut und dabei einen Fehler in einer Folgeauswertung gefunden; die betroffenen Werte sind korrigiert.

Wir bewerten nach drei Regeln. Erstens sagen wir die Zukunft vorher: Getestet wird auf dem jüngsten Jahr, und Server- und Cloud-Zwillinge bleiben im selben Teil. Zweitens kosten Fehler unterschiedlich viel. Einen kritischen Bug als „Minor“ abzulegen kostet 10, einen harmlosen als kritisch zu markieren 1. Eine Kosteneinheit entspricht einer menschlichen Prüfung von 6 Minuten, also 5,85 € (BC-KE-EURO). Drittens muss die Sicherheitsangabe stimmen. Erst dann darf ein Modell selbst entscheiden, wann es ein Ticket an einen Menschen abgibt.

## Teil 3 · Screening (4 Min.)

**Folie `screening`.** Jede der neun Ideen muss drei Fragen bestehen. Steht die Antwort beim Eingang im Ticket? Ist das Label im Datensatz verlässlich? Trägt der Hebel den Aufwand?

Drei Ideen bestehen alle drei Fragen und werden Quick Wins. Die Severity sinkt mit dem Modell von 62,6 auf 33,1 Fehlerkosten je 100 Bugs (SEV-K4-VOLL). Das grobe Routing ordnet 81 % richtig zu (ROUT-GROB). Ähnliche Tickets finden das Original bei 55 % unter den ersten fünf (DUP-TOP5).

Zwei Ideen haben ein gutes Label, aber die Information fehlt im Text. Sie werden Piloten mit angebundenen Systemen. Bei der Priorität ist das Text-Modell mit 53,1 nicht besser als „immer Low“ mit 50,9 (PRIO-TEXT, PRIO-LOW-VOLL). Die Komponente trifft aus dem Text 80 % unter den ersten drei (KOMP-TOP3); sie ist aber das Feld mit den meisten Korrekturen.

Vier Ideen verwerfen wir. Beim Ticket-Typ steht die Antwort schon im Ticket, weil Bearbeiter ihn selbst setzen. Bei der Rückfrage trifft das abgeleitete Label nur in 13 von 40 Fällen (RUECK-PRAEZ). Den Bearbeiter trifft das Modell nur zu 40 % (BEARB-K1). Bei der Relevanz schlägt kein Modell die Mehrheitsregel (REL-FK). Aus jedem Ergebnis vertiefen wir eine Teilaufgabe: Severity, Priorität und Ticket-Typ.

## Teil 4 · Vertiefungen (15 Min.)

### Severity: Der Text reicht (5 Min., Folie `v_severity`, fehlt noch, C2)

Die Severity beschreibt, wie schwer ein Fehler ist. Diese Information steht im Text: Wer einen Absturz oder Datenverlust beschreibt, schreibt anders als jemand mit einem Schönheitsfehler. Das Modell erkennt einen kritischen Bug mit einem AUROC von 0,909 (SEV-AUROC). Entscheidet es kostenoptimal, sinken die Fehlerkosten von 62,6 auf 33,1 je 100 Bugs, also um 47 % (SEV-K4-VOLL, SEV-REL-VOLL). Als Prüfliste genutzt, markiert es 5 % der Bugs und findet darin 56 % aller kritischen (SEV-PRUEF5).

Der Befund hält, wenn wir die Kosten anders gewichten. Wir haben sechs Szenarien gerechnet, vom halbierten Schaden bis zu teureren Prüfungen. In jedem spart das Modell signifikant; im ungünstigsten Szenario noch 9,7 Punkte (SEV-S-ERSPARNIS). Die Grenze steht in W26: Gemessen ist gegen „immer Minor“, nicht gegen die heutige Einstufung durch das Team.

### Priorität: Erst der Kontext hilft (5 Min., Folie `v_prioritaet`, Rolle D)

Die Priorität entscheidet, was zuerst bearbeitet wird. Kein Verfahren aus dem Methodenvergleich schlägt die Regel „immer Low“. Den Grund nennt Atlassian selbst: Seit 2016 misst die Priorität, wie stark alle Kunden betroffen sind. Das steht in keinem Ticket-Text.

Wir haben deshalb rekonstruiert, was das Support-System zu jedem Zeitpunkt über ein Ticket wusste. Beim Eingang hilft das kaum: Die Fehlerkosten sinken von 53,1 auf 48,0 (PRIO-0H-GEWINN), weil erst 1,4 % der Bugs einen verknüpften Support-Fall haben. Nach 48 Stunden haben 69 % einen. Dann sinken die Fehlerkosten auf 39,1, also um 14,1 Punkte (PRIO-48H-DIFF, KI95 −17,2 bis −11,2). Nach sieben Tagen liegen sie bei 34,2, das sind 36 % weniger als aus dem Text (PRIO-168H-REL).

Fast der ganze Gewinn kommt aus einem Signal: der Zahl der verknüpften Support-Fälle. Ein Modell mit Support-Fällen allein ist nicht signifikant schlechter als eines mit allen Signalen (PRIO-48H-SUP-VS-ALLE). Für einen Piloten genügt also die Anbindung des Support-Systems.

### Ticket-Typ: 95 % und kein Nutzen (5 Min., Folie `v_tickettyp`, Rolle B)

Das Modell erkennt sehr gut, ob ein Ticket ein Bug oder ein Wunsch ist: Macro-F1 0,94 (TYP-F1). Trotzdem verwerfen wir die Aufgabe. Nach dem Anlegen ändert jemand den Typ nur noch bei 1,8 % der Tickets. Die Entscheidung ist gefallen, bevor das Ticket entsteht, weil meist Bearbeiter es anlegen. Die Vorlage erklärt nur einen Teil: Ohne Vorlagen-Überschriften trifft das Modell noch 0,92, weil ein Fehler anders beschrieben wird als ein Wunsch.

Die eigentliche Frage wäre: Ist das ein echter Fehler oder ein Support-Fall? Diese Frage lässt sich mit Tracker-Daten nicht beantworten. Kein Verfahren schlägt „immer echter Bug“, auch kein stärkeres Sprachmodell (AUROC 0,64, TYP-E1B-AUROC). Der Filter sitzt heute schon vor dem Tracker. Eine KI für diese Frage gehört in den Kundenkanal, wo die ursprüngliche Anfrage vorliegt.

Die drei Vertiefungen zeigen dasselbe Muster aus drei Richtungen. Steht die Information im Text, gelingt die Aufgabe. Liegt sie in einem anderen System, braucht die KI diesen Kontext. Ist die Entscheidung schon gefallen, nützt auch eine hohe Trefferquote nichts. Was ist das in Euro wert?

## Teil 5 · Bewertung und Empfehlung (5,5 Min.)

**Folie `businesscase`.** Wir bewerten nur gemessene Quoten, jede auf ihrem Feld. Die drei Quick Wins sparen zusammen 0,91 € je Ticket (BC-NUTZEN-TICKET). Den größten Anteil trägt die Severity-Prüfliste mit 0,64 €; das grobe Routing bringt 0,15 €, ähnliche Tickets 0,11 €. Bei 1.106 Tickets sind das 1.003 € im Monat (BC-NUTZEN-MONAT).

Dem stehen Kosten gegenüber: Einführung, Wartung und eine VM. Bei 60 Personentagen Einführung, verteilt auf drei Jahre, kostet das 1.284 € im Monat (BC-KOSTEN-MONAT). Die Quick Wins tragen sich dann erst ab 1.416 Tickets im Monat (BC-BREAKEVEN), heute fehlen 281 €. Mit einer Einführung von 30 Personentagen sinken die Kosten auf 894 €. Der Break-even liegt dann bei 986 Tickets, unter dem heutigen Volumen; es bleiben 109 € im Monat (BC-BREAKEVEN-SCHLANK, BC-NETTO-SCHLANK). Erreicht der Komponenten-Pilot sein Ziel von 65 % Top-1, sinkt der Break-even auf 527 Tickets (BC-BREAKEVEN-KOMP).

Zwei Annahmen bestimmen die Rechnung: wie viele Minuten ein Eingriff kostet und wie teuer die Einführung ist. Der Stundensatz spielt kaum eine Rolle (b_businesscase). Die Minuten je Eingriff hat niemand gemessen. Halbieren sie sich, steigt der Break-even auf 3.174 Tickets.

**Folie `empfehlung`.** Daraus folgt unsere Empfehlung: schlank starten, im Schattenbetrieb messen, mit Kontext ausbauen. Drei Aufgaben gelingen aus dem Text: Severity-Prüfliste, grobes Routing, ähnliche Tickets. Sie tragen sich nur, wenn die Einführung auf 30 Personentage begrenzt bleibt. Den größeren Hebel haben zwei Integrationspiloten. Die Priorität mit Support-Fällen senkt die Fehlerkosten um 36 %. Die Komponente mit ähnlichen alten Tickets verdoppelt die Trefferquote eines Sprachmodells von 24 auf 49 % (KOMP-LLM). Vier Ideen verwerfen wir, weil die Information oder ein verlässliches Label fehlt. Die Support-Leitung entscheidet, das Triage-Team bewertet im Schattenbetrieb, die IT betreibt die VM.

**Folie `roadmap`.** Jede Phase endet mit einem messbaren Go/No-Go. In Phase 1, Woche 1 bis 6, laufen die Quick Wins im Schattenbetrieb; das Team sieht nur Vorschläge. Dabei messen wir zwei Werte. Erstens die Minuten je Eingriff: Die Quick Wins tragen sich erst ab 5,4 Minuten (BC-GO-MINUTEN). Zweitens die Severity gegen die heutige Einstufung. Ab Woche 7 starten die Piloten mit Support-System und Ticket-Historie. Die Priorität erreicht ihr Go-Kriterium von 10 Punkten mit korrigierten Daten nach 48 Stunden, beim Eingang nicht. Datenschutz und AI Act prüft der Datenschutz vor Phase 2, weil Support-Fälle Kundendaten enthalten. Betrieb gibt es nur bei erreichtem Go, mit Nachtraining bei Drift.

**Folie `demo`** (fehlt noch, C3). Der Prototyp zeigt einen Quick Win an einem Ticket aus dem Testjahr.

## Teil 6 · Rücksprung (3 Min.)

**Folie `ruecksprung`.** Was KI kann, hängt am Kontext, den man ihr gibt. Aus dem Text allein gelingen nur die Aufgaben, deren Antwort im Ticket steht. Wo die Information im Support-System oder in der Historie liegt, bringt Kontext 36 % weniger Fehlerkosten bei der Priorität und die doppelte Trefferquote bei der Komponente.

Die Hypothesen beantworten wir einzeln. Canvas-H1 gilt teilweise: KI klassifiziert gut, wo die Antwort schon im Ticket steht, und schwach bei feinen Klassen. Canvas-H2 ist bestätigt, mit X gleich Support-Fälle nach 48 Stunden und Y gleich nur Text. Canvas-H3 gilt teilweise: Das Routing entscheidet 78 % automatisch bei 88 % richtig, die Meldenden sind heute aber selbst schon gut. Unsere Annahme, die Daten seien zuverlässig gelabelt, ist teilweise widerlegt.

Auf die Volumenfrage antworten wir mit drei Zahlen: 1.416 Tickets bei 60 Personentagen Einführung, 986 bei 30, 527 mit Komponenten-Pilot. Heute sind es 1.106. Der nächste Durchlauf beginnt deshalb wieder beim Business Understanding, diesmal als Integrationsprojekt mit Support-System, CRM und Dokumentation. Der Kunde investiert zuerst in Datenanbindung, dann in Modelle.

**Folie `lessons`** (fehlt noch, Z1). Je Person eine Erkenntnis in einem Satz. Kandidaten aus den Entwürfen: Erst prüfen, ob die Aufgabe richtig gestellt ist (Ticket-Typ). Auch die eigene Analyse kann Zukunftswissen enthalten (Fehler K1). Daten verändern sich mit dem Prozess („Low“ 61 % → 87 %).

**Folie `quellen`.** Nur zeigen, nicht sprechen.

---

## Kleinere Abweichungen zwischen den Entwürfen

| Stelle | Abweichung | Vorschlag |
|---|---|---|
| `ist` (D) | Hinweis nennt 69 % Tickets von Bearbeiterkonten; zeitlich korrekt sind 60 % (W4) | 60 % auf allen Folien |
| `ist` (D) | Titel „Jedes vierte Ticket wird von Hand nachsortiert“; Wert 28 % | Titel passt; 28 % im Text |
| `daten` (B) | Kostenmatrix mit Platzhalter [C1] für Euro | 1 KE = 5,85 € (BC-KE-EURO) eintragen |
| `idee` (D) | Sprechertext nennt „drei Quick Wins und zwei Piloten“ als Vorschau | passt, wenn das Team W30 zustimmt |
| `v_prioritaet` (D) | 0 h 42,3 → 48,0; 24 h 39,6 → 41,9; 48 h 38,5 → 39,1; 7 Tage 33,0 → 34,2; Text 52,5 → 53,1; Support-Fälle beim Eingang 29 % → 1,4 % | korrigierte Werte aus `zahlen.md` (PRIO-*) |
| `screening` | Severity 62,6 → 33,1 (volle Menge), Vorlage und C1 nennen 63,2 → 31,6 (Stichprobe) | eine Kernzahl festlegen (W2) |
