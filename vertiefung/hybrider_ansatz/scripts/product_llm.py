"""
Product routing with a local-LLM fallback: the TF-IDF classifier decides when it is confident,
a local LLM (Ollama) decides the uncertain tickets.

Test design (same time split as product_classify.py: train < 2018, test 2018+):
  1. Train the TF-IDF product-family classifier on the training tickets.
  2. Test tickets with classifier confidence >= --threshold are routed by the classifier (accuracy measured on all of them).
  3. From the UNCERTAIN test tickets, a random sample of --n is sent to the LLM with a product catalog
     (and the classifier's top-3 as hints, unless --no-hints).
  4. Compare classifier vs LLM on that sample, also for "new" products with (almost) no training tickets,
     and estimate the accuracy of the combined system.

    ollama pull qwen2.5:7b
    uv run python scripts/product_llm.py run --data data --n 400          # resumable cache: product_llm_cache.jsonl
    uv run python scripts/product_llm.py run --data data --n 400 --no-hints --cache product_llm_cache_nohints.jsonl
Outputs: results/product_llm.json and results/product_llm.md (aggregates only, safe to share).
"""
import argparse
import json
import re
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from common import load, save_json, text_col
from product_classify import JIRA_MERGE, add_labels, fit_lr

CATALOG = {
    "Jira": "core issue tracking: issues, workflows, custom fields, JQL search, filters, dashboards, permissions, "
            "notifications, Jira administration",
    "Jira Software": "agile features of Jira: boards, sprints, backlog, epics, story points, velocity/burndown reports, "
                     "releases, development panel (branches/commits in issues)",
    "Jira Service Management": "service desk (formerly Jira Service Desk): customer portal, request types, queues, SLAs, "
                               "agents and customers, organizations, knowledge base, incidents, assets/Insight",
    "Jira Work Management": "business projects for non-software teams in Jira Cloud: list, calendar, timeline and form views",
    "Automation for Jira": "automation rules in Jira: triggers, conditions, actions, smart values, rule audit log",
    "Advanced Roadmaps": "Advanced Roadmaps / Portfolio for Jira: plans, cross-project roadmaps, capacity, scenarios, teams",
    "Confluence": "wiki: pages, spaces, the editor, macros, page tree, attachments, comments, blogs, templates",
    "Bitbucket": "Git repository hosting: repositories, pull requests, branches, Bitbucket Pipelines (Cloud), "
                 "Bitbucket Server/Data Center (formerly Stash)",
    "Sourcetree": "Sourcetree desktop Git/Mercurial client application for Windows and Mac",
    "Bamboo": "CI/CD server: build plans, build agents, deployment projects, artifacts",
    "FishEye": "source code browsing and search across repositories, changeset history",
    "Crucible": "code review tool: reviews, review comments, reviewers (often bundled with FishEye)",
    "Crowd": "user management and single sign-on server: directories, LDAP, SSO for Atlassian applications",
    "Atlassian Cloud platform": "Atlassian account, login, site administration, billing, user management across cloud "
                                "products, Atlassian Access / identity",
    "Migration": "moving data from Server/Data Center to Cloud: Cloud Migration Assistants, migration errors",
    "Other": "anything else (translations/internationalization, developer APIs, other topics)",
}


def build_prompt(text, hints):
    cat = "\n".join(f"- {k}: {v}" for k, v in CATALOG.items())
    system = ("You route tickets from Atlassian's public issue tracker to the product they are about.\n"
              f"Products:\n{cat}\n\nChoose exactly one product from the list. Answer with JSON only.")
    user = f"TICKET:\n{text}"
    if hints:
        user += ("\n\nA keyword classifier's top guesses (may be wrong): "
                 + ", ".join(f"{p} ({c:.0%})" for p, c in hints))
    return system, user


def schema():
    return {"type": "object",
            "properties": {"product": {"type": "string", "enum": list(CATALOG)},
                           "confidence": {"type": "string", "enum": ["low", "medium", "high"]}},
            "required": ["product", "confidence"]}


