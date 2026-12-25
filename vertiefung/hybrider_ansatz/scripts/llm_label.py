"""
Missing-information labels with a LOCAL LLM (Ollama). Comment text never leaves your machine.

What gets labeled: the FIRST staff comment on customer-filed Bugs/Suggestions (before resolution),
together with the ticket's summary + originally submitted description and the reporter's next reply.
For each one the model answers (JSON, schema-enforced):
    response_type      info_request | workaround_or_answer | redirect_to_support | duplicate |
                       status_update | closure_or_policy | other
    asks_reporter      does the comment ask the reporter to provide or do something?
    requested_items    what is asked for (version, logs, steps, ...)
    missing_in_report  was that information really absent from the original description?
    reporter_answered  yes | partially | no | no_reply
    confidence         low | medium | high

Commands (run with Ollama running: https://ollama.com, then `ollama pull qwen2.5:7b`):
    python scripts/llm_label.py label     --data data --n 2000          # resumable; writes llm_labels.jsonl
    python scripts/llm_label.py review    --data data --k 40            # review.csv to check labels by hand (LOCAL ONLY: contains names)
    python scripts/llm_label.py summarize --data data --out results     # aggregates only, safe to share
"""
import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from common import load, quality_features, save_json, staff_accounts

RESPONSE_TYPES = ["info_request", "workaround_or_answer", "redirect_to_support", "duplicate",
                  "status_update", "closure_or_policy", "other"]
ITEMS = ["version", "environment", "logs_or_stacktrace", "steps_to_reproduce", "screenshot_or_video",
         "configuration", "example_or_sample_data", "error_message", "use_case", "clarification",
         "try_workaround_or_newer_version", "other"]
ANSWERED = ["yes", "partially", "no", "no_reply"]

