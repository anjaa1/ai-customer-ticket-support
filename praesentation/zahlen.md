# Zahlentabelle · einzige Quelle für Zahlen auf den Folien

Stand 2026-12-17. Folien-Dateien nennen nur die ID. Ändert sich ein Wert, ändert er sich nur hier.

**Mengen:** `S1000` = Spike-Stichprobe, 1.000 Test-Tickets 2021 (Original-Export des Spikes) · `voll` = volle Testmenge 2021 der Aufgabe · `Test 2020` = zweiter Testzeitraum (Training 2015–2018) · `EDA 19–21` = neue Tickets 2019–2021, ohne Massenänderungen · `Datensatz` = Rohexport Instanz Jira.

**Status:** `bestätigt` = gegen Quelldatei nachgeschlagen · `korrigiert` = Spike- oder Rollenwert durch Korrektur ersetzt, beide Werte genannt · `vorläufig` = Wert liegt vor, hängt aber an einer offenen Entscheidung (W-Nummer in `widersprueche.md`) · `Annahme` = keine Messung, begründet in der Quelle.

**Einheit „FK“** = Fehlerkosten je 100 Tickets (bei Bugs: je 100 Bugs) in Kosteneinheiten (KE) der Kostenmatrix (`spike/src/triage/tasks.py`). Niedriger ist besser.

**Stichprobenprüfung (Kriterium 1e):** Folgende 9 Werte sind von Rolle A in der JSON-Quelle nachgeschlagen und stimmen: DATA-VOLUMEN, IST-EINGRIFFE, SEV-K4-S1000, SEV-K4-VOLL, PRIO-48H-TK, PRIO-48H-DIFF, PRIO-K1-0H-TK, ROUT-GROB-AUTO, TYP-KONTO.

## Datensatz und Ausgangslage

