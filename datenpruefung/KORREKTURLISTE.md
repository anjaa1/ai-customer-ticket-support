# B1 · Korrekturliste (Stand 29.11.2026)

Ergebnis der Datenprüfung (Paket B1). Der Code im Repository ist **nicht** geändert. Jede Korrektur ändert Daten oder Ergebnisse für das ganze Team und braucht deshalb eine Teamentscheidung. Belege: Skripte und JSON/CSV in diesem Ordner; Zusammenfassung in `PRUEFERGEBNISSE.md`.

| Nr. | Was | Wirkung | Wichtigkeit | An |
|---|---|---|---|---|
| K1 | V17 Frühsignale: NULL wird übersprungen | „Beim Anlegen“ 41,0 → 47,8; nach 1 Tag 39,2 → 42,5; 7 Tage unverändert | **hoch** | D (D2, D3), A (A2 Go/No-Go) |
| K2 | Stichprobe hängt an der Zeilenreihenfolge | Neuer Import = andere 1.000 Test-Tickets (nur 20 % gleich); D1-Baseline 49,8 ↔ 59,2 | **hoch** (jeder exportiert selbst) | alle, besonders C, D |
| K3 | Label E2 überwiegend Rauschen | ≈ 33 % Präzision (13/40) | mittel (Einordnung) | A (Backup-Folie Rückfrage), B3 |
| K4 | Beschreibung beim Anlegen: nachgetragener Text | nur Training, Test ±0,2 | niedrig (dokumentieren) | alle |
| K5 | Textbereinigung je nach Umgebung | 1.161 Beschreibungen, D2: 355 | niedrig | alle |
| K6 | `priority_initial` in Notebook 06 | 230 Tickets, nur EDA-Kennzahl | niedrig | A (EDA-Zahlen) |
| K7 | Label-Drift E1b | „kein Bug“ 22,8 % → 8,0 % | Einordnung | B3 (eigene Vertiefung) |
| K8 | Docker-Worker: ModernBERT bricht ab („Failed to find C compiler“) | E2-Läufe im Image nur mit Umgehung | mittel (für alle mit GPU) | alle, die E2 rechnen |

## K8 · Docker-Worker ohne C-Compiler (06.12.2026)

ModernBERT nutzt in transformers 4.57 `torch.compile`; dafür braucht Triton einen C-Compiler, den `python:3.12-slim` nicht hat. Umgehung ohne Neubau: `docker compose run … -e TORCHDYNAMO_DISABLE=1 …` (getestet, Laufzeit unkritisch). Dauerhafte Lösung im `spike/Dockerfile`: `gcc` zusätzlich zu `libgomp1` installieren oder `ENV TORCHDYNAMO_DISABLE=1` setzen. Sonst läuft das Image (RTX 4070 SUPER, torch 2.7.1+cu128, CUDA im Container verfügbar).

## K1 · V17 Frühsignale (hoch)

`spike/src/triage/s07_folgeversuche_2.py`, Funktion `v17`, innere Funktion `as_of`:

```python
before = x[x["created"] <= x["t"]].groupby("issue_key")["to_string"].last(skipna=False)
first_from = x.groupby("issue_key")["from_string"].first(skipna=False)
```

Grund: `groupby().first()` und `.last()` überspringen NULL. War z. B. „Support reference count“ beim Anlegen leer und wurde nach drei Tagen gesetzt, bekam das Ticket für den Zeitpunkt „Eingang“ den späteren Wert. Betroffen im Test: 1.429 von 5.103 Bugs (Support-Fälle), 704 (UIS), 0 (Severity).

| Merkmale | Original | korrigiert |
|---|---|---|
| Text + Kontext beim Anlegen | 41,0 (AUROC 0,783) | **47,8 (0,693)** |
| nur Kontext beim Anlegen | 42,3 (0,755) | 48,8 (0,609) |
| Text + Kontext nach 1 Tag | 39,2 (0,803) | 42,5 (0,783) |
| Text + Kontext nach 7 Tagen | 34,3 (0,845) | 34,1 (0,852) |

Folgen für D: Die Aussage „früh vorhersagbar“ gilt erst ab einigen Tagen. Das Go/No-Go-Kriterium „Fehlerkosten unter 40 mit Signalen der ersten 48 Stunden“ ist mit den korrigierten Werten (1 Tag: 42,5) offen. Der neue 48-Stunden-Lauf in D2 sollte die korrigierte Fassung nutzen. Nachweis: `b1_05_v17_fruehsignale.py`, `ergebnisse/b1_05_v17.json`.

