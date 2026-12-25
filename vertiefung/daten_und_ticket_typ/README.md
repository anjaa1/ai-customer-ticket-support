# Rolle B · Daten und Grenzen

> **Hinweis zur Abgabe:** Dieser Ordner liegt jetzt im selben Repository wie der Spike. `umgebung.py` findet ihn ohne `SPIKE_REPO`. Die Beschreibung mit zwei getrennten Ordnern weiter unten gilt für den ursprünglichen Branch.

Ergebnisse der Pakete **B1** (Datenaufbereitung prüfen), **B2** (Teil 2 „Daten und Vorgehen“) und **B3** (Vertiefung Ticket-Typ / „echter Fehler?“).

Der Ordner ist eigenständig. Er enthält nur neue Dateien und ändert nichts am Spike-Repository oder an den Daten des Teams. Code und Daten des Spikes werden nur gelesen. Die einzige gewollte Ausnahme ist `stichprobe_teilen.py apply`.

## Kernaussagen

| Paket | Ergebnis |
|---|---|
| B1 | Die Datenaufbereitung des Spikes ist im Kern korrekt: Split, Zwillinge, Titel und Typ beim Anlegen stimmen zu 100 %. **Zwei Befunde mit Wirkung:** (K1) Die Frühsignale für die Priorität „beim Anlegen“ enthalten spätere Werte, korrigiert 41,0 → 47,8 Fehlerkosten. (K2) Die 1.000er-Stichprobe hängt an der Zeilenreihenfolge des Exports. Lösung ohne Code-Änderung ist eine gemeinsame Schlüsselliste. Alle 8 Punkte stehen in `datenpruefung/KORREKTURLISTE.md`. |
| B2 | 4 Folien zu Datensatz, Grenzen, CRISP-DM und Bewertungslogik mit Begriffsliste. Die Euro-Werte von C1 sind noch offen. |
| B3 | „Bug oder Wunsch?“ ist mit 95 % leicht, beantwortet aber eine Frage, die beim Kunden schon entschieden ist. „Echter Fehler?“ lässt sich mit Tracker-Daten nicht automatisieren: Weder TF-IDF noch ModernBERT schlagen die Mehrheitsregel. Die Empfehlung ist eine KI im Kundenkanal statt im Tracker. |

## Inhalt

```
umgebung.py                         Pfade zum Spike-Repository (für alle Skripte)
datenpruefung/                      B1
  PRUEFERGEBNISSE.md                alle Prüfungen mit Ergebnis
  KORREKTURLISTE.md                 K1–K8 mit Wirkung, Vorschlag und Adressat
  STICHPROBE.md                     Problem Stichprobe/Reihenfolge und Vorschlag
  stichprobe_teilen.py              gemeinsame Stichprobe exportieren / prüfen / übernehmen
  b1_01 … b1_09 *.py                Prüfskripte
  ergebnisse/                       Rohergebnisse, Handbewertung E2, Schlüsselliste der Stichprobe
ticket_typ/                         B3
  README_ticket_typ_abgewandelt.md  Ergebnis, Methoden 01–07, Grenzen
  01_baseline_spike_kopie.py        Kopie des Baseline-Skripts aus dem Repository
  02 … 07 *.py, hilfen.py           Experimente (07 = ModernBERT, Grafikkarte)
  alle_rechnen.ps1                  01–06 neu rechnen
  ergebnisse/                       Ergebnisse je Skript
praesentation/
  teil2_daten_und_vorgehen.md       B2: 4 Folien mit Sprechernotizen und Begriffsliste
  teil4_ticket_typ.md               B3: 3 Folien, Backup, Lessons Learned, Übergabe an A2
```

Dateien mit `_kopie` oder `_abgewandelt` im Namen stammen aus dem Spike-Repository und sind hier kopiert bzw. umgeschrieben. Alle anderen Dateien sind neu.

## Voraussetzungen

1. Eine lokale Kopie des Spike-Repositorys (Branch `spike/methodenvergleich`) mit
   - `analysis/data/parquet` und `analysis/data/metadata`: eigener Export aus MongoDB, siehe `analysis/README.md` dort,
   - `spike/.venv` mit `pip install -r spike/requirements.txt`,
   - erzeugten Aufgaben-Datensätzen `spike/work/tasks` (`python -m triage.s01_daten`).
2. Dieser Ordner liegt **neben** dem Repository-Ordner `ai-customer-ticket-support-spike-methodenvergleich`. Liegt er woanders, die Umgebungsvariable `SPIKE_REPO` auf den Repository-Ordner setzen.

## Ausführen

In diesem Ordner, mit dem Python aus `spike/.venv` des Repositorys:

```powershell
$py = "..\ai-customer-ticket-support-spike-methodenvergleich\spike\.venv\Scripts\python.exe"
& $py datenpruefung\b1_03_splits_zwillinge.py          # ein Prüfskript
& $py datenpruefung\stichprobe_teilen.py check          # eigene Stichprobe mit der Liste vergleichen
& .\ticket_typ\alle_rechnen.ps1                         # B3-Experimente 01–06 (CPU, ca. 10 Min.)
```

`b1_08` braucht vorher `b1_02c`, und `b1_09` braucht `b1_05`. Die Ergebnisse dafür liegen bereits in `ergebnisse/`.

ModernBERT (07) braucht eine Grafikkarte und läuft im Docker-Worker des Spikes (`spike/docker-compose.yml`, `.env` mit `JIRA_DATA_DIR`). Aufruf im Ordner `spike` des Repositorys:

```powershell
docker compose run --rm --no-deps -e TORCHDYNAMO_DISABLE=1 -e SPIKE_REPO=/repo -v "<Repository>\vertiefung:/repo/vertiefung:ro" -v "<dieser Ordner>:/rolle_b" --entrypoint python worker /rolle_b/ticket_typ/07_e1b_modernbert.py
```

Dauer auf einer RTX 4070 SUPER: etwa 18 Minuten für 6 Trainings.

## Datengrundlage und Grenzen

- Alle Zahlen beruhen auf einem eigenen Export (Standard-Import mit `mongorestore`). Die Daten sind identisch mit dem Spike, die Zeilenreihenfolge ist anders. Werte auf der **vollen Testmenge** hängen davon nicht ab. Werte auf der **1.000er-Stichprobe** weichen vom Spike-Bericht ab (siehe `datenpruefung/STICHPROBE.md`).
- Korrekturen am Code des Teams (K1–K8) sind nur vorgeschlagen, nicht umgesetzt. Wo Ergebnisse „korrigiert“ heißen, sind sie korrigiert nachgerechnet.
- Die Daten selbst (Public Jira Dataset, Montgomery et al. 2022, Zenodo 15719919, CC BY 4.0) liegen nicht in diesem Ordner. Die CSV-Dateien in `ergebnisse/` enthalten nur Ticket-Schlüssel, Kennzahlen und für die Handprüfungen kurze Textauszüge.
