# Vertiefungen

Hier vertiefen wir einzelne Aufgaben aus dem Spike. Jede Vertiefung hat einen eigenen Ordner, einen eigenen Branch (`vertiefung/<thema>`) und eine verantwortliche Person. Die Ordner `severity/`, `prioritaet/` und `ticket_typ/` sind angelegt; weitere entstehen nach demselben Muster.

## Regeln

- **Eine Datei oder ein Ordner je Methode**, durchnummeriert in der Reihenfolge, in der wir sie ausprobieren: `01_baseline_spike.py`, `02_<methode>.py`, `03_<methode>/` …
- **01 ist immer die Baseline** aus dem Spike. Jede weitere Methode vergleicht gegen diesen Wert.
- **Gleiche Bewertung wie im Spike:** `basis.py` lädt den Datensatz und bewertet mit Stichprobe, Kostenmatrix und Kalibrierung. Split, Stichprobe und Kostenmatrix ändern wir nicht, weil die Ergebnisse sonst nicht vergleichbar sind.
- **Ergebnisse** schreibt jedes Skript nach `ergebnisse/<Skriptname>.json` (`basis.speichern`).
- **README je Vertiefung** nach der Vorlage unten. Die Tabelle „Methoden“ ist die Zusammenfassung dessen, was wir probiert haben: je Methode eine Zeile mit Was, Warum und Ergebnis.
- **Kurze Kommentare im Code:** eine Kopfzeile je Skript reicht; Begründungen stehen im README.

## Ausführen

Voraussetzungen:

- Umgebung aus `spike/` (siehe README im Hauptordner, Abschnitt „Umgebung“).
- Datensätze aus dem Spike unter `spike/work/tasks/` (siehe [spike/README.md](../spike/README.md), `s01_daten`).

Mit aktivierter Umgebung vom Repository-Ordner aus:

```bash
python vertiefung/severity/01_baseline_spike.py
```

`basis.py` bindet `spike/src` ein und setzt `SPIKE_WORK=spike/work` sowie `SPIKE_DATA=analysis/data`, wenn diese Variablen fehlen. Pakete: `spike/requirements.txt`.

Hinweis: K1 weicht zwischen Rechnern um bis zu 2 Fehlerkostenpunkte vom Spike ab. Annahme: Der Optimierer der logistischen Regression endet je nach Bibliotheksversion an leicht anderer Stelle. R und K4 stimmen exakt überein.

## Vorlage README

```markdown
# Vertiefung <Thema>

## Ergebnis
<1–3 Sätze, Kernaussage zuerst. Am Ende ausfüllen.>

## Problemstellung
<Was beim Kunden schiefläuft, 2–3 Sätze, mit Zahl.>

## Ziel
<Welche Frage wir beantworten und woran wir Erfolg messen.>

## Ausgangspunkt
<Ergebnis aus dem Spike, mit Zahl und Messbedingung.>

## Methoden
| Nr. | Methode | Was | Warum | Ergebnis |
|---|---|---|---|---|
| 01 | Baseline | Spike-Verfahren nachgerechnet | Vergleichswert | … |

## Grenzen und offene Punkte
```
