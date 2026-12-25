# Findings (full data, November 2026)

Source files: `reference/full_data/*.json`. Online report (private, owner only): https://claude.ai/artifact/T44PpK5FPoSjmqSAxo2q1n
(its page source and data are in `report/`).

## The data

* jira.atlassian.com is Atlassian's **public bug and feature tracker, not a helpdesk**: 131,040 Bugs and 138,378 Suggestions
  (98% of 274,545 issues). Support Requests (2,438) stop after 2015.
* A large share of tickets is filed by **staff accounts** (55% by a loose rule; ~32% in the sample with the stricter rule of
  at least 5 workflow changes on other people's tickets, used by `llm_label.py`).
* **Leakage, removed before modeling:**
  * `customfield_14830`, `19330`, `14930` and `10200` map almost 1:1 to the issue type.
  * 26% of descriptions carry a staff banner ("This suggestion is for …") that names the type. `common.clean_text()` strips it.
* Most issue-type changes in the history are bulk migrations. Real reclassifications affect 1.7% of tickets, so the final type is a clean label.
* Descriptions were often edited later, many by staff. The export keeps the **originally submitted** text
  (`description_original`), and the report-quality features use it.
* Comment bodies contain real names, so they stay local.

## 1. Ticket type (time split: train before 2018, test 2018+)

| Input | Bug vs Suggestion accuracy |
|---|---|
| Project only | 55.5% |
| Summary only | 87.7% |
| Summary + description | 91.0% |
| + project | 90.9% |
| + leaky custom fields | 100% (fake) |

* **Bug vs Suggestion is solved by text.**
* **Real bug vs misfiled support case** (resolved as Support Request / Answered / Not a bug / …) is hard: ROC-AUC 0.68,
  PR-AUC 0.26. Precision in the top 10% is 31%, vs a 12% base rate. This is the target worth a fine-tuned model.

## 2. Duplicates (22,609 "Duplicate" pairs, candidates = all earlier tickets, Cloud/Server copies count as one)

Test half of 3,000 random pairs (1,486 pairs), same project:

| Method | Top 1 | Top 5 | Top 10 | Top 20 | Median rank |
|---|---|---|---|---|---|
| TF-IDF | 18.0% | 35.7% | 42.3% | 51.7% | 18 |
| Embeddings (bge-base) | **28.7%** | 48.8% | 57.7% | 65.5% | 6 |
| **Hybrid** (emb + 0.5 × TF-IDF) | 27.5% | **52.2%** | **61.3%** | **67.9%** | **5** |

* Duplicates are mostly **worded differently** (median TF-IDF similarity 0.09), which is why embeddings help.
* Hybrid = best candidate list; the top 1 does not improve. **Next: a re-ranker fine-tuned on the duplicate pairs.**

## 3. Missing information (rule-based labels, ~65% precision on a manual check)

* Staff ask for information on **11.4% of customer bugs** (4.2% of suggestions). This fell from ~20% (2003–2007) to ~3–5%
  (2019–2021), as troubleshooting moved to Atlassian's private support portal.
* What is asked for on bugs: examples/files (32%), version (23%), environment (21%), setup (18%), steps (18%).
  On suggestions: the use case.
* On the text as originally submitted, **"expected vs actual result" halves the questions** (8.2% vs 16.3%).
  Steps to reproduce help less (13.0% vs 16.2%). Version/environment fields filled → *more* questions, likely
  because they get filled *after* the question.
* After a question: 64.5% of reporters reply (median 0.4 days). Without a reply, bugs end as Timed out (11.5% vs 5.8%),
  Cannot Reproduce (9.2% vs 2.4%) or unresolved (14.8% vs 3.5%) far more often than bugs nobody asked about.
* The completeness baseline (simple features) reaches ROC-AUC 0.65. **Next: `llm_label.py`** for better labels
  (written and tested with a stand-in model, not run yet).

## Open next steps

1. Run `llm_label.py` (2,000 comments) plus a manual check of 40 labels; then rebuild the completeness model on LLM labels.
2. Fine-tune a cross-encoder re-ranker on the duplicate pairs (top 50 hybrid candidates → re-ranked).
3. Fine-tune DeBERTa / ModernBERT for "real bug vs support case" on `description_original`.
