# Product routing from ticket text

**Pitch in one sentence:** a simple, retrainable text classifier can route about **4 out of 5 tickets automatically to
the right product, at about 91% accuracy**, and hands the rest to a person, a local LLM, or a question to the reporter.

*Data: Atlassian's public Jira (The Public Jira Dataset, Zenodo), 274,535 tickets. Model trained on 218,878 tickets created
before 2018 and tested on 55,657 tickets from 2018 on, so it is always evaluated on tickets "from the future".
Input: summary + description only.*

---

## The problem

When a ticket comes in through a shared channel (portal, e-mail, chat), someone has to decide which product or team it
belongs to. That costs time, and wrong routing means reassignments and delays. In Jira, every ticket already carries
the answer (its project), so **no labels need to be created by hand**: 274k examples are available for free.

## Results

| What is predicted | Top 1 correct | Right answer in top 3 |
|---|---|---|
| **Product family, Jira products merged** (Jira, Confluence, Bitbucket, Bamboo, …; 12 classes) | **83.8%** | **94.0%** |
| Product family (incl. Jira Software / Service Management; 16 classes) | 70.9% | 88.0% |
| Exact project incl. Cloud vs Server (27 classes) | 48.6% | 78.6% |
| Cloud vs Server/Data Center | 63.5% | (baseline 59.6%) |

TF-IDF + logistic regression. Embeddings plus TF-IDF are only 0.3–0.5 points better, so the simple model is the recommendation.

### "Route when confident, ask when unsure"

The model reports a confidence for every prediction. Routing only above a confidence threshold:

| Confidence threshold | Tickets routed automatically | Accuracy of the routed tickets |
|---|---|---|
| none | 100% | 83.8% |
| ≥ 0.7 | **80%** | **91.2%** |
| ≥ 0.9 | 63% | 94.2% |
| ≥ 0.95 | 52% | 95.1% |

*(Product family, Jira products merged.)*

### Per product

| Product | Accuracy | Note |
|---|---|---|
| Jira | 95% | |
| Confluence | 89% | |
| Bamboo | 87% | |
| Bitbucket | 83% | mostly confused with Jira |
| Sourcetree | 81% | confused with Jira and Bitbucket |
| Crowd | 64% | |
| Crucible / FishEye | 51% / 43% | sister products, confused with each other and with Jira |
| Atlassian Cloud platform (login, accounts, billing) | 18% | cross-product topics, naturally overlap with Jira/Confluence |

*(Per-product numbers from the combined TF-IDF + embedding model, Jira products merged.)*

## What we learned

1. **Product families are clearly recognisable** from text. Product names and feature words ("space", "sprint",
   "build plan", "pull request") carry the signal.
2. **Jira vs Jira Software vs Jira Service Management is mainly an organisational boundary.** About half of their tickets
   look like plain Jira tickets. Better to route to "Jira" first and split afterwards.
3. **Cloud vs Server cannot be read from the text** (barely above guessing). The agent should **ask**, not guess.
4. **New products are the main risk.** Products created after the training cut-off (Automation for Jira, Migration,
   Jira Work Management, …; ~2,000 test tickets) are never predicted correctly. Without them, accuracy is ~87%.
   Hence: **retrain regularly**, and use an LLM fallback that knows the product list without training data (next section).

## Proposed design

```
new ticket ──► TF-IDF classifier ──► confidence ≥ 0.7 ? ──yes──► route to product (≈80% of tickets, ≈91% correct)
                                            │
                                            no
                                            ▼
                        local LLM with product catalog (+ classifier top 3)
                        or show top 3 to the agent / ask the reporter
                                            │
                       Cloud or Data Center relevant? ──► ask the reporter
```

* Runs locally (CPU for the classifier, Ollama for the LLM). Ticket text does not leave the company.
* Explainable: the classifier's deciding words can be shown.
* Cheap to keep current: retraining takes minutes.

## LLM fallback for uncertain tickets (qwen2.5:7b, hints: on)

Classifier confident (≥ 0.7) on **68.8%** of 55,657 test tickets, accuracy there **82.3%**. LLM tested on a random sample of **400** uncertain tickets.

| Uncertain tickets | Classifier | LLM |
|---|---|---|
| All products | 51.7% | **50.5%** |
| Jira products merged | 67.5% | 70.3% |
| Known products | 52.5% | 50.3% |
| New products (6 tickets) | 0.0% | 66.7% |

Classifier top-3 contains the right product for 82.3% of the uncertain tickets.
LLM time per ticket: 3.54 s.

| Whole system (estimate) | Accuracy |
|---|---|
| Classifier only | 70.9% |
| Classifier + LLM fallback | **72.4%** |

New products (fewer than the minimum training tickets before the split): Automation for Jira, Jira Work Management, Migration.

## Demo

```zsh
uv run python scripts/product_classify.py --data data --out results --save-model models/product_family.joblib
uv run python scripts/product_classify.py predict --model models/product_family.joblib "Build plan stuck in queue, remote agent offline"
```
Output: top 3 products with confidence, plus "route automatically" or "unsure – show the top 3 / ask the reporter".

## Limits

* Public data from one vendor (Atlassian). Numbers will differ on our own tickets, but the approach transfers:
  we need ticket text plus the product/team it ended up with.
* "Correct" means "the project the ticket ended up in". Some tickets may have been mis-filed and never moved.
* Results from one time split; a rolling evaluation (e.g. retrain yearly) is the next check.

## Next steps

1. Run the LLM fallback test (above) and decide whether the uncertain ~20% go to the LLM or to a person.
2. Rolling evaluation: retrain on data up to year X and test on year X+1.
3. Pilot on our own tickets: export ticket text + final team/product, rerun the same scripts.
