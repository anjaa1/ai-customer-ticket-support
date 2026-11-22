# Reference results

Result files from the full-data runs (November 2026), kept so a rebuild can be checked against them.
All files are aggregates (counts, rates, model scores). They contain no comment or description text.

| File | Produced by |
|---|---|
| `full_data/export_summary.json` | `export_jira.py` (`data/summary.json`) |
| `full_data/classify.json` | `classify.py --data data` |
| `full_data/duplicates.json` | `duplicates.py --data data` (all 22,609 pairs) |
| `full_data/duplicates_embed_BAAI_bge_base_en_v1_5.json` | `dup_embed.py --data data --max-pairs 3000` |
| `full_data/missing_info.json` | `missing_info.py --data data` (old staff rule: ≥ 1 workflow action) |
| `schema_sample.json` | `export_jira.py --inspect` (structure of one document; person fields are masked IDs) |
