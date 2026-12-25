# C1 – Wissenschaftlicher Bewertungsrahmen und Kostenmatrix für die Severity-Klassifikation

**Studienprojekt:** KI-basierte Support-Ticket-Optimierung  
**Stand:** 6. Dezember 2026  
**Status:** Arbeitsfassung zur Abstimmung im Projektteam; keine empirisch validierten Euro-Kosten

## 1. Problemstellung und Forschungsfrage

Die Einordnung von Softwarefehlern in die geordneten Severity-Klassen *Critical*, *Major* und *Minor* ist eine Entscheidung unter Unsicherheit. Klassifikationsgüte allein ist dabei kein hinreichendes Erfolgskriterium: Die Unterschätzung eines kritischen Ausfalls kann wesentlich größere Folgen haben als die vorsorgliche Höherstufung eines weniger gravierenden Fehlers. Für eine wirtschaftlich begründbare Automatisierung ist deshalb neben der statistischen Modellgüte eine explizite Modellierung der Fehlerfolgen notwendig (Elkan, 2001).

**Forschungsfrage:** Inwiefern reduziert eine kosten-sensitive und probabilistisch kalibrierte Severity-Klassifikation die erwarteten Fehlentscheidungskosten gegenüber einer konstanten Mehrheitsklassenentscheidung, und wie robust ist dieser Vorteil gegenüber alternativen Kostenannahmen?

**H1 – Kostenreduktion:** Die kostenoptimale Entscheidungsregel des ordinalen Modells K4 verursacht geringere gewichtete Fehlerkosten je 100 Tickets als eine Einstufung aller Tickets als *Minor*.

**H2 – Robustheit:** Die Kostenreduktion bleibt in mehreren vorab definierten Szenarien zur Unter- und Überbewertung sowie zu menschlichen Prüfkosten erhalten. Diese Hypothese wird szenarienweise geprüft und nicht aus dem Basisszenario abgeleitet.

**H3 – Prüflisten-Nutzen:** Eine auf den vorhergesagten Critical-Wahrscheinlichkeiten basierende Prüfliste identifiziert bei einer auf 5 % begrenzten Prüfkapazität einen größeren Anteil kritischer Tickets als eine zufällige Auswahl derselben Größe.

## 2. Datengrundlage und Studiendesign

- Quelle: Public Jira Dataset; Ticketaufgabe D2 (*Symptom Severity* im Endzustand, Eingabe: Titel + Beschreibung beim Anlegen).
- Trainingszeitraum: 2015–2019 (30.633 Bugs), Kalibrierung: 2020, Test: 2021.
- Für den im Spike dokumentierten Methodenvergleich wurde eine **feste Teststichprobe von 1.000 Tickets** verwendet. Das vollständige D2-Testset enthält 4.020 Tickets. Die primäre replizierte Analyse bleibt bei der vorgegebenen 1.000er-Stichprobe, damit die Zahlen mit dem Spike vergleichbar sind. Der gesamte Testsplit dient nur als zusätzliche Robustheitsprüfung und muss separat ausgewiesen werden.
- Modell: ordinales Verfahren K4 nach Frank und Hall (2001); Wahrscheinlichkeiten werden auf dem getrennten Kalibrierungssplit mittels Temperature Scaling kalibriert (Guo et al., 2017). Die Kalibrierungsparameter werden **nicht** anhand des Testsplits optimiert.
- Vergleichsverfahren: konstante Mehrheitsklassifikation (*Minor*), K4 mit wahrscheinlichster Klasse, K4 mit kostenoptimaler Entscheidungsregel sowie optional K4 mit einer idealisierten menschlichen Prüfoption.

**Datenstatus:** Die bereitgestellte ZIP enthält aggregierte Resultate sowie K4-Vorhersagewahrscheinlichkeiten (`spike/work/results/D2/K4.npz`), aber nicht die für eine ticketweise Neuberechnung erforderliche Datei `spike/work/tasks/D2.parquet` mit den Testlabels. Deshalb können neue Sensitivitätswerte und gepaarte Konfidenzintervalle erst nach Bereitstellung dieses Datensatzes berechnet werden. Vorliegende Spike-Zahlen werden im Folgenden als *Sekundärauswertung* gekennzeichnet.

## 3. Operationalisierung der Kostenmatrix

