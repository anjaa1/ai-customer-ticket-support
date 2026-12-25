# Gemeinsame Stichprobe (K2) – Vorschlag fürs Team

## Problem

Es gibt keinen gemeinsamen Parquet-Export; jede Person exportiert selbst aus MongoDB. Der Inhalt ist dann gleich, die **Zeilenreihenfolge nicht**. Zwei Schritte in `s01_daten.py` hängen an der Reihenfolge:

- `finish`: Die 1.000er-Stichproben für Kalibrierung und Test werden mit `rng.choice` über Zeilenpositionen gezogen.
- `twin_safe`: Von einem Server/Cloud-Paar im selben Split bleibt der Zwilling, der zuerst in der Tabelle steht.

Test mit gemischter Reihenfolge (D1): Nur **20 %** der Stichprobe stimmen mit der eigenen überein. Folge: Alle Werte „auf der Stichprobe“ (LLM-Vergleich, Spike-Tabelle) unterscheiden sich zwischen Personen, z. B. D1 „immer Low“ 49,8 / 59,2 / 72,2 Fehlerkosten. Werte auf der **vollen Testmenge** sind nicht betroffen (nachgerechnet: identisch).

## Vorschlag A (sofort, ohne Code-Änderung): Liste teilen

Eine Person stellt die Liste bereit, alle übernehmen sie nach jedem `s01_daten`-Lauf:

```powershell
python datenpruefung\stichprobe_teilen.py apply datenpruefung\ergebnisse\stichprobe_schluessel.csv
```

- Liste: `ergebnisse/stichprobe_schluessel.csv` (16.910 Zeilen; 9 Aufgaben × cal/test, R3 kleiner; E3 braucht keine).
- Abgleich über die Zwillingsgruppe `gid`; wer den anderen Zwilling behalten hat, bekommt dieselbe Gruppe (`davon_gleicher_zwilling` zeigt das an).
- `check` vergleicht nur, `apply` bricht ab, wenn Gruppen fehlen, und schreibt dann nichts.
- Getestet: Reihenfolge gemischt → 20 % gleich; nach `apply` 100 % gleich.

## Vorschlag B (dauerhaft, Code-Änderung): Reihenfolge festlegen

In `s01_daten.py` vor `twin_safe` und Stichprobe nach `key` sortieren, z. B. am Anfang von `finish`:

```python
d = d.sort_values("key", kind="stable").reset_index(drop=True)
```

Dann ziehen alle unabhängig vom Export dieselbe Stichprobe. Nachteil: Die Stichprobe ändert sich einmalig gegenüber dem Spike; alle Stichprobenwerte (auch LLM-Läufe) müssten neu gerechnet werden. Nur nach Teamentscheidung und mit GitHub.

## Empfehlung

**A jetzt**, damit die Vertiefungen vergleichbar sind. B erst, wenn die LLM-Läufe ohnehin neu gerechnet werden.

**Nachtrag 06.12.2026:** Ein zweiter, unabhängiger Export aus dem Team (Colab, `mongorestore` mit einem Worker, das ist die Voreinstellung) hat **exakt dieselbe Zeilenreihenfolge** wie unser Export. Ein normaler Import ergibt also überall dieselbe Reihenfolge. Abweichend war nur der Original-Import des Spikes mit 4 parallelen Workern, und den kann niemand reproduzieren. Deshalb ist diese Liste der naheliegende Team-Standard. Wer normal importiert, bekommt sie meist ohnehin; `check` zeigt das sofort.
