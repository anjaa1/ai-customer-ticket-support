# Spike: Methodenvergleich für die Ticket-Triage

Jedes Verfahren der Methodenmatrix läuft einmal auf jeder Aufgabe, mit derselben Datenbasis und derselben Auswertung.
Plan und Begründung: Planseite „Triage-Machbarkeit“ und `docs/plan_teilaufgaben.md` im Projektordner.

## Aufgaben und Verfahren

| Aufgabe | Frage | Verfahren |
|---|---|---|
| E1 | Bug oder Suggestion? | R, K1, K2, K3, E1, E2, S1b, S1, L1 |
| E2 | Rückfrage nötig? (Label ungeprüft) | R, K1, E1, L1 |
| E3 | Duplikat unter den älteren Tickets? | tfidf, bm25, dense, hybrid, ce, llm |
| R1 | Produktfamilie | R, K1, K2, K3, E1, E2, S1b, S1, L1, L2 |
| R2 | Komponente (Jira) | R, K1, K2, E1, E2, S1b, S1, L2 |
| R3 | Bearbeiter (anonymisiert) | R, K1, E1, kNN |
| D1 | Priorität (Bugs) | R, K1, K4, S1b, S1, L1 |
| D2 | Severity (Bugs) | R, K1, K2, K3, K4, E1, E2, S1b, S1, L1, L2 |
| D3 | Relevanz von Suggestions (Votes) | R, K1, K3, G, E1 |

R Regel/Mehrheit · K1 TF-IDF + LR · K2 lineare SVM kalibriert · K3 LightGBM · K4 ordinal · G Zähl-Regression ·
E1 bge-Embeddings + LR · kNN · E2 ModernBERT-base fine-tuned · S1b/S1 Laya Basis/fine-tuned · L1/L2 lokales LLM
(Qwen3 8B und 14B über Ollama) zero-shot bzw. mit Beispielen.

## Ausführen

Voraussetzungen: Docker mit GPU-Unterstützung, das Image `nlp-experiment:latest` aus dem NLP-Projekt, Laya-Checkpoint.

```bash
cp .env.example .env          # Pfade zu analysis/data und zum Laya-Checkpoint eintragen
docker volume create spike-hf-cache
docker volume create spike-ollama
docker compose build worker
docker compose up -d llm && docker compose exec llm ollama pull qwen3:8b && docker compose exec llm ollama pull qwen3:14b
docker compose run --rm --no-deps worker triage.data      # Datensätze je Aufgabe
bash run_spike.sh                                          # alles, nacheinander, mit Temperaturwächter
```

Einzelne Läufe: `docker compose run --rm --no-deps worker triage.run --task R1 --method K1`.
Ergebnisse: `work/results/<Aufgabe>/<Verfahren>.json`, Zusammenfassung `work/results/zusammenfassung.md`.

## Hardware schonen

`run_spike.sh` startet immer nur einen Job. Das LLM läuft nur in seiner Welle, mit einer Anfrage zur Zeit
und höchstens einem geladenen Modell. Vor jedem Job wartet das Skript, bis die GPU unter 65 °C ist;
ein Wächter pausiert die Container ab 83 °C (`HOT_C`, `COOL_C` anpassbar).

## Auswertung

`src/triage/metriken.py`: Güte (Macro-F1, Precision/Recall je Klasse, Top-3), Fehlerkosten nach Kostenmatrix,
Kalibrierung (ECE, Brier, Temperature Scaling auf 2020), Übergabe an den Menschen, „dringend markieren“.
Verglichen wird auf einer festen Stichprobe von 1.000 Test-Tickets je Aufgabe, auf der auch die LLMs laufen.

## LLM austauschen

`src/triage/config.py`, `LLM_BACKENDS`. Für den finalen Lauf kommen Claude Haiku 5.5 und GPT-6 Luna dazu
(Plan, Abschnitt 3.7); dafür fehlt nur der Zweig für `anthropic`/`openai` in `methods/llm.py:chat_json`.