SCHEMA = {
    "type": "object",
    "properties": {
        "response_type": {"type": "string", "enum": RESPONSE_TYPES},
        "asks_reporter": {"type": "boolean"},
        "requested_items": {"type": "array", "items": {"type": "string", "enum": ITEMS}},
        "missing_in_report": {"type": "boolean"},
        "reporter_answered": {"type": "string", "enum": ANSWERED},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["response_type", "asks_reporter", "requested_items", "missing_in_report",
                 "reporter_answered", "confidence"],
}

SYSTEM = """You analyse tickets from a public software bug and feature tracker (Atlassian Jira).
You get a ticket (summary and description as the reporter submitted it), the FIRST reply from a staff
member, and the reporter's next reply if there is one. Classify the STAFF REPLY.

response_type:
- info_request: staff asks the reporter for information or for an action needed to continue
  (details, version, logs, steps, screenshots, test something, clarify the use case).
- workaround_or_answer: staff explains, answers the question or gives a workaround, without needing anything back.
- redirect_to_support: staff sends the reporter to a support channel / support ticket / community forum.
- duplicate: staff says the ticket duplicates another ticket.
- status_update: staff reports progress, triage, priority, planned fix, "we can reproduce", etc.
- closure_or_policy: closing notice, standard policy text, "not planned", automated message.
- other: anything else.
If the reply both answers and asks something, choose info_request.

asks_reporter: true if the reply asks the reporter to provide or do anything.
requested_items: everything the staff asks for (empty list if nothing is asked).
missing_in_report: true if at least one requested item was NOT already present in the original
  description; false if nothing was asked or everything asked was already there.
reporter_answered: no_reply if there is no reporter reply; otherwise yes / partially / no depending on
  whether the reply provides what was asked (if nothing was asked, use "yes" when the reporter replied).
confidence: how sure you are about response_type.
Answer only with the JSON object."""


def trim(s, n):
    s = re.sub(r"\s+", " ", s if isinstance(s, str) else "").strip()
    return s if len(s) <= n else s[:n] + " [...]"


def build_items(data_dir, staff_min_actions, types, seed=0):
    """One row per customer ticket: first staff comment before resolution + reporter's next reply."""
    issues, comments, _, changelog = load(data_dir)
    staff = staff_accounts(issues, changelog, min_actions=staff_min_actions)
    cust = issues[~issues["reporter"].isin(staff) & issues["issuetype"].isin(types)]
    c = comments.merge(cust[["key", "created", "resolutiondate", "reporter"]].rename(columns={"created": "i_created"}),
                       left_on="issue_key", right_on="key")
    c = c[c["created"] >= c["i_created"]]
    sc = c[c["author"].isin(staff) & ~c["is_reporter"]]
    sc = sc[sc["resolutiondate"].isna() | (sc["created"] <= sc["resolutiondate"])]
    first = sc.sort_values("created").groupby("issue_key").head(1)[["issue_key", "comment_id", "created", "body"]]
    rep = c[c["is_reporter"]][["issue_key", "created", "body"]]
    nxt = first.merge(rep, on="issue_key", suffixes=("", "_rep"))
    nxt = nxt[nxt["created_rep"] > nxt["created"]].sort_values("created_rep").groupby("issue_key").head(1)
    items = first.merge(nxt[["issue_key", "body_rep", "created_rep"]], on="issue_key", how="left")
    items = items.merge(cust, left_on="issue_key", right_on="key")
    return items.sample(frac=1, random_state=seed).reset_index(drop=True), issues, staff


def prompt_for(r):
    desc_col = "description_original" if isinstance(r.get("description_original"), str) else "description"
    reply = trim(r.get("body_rep"), 1000) if isinstance(r.get("body_rep"), str) else "(no reply from the reporter)"
    return (f"TICKET TYPE: {r['issuetype']}\nSUMMARY: {trim(r['summary'], 300)}\n"
            f"ORIGINAL DESCRIPTION: {trim(r.get(desc_col), 2000) or '(empty)'}\n\n"
            f"STAFF REPLY: {trim(r['body'], 1500)}\n\nREPORTER'S NEXT REPLY: {reply}")


def ask_ollama(model, prompt, host, timeout=180, retries=2):
    payload = {"model": model, "stream": False, "format": SCHEMA,
               "options": {"temperature": 0, "num_ctx": 4096},
               "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
    data = json.dumps(payload).encode()
    last = None
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(f"{host}/api/chat", data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                out = json.loads(resp.read())
            lab = json.loads(out["message"]["content"])
            return validate(lab)
        except (urllib.error.URLError, json.JSONDecodeError, KeyError, ValueError, TimeoutError) as e:
            last = e
            time.sleep(2)
    raise RuntimeError(f"Ollama call failed: {last}")


def validate(lab):
    if lab.get("response_type") not in RESPONSE_TYPES or lab.get("reporter_answered") not in ANSWERED:
        raise ValueError(f"invalid label {lab}")
    lab["requested_items"] = [x for x in lab.get("requested_items", []) if x in ITEMS]
    lab["asks_reporter"] = bool(lab.get("asks_reporter"))
    lab["missing_in_report"] = bool(lab.get("missing_in_report"))
    return lab


def fake_label(prompt):
    """Offline test hook (no Ollama): crude rules, only to exercise the pipeline."""
    staff = prompt.split("STAFF REPLY:")[1].split("REPORTER'S NEXT REPLY:")[0].lower()
    reply = prompt.split("REPORTER'S NEXT REPLY:")[1]
    asks = "?" in staff or "could you" in staff or "please provide" in staff
    items = [i for i, kw in [("version", "version"), ("logs_or_stacktrace", "log"), ("steps_to_reproduce", "reproduc"),
                             ("screenshot_or_video", "screenshot"), ("use_case", "use case")] if kw in staff]
    rt = "redirect_to_support" if "support" in staff else ("info_request" if asks else "other")
    return validate({"response_type": rt, "asks_reporter": asks, "requested_items": items if asks else [],
                     "missing_in_report": asks, "reporter_answered": "no_reply" if "(no reply" in reply else "yes",
                     "confidence": "low"})


# ------------------------------------------------------------------------------------------------
def cmd_label(a):
    items, _, _ = build_items(a.data, a.staff_min_actions, a.types.split(","))
    per_type = a.n // len(a.types.split(","))
    items = items.groupby("issuetype", group_keys=False).head(per_type)   # balanced, random order
    out = Path(a.labels)
    done = set()
    if out.exists():
        done = {json.loads(l)["comment_id"] for l in out.read_text(encoding="utf-8").splitlines() if l.strip()}
    todo = items[~items["comment_id"].isin(done)]
    print(f"{len(items):,} comments selected, {len(done):,} already labeled, {len(todo):,} to go "
          f"(model {a.model if not a.fake else 'FAKE'})")
    from tqdm import tqdm
    with out.open("a", encoding="utf-8") as f:
        for _, r in tqdm(todo.iterrows(), total=len(todo), unit="comment"):
            p = prompt_for(r)
            try:
                lab = fake_label(p) if a.fake else ask_ollama(a.model, p, a.host)
            except Exception as e:          # never let one ticket stop a long run
                print(f"\n{r['issue_key']}: skipped ({e})")
                continue
            f.write(json.dumps({"comment_id": r["comment_id"], "issue_key": r["issue_key"],
                                "issuetype": r["issuetype"], "model": a.model if not a.fake else "fake", **lab}) + "\n")
            f.flush()
    print(f"Labels in {out}")


def read_labels(path):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    return pd.DataFrame(rows)


def cmd_review(a):
    lab = read_labels(a.labels)
    items, _, _ = build_items(a.data, a.staff_min_actions, a.types.split(","))
    m = lab.merge(items[["comment_id", "summary", "body", "body_rep"]], on="comment_id")
    s = m.sample(min(a.k, len(m)), random_state=1)
    s = s.assign(staff_reply=s["body"].map(lambda x: trim(x, 1500)), reporter_reply=s["body_rep"].map(lambda x: trim(x, 600)),
                 requested_items=s["requested_items"].map(", ".join),
                 correct_response_type="", correct_items="", note="")
    cols = ["issue_key", "issuetype", "summary", "staff_reply", "reporter_reply", "response_type", "asks_reporter",
            "requested_items", "missing_in_report", "reporter_answered", "confidence",
            "correct_response_type", "correct_items", "note"]
    s[cols].to_csv(a.review_file, index=False, encoding="utf-8-sig")
    print(f"Wrote {a.review_file} ({len(s)} rows). LOCAL ONLY: contains comment text with real names.\n"
          "Fill 'correct_response_type' (y/n) and 'correct_items' (y/n), then run: "
          "python scripts/llm_label.py summarize ... --review-file " + a.review_file)


def cmd_summarize(a):
    from missing_info import classify_response
    lab = read_labels(a.labels)
    items, issues, staff = build_items(a.data, a.staff_min_actions, a.types.split(","))
    m = lab.merge(items, on=["comment_id", "issue_key", "issuetype"])
    m["regex_label"] = m["body"].map(classify_response)
    m["llm_info"] = m["response_type"] == "info_request"
    res = {"model": lab["model"].iloc[0], "n_labeled": len(m), "staff_min_actions": a.staff_min_actions,
           "n_staff_accounts": len(staff), "by_type": {}}
    for t, g in m.groupby("issuetype"):
        ex = g.explode("requested_items")
        asked = g[g["asks_reporter"]]
        res["by_type"][t] = {
            "n": len(g),
            "response_type_share": g["response_type"].value_counts(normalize=True).round(3).to_dict(),
            "asks_reporter_share": round(g["asks_reporter"].mean(), 3),
            "requested_items_share_of_asking": (ex[ex["asks_reporter"]]["requested_items"].value_counts()
                                                / max(1, len(asked))).round(3).to_dict(),
            "missing_in_report_share_of_asking": round(asked["missing_in_report"].mean(), 3) if len(asked) else None,
            "reporter_answered_share_of_asking": asked["reporter_answered"].value_counts(normalize=True).round(3).to_dict(),
            "confidence_share": g["confidence"].value_counts(normalize=True).round(3).to_dict(),
        }
    # agreement with the old regex labels (info request yes/no)
    rx = m["regex_label"] == "info_request"
    res["regex_vs_llm_info_request"] = {
        "both": int((rx & m["llm_info"]).sum()), "llm_only": int((~rx & m["llm_info"]).sum()),
        "regex_only": int((rx & ~m["llm_info"]).sum()), "neither": int((~rx & ~m["llm_info"]).sum()),
        "regex_precision_vs_llm": round(float(m.loc[rx, "llm_info"].mean()), 3) if rx.any() else None,
        "regex_recall_vs_llm": round(float(rx[m["llm_info"]].mean()), 3) if m["llm_info"].any() else None,
    }
    # report properties -> probability that staff must ask for missing info (bugs)
    b = m[m["issuetype"] == "Bug"].reset_index(drop=True)
    if len(b) >= 100:
        q = quality_features(b)
        y = (b["asks_reporter"] & b["missing_in_report"]).astype(int)
        res["bug_needed_missing_info_rate"] = round(float(y.mean()), 3)
        res["bug_feature_lift"] = {c: {"share_with": round(float(q[c].mean()), 3),
                                       "rate_with": round(float(y[q[c]].mean()), 3),
                                       "rate_without": round(float(y[~q[c]].mean()), 3)}
                                   for c in q.columns if q[c].dtype == bool and 20 <= q[c].sum() <= len(q) - 20}
        # which items are missing most often, per original description having / lacking a structure
        exb = b[b["asks_reporter"] & b["missing_in_report"]].explode("requested_items")
        res["bug_missing_items_share"] = (exb["requested_items"].value_counts() / max(1, y.sum())).round(3).to_dict()
        # outcome
        grp = np.where(~(b["asks_reporter"]), "not asked",
                       np.where(b["reporter_answered"].isin(["yes", "partially"]), "asked, answered", "asked, not answered"))
        res["bug_resolution_by_group"] = (pd.crosstab(grp, b["resolution"].fillna("(unresolved)"), normalize="index")
                                          .round(3).to_dict("index"))
        res["bug_group_sizes"] = pd.Series(grp).value_counts().to_dict()
    # optional manual review results
    if a.review_file and Path(a.review_file).exists():
        rv = pd.read_csv(a.review_file, encoding="utf-8-sig")
        yes = lambda s: s.astype(str).str.strip().str.lower().isin(["y", "yes", "j", "ja", "1", "true"])
        filled = rv["correct_response_type"].astype(str).str.strip().isin(["y", "n", "yes", "no", "j", "ja", "nein", "1", "0"])
        if filled.any():
            res["manual_review"] = {"n_reviewed": int(filled.sum()),
                                    "response_type_accuracy": round(float(yes(rv.loc[filled, "correct_response_type"]).mean()), 3),
                                    "items_accuracy": round(float(yes(rv.loc[filled, "correct_items"]).mean()), 3)}
    save_json(res, f"{a.out}/llm_summary.json")
    print(json.dumps(res, indent=2, default=str))
    print(f"\nWrote {a.out}/llm_summary.json (aggregates only, no text)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["label", "review", "summarize"])
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--labels", default="llm_labels.jsonl")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--n", type=int, default=2000, help="comments to label (split evenly across --types)")
    ap.add_argument("--types", default="Bug,Suggestion")
    ap.add_argument("--staff-min-actions", type=int, default=5,
                    help="workflow changes on others' tickets needed to count as staff (stricter than before)")
    ap.add_argument("--k", type=int, default=40, help="rows for manual review")
    ap.add_argument("--review-file", default="review.csv")
    ap.add_argument("--fake", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    {"label": cmd_label, "review": cmd_review, "summarize": cmd_summarize}[a.command](a)


if __name__ == "__main__":
    main()