| ID | Aussage | Wert | Einheit | Menge | Quelle (Datei · Kennzahl) | Status | Folie |
|---|---|---|---|---|---|---|---|
| DATA-TICKETS | Tickets der Instanz Jira nach Entfernen von 10 doppelten Zeilen | 274.535 | Tickets | Datensatz | `README.md` (Spike-Branch) Z. 3: Rohexport 274.545, davon 10 doppelt | bestätigt (W3) | `cover`, `daten`, `ist` |
| DATA-TICKETS-ROH | Zeilen im Rohexport | 274.545 | Zeilen | Datensatz | ebenda; B `teil2_daten_und_vorgehen.md` Folie 1 | bestätigt (W3) | nur Fußnote |
| DATA-AB2015 | Tickets ab 2015 (genutzter Zeitraum) | 121.100 | Tickets | Datensatz | B `teil2_daten_und_vorgehen.md` Folie 1; B `PRUEFERGEBNISSE.md` (121.102 aus `issues_raw`) | vorläufig (Differenz 2, W12) | `daten` |
| DATA-ZEITRAUM | Zeitraum des Datensatzes; späte Labels (Duplikat, Rückfrage, echter Bug) nur bis | 2002 bis 01/2022; 2021-09-30 | Datum | Datensatz | B Teil 2 Folie 1–2; `spike/DATEN.md` Regeln | bestätigt (Text) | `daten` |
| DATA-INSTANZEN | Jira-Instanzen im Public Jira Dataset | 16 | Instanzen | Datensatz | Montgomery et al. (2022), Q1 | bestätigt | `daten` |
| DATA-AENDERUNGEN | Einträge der Änderungshistorie | 5,7 | Mio. | Datensatz | B Teil 2 Folie 1; `PRUEFERGEBNISSE.md` „5,69 Mio.“ | bestätigt | `daten` |
| DATA-KOMMENTARE | Kommentare | 779.000 | Kommentare | Datensatz | B Teil 2 Folie 1 | vorläufig (nicht nachgeschlagen) | `daten` |
| DATA-LINKS | Verknüpfungen | 202.000 | Links | Datensatz | B Teil 2 Folie 1 | vorläufig (nicht nachgeschlagen) | `daten` |
| DATA-PROJEKTE | Projekte / Produktfamilien | 30 / 24 | Anzahl | Datensatz | B Teil 2 Folie 1 | vorläufig (nicht nachgeschlagen) | `daten` |
| DATA-ZWILLINGE | Anteil Server/Cloud-Zwillinge | 39 | % der Tickets | Datensatz | `docs/plan_teilaufgaben.md` Abschn. 3.2 (Projektordner); B Teil 2 Folie 4 | bestätigt (Text) | `aufbereitung` |
| DATA-TEST-SCHRUMPF | Test schrumpft durch Zwillingsgruppierung um | 15 | % | voll | `docs/plan_teilaufgaben.md` Abschn. 3.2 | bestätigt (Text) | `aufbereitung` |
| DATA-PRIO-LOW-ANLAGE | Priorität beim Anlegen ist „Low“ | 99 | % | Bugs | `docs/plan_teilaufgaben.md` Abschn. 3.2 | bestätigt (Text) | `aufbereitung` |
| DATA-ENGLISCH | Anteil englischer Texte | ≈ 99 | % | Stichprobe 3.000 Texte | B Teil 2 Folie 2 | vorläufig (nicht nachgeschlagen) | `daten` |
| DATA-KONTO | Neue Tickets von Konten, die beim Anlegen schon Bearbeiter sind | 60,0 | % | voll (E1-Test 2021, n = 10.971) | B `ticket_typ/ergebnisse/02_herkunft.json` · `E1.test.bearbeiter_beim_anlegen_%` | bestätigt (W4) | `daten`, `v_tickettyp` |
| DATA-KONTO-EDA | dieselbe Kennzahl mit Zukunftswissen (Rolle irgendwann) | 68,9 | % | EDA 19–21 | `reports/results/12_business_case.json` · `reporter_bearbeiter` | korrigiert → DATA-KONTO (nicht verwenden; W4) | – |
| IST-VOLUMEN | Neue Tickets pro Monat (Mittel 2019–2021; Min. 809, Max. 1.709) | 1.106 | Tickets/Monat | EDA 19–21 | `12_business_case.json` · `volumen`; D `teil1_einstieg.md` Quellen | bestätigt | `ist`, `businesscase` |
| IST-EINGRIFFE | Manuelle Triage-Eingriffe je 100 neue Tickets | 67,2 | je 100 Tickets | EDA 19–21 | `12_business_case.json` · `rate_triage` | bestätigt | `ist`, `businesscase` |
| IST-KOMP | davon Komponente | 40,2 | je 100 Tickets | EDA 19–21 | `12_business_case.json` · Diagramm `12_business_case_eingriffe` | bestätigt | `ist`, `b_komponente` |
| IST-PRIO | davon Priorität | 13,5 | je 100 Tickets | EDA 19–21 | ebenda | bestätigt | `ist`, `businesscase` |
| IST-PROJEKT | davon Projekt (Key, inkl. Server ↔ Cloud) | 6,2 | je 100 Tickets | EDA 19–21 | ebenda (`Key`) | bestätigt; Abgrenzung zu IST-FAMILIE siehe W13 | `ist` |
| IST-SEV | davon Severity | 3,9 | je 100 Tickets | EDA 19–21 | ebenda | bestätigt | `ist` |
| IST-TYP | davon Typ | 3,4 | je 100 Tickets | EDA 19–21 | ebenda | bestätigt | `ist` |
| IST-FAMILIE | Familienwechsel je 100 neue Tickets (ohne Server ↔ Cloud) | 3,88 | je 100 Tickets | EDA 19–21 | `12_business_case.json` · `rate_familie` | bestätigt | `businesscase` |
| IST-TRIAGE-ANTEIL | Tickets mit mindestens einem manuellen Triage-Eingriff | 27,9 | % | EDA 19–21 | `12_business_case.json` · `triage_tickets` | bestätigt | `ist` |
| IST-RUECKFRAGE | Rückfragen je 100 neue Tickets | 9,6 | je 100 Tickets | EDA 19–21 | `12_business_case.json` · `rate_rueckfrage` | bestätigt (Label-Güte K3, W8) | `ist`, `b_rueckfrage` |
| IST-DUPLIKAT | Duplikate je 100 neue Tickets | 3,9 | je 100 Tickets | EDA 19–21 | `12_business_case.json` · `rate_duplikat` | bestätigt | `ist`, `businesscase` |
| IST-DUP-TAGE | Median Tage bis ein Duplikat erkannt ist | 15,3 | Tage | EDA 19–21 | `12_business_case.json` · `dup_days` | bestätigt | `ist`, `b_aehnlich` |
| IST-DUP-TAG1 | Duplikate am ersten Tag erkannt | 21,1 | % | EDA 19–21 | `12_business_case.json` · `dup_1day` | bestätigt | `b_aehnlich` |
| IST-BUG-ANTEIL | Anteil Bugs an neuen Tickets | 47,1 | % | EDA 19–21 | `12_business_case.json` · `anteil_bug` | bestätigt | `businesscase` |

## Bewertungsrahmen

| ID | Aussage | Wert | Einheit | Menge | Quelle | Status | Folie |
|---|---|---|---|---|---|---|---|
| KM-FEHL | Falsch zugeordnet (Produkt, Komponente, Typ) | 1 | KE | – | `spike/src/triage/tasks.py`; B Teil 2 Folie 4 | bestätigt | `aufbereitung` |
| KM-MENSCH | Prüfung durch Menschen (Priorität/Severity: 1) | 0,3 | KE | – | `tasks.py` Z. 35, 74, 81 | bestätigt | `aufbereitung`, `businesscase` |
| KM-SEV-UNTER | Severity zu niedrig: Critical / Major je Stufe | 5 / 2 | KE | – | `tasks.py` Z. 81; C1 Abschn. 3 | bestätigt | `aufbereitung` |
| KM-PRIO-UNTER | Priorität zu niedrig: Highest / High / Medium je Stufe | 5 / 3 / 1 | KE | – | `tasks.py` Z. 74 | bestätigt | `aufbereitung` |
| KM-UEBER | zu hoch eingestuft je Stufe | 0,5 | KE | – | C1 Abschn. 3 | bestätigt | `aufbereitung` |
| SPLIT | Training 2015–2019 · Kalibrierung 2020 · Test 2021 | – | – | alle Aufgaben außer D3 | `spike/DATEN.md` Regeln; B `b1_03_ergebnis.json` | bestätigt | `aufbereitung`, `teilaufgaben` |