def ask(model, host, system, user, timeout=180):
    payload = {"model": model, "stream": False, "format": schema(), "options": {"temperature": 0, "num_ctx": 4096},
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    req = urllib.request.Request(f"{host}/api/chat", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(json.loads(r.read())["message"]["content"])
    if out.get("product") not in CATALOG:
        raise ValueError(f"invalid answer {out}")
    return out


def fake_ask(user):
    """Offline test hook: picks the first hint (or a keyword) - only exercises the pipeline."""
    m = re.search(r"top guesses \(may be wrong\): ([^(]+) \(", user)
    if m and m.group(1).strip() in CATALOG:
        return {"product": m.group(1).strip(), "confidence": "low"}
    for k in CATALOG:
        if k.lower() in user.lower():
            return {"product": k, "confidence": "low"}
    return {"product": "Jira", "confidence": "low"}


def trim(s, n):
    s = re.sub(r"\s+", " ", s if isinstance(s, str) else "").strip()
    return s if len(s) <= n else s[:n] + " [...]"


def run(a):
    issues, _, _, _ = load(a.data)
    df = add_labels(issues.reset_index(drop=True), min_count=1)        # keep every family, incl. new products
    df["family"] = df["family"].where(df["family"].isin(CATALOG), "Other")
    df["text"] = text_col(df)
    tr = (df["created"] < a.split_date).values
    te = ~tr
    train_counts = df.loc[tr, "family"].value_counts()
    new_products = sorted(c for c in CATALOG if train_counts.get(c, 0) < a.min_class_count)

    print("Training the TF-IDF classifier ...")
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=200_000, sublinear_tf=True, strip_accents="unicode")
    vec.fit(df.loc[tr, "text"])
    X = vec.transform(df["text"])
    clf = fit_lr(X[tr], df.loc[tr, "family"].values, 4.0)
    P = clf.predict_proba(X[te])
    classes = clf.classes_
    test = df.loc[te, ["key", "family", "summary", "text"]].reset_index(drop=True)
    test["clf_pred"] = classes[P.argmax(1)]
    test["clf_conf"] = P.max(1)
    top3 = np.argsort(-P, 1)[:, :3]
    test["hints"] = [[(classes[j], float(P[i, j])) for j in row] for i, row in enumerate(top3)]
    confident = test["clf_conf"] >= a.threshold
    unsure = test[~confident]
    sample = unsure.sample(min(a.n, len(unsure)), random_state=0)
    print(f"Test tickets: {len(test):,} | confident (>= {a.threshold}): {confident.mean():.1%} | "
          f"uncertain: {(~confident).mean():.1%} | LLM sample: {len(sample):,}")

    cache = Path(a.cache)
    done = {}
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line); done[r["key"]] = r
    from tqdm import tqdm
    with cache.open("a", encoding="utf-8") as f:
        for _, r in tqdm(sample.iterrows(), total=len(sample), unit="ticket"):
            if r["key"] in done:
                continue
            text = f"SUMMARY: {trim(r['summary'], 300)}\nDESCRIPTION: {trim(r['text'], 1500)}"
            system, user = build_prompt(text, None if a.no_hints else r["hints"])
            t0 = time.time()
            try:
                ans = fake_ask(user) if a.fake else ask(a.model, a.host, system, user)
            except Exception as e:                   # one bad ticket must not stop the run
                print(f"\n{r['key']}: skipped ({e})")
                continue
            rec = {"key": r["key"], "llm": ans["product"], "llm_confidence": ans["confidence"],
                   "seconds": round(time.time() - t0, 2)}
            done[r["key"]] = rec
            f.write(json.dumps(rec) + "\n"); f.flush()

    s = sample.merge(pd.DataFrame(done.values()), on="key")
    m3 = lambda x: x.replace(JIRA_MERGE)
    is_new = s["family"].isin(new_products)
    acc = lambda pred, y: round(float((pred == y).mean()), 3) if len(y) else None
    conf_acc = float((test.loc[confident, "clf_pred"] == test.loc[confident, "family"]).mean())
    unsure_share = float((~confident).mean())
    res = {
        "model": "fake" if a.fake else a.model, "hints": not a.no_hints, "threshold": a.threshold,
        "n_test": len(test), "confident_share": round(1 - unsure_share, 3),
        "classifier_accuracy_confident": round(conf_acc, 3),
        "classifier_accuracy_all_test": round(float((test["clf_pred"] == test["family"]).mean()), 3),
        "n_llm_sample": len(s), "new_products": new_products,
        "uncertain_sample": {
            "classifier_accuracy": acc(s["clf_pred"], s["family"]),
            "classifier_top3_accuracy": round(float(np.mean([y in [h[0] for h in hs] for y, hs in zip(s["family"], s["hints"])])), 3),
            "llm_accuracy": acc(s["llm"], s["family"]),
            "classifier_accuracy_jira_merged": acc(m3(s["clf_pred"]), m3(s["family"])),
            "llm_accuracy_jira_merged": acc(m3(s["llm"]), m3(s["family"])),
            "n_new_product_tickets": int(is_new.sum()),
            "classifier_accuracy_new_products": acc(s.loc[is_new, "clf_pred"], s.loc[is_new, "family"]),
            "llm_accuracy_new_products": acc(s.loc[is_new, "llm"], s.loc[is_new, "family"]),
            "llm_accuracy_known_products": acc(s.loc[~is_new, "llm"], s.loc[~is_new, "family"]),
            "classifier_accuracy_known_products": acc(s.loc[~is_new, "clf_pred"], s.loc[~is_new, "family"]),
            "llm_seconds_per_ticket": round(float(s["seconds"].mean()), 2),
            "llm_confidence_share": s["llm_confidence"].value_counts(normalize=True).round(3).to_dict(),
        },
    }
    u = res["uncertain_sample"]
    res["estimated_system_accuracy"] = {
        "classifier_only": res["classifier_accuracy_all_test"],
        "classifier_plus_llm_fallback": round((1 - unsure_share) * conf_acc + unsure_share * u["llm_accuracy"], 3),
    }
    per = s.assign(clf_ok=s["clf_pred"] == s["family"], llm_ok=s["llm"] == s["family"]) \
           .groupby("family")[["clf_ok", "llm_ok"]].agg(["mean", "size"])
    res["per_product_uncertain_sample"] = {c: {"n": int(per.loc[c, ("clf_ok", "size")]),
                                               "classifier": round(float(per.loc[c, ("clf_ok", "mean")]), 3),
                                               "llm": round(float(per.loc[c, ("llm_ok", "mean")]), 3)}
                                           for c in per.index}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    save_json(res, f"{a.out}/product_llm.json")
    write_md(res, f"{a.out}/product_llm.md")
    print(json.dumps({k: res[k] for k in ("uncertain_sample", "estimated_system_accuracy")}, indent=2))
    print(f"\nWrote {a.out}/product_llm.json and {a.out}/product_llm.md")