Die Matrix **C(y, a)** beschreibt die Kosten einer Entscheidung *a* bei tatsächlich vorliegender Severity *y*. Eine korrekte Einstufung hat per Definition Kosten von 0; die Fehlentscheidungskosten werden in **relativen Kosteneinheiten (KE)** angegeben. Diese dürfen ohne externe Bewertung **nicht** als Eurobeträge ausgegeben werden.

| Tatsächlich \ Entscheidung | Critical | Major | Minor |
|---|---:|---:|---:|
| **Critical** | 0 | 5 | 10 |
| **Major** | 0,5 | 0 | 2 |
| **Minor** | 1 | 0,5 | 0 |

Die Matrix stammt unverändert aus `spike/src/triage/tasks.py`: Unterklassifizierung von *Critical* wird mit 5 KE **je Stufe** bewertet, von *Major* mit 2 KE je Stufe; Überklassifizierung kostet 0,5 KE je Stufe. Die Asymmetrie bildet die plausible, aber bislang **nicht extern validierte** Annahme ab, dass übersehene schwere Störungen größeren Schaden verursachen als vorsorgliche Eskalationen. Die konkreten Zahlen 5, 2 und 0,5 sind normative Modellannahmen und müssen durch Stakeholder-Einschätzungen sowie gegebenenfalls historische Fallkosten plausibilisiert werden.

**Empfohlene Validierung:** Ein strukturierter Workshop mit Support-Leitung, Incident-Management und gegebenenfalls Produktverantwortlichen erfasst je Entscheidung (i) mögliche Auswirkungen, (ii) erforderliche Zusatzarbeit, (iii) Verzögerungen und Eskalationen und (iv) organisatorische bzw. vertragliche Folgekosten. Die Beteiligten bewerten Kostenbereiche getrennt; strittige Annahmen gehen als Spannweite in die Sensitivitätsanalyse ein. Eine Zeitersparnis darf nicht zugleich als geringerer Fehlerkostenpunkt und nochmals als separater Euro-Nutzen doppelt erfasst werden.

## 4. Kosten-sensitive Entscheidungsregel

Aus den vom Modell geschätzten Klassenwahrscheinlichkeiten \(\hat p(y\mid x)\) wird für jede mögliche Entscheidung der erwartete Verlust berechnet:

\[
R(a\mid x) = \sum_{y \in \{Critical,Major,Minor\}} \hat p(y\mid x)\, C(y,a).
\]

Die kostenoptimale Entscheidung ergibt sich als

\[
a^*(x) = \operatorname*{arg\,min}_{a} R(a\mid x).
\]

Eine optionale Weitergabe an einen Menschen kann berücksichtigt werden, wenn der erwartete Modellverlust den angenommenen Prüfaufwand \(c_H\) übersteigt:

\[
\text{Menschliche Prüfung, falls } \min_a R(a\mid x) > c_H.
\]

**Interpretationsgrenze:** Die bisherige Implementierung (`metriken.py`) setzt im Fall einer menschlichen Prüfung eine fehlerfreie Korrektur an und berechnet ausschließlich den Prüfkostenpunkt. Dies ist eine *idealisierte Untergrenze* der Gesamtkosten, kein gemessener Human-in-the-loop-Betrieb. Für den Spike-Hauptwert von K4 wurden **0 % der Tickets** an Menschen abgegeben. Die gemeldeten 22,5 % an anderer Stelle beziehen sich auf *automatisch akzeptierte Tickets bei Konfidenzschwelle 0,9*, nicht auf eine realisierte menschliche Übergabe bei der Kostenregel.

Die operationalisierte Kennzahl lautet:

\[
\operatorname{Kosten}_{100} = \frac{100}{N}\sum_{i=1}^{N} C(y_i,a_i).
\]

## 5. Vorliegende Ergebnisse (Sekundärauswertung des Spikes)

| Bewertungsstrategie | Fehlerkosten (KE / 100 Tickets) | Hinweis |
|---|---:|---|
| Stets *Minor* | 63,2 | Mehrheits-Baseline |
| K4, wahrscheinlichste Klasse | 50,0 | Standardklassifikation |
| K4, kostenoptimale Entscheidung | 31,6 | Prognosewahrscheinlichkeiten + Kostenmatrix |
| K4, kostenoptimale Entscheidung mit menschlicher Prüfoption | 31,6 | Keine Übergabe im Basisszenario |

Die relative Differenz zwischen Mehrheits-Baseline und K4 beträgt

\[
\frac{63{,}2 - 31{,}6}{63{,}2} = 50\,\%.
\]