## Vertiefung Severity (D2)

| ID | Aussage | Wert | Einheit | Menge | Quelle | Status | Folie |
|---|---|---|---|---|---|---|---|
| SEV-K4-S1000 | K4 kostenoptimal gegen „immer Minor“ | 63,2 → 31,6 | FK | S1000 | `spike/work/results/D2/K4.json` · `stichprobe.kosten_mehrheit_je_100`, `stichprobe.kosten.kosten_je_100_kostenoptimal`; reproduziert mit `vertiefung/severity/01_baseline_spike.py` am 2026-12-17 | bestätigt (W2) | `v_severity`, `businesscase`, `empfehlung` |
| SEV-K4-VOLL | dieselbe Kennzahl auf der vollen Testmenge (n = 4.020) | 62,6 → 33,1 | FK | voll | `D2/K4.json` · `test.kosten_mehrheit_je_100`, `test.kosten.kosten_je_100_kostenoptimal` | bestätigt (W2) | `v_severity`, `businesscase` |
| SEV-K4-ARGMAX | K4, wahrscheinlichste Klasse | 50,0 (S1000) / 48,5 (voll) | FK | S1000 / voll | `D2/K4.json` · `kosten_je_100_wahrscheinlichste_klasse` | bestätigt | `v_severity` |
| SEV-AUROC | AUROC „Critical“ | 0,936 (S1000) / 0,909 (voll) | – | S1000 / voll | `D2/K4.json` · `dringend.auroc` | bestätigt | `v_severity` |
| SEV-PRUEF5 | Prüfliste: Anteil gefundener Critical bei 5 % markiert | 56,7 (S1000, 17 von 30) / 56,3 (voll) | % | S1000 / voll | `D2/K4.json` · `dringend.nach_anteil_markiert[markiert_%=5]`; C1 Abschn. 5 | bestätigt | `v_severity`, `businesscase` |
| SEV-PRUEF5-PREC | davon berechtigt bei 5 % markiert | 34,0 (S1000) / 33,3 (voll) | % | S1000 / voll | ebenda | bestätigt | `v_severity` |
| SEV-CRIT-ANTEIL | Anteil Critical im Test | 3,0 | % | S1000 / voll (119 von 4.020) | `D2/K4.json` · `dringend.anteil_dringend_%`, `je_klasse` | bestätigt | `v_severity` |
| SEV-REL | relative Senkung 63,2 → 31,6 | 50 | % | S1000 | C1 Abschn. 5 (Rechnung) | bestätigt | `v_severity` |
| SEV-REL-VOLL | relative Senkung 62,6 → 33,1 | −47 | % | voll | `nachrechnung/c1_sensitivitaet_voll.json` (Rechnung) | bestätigt (W2) | `empfehlung` |
| SEV-WILSON | Wilson-KI95 für Recall@5 % / Precision@5 % | 39,2–72,6 / 22,4–47,8 | % | S1000 (30 Critical) | C1 Abschn. 5 | bestätigt (Text) | `v_severity` |
| SEV-TRAIN | Trainings-Bugs D2 / Test voll / Kalibrierung | 30.633 / 4.020 / 3.900 | Bugs | – | B `b1_03_ergebnis.json` · `D2.n`; C1 Abschn. 2 | bestätigt | `v_severity` |
| SEV-S0…S5 | C1-Szenarien, K4 kostenoptimal gegen „immer Minor“: S0 Original · S1 geringer Schaden · S2 hoher Schaden · S3 teure Prüfung · S4 günstige Prüfung · S5 hohe Übertriage-Kosten | S1000: 63,2→31,6 · 31,6→21,6 · 126,4→48,7 · 63,2→31,6 · 63,2→31,6 · 63,2→43,2; voll: 62,6→33,1 · 31,3→21,6 · 125,2→47,7 · 62,6→33,1 · 62,6→33,1 · 62,6→43,2 | FK | S1000 / voll | `nachrechnung/c1_sensitivitaet_{stichprobe,voll}.json` · `szenarien[].baseline`, `k4_kostenoptimal` | bestätigt (S0 = SEV-K4-S1000 und SEV-K4-VOLL) | `v_severity`, `businesscase` |
| SEV-S-ERSPARNIS | Ersparnis K4 gegen „immer Minor“, kleinste Szenario-Ersparnis (S1) mit KI95 | voll: 29,5 (S0, KI95 24,5–34,8) · kleinste 9,7 (S1, KI95 7,5–11,9) | FK je 100 Bugs | voll | ebenda · `ersparnis_kostenoptimal`, `delta_ci95_kostenoptimal` | bestätigt | `v_severity`, `businesscase` |

## Vertiefung Priorität (D1)

Alle Werte von D sind ohne Korrektur K1 gerechnet (W1). Korrigierte Werte folgen aus Schritt 3.

