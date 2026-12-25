# Nachrechnung Rolle A

Stand 2026-12-17. Dieser Ordner enthält die Nachrechnungen aus Schritt 3 (Priorität mit Fix K1, Severity-Szenarien C1) und Schritt 5 (Business Case). Alle Läufe liefen auf der CPU, nacheinander, ohne Sprachmodell.

## Ergebnis

- **Priorität (W1):** Mit Fix K1 sinken die Fehlerkosten nach 48 h von 53,1 auf 39,1 FK je 100 Bugs (−14,1, KI95 −17,2 bis −11,2). Das Go-Kriterium „≥ 10 Punkte unter Text-Modell“ hält nach 48 h. Beim Eingang hält es nicht: 53,1 → 48,0, also −5,1.
- **Severity (C1):** Der Vorteil von K4 gegen „immer Minor“ hält in allen sechs Szenarien. Die kleinste Ersparnis liegt bei 9,7 FK je 100 Bugs (S1, KI95 7,5–11,9, volle Testmenge).

## Dateien

| Datei | Inhalt | Erzeugt von |
|---|---|---|
| `prio_02_fruehsignale_48h_{original,korrigiert}.json` | Text, Kontext und Text + Kontext zu 0/24/48/168 h; Anteil Bugs mit Signal | `vertiefung/prioritaet_fix/02_fruehsignale_48h.py` |
| `prio_03_signal_wichtigkeit_{original,korrigiert}.json` | Ablation nach 48 h: Text + ein Signal, alle Signale ohne eines | `vertiefung/prioritaet_fix/03_signal_wichtigkeit.py` |
| `prio_04_robustheit_{original,korrigiert}.json` | KI95 aus 2.000 Bootstrap-Ziehungen, gepaarte Differenzen, 5 Startwerte, Test 2020 | `vertiefung/prioritaet_fix/04_robustheit.py` |
| `c1_sensitivitaet_{stichprobe,voll}.{json,csv}` | C1-Szenarien S0–S5 für K4 auf S1000 und voller Testmenge (n = 4.020), Prüfliste 5 % | `c1_sensitivitaet.py` |
| `business_case.py`, `business_case.json` | Business Case Schritt 5 | `business_case.py` |

## Methode

**Priorität.** Die Skripte in `vertiefung/prioritaet_fix/` sind Kopien von Marcs Skripten aus `origin/vertiefung/prioritaet` (97fbcc6). Geändert ist nur `signale.py`: Mit `K1_FIX=1` nutzt `_as_of` die Aufrufe `last(skipna=False)` und `first(skipna=False)`. Ein Feld, das zum Zeitpunkt t leer war, bleibt damit leer. Mit `K1_FIX=0` rechnen die Skripte wie das Original (Kontrolllauf). Marcs Dateien bleiben unverändert.

**Severity.** `c1_sensitivitaet.py` ist eine Kopie von `vertiefung/C1_02_kostenmatrix_sensitivitaet.py` (Oli). Ergänzt sind der Schalter `--voll` (volle Testmenge statt S1000) und das KI95 der Ersparnis für die reine Kostenregel (`delta_ci95_kostenoptimal`).

## Kontrolle

| Kennzahl | Referenz | Kontrolllauf | Abweichung |
|---|---|---|---|
| Priorität nur Kontext 168 h | D 35,1 | 35,1 | 0,0 |
| Priorität nur Text | D 52,5 | 53,1 | 0,6 |
| Priorität Text + Kontext 0 h | D 42,3 · Spike 41,0 | 41,4 | 0,9 · 0,4 |
| Priorität Text + Kontext 48 h | D 38,5 | 37,7 | 0,8 |
| Priorität Text + Kontext 168 h | D 33,0 · Spike 33,8 | 33,3 | 0,3 · 0,5 |
| Priorität korrigiert 0 h | B 47,8 | 48,0 | 0,2 |
| Severity S0, S1000 | 63,2 → 31,6 | 63,2 → 31,6 | 0,0 |
| Severity S0, voll | 62,6 → 33,1 | 62,59 → 33,1 | 0,0 |

Die Abweichungen der Text-Modelle liegen innerhalb der bekannten Spanne von 1,3 Punkten (W14, W29). Ursache sind Textmerkmale je Bibliotheksversion. Deshalb vergleichen wir korrigiert immer gegen Original aus demselben Lauf.

## Ausführen

Vom Repo-Ordner, nacheinander:

```
PYTHONIOENCODING=utf-8 K1_FIX=0 spike/.venv/Scripts/python.exe vertiefung/prioritaet_fix/02_fruehsignale_48h.py
PYTHONIOENCODING=utf-8 K1_FIX=1 spike/.venv/Scripts/python.exe vertiefung/prioritaet_fix/02_fruehsignale_48h.py
```

Ebenso `03_signal_wichtigkeit.py` und `04_robustheit.py`. Laufzeit je Skript 40 s bis 2 min. Danach:

```
PYTHONIOENCODING=utf-8 spike/.venv/Scripts/python.exe praesentation/nachrechnung/c1_sensitivitaet.py
PYTHONIOENCODING=utf-8 spike/.venv/Scripts/python.exe praesentation/nachrechnung/c1_sensitivitaet.py --voll
PYTHONIOENCODING=utf-8 spike/.venv/Scripts/python.exe praesentation/nachrechnung/business_case.py
```

Voraussetzung: Daten unter `analysis/data/` und Aufgaben unter `spike/work/tasks/` wie im Spike.
