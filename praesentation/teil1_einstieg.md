# Teil 1: Einstieg und Kundenfrage (Paket D1)

Entwurf, ca. 3 Minuten, 2 Folien. Zahlen aus der EDA (2019–2021, Massenänderungen herausgerechnet), Quelle je Zahl unten.

---

## Folie 1: So läuft die Triage heute

**Titel:** Jedes vierte Ticket wird von Hand nachsortiert

**Ablauf (als Flussdiagramm, links nach rechts):**

```
Ticket kommt rein  →  Eingangsprüfung        →  Routing                →  Dringlichkeit           →  Bearbeitung
(1.106 / Monat)       Typ richtig?              Produkt, Komponente        Priorität, Severity
                      Rückfrage nötig?          richtig?                   richtig?
                      Schon gemeldet?
```

**Handarbeit je 100 neue Tickets** (Balken unter dem Ablauf, je Schritt):

| Schritt | Eingriffe je 100 Tickets |
|---|---|
| Komponente korrigiert | 40,2 |
| Priorität korrigiert | 13,5 |
| Projekt gewechselt (z. B. Server ↔ Cloud) | 6,2 |
| Severity korrigiert | 3,9 |
| Typ korrigiert | 3,4 |
| **Summe Triage-Eingriffe** | **67,2** |
| zusätzlich: Rückfragen | 9,6 |
| zusätzlich: Duplikate | 3,9 |

**Kernaussage unten auf der Folie:** 28 % aller neuen Tickets brauchen mindestens einen manuellen Triage-Eingriff. Ein Duplikat wird im Median erst nach 15 Tagen erkannt.

**Sprechertext:**
> Unser Kunde bekommt jeden Monat rund 1.100 neue Tickets. Bevor jemand ein Ticket bearbeitet, wird es geprüft, zugeordnet und eingestuft. Bei 28 % der Tickets greift dabei ein Mensch korrigierend ein, im Schnitt 67 Mal je 100 Tickets. Am häufigsten wird die Komponente umgestellt, am zweithäufigsten die Priorität. Dazu kommen Rückfragen und Duplikate: Ein doppelt gemeldetes Problem fällt im Median erst nach gut zwei Wochen auf.

---

## Folie 2: Die Kundenfrage

**Titel:** „Was kann KI mit unseren Tickets?“

**Inhalt:**

- Welche Schritte der Triage kann KI übernehmen, und wie zuverlässig?
- Wo braucht KI mehr als den Ticket-Text, also Daten aus anderen Systemen?
- Ab welchem Volumen lohnt sich das?

**Unser Datensatz** (eine Zeile, Details in Teil 2): öffentlicher Bug-Tracker von Atlassian, 274.535 Tickets.

**Sprechertext:**
> Die Frage des Kunden ist bewusst offen: Was kann KI mit unseren Tickets? Wir haben sie in drei Teilfragen zerlegt: Was geht, was braucht Kontext, was lohnt sich. Die Antwort kommt am Ende als Empfehlung mit drei Quick Wins und zwei Piloten.

---

## Quellen

| Zahl | Wert | Quelle |
|---|---|---|
| Neue Tickets pro Monat (2019–2021) | 1.106 (Min. 809, Max. 1.709) | `analysis/reports/results/05_time.json`, Notebook 05 |
| Tickets mit manueller Triage | 27,9 % | `12_business_case.json`, Kennzahl `triage_tickets`, Notebook 12 |
| Triage-Eingriffe je 100 neue Tickets | 67,2 | `12_business_case.json`, Kennzahl `rate_triage`, Diagramm `12_business_case_eingriffe` |
| Aufteilung nach Feld | Komponente 40,2 · Priorität 13,5 · Projekt 6,2 · Severity 3,9 · Typ 3,4 | ebenda, Diagramm `12_business_case_eingriffe` (ohne Bearbeiterwechsel, 33,7) |
| Rückfragen je 100 neue Tickets | 9,6 | `12_business_case.json` |
| Duplikate je 100 neue Tickets | 3,9 | `12_business_case.json`, Kennzahl `rate_duplikat` |
| Median Tage bis ein Duplikat erkannt ist | 15,3 | `12_business_case.json` |
| Tickets im Datensatz | 274.535 | `README.md` |

## Hinweise für das Team

- Der Arbeitsplan nennt die 28 % „umsortiert“. Genau ist: Tickets mit mindestens einem manuellen Triage-Eingriff (Komponente, Priorität, Projekt, Severity oder Typ). Auf der Folie deshalb „von Hand nachsortiert“.
- Bearbeiterwechsel (33,7 je 100) zählt die EDA nicht zur Triage und steht deshalb nicht in der Summe.
- 69 % der neuen Tickets legen Konten mit Bearbeiterrolle an, nur 31 % Kunden. Wenn jemand fragt, ob das echte Kundentickets sind: Das gehört zu den Grenzen in Teil 2 (Rolle B).