| ID | Aussage | Wert | Einheit | Menge | Quelle | Status | Folie |
|---|---|---|---|---|---|---|---|
| PRIO-LOW-S1000 | „immer Low“ | 49,8 | FK | S1000 | `zusammenfassung.md` D1; D `01_baseline_spike.json` · `R (immer Low)` | bestätigt (W5) | `v_prioritaet` |
| PRIO-LOW-VOLL | „immer Low“ | 50,9 | FK | voll (5.103 Bugs) | D `04_robustheit.json` · `test_2021.immer_low` | bestätigt (W5) | `v_prioritaet` |
| PRIO-TEXT | nur Text (TF-IDF/SVD + LightGBM) | 52,5 (D) → 53,1 (Nachrechnung), KI95 49,1–57,5 | FK | voll | D `04_robustheit.json` · `test_2021.nur_text`; `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2021.nur_text` | korrigiert (Abweichung 0,6 im Text-Modell, Kontrolllauf ohne Fix ebenfalls 53,1) | `v_prioritaet`, `roadmap` |
| PRIO-K1-0H-TK | Text + Kontext beim Eingang (0 h), KI95 44,4–51,4 | 42,3 (D) · 41,0 (Spike V17) → **48,0** korrigiert (B: 47,8) | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2021.text_kontext_0h`; B `b1_05_v17.json` | korrigiert (W1) | `v_prioritaet` |
| PRIO-K1-0H-K | nur Kontext beim Eingang | 42,3 → 48,8 | FK | voll | `nachrechnung/prio_02_fruehsignale_48h_korrigiert.json` · `kontext_0h`; B `b1_05_v17.json` · `kontext_0_tage` | korrigiert (W1) | – |
| PRIO-K1-1T-TK | Text + Kontext nach 1 Tag | 39,2 (B-Original) · 39,8 (Spike) → 42,5 | FK | voll | B `b1_05_v17.json` | korrigiert (W1, W14) | `v_prioritaet` |
| PRIO-K1-7T-TK | Text + Kontext nach 7 Tagen | 34,3 (B-Original) · 33,8 (Spike) → 34,1 | FK | voll | B `b1_05_v17.json` | korrigiert (W1, W14) | `v_prioritaet`, `ruecksprung` |
| PRIO-24H-TK | Text + Kontext nach 24 h | 39,6 (D) → 41,9 | FK | voll | `nachrechnung/prio_02_fruehsignale_48h_korrigiert.json` · `text_und_kontext_24h` | korrigiert (W1) | `v_prioritaet` |
| PRIO-48H-TK | Text + Kontext nach 48 h, KI95 36,1–42,2 | 38,5 (D) → 39,1 | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2021.text_kontext_48h` | korrigiert (W1) | `v_prioritaet`, `roadmap` |
| PRIO-168H-TK | Text + Kontext nach 168 h, KI95 31,4–37,0 | 33,0 (D) → 34,2 | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2021.text_kontext_168h` | korrigiert (W1) | `v_prioritaet` |
| PRIO-168H-REL | relative Senkung nach 7 Tagen gegen nur Text (53,1 → 34,2) | −36 | % | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2021` (Rechnung) | korrigiert (W20) | `empfehlung`, `ruecksprung` |
| PRIO-48H-REL | relative Senkung nach 48 h gegen nur Text (53,1 → 39,1) | −26 | % | voll | ebenda (Rechnung) | korrigiert (W1) | `roadmap` |
| PRIO-48H-DIFF | 48 h gegen nur Text, gepaarter Bootstrap (2.000), KI95 −17,2 bis −11,2 | −14,0 (D) → −14,1 | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `differenzen_2021["text_kontext_48h minus nur_text"]` | korrigiert (W1) | `v_prioritaet`, `roadmap` |
| PRIO-48H-SUPPORT | Text + nur Support-Fälle nach 48 h, KI95 36,6–43,1 | 40,1 (D) → 39,8 | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2021.text_support_refs_48h` | korrigiert (W1) | `v_prioritaet` |
| PRIO-48H-AUROC | AUROC „dringend“ nach 48 h (nur Text 0,663) | 0,81 (D: 0,819) → 0,808 | – | voll | `nachrechnung/prio_02_fruehsignale_48h_korrigiert.json` · `text_und_kontext_48h.dringend_auroc` | korrigiert (W1) | `roadmap` |
| PRIO-SUPPORT-ANTEIL | Bugs mit Support-Fall beim Eingang / nach 48 h | 29,4 / 71,4 (D) → 1,4 / 69,4 | % | voll | `nachrechnung/prio_02_fruehsignale_48h_korrigiert.json` · `anteil_mit_signal_test_%` | korrigiert (W1: D zählte spätere Support-Fälle zum Eingang) | `v_prioritaet`, `roadmap` |
| PRIO-2020-DIFF | Test 2020: 48 h gegen nur Text, KI95 −18,8 bis −13,2 | −17,6 (D) → −16,0 | FK | Test 2020 | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2020["text_kontext_48h minus nur_text"]` | korrigiert (W1) | `v_prioritaet` |
| PRIO-48H-ABL | Ablation 48 h: Text + UIS / + Aktivität / + Severity | 49,4 / 49,4 / 47,7 (D) → 53,0 / 49,2 / 47,2 | FK | voll | `nachrechnung/prio_03_signal_wichtigkeit_korrigiert.json` · `text_plus` | korrigiert (W1) | `v_prioritaet` |
| PRIO-48H-OHNE-SUP | Text + alle Signale ohne Support-Fälle | 44,0 (D) → 46,6 | FK | voll | `nachrechnung/prio_03_signal_wichtigkeit_korrigiert.json` · `alle_ohne.support_refs` | korrigiert (W1) | `v_prioritaet` |
| PRIO-48H-SUP-VS-ALLE | Text + Support-Fälle gegen Text + alle Signale, 48 h, KI95 −1,3 bis +2,6 | +0,7 (D: +3,2, KI95 1,1–5,3) | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `differenzen_2021["text_support_refs_48h minus text_kontext_48h"]` | korrigiert (W1, W27) | `v_prioritaet` |
| PRIO-0H-GEWINN | Text + Kontext beim Eingang gegen nur Text (53,1 − 48,0) | 5,1 | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2021` (Differenz ohne eigenes KI) | korrigiert (W1, W21) | `v_prioritaet` |
| PRIO-48H-0H | 48 h gegen 0 h, KI95 −11,4 bis −6,4 | −3,7 (D) → −8,9 | FK | voll | `nachrechnung/prio_04_robustheit_korrigiert.json` · `differenzen_2021["text_kontext_48h minus text_kontext_0h"]` | korrigiert (W1) | `v_prioritaet` |
| PRIO-2020-48H | Test 2020: nur Text / Text + Kontext 48 h | 67,7 / 50,1 (D) → 67,3 / 51,3 | FK | Test 2020 | `nachrechnung/prio_04_robustheit_korrigiert.json` · `test_2020` | korrigiert (W1) | `v_prioritaet`, `roadmap` |
| PILOT-PRIO-GO | Go Priorität: FK ≥ 10 Punkte unter Text-Modell und AUROC „dringend“ ≥ 0,80 | 10 / 0,80 | FK / – | Schattenbetrieb | D `teil5_pilot_design.md` Folie 1 | Annahme (Setzung D, W6) | `roadmap`, `empfehlung` |
| PILOT-PRIO-NOGO | No-Go Priorität: Verbesserung < 5 Punkte oder < 50 % Bugs mit Support-Fall nach 48 h | 5 / 50 | FK / % | Schattenbetrieb | ebenda | Annahme (Setzung D) | `roadmap` |
| PILOT-KOMP-GO | Go Komponente: Top-1 ≥ 65 %, Top-3 ≥ 90 %; No-Go Top-3 < 85 % | 65 / 90 / 85 | % | Schattenbetrieb | D `teil5_pilot_design.md` Folie 2 („Zielwert, kein Messwert“) | Annahme | `roadmap`, `empfehlung` |
| PILOT-DAUER | Schattenbetrieb | 4–6 | Wochen | – | D `teil5_pilot_design.md`; Vorlage `roadmap` | Annahme | `roadmap` |
| PRIO-ENDSTAND | Text + Kontext im Endstand (Obergrenze, V14) | 29,7 | FK | voll | `folgeversuche_2.json` · `V14`; D `01_baseline_spike.json` | bestätigt | `v_prioritaet` |
| PRIO-LOW-DRIFT | Anteil „Low“ an Bugs 2015–2018 / 2020 / 2021 | ≈ 61 / 85,7 / 87,4 | % | je Jahr | D `04_robustheit.json` · `anteil_low_je_jahr_%` | bestätigt | `v_prioritaet`, `roadmap` |
| PRIO-CRIT-LOW | Kritische Fehler (Severity Critical) mit Priorität „Low“, 2015–2021 | 30 | % | Bugs 2015–2021 | D `vertiefung/prioritaet/README.md` Problemstellung; kein JSON | vorläufig (Quelle offen, W15) | `v_prioritaet` |

## Vertiefung Ticket-Typ (E1, E1b)

| ID | Aussage | Wert | Einheit | Menge | Quelle | Status | Folie |
|---|---|---|---|---|---|---|---|
| TYP-F1 | Macro-F1 „Bug oder Wunsch?“: Regel / TF-IDF / ModernBERT | 0,91 / 0,94 / 0,95 | – | voll (Regel, TF-IDF) / S1000 (ModernBERT) | B `teil4_ticket_typ.md` Folie 1; `zusammenfassung.md` E1 | bestätigt | `v_tickettyp`, `screening` |
| TYP-AENDERUNG | Typ nach dem Anlegen geändert (Test 2021 / Training) | 1,8 / 10,6 | % | voll | B `teil4_ticket_typ.md` Folie 1 | vorläufig (nicht nachgeschlagen) | `v_tickettyp` |
| TYP-KONTO | = DATA-KONTO | 60,0 | % | voll | B `02_herkunft.json` | bestätigt | `v_tickettyp` |
| TYP-VORLAGE | Bug-Vorlage im Text, Test / Training | 42,9 / 20,4 | % | voll | B `02_herkunft.json` · `bug_vorlage_%` | bestätigt | `v_tickettyp` |
| TYP-KEINBUG | Anteil „kein Bug“ Training / Test | 22,8 / 8,0 | % | voll | B `b1_07_ergebnis.json` · `e1b_kein_bug_%` | bestätigt | `v_tickettyp`, `ruecksprung` |
| TYP-E1B-FK | „echter Fehler?“: Mehrheitsregel / bestes Verfahren | 8,0 / 7,9 | FK | voll | B `teil4_ticket_typ.md` Folie 3 | vorläufig (7,9 nicht in JSON gefunden, W16) | `v_tickettyp` |
| TYP-E1B-AUROC | AUROC ModernBERT, Mittel 3 Startwerte | 0,64 | – | voll | B `README_ticket_typ_abgewandelt.md` Methode 07 | bestätigt (Text) | `v_tickettyp` |
| TYP-MASKIERT | Macro-F1 TF-IDF mit / ohne Vorlagen-Überschriften; Kunden ohne Vorlage | 0,935 → 0,922; 0,855 → 0,845 | – | voll | B `README_ticket_typ_abgewandelt.md` Methode 03 | bestätigt (Text) | `v_tickettyp` |
| TYP-E1B-JUNG | AUROC TF-IDF Training 2015–2019 / 2018–2019, gepaarter Bootstrap (2.000) Differenz +0,056 [0,009; 0,103] | 0,612 → 0,667 | – | voll (n = 1.143, 91 „kein Bug“) | B `05_e1b_bootstrap.json` | bestätigt | `v_tickettyp` |
| TYP-E1B-KUNDE | Kunden-Tickets: AUROC; 10 % markiert = berechtigt | 0,75; 36–39 % (Basis 11 %) | – / % | n = 277 | B `README_ticket_typ_abgewandelt.md` Methoden 04, 07 | bestätigt (Text) | `v_tickettyp` |

## Routing, Duplikate, Komponente, Rückfrage

| ID | Aussage | Wert | Einheit | Menge | Quelle | Status | Folie |
|---|---|---|---|---|---|---|---|
| ROUT-FEIN | Produktfamilie fein (14 Klassen), K1 Accuracy | 61,8 (S1000) / 63,4 (voll) | % | S1000 / voll | `spike/work/results/R1/K1.json` · `stichprobe.accuracy`, `test.accuracy` | bestätigt (W7) | `b_routing` |
| ROUT-GROB | Grobzuordnung „Jira-Familie oder anderes Produkt“, Stufe 1 richtig | 81,2 | % | S1000 | `folgeversuche_2.json` · `V11_zweistufiges_routing.nur_stufe1.accuracy` | bestätigt (W7) | `b_routing`, `empfehlung` |
| ROUT-GROB-AUTO | davon automatisch entschieden (Schwelle 0,725) | 77,5 (gerundet 78) | % | S1000 | `folgeversuche_2.json` · `V11.nur_stufe1.automatisch_%`; `spike/BEFUNDE.md` Z. 51 | bestätigt (W17 entkräftet: mit Schwelle aus Kalibrierung 77,7) | `b_routing`, `businesscase`, `empfehlung` |
| ROUT-GROB-AUTO-KAL | automatisch mit Schwelle aus der Kalibrierung 2020: S1000 (Schwelle 0,725) / voll (Schwelle 0,675); Kosten 16,3 / 16,2 | 77,7 / 79,6 | % | S1000 / voll (n = 10.989) | `nachrechnung/routing_w17.json` · `schwelle_aus_kal_stichprobe`, `schwelle_aus_kal_voll` | bestätigt | Fußnote `b_routing` |
| ROUT-GROB-AUTO-RICHTIG | richtig unter den automatisch entschiedenen (Schwelle 0,725) | 87,6 (S1000) / 88,0 (voll) | % | S1000 / voll | `nachrechnung/routing_w17.json` · `schwelle_aus_kal_stichprobe.*.richtig_unter_automatischen_%` | bestätigt | `businesscase` |
| ROUT-GROB-VOLL | Grobzuordnung Stufe 1 richtig, volle Testmenge | 80,8 | % | voll | `nachrechnung/routing_w17.json` · `accuracy_%.test_voll` | bestätigt | `b_routing` |
| ROUT-GROB-FK | Kosten Stufe 1 mit Mensch | 16,2 | FK | S1000 | ebenda · `kosten_je_100` | bestätigt | `b_routing` |
| ROUT-OLI-FEIN | Oli, TF-IDF + Linear SVM, fein (12 Familien), Test 2017-12 bis 2022-01 (n = 51.104) / nur 2021 (n = 11.389) | 78,3 / 68,0 | % Accuracy | Test 2017–2022, Endtext, keine Zwillingsgruppen | `Olis-Branch:routing_vergleich.csv`; `nachrechnung/routing_oli_abgleich.json` · `oli_je_jahr` | bestätigt (W7) | Fußnote `b_routing` |
| ROUT-OLI-GROB | Oli, grob (Jira, Jira Software, JSM zusammengefasst), gesamt / nur 2021 | 89,1 / 86,0 | % Accuracy | wie ROUT-OLI-FEIN | ebenda | bestätigt (W7) | Fußnote `b_routing` |
| ROUT-MARC | marc-wip, 12 Klassen (Jira-Produkte zusammengefasst), Top-1; ab Konfidenz 0,7: 80 % automatisch bei 91,2 % richtig | 83,8 | % | Training < 2018, Test ab 2018 (n = 55.657) | `marc-wip:PRODUCT_ROUTING.md` Abschn. Results | bestätigt (W7) | Fußnote `b_routing` |
| DUP-TOP5 | Ähnliche Tickets: Original unter den Top 5 (Cross-Encoder nachtrainiert) | 55,2 | % Recall@5 | 426 Duplikat-Anfragen 2020 bis 2021-09 | `zusammenfassung.md` E3 · `ce_ft2` | bestätigt | `b_aehnlich`, `businesscase`, `empfehlung` |
| DUP-TOP10 | Original unter den Top 10 | 64,8 | % Recall@10 | ebenda | ebenda | bestätigt | `b_aehnlich` |
| DUP-LLM | Ähnliche Tickets mit LLM (Qwen3 8B), Original unter Top 5 | 56,3 | % Recall@5 | 426 Duplikat-Anfragen | `spike/work/results/zusammenfassung.md` E3 · `llm@qwen3-8b` | bestätigt | `b_aehnlich` |
| KOMP-TOP3 | Komponente aus dem Text, Top-3 (K1) | 80,3 | % | S1000 | `zusammenfassung.md` R2 · K1 | bestätigt | `b_komponente`, `roadmap` |
| KOMP-LAYA | Laya fine-getunt Top-1 / Top-3 | 52 / 82 | % | S1000 | D `teil5_pilot_design.md` Folie 2 | vorläufig (nicht nachgeschlagen) | `b_komponente`, `roadmap` |
| KOMP-LLM | LLM (Qwen3 14B) ohne / mit 10 ähnlichen Tickets | 23,6 → 49,2 | % Accuracy | S1000 | `zusammenfassung.md` R2 · `L2@qwen3-14b`, `L4@qwen3-14b` | bestätigt | `b_komponente`, `empfehlung`, `ruecksprung` |
| RUECK-AUROC | Rückfrage aus dem Text, K1 | 0,63 | AUROC | S1000 | `zusammenfassung.md` E2 · K1 (0,635) | bestätigt | `b_rueckfrage` |
| RUECK-PRAEZ | Label „Rückfrage“: echte Rückfragen in Handprüfung | 13 von 40 (≈ 33) | % | 40 positive Test-Tickets | B `KORREKTURLISTE.md` K3; `b1_07_e2_handbewertung.csv` | bestätigt (Text) | `b_rueckfrage`, `ruecksprung` |
| BEARB-K1 | Bearbeiter aus dem Text (K1): Accuracy / Top-3 | 39,9 / 64,0 | % | S1000 | `spike/work/results/zusammenfassung.md` R3 · K1 | bestätigt | `b_bearbeiter` |
| BEARB-FK | Bearbeiter: Mehrheitsregel / K1 mit Mensch | 100,0 / 32,2 | FK | S1000 | ebenda · Kosten Mehrheit/Mensch | bestätigt | `b_bearbeiter` |
| REL-FK | Relevanz (D3): Mehrheitsregel / bestes Modell (K3, G) kostenoptimal | 11,8 / 11,8 (K3 12,7) | FK | S1000 (Split D3: Test 2019) | `zusammenfassung.md` D3 | bestätigt | `b_relevanz` |
| KASK-E1 | Kaskade Ticket-Typ (V8): TF-IDF / ModernBERT / Mensch entscheiden; Kosten 4,1 statt 4,2 (beste Einzelstufe) | 63,7 / 33,9 / 2,4 | % | S1000 | `spike/work/results/folgeversuche.json` · `V8_kaskade["E1:K1→E2"].beste_kaskade` | bestätigt (W31) | `roadmap` |
| KASK-LLM | Kaskade mit LLM als Stufe 2 (E1): Kosten | 6,3 (statt 4,1) | FK | S1000 | ebenda · `E1:K1→L1@qwen3-14b` | bestätigt | `roadmap` |

## Business Case

Rechenweg: `business_case_rechnung.md`. Alle BC-Werte `vorläufig`, weil sie an W2, W25, W26 und W30 hängen und Annahmen enthalten.

| ID | Aussage | Wert | Einheit | Menge | Quelle | Status | Folie |
|---|---|---|---|---|---|---|---|
| BC-ALT-BREAKEVEN | Break-even mit Standardannahmen Notebook 12 | 711 | Tickets/Monat | EDA 19–21 + Annahmen | `12_business_case.json` · `break_even` | korrigiert (BC-BREAKEVEN; reproduziert in `nachrechnung/business_case.json` · `abgleich_notebook_12`) | `businesscase` |
| BC-ALT-ERSPARNIS | Ersparnis je Ticket (Standardannahmen) | 3,30 | €/Ticket | ebenda | `12_business_case.json` · `ersparnis_ticket` | korrigiert in Schritt 5 | – |
| BC-ALT-KOSTEN | KI-Kosten pro Monat (Standardannahmen) | 2.355 | €/Monat | ebenda | `12_business_case.json` · `kosten_monat` | Annahme (Notebook 12) | – |
| BC-STUNDENSATZ | Arbeitskosten je geleistete Stunde, Abschnitt J, 2025 (keine Vollkosten) | 58,5 | €/h | – | Destatis PM Nr. 148 (Q3) | bestätigt | `businesscase` |
| BC-MIN-EINGRIFF | Minuten je Triage-Eingriff / je Duplikat / Vorschläge ansehen je Ticket | 6 / 10 / 0,1 (Spanne 3–12 / 5–20 / 0–0,3) | min | – | Notebook 12 `ASSUMPTIONS`; eigene Setzung | Annahme | `businesscase` |
| BC-KE-EURO | 1 KE = eine menschliche Prüfung = 6 min × 58,5 €/h | 5,85 | €/KE | – | C1 Abschn. 3 (c_H = 1 KE); BC-STUNDENSATZ; BC-MIN-EINGRIFF | Annahme | `businesscase` |
| BC-HEBEL-ROUTING | Grobes Routing: 3,88 Familienwechsel je 100 × 77,5 % × 87,6 % × 6 min | 0,154 / 170 | €/Ticket / €/Monat | 1.106 Tickets | `nachrechnung/business_case.json` · `basisfall.hebel_je_ticket_eur` | vorläufig (W25) | `businesscase` |
| BC-HEBEL-SEV | Severity: 47,1 % Bugs × 78,8 % mit Label × 29,5 KE je 100 × 5,85 € | 0,640 / 708 | €/Ticket / €/Monat | 1.106 Tickets | ebenda | vorläufig (W2, W26) | `businesscase` |
| BC-HEBEL-DUP | Ähnliche Tickets: 3,9 je 100 × 55,2 % × 10 min − 0,1 min | 0,112 / 124 | €/Ticket / €/Monat | 1.106 Tickets | ebenda | vorläufig | `businesscase` |
| BC-NUTZEN-TICKET | Nutzen der drei Quick Wins je Ticket | 0,91 | €/Ticket | – | `nachrechnung/business_case.json` · `basisfall.nutzen_je_ticket_eur` | vorläufig | `businesscase` |
| BC-NUTZEN-MONAT | Nutzen pro Monat | 1.003 | €/Monat | 1.106 Tickets | `nachrechnung/business_case.json` · `basisfall.nutzen_monat_eur` | vorläufig | `businesscase` |
| BC-KOSTEN-MONAT | Laufende Kosten: Betrieb 36 + Wartung 468 (8 h) + Einführung 780 (60 PT = 28.080 € / 36 Monate) | 1.284 | €/Monat | – | `nachrechnung/business_case.json` · `basisfall.kosten_aufteilung_monat_eur`; Q19 | Annahme (Wartung, Einführung) | `businesscase` |
| BC-NETTO | Netto pro Monat | −281 | €/Monat | 1.106 Tickets | `nachrechnung/business_case.json` · `basisfall.netto_monat_eur` | vorläufig | `businesscase` |
| BC-BREAKEVEN | Break-even Quick Wins (ohne Severity: 4.818) | 1.416 | Tickets/Monat | – | `nachrechnung/business_case.json` · `basisfall.break_even_tickets_monat` | vorläufig (W30) | `businesscase`, `empfehlung` |
| BC-BREAKEVEN-KOMP | Break-even mit Komponenten-Pilot (Zielwert 65 %) / mit beiden Piloten | 527 / 455 | Tickets/Monat | – | `nachrechnung/business_case.json` · `mit_pilot_komponente`, `mit_beiden_piloten` | Annahme (Go-Kriterium erreicht, gleiche Kosten) | `businesscase`, `roadmap` |
| BC-POT-KOMP | Potenzial Pilot Komponente / Pilot Priorität | 1,53 / 0,39 | €/Ticket | – | `nachrechnung/business_case.json` · `potenzial_pilot_*` | Annahme | `roadmap` |
| BC-SENS-SATZ | Break-even bei Stundensatz halb / doppelt | 1.456 / 1.396 | Tickets/Monat | – | `nachrechnung/business_case.json` · `sensitivitaet` | vorläufig | `b_businesscase` |
| BC-SENS-MIN | Break-even bei Minuten halb / doppelt | 3.174 / 672 | Tickets/Monat | – | ebenda | vorläufig | `b_businesscase` |
| BC-SENS-KOSTEN | Break-even bei Kosten halb / doppelt | 708 / 2.833 | Tickets/Monat | – | ebenda | vorläufig | `b_businesscase` |
| BC-BREAKEVEN-SCHLANK | Break-even bei Einführung 30 PT (Kosten 894 €/Monat), sonst Basisfall | 986 | Tickets/Monat | – | `nachrechnung/business_case.json` · `empfehlung_schlank_30pt` | vorläufig (Empfehlung zu W30) | `businesscase`, `empfehlung` |
| BC-NETTO-SCHLANK | Netto pro Monat bei 30 PT Einführung | +109 | €/Monat | 1.106 Tickets | ebenda · `netto_monat_eur` | vorläufig | `businesscase` |
| BC-GO-MINUTEN | Mindestminuten je Eingriff, ab denen der Break-even bei 30 PT unter 1.106 liegt | 5,4 | min | 1.106 Tickets | ebenda · `go_mindestminuten_je_eingriff` | vorläufig | `empfehlung`, `roadmap` |
| BC-SENS-C1 | Break-even im ungünstigsten C1-Szenario (S1) | 2.693 | Tickets/Monat | – | ebenda | vorläufig | `b_businesscase` |
| BC-STUNDEN | Eingesparte Arbeitszeit aus Routing und ähnlichen Tickets ((0,154 + 0,112) € × 1.106 / 58,5 €/h); Severity ist in KE bewertet, nicht in Stunden | 5,0 | h/Monat | 1.106 Tickets | `nachrechnung/business_case.json` · `basisfall.hebel_je_ticket_eur` | vorläufig | `ruecksprung` |