Es handelt sich um eine **Reduktion modellierter Kostenpunkte unter einer konkreten Kostenmatrix**, nicht um den Nachweis, dass im realen Supportprozess 50 % der tatsächlichen Kosten oder Arbeitszeit eingespart werden. Auch die 31,6 KE sind nicht direkt in Geld umrechenbar.

**Budgetgebundene Prüfliste:** Im Spike waren 30 von 1.000 Testtickets als *Critical* gelabelt. Die höchstbewerteten 5 % (50 Tickets) enthielten 17 dieser 30 Fälle. Daraus ergeben sich **Recall@5 % = 56,7 %** und **Precision@5 % = 34,0 %**. Zur Einordnung liegen einfache Wilson-95-%-Intervalle für den Recall bei ungefähr **39,2–72,6 %** und für die Precision bei **22,4–47,8 %** (kleine Critical-Fallzahl). Bei einer zufälligen Auswahl von 5 % der Tickets beträgt der erwartete Recall 5 %. Diese Prüflistenanalyse ist **separat** von der kostenoptimalen Klassifikationsentscheidung zu berichten.

## 6. Vorab definierte Sensitivitätsanalyse

Bei jeder Variation werden die Entscheidungen von K4 aus den kalibrierten Wahrscheinlichkeiten **unter der jeweils neuen Matrix neu berechnet**. Es reicht nicht, nur eine bestehende Confusion Matrix nachträglich umzubewerten, denn die optimale Entscheidung kann sich mit den Kosten ändern.

| Szenario | Critical-Unterbewertung je Stufe | Major-Unterbewertung je Stufe | Überbewertung je Stufe | Prüfkosten \(c_H\) |
|---|---:|---:|---:|---:|
| S0 – Original | 5 | 2 | 0,5 | 1 |
| S1 – geringerer Schaden | 2,5 | 1 | 0,5 | 1 |
| S2 – höherer Schaden | 10 | 4 | 0,5 | 1 |
| S3 – aufwendigere Prüfung | 5 | 2 | 0,5 | 2 |
| S4 – günstigere Prüfung | 5 | 2 | 0,5 | 0,5 |
| S5 – höhere Kosten durch Übertriage | 5 | 2 | 1 | 1 |

Die Szenarien sind **explorative Plausibilitätsbereiche**, keine empirisch geschätzten Kosten. Für jedes Szenario werden Baseline-Kosten, K4-Kosten (argmax, kostenoptimal, optional Prüfung), Prüfanteil und absolute/relative Kostendifferenz ausgewiesen.

**Wichtig:** Das Szenario mit Prüfoption wird nur unter der expliziten Annahme fehlerfreier menschlicher Beurteilung beurteilt; eine realistische Pilotierung muss die Qualitäts- und Durchlaufzeitkosten menschlicher Entscheidungen separat messen.

## 7. Statistische Auswertung und Entscheidungskriterien

1. **Primäre Zielgröße:** Kostenreduktion je 100 Tickets von *stets Minor* gegenüber kostenoptimalem K4, bei identischen Ticketfällen und identischer Kostenmatrix.
2. **Unsicherheit:** Gepaarter Bootstrap mit 2.000 Wiederholungen und festem Zufalls-Seed; auf jedem Ziehungssatz werden die ticketweisen Differenzen neu gemittelt. Berichtet werden Punktschätzer und 95-%-Perzentilintervalle. Die Konfidenzintervalle erfassen Stichprobenunsicherheit **bei fixiertem Modell**, nicht die Variation durch erneutes Training oder Veränderungen des Kundenprozesses (Efron & Tibshirani, 1986).
3. **Sekundäre Kennzahlen:** Macro-F1, Recall für Critical, AUROC Critical, Brier Score/ECE, Anteil übergebener Tickets, Precision@5 % und Recall@5 %.
4. **Robustheit:** Die 1.000er-Teststichprobe bleibt der primäre Vergleich; der vollständige Testsplit mit 4.020 Tickets wird ergänzend analysiert und als solcher gekennzeichnet. Bei wiederholten Kostenannahmen handelt es sich nicht um unabhängige Bestätigungstests.
5. **Management-Interpretation:** Die Beibehaltung des Kostenvorteils in mehreren **plausiblen** Szenarien stützt die Empfehlung. Fällt der Vorteil bei leicht veränderten Annahmen weg, muss die Bewertung als sensitiv bzw. unsicher ausgewiesen werden.