def write_md(r, path):
    u, e = r["uncertain_sample"], r["estimated_system_accuracy"]
    pct = lambda x: "–" if x is None else f"{x:.1%}"
    lines = [
        f"## LLM fallback for uncertain tickets ({r['model']}, hints: {'on' if r['hints'] else 'off'})", "",
        f"Classifier confident (≥ {r['threshold']}) on **{pct(r['confident_share'])}** of {r['n_test']:,} test tickets, "
        f"accuracy there **{pct(r['classifier_accuracy_confident'])}**. "
        f"LLM tested on a random sample of **{r['n_llm_sample']}** uncertain tickets.", "",
        "| Uncertain tickets | Classifier | LLM |", "|---|---|---|",
        f"| All products | {pct(u['classifier_accuracy'])} | **{pct(u['llm_accuracy'])}** |",
        f"| Jira products merged | {pct(u['classifier_accuracy_jira_merged'])} | {pct(u['llm_accuracy_jira_merged'])} |",
        f"| Known products | {pct(u['classifier_accuracy_known_products'])} | {pct(u['llm_accuracy_known_products'])} |",
        f"| New products ({u['n_new_product_tickets']} tickets) | {pct(u['classifier_accuracy_new_products'])} | "
        f"{pct(u['llm_accuracy_new_products'])} |", "",
        f"Classifier top-3 contains the right product for {pct(u['classifier_top3_accuracy'])} of the uncertain tickets.",
        f"LLM time per ticket: {u['llm_seconds_per_ticket']} s.", "",
        "| Whole system (estimate) | Accuracy |", "|---|---|",
        f"| Classifier only | {pct(e['classifier_only'])} |",
        f"| Classifier + LLM fallback | **{pct(e['classifier_plus_llm_fallback'])}** |", "",
        f"New products (fewer than the minimum training tickets before the split): {', '.join(r['new_products']) or '–'}.",
    ]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["run"])
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--n", type=int, default=400, help="uncertain test tickets sent to the LLM")
    ap.add_argument("--threshold", type=float, default=0.7, help="classifier confidence needed to skip the LLM")
    ap.add_argument("--split-date", default="2018-01-01")
    ap.add_argument("--min-class-count", type=int, default=50, help="below this many training tickets = 'new product'")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--cache", default="product_llm_cache.jsonl")
    ap.add_argument("--no-hints", action="store_true", help="do not show the classifier's top-3 to the LLM")
    ap.add_argument("--fake", action="store_true", help=argparse.SUPPRESS)
    run(ap.parse_args())


if __name__ == "__main__":
    main()