Einzelfälle: `b1_09_fruehsignale_einzelfaelle.py` rechnet 10 Testtickets (5 betroffen, 5 nicht) unabhängig je Ticket aus der Historie nach. 90 von 90 Werten stimmen mit der korrigierten Fassung überein. Der Team-Code liegt nur bei den betroffenen Tickets daneben (11 Werte; 6 bei 0 Tagen, 3 bei 1 Tag, 2 bei 7 Tagen). Typischer Fall: Support-Fälle beim Anlegen leer, wenige Stunden später 1 gesetzt; der Team-Code zeigt schon beim Anlegen 1. Lesbare Tabelle: `ergebnisse/b1_09_einzelfaelle.md`.

## K2 · Stichprobe und Reihenfolge (mittel)

`s01_daten.finish` zieht die Stichprobe über Zeilenpositionen (`rng.choice(idx, …)`), `twin_safe` behält per `drop_duplicates("gid")` den ersten Zwilling. Die Reihenfolge kommt aus MongoDB; der Original-Import lief mit vier parallelen Workern und ist nicht reproduzierbar.

Vorschlag: in `s01_daten.base()` am Ende `allx` und `df` nach `key` sortieren (ebenso EDA 04/09 vor `.sample`). Danach erzeugt jeder Import dieselben Datensätze. Nachteil: Die Stichprobe ändert sich einmalig gegenüber dem Spike-Bericht. Bis zur Entscheidung: Kennzahlen zusätzlich auf der vollen Testmenge berichten.

**Nachtrag 06.12.2026:** Es gibt keinen gemeinsamen Export; jede Person exportiert selbst. K2 wird damit **hoch**: Bei gemischter Reihenfolge stimmen nur 20 % der Stichprobe überein. Sofortlösung ohne Code-Änderung: gemeinsame Schlüsselliste mit `stichprobe_teilen.py` übernehmen. Details und Empfehlung: `STICHPROBE.md`.

## K3 · Label E2 (Einordnung)

Die Heuristik „Kommentar einer anderen Person mit Fragezeichen in 14 Tagen“ trifft in 13 von 40 Fällen eine echte Rückfrage nach fehlenden Angaben. Häufige Fehltreffer: Fragen nach Status oder ETA, interne Abstimmung, Fragen anderer Kunden. „E2 trägt nicht“ lässt sich daher nicht von „das Label taugt nicht“ trennen. Handbewertung: `ergebnisse/b1_07_e2_handbewertung.csv`.

## K4 · Beschreibung beim Anlegen (dokumentieren)

`s01_daten.first_value` nutzt `arg_min(from_string, created)`; DuckDB überspringt dabei NULL. Bei leerer Anfangsbeschreibung wird der erste eingetragene Text genommen. Das ist in 97 % der Fälle der Melder selbst innerhalb weniger Minuten, also eher erwünscht. Empfehlung: Verhalten beibehalten, Regel in `DATEN.md` als bewusste Entscheidung aufnehmen („erster eingetragener Text des Anlegevorgangs“). Strenge Alternative: `arg_min_null`; Wirkung auf der Testmenge ±0,2.

## K5 · Textbereinigung (niedrig)

`s01_daten.clean`: `https?://\S+` durch `https?://[^\s ]+` ersetzen. Dann verhält sich der Filter in jeder Umgebung gleich. Ändert 1.161 Beschreibungen.

## K6 · Priorität beim Anlegen in Notebook 06 (niedrig)

`analysis/src/jira_eda/a06_changelog.py`, `initial_scalar`: `first = c.groupby("issue_key").first(skipna=False)` (ebenso `last`). Betrifft nur die EDA-Kennzahlen zur Prioritätsstabilität (230 Tickets).

## K7 · Label-Drift E1b (für B3)

„Support Request“, „Handled by Support“ und „Answered“ verschwinden nach 2019 aus dem öffentlichen Tracker. Der Kanal filtert solche Fälle inzwischen vorher. Das bestätigt die Spike-Deutung und ist eine Kernaussage für B3. „Won't Fix“ als „echter Bug“ ist eine Annahme und sollte auf der Folie stehen.