Die präzise Hypothesenentscheidung ist **noch offen**, solange die ticketweisen Labels und die daraus neu berechneten Szenarioergebnisse nicht vorliegen.

## 8. Limitationen und interne Validität

- **Labeldefinition:** Die Zielgröße ist das Jira-Feld *Symptom Severity im Endzustand*. Dieses ist eine historische Organisationsentscheidung und nicht zwangsläufig eine unabhängige Messung des realen Kundenschadens.
- **Übertragbarkeit:** Atlassian-Jira-Tickets (2015–2021) bilden keinen repräsentativen Querschnitt aller Supportorganisationen; eine Anwendung auf deutschsprachige Tickets oder andere Unternehmen erfordert eine neue Validierung.
- **Seltene Ereignisse:** In der Teststichprobe gibt es nur 30 Critical-Fälle. Entsprechend breit sind Intervalle für die Erkennung kritischer Tickets.
- **Annahmen der Kostenmatrix:** Die relative Schadenshöhe wurde nicht aus Abrechnungsdaten oder Incident-Reports bestimmt. Plausibilität ist noch kein Beleg für reale Wirtschaftlichkeit.
- **Menschliche Prüfung:** Der Code nimmt eine perfekte Prüfung an; zusätzliche menschliche Fehler, Wartezeiten und Kapazitätsgrenzen wurden bisher nicht gemessen.
- **Kalibrierung und Zeitdrift:** Änderungen der Klassenverteilung können Vorhersagewahrscheinlichkeiten und damit kostenoptimale Entscheidungen beeinflussen. Ein produktiver Einsatz benötigt Monitoring und periodische Re-Evaluation.

## 9. Vorläufiges Fazit

Die vorhandenen Spike-Ergebnisse sprechen dafür, dass K4 in der D2-Aufgabe eine erhebliche Reduktion **gewichteter Fehlentscheidungskosten** gegenüber einer konstanten Minor-Einstufung ermöglicht. Dieser Befund ist jedoch von den derzeit nicht extern validierten Kostenannahmen und von der Repräsentativität der historischen Labels abhängig. Eine belastbare Kundenempfehlung erfordert daher als nächsten Schritt eine vorab definierte Sensitivitätsanalyse, ticketweise Unsicherheitsintervalle und die fachliche Validierung der Kostenmatrix. Die budgetgebundene Critical-Prüfliste stellt eine zusätzlich untersuchbare Einsatzform dar und sollte nicht mit dem Kostenvergleich verwechselt werden.

## 10. Konkrete nächste Schritte für C1

1. Team um `spike/work/tasks/D2.parquet` bitten oder den Datenaufbereitungslauf reproduzieren.
2. Das beiliegende Skript `C1_02_kostenmatrix_sensitivitaet.py` ins Repository-Hauptverzeichnis kopieren und ausführen; Ergebnisse in `vertiefung/severity/ergebnisse/` übernehmen.
3. Die Matrix in einem kurzen Workshop fachlich begründen (Kostenfaktoren, Stakeholder, Unsicherheitsbereiche).
4. Den Methodik- und Ergebnisabschnitt mit echten Szenariowerten und Konfidenzintervallen vervollständigen.
5. Für die spätere Präsentation zwei Darstellungen erstellen: (i) Kostenvergleich inkl. Fehlerbalken, (ii) Robustheit des Vorteils über die sechs Szenarien.

## Literatur

- Elkan, C. (2001). *The Foundations of Cost-Sensitive Learning*. IJCAI 2001, 973–978. https://ijcai.org/proceedings/2001/133
- Frank, E., & Hall, M. (2001). *A Simple Approach to Ordinal Classification*. ECML 2001, 145–156. https://doi.org/10.1007/3-540-44795-4_13
- Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). *On Calibration of Modern Neural Networks*. ICML 2017, 1321–1330. https://proceedings.mlr.press/v70/guo17a.html
- Efron, B., & Tibshirani, R. (1986). *Bootstrap Methods for Standard Errors, Confidence Intervals, and Other Measures of Statistical Accuracy*. Statistical Science, 1(1), 54–75. https://doi.org/10.1214/ss/1177013815

**Projektnachweise:** `spike/src/triage/tasks.py`, `spike/src/triage/metriken.py`, `spike/work/results/D2/K4.json`, `spike/work/results/zusammenfassung.md`, `vertiefung/severity/README.md`.
