# Jira ticket AI: exploratory analysis and agent prototypes

Exploratory analysis of the **Atlassian `Jira` collection** of
[The Public Jira Dataset](https://zenodo.org/records/15719919) (≈274k issues, ≈779k comments, 2.5M change-history entries).
It builds towards three AI agents:

1. **Ticket-type classifier**: Bug vs Suggestion, and the harder "real bug vs misfiled support case".
2. **Duplicate finder**: given a new ticket, suggest the earlier tickets it duplicates.
3. **Missing-information detector**: which information staff have to ask for, and which reports will need follow-up questions.

> **Status (Nov 2026):** steps 1–3 done on the full data, step 4 (local-LLM labels) written and tested, but not yet run on the full data.
> Key results: [`docs/FINDINGS.md`](docs/FINDINGS.md). Rebuild from scratch: [`docs/REBUILD_macOS.md`](docs/REBUILD_macOS.md)
> (Apple Silicon, uv, no MongoDB) or [`docs/REBUILD_windows.md`](docs/REBUILD_windows.md) (AMD GPU).

## Repository layout

```
scripts/
  export_jira.py        dump file (or MongoDB)  ->  data/*.parquet (issues, comments, links, changelog)
  dump_reader.py        reads mongodump archives / .bson files directly, no MongoDB server needed
  common.py             shared loading (de-duplication), staff detection, leakage cleaning, report-quality features
  classify.py           ticket-type baselines (TF-IDF + logistic regression, time split)
  duplicates.py         duplicate retrieval baseline (TF-IDF / BM25, Recall@k)
  dup_embed.py          duplicate retrieval with sentence embeddings + hybrid (GPU)
  missing_info.py       rule-based analysis of staff follow-up questions
  llm_label.py          local-LLM labels for follow-up questions (Ollama)
  build_report_data.py  small aggregated CSVs for the report
  gpu_check.py          shows which accelerator PyTorch uses (cuda/ROCm, Apple mps, or CPU)
docs/
  REBUILD_macOS.md      step-by-step rebuild on Apple Silicon (uv, no MongoDB)
  REBUILD_windows.md    step-by-step rebuild on Windows with an AMD GPU
  FINDINGS.md           results and what they mean
  datenkatalog.md       field catalog of the Jira collection (fill rates, types)
report/                 source of the online report page + its aggregated data
reference/              result files from the full-data runs, to compare a rebuild against
tests/                  tests for the export transform and the dump reader (synthetic data)
pyproject.toml, uv.lock project definition for uv (Python 3.12, pinned versions)
requirements*.txt       the same packages for plain pip (Windows/AMD path)
```

## Quick start (macOS / Linux, with uv)

```zsh
uv sync                                                                    # Python 3.12 + packages from uv.lock
uv run python scripts/export_jira.py --dump <dump file> --out data --sample 30000
uv run python scripts/classify.py     --data data --out results
uv run python scripts/duplicates.py   --data data --out results --max-pairs 3000
uv run python scripts/missing_info.py --data data --out results
uv sync --extra embed && uv run python scripts/dup_embed.py --data data --out results --max-pairs 3000
```

Details, time estimates and the Ollama step: [`docs/REBUILD_macOS.md`](docs/REBUILD_macOS.md).

## Data and privacy

* The dataset is **not** in this repository (5.8 GB). Download it from Zenodo and cite it as stated on the record.
* Person fields in the dataset are masked, but **comment bodies still contain real names** (signatures, @-mentions).
  Never commit `data/`, `llm_labels.jsonl` or `review.csv`; `.gitignore` excludes them.
  Everything under `reference/` and `report/` is aggregated (counts, rates, ticket keys), with no comment text.
