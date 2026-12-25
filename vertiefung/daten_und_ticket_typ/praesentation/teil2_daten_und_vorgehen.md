# B2 · Teil 2 „Daten und Vorgehen“ – Folienkern (~5 Min., 4 Folien)

Ziel: Das Publikum versteht Datensatz, Vorgehen und Bewertungslogik, bevor Teil 3 (Screening) und Teil 4 (Vertiefungen) Ergebnisse zeigen.
Quellen: EDA-Ergebnisse `analysis/reports/results/*.json`, `spike/DATEN.md` (Spike-Repository), `datenpruefung/PRUEFERGEBNISSE.md` (dieser Ordner), `spike/src/triage/tasks.py`, `metriken.py`.
Platzhalter **[C1]**: Euro-Werte der Kostenmatrix, sobald Rolle C sie abgenommen hat.

---

## Folie 1 · Datensatz-Steckbrief (~1 Min.)

**Titel:** Unser „Kunde“: der öffentliche Bug-Tracker von Atlassian

| | |
|---|---|
| Quelle | Public Jira Dataset (Montgomery et al., 2022), Zenodo 15719919, Lizenz CC BY 4.0 |
| Instanz | Jira von Atlassian, eine von 16 Instanzen im Datensatz |
| Umfang | 274.545 Tickets · 5,7 Mio. Änderungen · 779.000 Kommentare · 202.000 Verknüpfungen |
| Zeitraum | 2002 bis Januar 2022; genutzt: ab 2015 (121.100 Tickets) |
| Volumen heute | Ø 1.106 neue Tickets pro Monat (2019–2021) |
| Inhalt | 30 Projekte / 24 Produktfamilien; Bugs und Suggestions (Wünsche) je etwa die Hälfte |
| Besonderheit | Änderungshistorie vollständig: Jeder Zustand eines Tickets lässt sich zurückverfolgen |

**Sprechernotiz:** Wir arbeiten mit echten, öffentlichen Tickets eines Software-Herstellers. Der wichtigste Schatz ist die Änderungshistorie: Damit sehen wir nicht nur, wie ein Ticket am Ende aussieht, sondern auch, was beim Eingang bekannt war.

---

## Folie 2 · Was die Daten können – und was nicht (~1,5 Min.)

**Titel:** Grenzen des Datensatzes

| Grenze | Was das für unsere Ergebnisse heißt |
|---|---|
| **Aufbereitete Tickets statt Kundenanfragen.** 60 % der Tickets aus 2021 legen Konten an, die schon eine Bearbeiterrolle haben; der Support läuft über ein privates Portal | Wir sehen das Ergebnis der Erst-Triage, nicht die ursprüngliche Anfrage. Aufgaben wie „echter Fehler?“ sind hier nicht lösbar (Teil 4) |
| **Englisch** (rund 99 % der Texte, Stichprobe von 3.000) | Übertragung auf deutschen Support nur mit mehrsprachigen Modellen |
| **Keine Kunden- oder Vertragsdaten,** Personen anonymisiert | Kontext wie Vertragsstufe oder betroffene Kunden fehlt; genau der ist für die Priorität der Hebel (Teil 4) |
| **Prozess ändert sich** (2019/2020: Vorlagen, Pflichtfelder, Support-Fälle verschwinden) | Wir testen auf dem jüngsten Jahr; Modelle müssen mit Drift umgehen |
| **Labels teils Näherungen** („echter Bug“ aus der Lösung, „Rückfrage“ aus Kommentaren) | Wir kennzeichnen sie; „Rückfrage“ ist laut Handprüfung zu ⅔ Rauschen |
| **Datenstand Januar 2022** | Labels, die Zeit brauchen (Duplikat, Rückfrage), testen wir nur bis 30.09.2021 |

**Sprechernotiz:** Die erste Zeile ist die wichtigste. Ein öffentlicher Bug-Tracker ist nicht der Posteingang eines Support-Teams. Deshalb trennen wir in Teil 3 Aufgaben, die mit diesen Daten lösbar sind, von solchen, die erst mit angebundenen Systemen gehen.

---

## Folie 3 · Vorgehen nach CRISP-DM (~1 Min.)

**Titel:** Vom Rohdatensatz zur Empfehlung

