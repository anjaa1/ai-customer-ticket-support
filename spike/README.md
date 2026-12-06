# Spike: Methodenvergleich für die Ticket-Triage

Wir haben neun Triage-Aufgaben mit allen gängigen Verfahren je einmal gerechnet: Regel, klassisches Machine Learning, Sprachmodelle und lokale LLMs. Alle Verfahren nutzen dieselben Daten und dieselbe Bewertung. Ergebnis: Drei Aufgaben tragen aus dem Text, zwei erst mit Kontext, vier tragen nicht.

## Ergebnis

Gemessen auf je 1.000 Test-Tickets aus 2021. Fehlerkosten: siehe Abschnitt „Bewertung“. Kürzel der Aufgaben und Verfahren: [README im Hauptordner](../README.md#kürzel). Die Verfahren stehen hier mit Namen, weil die Kürzel E1 und E2 auch Aufgaben bezeichnen.

| Aufgabe | Frage | Bestes Ergebnis | Einordnung |
|---|---|---|---|
| D2 | Wie schwer ist der Fehler (Severity)? | ordinales Modell (K4): Fehlerkosten 31,6 statt 63,2 je 100 Bugs; „kritisch“ AUROC 0,94 | trägt aus dem Text |
| R1 | Welches Produkt? | ModernBERT (E2): 63 % genau; TF-IDF (K1) Top-3 85 %; grob (Jira-Familie oder anderes Produkt) 81 % (V11) | grob trägt |
| E3 | Gibt es das Ticket schon (Duplikat)? | Hybrid + nachtrainierter Cross-Encoder: Original bei 55 % unter den Top 5, 65 % unter den Top 10 | trägt als Vorschlag |
| D1 | Welche Priorität? | aus dem Text kein Verfahren besser als „immer Low“; mit Support-Signalen nach 7 Tagen Fehlerkosten 52,5 → 33,8 (V17) | erst mit Kontext |
| R2 | Welche Komponente? | Laya fine-getunt (S1) Top-3 82 %; LLM mit 10 ähnlichen Tickets als Kontext 24 % → 49 % (V16) | erst mit Kontext |
| E1 | Bug oder Wunsch? | ModernBERT (E2): Macro-F1 0,95 (Regel 0,91) | zu leicht: Tickets sind vom Support aufbereitet (V15); ersetzt durch E1b |
| E1b | Ist der gemeldete Bug ein echter Fehler? | kein Verfahren besser als die Mehrheitsregel | trägt nicht |
| E2 | Braucht das Ticket eine Rückfrage? | TF-IDF (K1): Macro-F1 0,56; Label ist eine Heuristik | trägt nicht |
| R3 | Welche Person bearbeitet? | TF-IDF (K1): 40 % genau, Top-3 64 % | trägt nicht |
| D3 | Gehört der Wunsch zu den 10 % mit den meisten Votes? | kein Verfahren besser als die Mehrheitsregel | trägt nicht |

Alle Zahlen je Verfahren: `work/results/zusammenfassung.md`. Befunde und Folgeversuche mit Begründung: [BEFUNDE.md](BEFUNDE.md).

## Was der Spike ist und was nicht

- Je Verfahren ein Lauf mit Standardeinstellungen. Wir haben keine Parameter abgestimmt.
- LLMs nur lokal: Qwen3 mit 8 und 14 Mrd. Parametern über Ollama, einfache Prompts.
- Unterschiede von wenigen Prozentpunkten sind meist nicht belastbar (V9: Bootstrap-Intervalle).
- Der Spike zeigt, wo sich Vertiefung lohnt. Er ist kein fertiges Ergebnis.

## Bewertung

- **Daten und Split:** Training 2015–2019, Kalibrierung 2020, Test 2021. Regeln und Begründungen: [DATEN.md](DATEN.md).
- **Stichprobe:** Alle Verfahren werden auf derselben Stichprobe von 1.000 Test-Tickets verglichen, weil LLM und Laya je Ticket 0,2–1 s brauchen.
- **Fehlerkosten je 100 Tickets:** Fehler kosten unterschiedlich viel (`tasks.py`). Routing: Fehler 1, Prüfung durch einen Menschen 0,3. Priorität zu niedrig je Stufe: Highest 5, High 3, Medium 1. Severity zu niedrig: 5 bzw. 2. Zu hoch: 0,5 je Stufe. Die Gewichte sind Annahmen, nicht mit Euro-Werten belegt.
- **Kalibrierung:** Stimmt die Sicherheitsangabe eines Modells mit seiner Trefferquote überein? Gemessen mit ECE; Temperature Scaling auf dem Kalibrierungsjahr. Nur kalibrierte Modelle eignen sich, um unsichere Fälle an Menschen zu geben.
- **Kostenoptimale Entscheidung:** Das Modell wählt die Klasse mit den geringsten erwarteten Fehlerkosten, nicht die wahrscheinlichste.

## Verfahren

Eine Datei je Verfahren unter `src/triage/methods/`. Jedes Verfahren liefert Wahrscheinlichkeiten je Klasse.

| Kürzel | Datei | Was | Warum |
|---|---|---|---|
| R | `r_regel.py` | Stichwort-Regel oder Mehrheitsklasse | Untergrenze, die jedes Modell schlagen muss |
| K1 | `k1_tfidf_lr.py` | TF-IDF + logistische Regression | schnelle, gut kalibrierte Standard-Baseline |
| K2 | `k2_svm.py` | TF-IDF + lineare SVM, kalibriert | bei Text oft etwas stärker als K1 |
| K3 | `k3_lightgbm.py` | LightGBM auf Text plus Strukturmerkmalen | prüft, ob Länge, Vorlage, Code, Stacktrace etwas beitragen |
| K4 | `k4_ordinal.py` | ordinale Klassifikation (Frank & Hall) | bei Priorität und Severity ist eine Stufe daneben weniger schlimm als zwei |
| G | `g_zaehlregression.py` | Poisson-Regression auf Votes je Jahr (nur D3) | Votes sind Zählwerte |
| E1 | `e1_embeddings_lr.py` | Satz-Embeddings (bge-base) + logistische Regression | erfasst Bedeutung statt Wortlaut, ohne Training des Sprachmodells |
| kNN | `knn.py` | 25 ähnlichste Trainings-Tickets stimmen ab (nur R3) | viele kleine Klassen; ähnliche Fälle landen oft bei derselben Person |
| E2 | `e2_modernbert.py` | ModernBERT-base auf die Aufgabe fine-getunt | stärkstes Textmodell ohne LLM |
| S1b, S1 | `s1_laya.py` | Laya, ohne und mit Fine-Tuning | Entscheidungsmodell, das zu Text und Frage eine Wahrscheinlichkeit je Antwortoption liefert; optional |
| L1 | `l1_zero_shot.py` | lokales LLM ohne Beispiele | löst ein allgemeines LLM die Aufgabe ohne Training? |
| L2 | `l2_beispiele.py` | wie L1, plus 2 Beispiele je Klasse | zeigen Beispiele dem LLM die Bedeutung der Klassen? |
| L3 | `l3_basisraten.py` | wie L1, plus Häufigkeit je Klasse | wählt das LLM seltene Klassen dann seltener? |
| L4 | `l4_kontext.py` | wie L1, plus 10 ähnliche Tickets mit Antwort | wie viel hilft Kontext aus früheren Fällen? |

E3 (Duplikate) ist eine Suche, keine Klassifikation. Die Suchverfahren stehen in `s02_duplikate.py`: TF-IDF, BM25, Dense (bge), Hybrid (Rangfusion BM25 + Dense), Cross-Encoder, LLM-Reranking. Der nachtrainierte Cross-Encoder steht in `s06_cross_encoder.py`.

## Skripte

Die Skripte laufen in dieser Reihenfolge. Jedes Skript überspringt Ergebnisse, die schon vorliegen.

| Skript | Was | Ergebnis |
|---|---|---|
| `s01_daten.py` | Datensatz je Aufgabe mit festem Split | `work/tasks/<Aufgabe>.parquet`, `datenblatt.json` |
| `s02_duplikate.py` | E3: Suche nach dem Original | `work/results/E3/` |
| `s03_laeufe.py` | alle Verfahren auf allen Aufgaben (Tabelle `PLAN`) | `work/results/<Aufgabe>/<Verfahren>.json` und `.npz` |
| `s04_bericht.py` | Zusammenfassung aller Läufe | `work/results/zusammenfassung.md` |
| `s05_folgeversuche_1.py` | V2, V3, V4, V8 (Auswertung vorhandener Vorhersagen) | `work/results/folgeversuche.json` |
| `s06_cross_encoder.py` | V6, V6b: Cross-Encoder für Duplikate nachtrainieren | `work/results/E3/ce_ft*.json` |
| `s07_folgeversuche_2.py` | V9–V14, V17 | `work/results/folgeversuche_2.json` |

Gemeinsame Bausteine: `config.py` (Pfade, Split, Modelle), `tasks.py` (Aufgaben, Kostenmatrix), `metriken.py` (Bewertung), `encoders.py` (Embeddings, Cross-Encoder).

## Ausführen

Voraussetzung: Daten nach [analysis/README.md](../analysis/README.md), Notebook 06 ausgeführt.

**Ohne Grafikkarte** (R, K1–K4, G, alle Auswertungen), im Ordner `spike/`:

```bash
uv venv && uv pip install -r requirements.txt
export SPIKE_DATA=../analysis/data SPIKE_WORK=work PYTHONPATH=src
uv run python -m triage.s01_daten --task D2
uv run python -m triage.s03_laeufe --task D2 --method R,K1,K4
```

**Mit Grafikkarte** über Docker (alle Verfahren). Hinweis: Das Image mit der öffentlichen Basis (`python:3.12-slim` plus torch für CUDA 12.8) ist noch nicht getestet. Wenn der Build scheitert, zuerst den Weg ohne Grafikkarte nutzen.

```bash
cp .env.example .env                      # JIRA_DATA_DIR eintragen
docker volume create spike-hf-cache
docker volume create spike-ollama
docker compose build worker
docker compose run --rm --no-deps worker triage.s01_daten
docker compose run --rm --no-deps worker triage.s03_laeufe --task D2 --method E2
```

**LLM-Verfahren** brauchen zusätzlich den Container `llm`:

```bash
docker compose up -d llm
docker compose exec llm ollama pull qwen3:8b
docker compose run --rm --no-deps worker triage.s03_laeufe --task R1 --method L1@qwen3-8b
```

**Alles auf einmal:** `bash run_spike.sh` rechnet alle Läufe nacheinander. Vor jedem Job wartet das Skript, bis die Grafikkarte unter 65 °C ist. Ab 83 °C pausiert es die Container. `run_parallel.sh` rechnet drei Spuren parallel und ist auf eine Grafikkarte mit 16 GB abgestimmt.

**Laya** ist optional: Paket `laya` 0.4.29 und ein Basis-Checkpoint. In `.env` `LAYA=1` und `LAYA_CHECKPOINTS` setzen, dann neu bauen.

## Erweitern

- **Neues Verfahren:** Datei in `src/triage/methods/` mit einer Klasse, die von `Method` erbt (`fit`, `predict_proba`). Kürzel in `registry()` und `PLAN` in `s03_laeufe.py` eintragen.
- **Anderes LLM:** Eintrag in `config.LLM_BACKENDS`. API-Modelle brauchen einen weiteren Zweig in `chat_json` (`methods/l1_zero_shot.py`).
- **Eigene Versuche:** nicht hier, sondern in `vertiefung/<thema>/` (siehe [vertiefung/README.md](../vertiefung/README.md)).