| Phase | Was wir gemacht haben | Ergebnis |
|---|---|---|
| Business Understanding | Ist-Ablauf der Triage, Kundenfrage „Was kann KI mit unseren Tickets?“ | Teil 1 |
| Data Understanding | EDA in 13 Notebooks: Qualität, Texte, Historie, Zusammenhänge | Datenkatalog, EDA-Bericht |
| Data Preparation | MongoDB-Dump → Parquet (Prüfsummen geprüft) → **Anfangszustand rekonstruiert** → Datensatz je Aufgabe | 10 Aufgaben mit festem Split; unabhängig geprüft (B1) |
| Modeling | Spike: 9 Triage-Aufgaben × Regel, klassisches ML, Sprachmodelle, lokale LLMs | Methodenvergleich |
| Evaluation | Zeitlicher Test, Fehlerkosten, Kalibrierung (Folie 4); Screening mit 3 Prüffragen | 3 + 2 + 4 (Teil 3) |
| Deployment | Prototyp (Quick Win), Roadmap mit Integrationspiloten | Teil 5 |

**Grafik-Idee:** CRISP-DM-Kreis; die Phase „Data Preparation“ hervorheben mit dem Satz: *„Das Modell sieht nur, was beim Anlegen bekannt war.“*

**Sprechernotiz:** Der entscheidende Schritt war die Rekonstruktion des Anfangszustands. Viele Felder ändern sich nach dem Anlegen; der Endzustand würde die Antwort verraten. Wir haben das unabhängig nachgebaut. Dabei haben wir einen Fehler in einer Folgeauswertung gefunden (Frühsignale „beim Anlegen“ enthielten spätere Werte) und die Werte korrigiert nachgerechnet.

---

## Folie 4 · Wie wir bewerten (~1,5 Min.)

**Titel:** Drei Regeln für eine ehrliche Bewertung

**1 · Wir sagen die Zukunft vorher.**
Training 2015–2019 · Kalibrierung 2020 · Test 2021. Ein zufälliger Split würde Tickets derselben Zeit mischen und die Güte überschätzen. Server-/Cloud-Zwillinge (39 % der Tickets) bleiben immer im selben Teil.

**2 · Fehler kosten unterschiedlich viel.**
Wir zählen nicht Treffer, sondern **Fehlerkosten je 100 Tickets**:

| Fehler | Gewicht | in Euro |
|---|---|---|
| falsch zugeordnet (Produkt, Komponente, Typ) | 1 | [C1] |
| Prüfung durch einen Menschen | 0,3 (Priorität/Severity: 1) | [C1] |
| Severity zu niedrig: Critical / Major | 5 / 2 je Stufe | [C1] |
| Priorität zu niedrig: Highest / High / Medium | 5 / 3 / 1 je Stufe | [C1] |
| zu hoch eingestuft | 0,5 je Stufe | [C1] |

Beispiel: Einen kritischen Bug als „Minor“ abzulegen kostet 10, einen harmlosen als „kritisch“ zu markieren 1. Vergleichsmaßstab ist immer die einfachste Regel (z. B. „immer Low“).

**3 · Die Sicherheitsangabe muss stimmen (Kalibrierung).**
Sagt das Modell „80 % sicher“, soll es in 8 von 10 Fällen richtig liegen. Wir justieren das am Jahr 2020 nach. Erst dann darf das Modell selbst entscheiden, wann ein Ticket besser an einen Menschen geht.

**Fußnote:** Verglichen werden alle Verfahren auf denselben 1.000 Test-Tickets (LLMs sind langsam); Kernaussagen zusätzlich auf der vollen Testmenge und mit Konfidenzintervall.

**Sprechernotiz:** Diese drei Regeln erklären, warum manche Ergebnisse in Teil 4 bescheidener aussehen als eine reine Trefferquote. 95 % Treffer können wertlos sein, 63 → 32 Fehlerkosten können viel Geld sein.

---

## Begriffe (einheitlich mit den Vertiefungen)

| Begriff auf den Folien | Bedeutung |
|---|---|
| beim Anlegen / Anfangszustand | Stand des Tickets zum Erstellzeitpunkt, aus der Historie rekonstruiert |
| Fehlerkosten je 100 Tickets | Summe der Gewichte aus Folie 4, kostenoptimale Entscheidung |
| Mehrheitsregel / Regel | einfachste Vergleichsbasis (z. B. „immer Low“, „Bug-Vorlage → Bug“) |
| volle Testmenge / Stichprobe | alle Tickets aus 2021 / 1.000 davon für den Vergleich mit LLMs |
| Bearbeiterkonto | Konto, das vor dem Anlegen schon fremde Tickets bearbeitet hat |
