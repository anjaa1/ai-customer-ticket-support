"""
Missing information / follow-up questions.

1. Staff = accounts that move other people's tickets through the workflow (see common.staff_accounts).
2. Every staff comment on a customer-reported ticket is classified by its type of response
   (info request, redirect to support, duplicate, fix released, closure notice, other) and
   info requests are tagged with WHAT is asked for (version, logs, steps, ...). Rule-based (regex),
   so precision should be spot-checked; an LLM labeler can replace `classify_response` later.
3. Which properties of the ticket at submission predict that staff had to ask (lift + model)?
4. What happens after a question (reporter answers? attachments? resolution?)

    python scripts/missing_info.py --data data/sample --out results
"""
import argparse
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from scipy.sparse import hstack, csr_matrix

from common import load, quality_features, save_json, staff_accounts, text_col

RX = lambda p: re.compile(p, re.I | re.S)

# ---- response type of a staff comment (first match wins) -----------------------------------
RESPONSE_RULES = [
    ("duplicate", RX(r"duplicate of|same (?:issue|problem) as [A-Z][A-Z0-9]+-\d+|clos\w+ (?:this )?as (?:a )?duplicate"
                     r"|^\W*duplicates? [A-Z][A-Z0-9]+-\d+|(?:are )?tracking this (?:suggestion|issue|bug) in [A-Z][A-Z0-9]+-\d+")),
    ("closure_notice", RX(r"atlassian update|bulk update|we are closing|we(?:'re| have) (?:decided to )?clos\w+ this"
                          r"|closing this (?:bug|suggestion|issue|request)|has been (?:closed|timed out)|closed due to inactivity|auto-closed"
                          r"|no plans to implement|regret to inform|large volume of|new feature policy|bug fix policy"
                          r"|we have reviewed this|no longer (?:be )?(?:accept|consider|maintain)|end of life|timed out")),
    ("fix_released", RX(r"fix (?:is |has been )?(?:now )?(?:available|released|deployed|shipped)|has been fixed|fixed in (?:version|\d)"
                        r"|release notes|now (?:live|available) (?:in|on)")),
    ("redirect_support", RX(r"support\.atlassian\.com|(?:raise|create|open|log|file|submit) a (?:new )?support (?:ticket|request|case)"
                            r"|contact (?:our |atlassian )?support|support team will|answers\.atlassian|community\.atlassian")),
]
# A sentence counts as "asking" if it is a question or a polite request
ASK_PHRASE = RX(r"could you|can you|would you|please (?:provide|attach|send|share|confirm|let|add|upload|include|check|try"
                r"|describe|clarify|explain|give|post|tell|run|enable)|let (?:us|me) know|would (?:be|help) (?:great|useful|helpful) (?:if|to)")
SENT_SPLIT = re.compile(r"(?<=[.?!])\s+|\n+")
GENERIC_INFO = RX(r"more (?:context|information|info|details?)|additional (?:information|details?)|what (?:exactly|do you mean)"
                  r"|clarify|elaborate|use ?case|describe|explain|tell us more")

# ---- what is being asked for (multi-label, matched inside asking sentences only) ------------
ASK_TOPICS = {
    "version": r"\bversions?\b|which release|build number|upgrade",
    "logs_stacktrace": r"\blogs?\b|log ?file|atlassian-\w+\.log|stack ?trace|catalina\.out|thread dumps?|\bhar\b|console (?:output|errors?)",
    "steps_to_reproduce": r"steps|reproduc|replicat|how (?:can|do|did) (?:we|i|you) (?:trigger|get|end up)|does (?:this|it) (?:happen|occur)",
    "screenshot_video": r"screen ?shots?|screen ?casts?|screen recording|video|\bgif\b",
    "environment": r"browser|operating system|\bos\b|windows|mac ?os|linux|database|postgres|mysql|oracle|sql server|java|\bjvm\b"
                   r"|\bjdk\b|tomcat|proxy|\bssh\b|https?\b|application server|network",
    "config_setup": r"configur\w+|settings?|set ?up|plugins?|add-?ons?|\bapps?\b|permissions?|ldap|directory|instance|scheme",
    "example_data": r"\burl\b|link to|example|sample|repository|\brepo\b|attach|export|xml|file",
    "support_zip_sysinfo": r"support zip|system info(?:rmation)?|sysinfo|diagnostic",
    "error_message": r"error|message you (?:see|get)|exception",
    "clarification": GENERIC_INFO.pattern,
}
ASK_RX = {k: RX(v) for k, v in ASK_TOPICS.items()}


def asking_sentences(text: str) -> list:
    return [x for x in SENT_SPLIT.split(text or "") if x.strip().endswith("?") or ASK_PHRASE.search(x)]


def classify_response(text: str) -> str:
    t = text or ""
    if not t.strip():
        return "empty"
    for name, rx in RESPONSE_RULES:
        if rx.search(t):
            return name
    if any(rx.search(s) for s in asking_sentences(t) for rx in ASK_RX.values()):
        return "info_request"
    return "other"


def ask_topics(text: str) -> list:
    sents = asking_sentences(text)
    return [k for k, rx in ASK_RX.items() if any(rx.search(s) for s in sents)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/sample")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    issues, comments, links, changelog = load(a.data)
    staff = staff_accounts(issues, changelog)
    res = {"n_staff_accounts": len(staff),
           "uses_original_description": "description_original" in issues.columns}

    issues = issues.copy()
    issues["reporter_is_staff"] = issues["reporter"].isin(staff)
    res["share_issues_reported_by_staff"] = round(issues["reporter_is_staff"].mean(), 3)
    res["share_reported_by_staff_by_type"] = issues.groupby("issuetype")["reporter_is_staff"].mean() \
        .round(3).loc[lambda s: s.index.isin(["Bug", "Suggestion", "Support Request"])].to_dict()
    cust = issues[~issues["reporter_is_staff"] & issues["issuetype"].isin(["Bug", "Suggestion", "Support Request"])]

    c = comments.merge(cust[["key", "created", "resolutiondate", "issuetype", "reporter"]]
                       .rename(columns={"created": "i_created"}), left_on="issue_key", right_on="key")
    c = c[c["created"] >= c["i_created"]]
    c["role"] = np.where(c["is_reporter"], "reporter", np.where(c["author"].isin(staff), "staff", "other"))
    res["comment_role_share"] = c["role"].value_counts(normalize=True).round(3).to_dict()

    sc = c[c["role"] == "staff"].copy()
    sc["response"] = sc["body"].map(classify_response)
    sc["hours"] = (sc["created"] - sc["i_created"]).dt.total_seconds() / 3600
    first = sc.sort_values("created").groupby("issue_key").head(1)
    res["first_staff_response_mix"] = {t: first[first["issuetype"] == t]["response"].value_counts(normalize=True).round(3).to_dict()
                                       for t in ["Bug", "Suggestion"]}
    res["share_customer_tickets_with_staff_comment"] = round(cust["key"].isin(sc["issue_key"]).mean(), 3)
    res["median_hours_to_first_staff_comment"] = {t: round(float(first[first["issuetype"] == t]["hours"].median()), 1)
                                                  for t in ["Bug", "Suggestion"]}

    # ---- info requests: what is asked -----------------------------------------------------
    ir = sc[sc["response"] == "info_request"].copy()
    ir_before_res = ir[ir["resolutiondate"].isna() | (ir["created"] <= ir["resolutiondate"])]
    first_ir = ir_before_res.sort_values("created").groupby("issue_key").head(1).copy()
    first_ir["topics"] = first_ir["body"].map(ask_topics)
    asked = cust["key"].isin(first_ir["issue_key"])
    res["info_request_rate"] = {
        "all_customer_tickets": round(asked.mean(), 3),
        "by_type": cust.assign(asked=asked).groupby("issuetype")["asked"].mean().round(3).to_dict(),
        "by_year_bug": cust[cust["issuetype"] == "Bug"].assign(asked=asked).groupby(cust["created"].dt.year)["asked"]
                       .mean().round(3).to_dict(),
        "by_project_bug_top": cust[cust["issuetype"] == "Bug"].assign(asked=asked).groupby("project_key")["asked"]
                              .agg(["mean", "size"]).query("size >= 200").sort_values("mean", ascending=False)
                              .round(3).head(12).to_dict("index"),
    }
    topics = first_ir.explode("topics")
    res["ask_topics_share_of_info_requests"] = {
        t: (topics[topics["issuetype"] == t]["topics"].value_counts() / (first_ir["issuetype"] == t).sum()).round(3).to_dict()
        for t in ["Bug", "Suggestion"]}
    res["n_first_info_requests"] = len(first_ir)

    # ---- predictors at submission (Bugs that got any staff comment) -----------------------
    bugs = cust[(cust["issuetype"] == "Bug") & cust["key"].isin(sc["issue_key"])].copy()
    bugs["asked"] = bugs["key"].isin(first_ir["issue_key"]).astype(int)
    qf = quality_features(bugs)
    lift = {}
    for col in [x for x in qf.columns if qf[x].dtype == bool]:
        on, off = bugs.loc[qf[col], "asked"], bugs.loc[~qf[col], "asked"]
        if len(on) >= 30 and len(off) >= 30:
            lift[col] = {"share_with": round(qf[col].mean(), 3), "ask_rate_with": round(on.mean(), 3),
                         "ask_rate_without": round(off.mean(), 3)}
    bins = pd.cut(qf["desc_len"], [-1, 0, 200, 500, 1000, 2000, 1e9],
                  labels=["0", "1-200", "201-500", "501-1000", "1001-2000", ">2000"])
    res["predictors_bug"] = {"n_bugs_with_staff_comment": len(bugs), "base_ask_rate": round(bugs["asked"].mean(), 3),
                             "feature_lift": lift,
                             "ask_rate_by_description_length": bugs.groupby(bins, observed=False)["asked"].mean().round(3).to_dict()}

    # completeness-checker baseline: quality features + text -> P(staff will ask), time split
    split = bugs["created"] < "2016-01-01"
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=100_000, sublinear_tf=True)
    Xt = vec.fit_transform(text_col(bugs[split]))
    Xs = vec.transform(text_col(bugs[~split]))
    qn = qf.astype(float).assign(desc_len=np.log1p(qf["desc_len"]))
    Xtr = hstack([Xt, csr_matrix(qn[split].values)]).tocsr()
    Xte = hstack([Xs, csr_matrix(qn[~split].values)]).tocsr()
    models = {}
    for name, (A, B) in {"quality_features_only": (csr_matrix(qn[split].values), csr_matrix(qn[~split].values)),
                         "text+quality_features": (Xtr, Xte)}.items():
        m = LogisticRegression(C=1, max_iter=3000, class_weight="balanced").fit(A, bugs.loc[split, "asked"])
        models[name] = round(roc_auc_score(bugs.loc[~split, "asked"], m.predict_proba(B)[:, 1]), 3)
    res["completeness_model_auc_bug"] = {"train_before": "2016-01-01", "n_train": int(split.sum()),
                                         "n_test": int((~split).sum()), **models}

    # ---- what happens after the first question ---------------------------------------------
    rep = c[c["role"] == "reporter"][["issue_key", "created"]]
    f = first_ir[["issue_key", "created", "issuetype"]].rename(columns={"created": "asked_at"})
    m = f.merge(rep, on="issue_key", how="left")
    m = m[m["created"] > m["asked_at"]]
    first_reply = m.groupby("issue_key")["created"].min()
    f["reply_days"] = (f["issue_key"].map(first_reply) - f["asked_at"]).dt.total_seconds() / 86400
    att = changelog[changelog["field"] == "Attachment"].merge(cust[["key", "reporter"]], left_on="issue_key", right_on="key")
    att = att[att["author"] == att["reporter"]]
    ma = f.merge(att[["issue_key", "created"]], on="issue_key", how="left")
    ma = ma[(ma["created"] > ma["asked_at"]) & (ma["created"] <= ma["asked_at"] + pd.Timedelta(days=30))]
    f["reporter_attached_within_30d"] = f["issue_key"].isin(ma["issue_key"])
    res["after_question"] = {
        "reporter_replied_ever": round(f["reply_days"].notna().mean(), 3),
        "reporter_replied_within_7d": round((f["reply_days"] <= 7).mean(), 3),
        "median_reply_days": round(float(f["reply_days"].median()), 1),
        "reporter_attached_file_within_30d": round(f["reporter_attached_within_30d"].mean(), 3),
    }
    b_all = cust[cust["issuetype"] == "Bug"].assign(asked=lambda d: d["key"].isin(first_ir["issue_key"]))
    b_all = b_all[b_all["key"].isin(sc["issue_key"])]
    replied = set(f.loc[f["reply_days"].notna(), "issue_key"])
    b_all["group"] = np.where(~b_all["asked"], "not asked",
                              np.where(b_all["key"].isin(replied), "asked, reporter replied", "asked, no reply"))
    res["bug_resolution_by_group"] = (pd.crosstab(b_all["group"], b_all["resolution"].fillna("(unresolved)"), normalize="index")
                                      .round(3)[["Fixed", "Timed out", "Cannot Reproduce", "Duplicate", "Won't Fix",
                                                 "Support Request", "Handled by Support", "Not a bug", "(unresolved)"]]
                                      .to_dict("index"))
    res["bug_group_sizes"] = b_all["group"].value_counts().to_dict()

    save_json(res, f"{a.out}/missing_info.json")
    # examples for manual precision check (keys only - comment bodies contain real names)
    first_ir.sample(min(200, len(first_ir)), random_state=0)[["issue_key", "issuetype", "topics"]] \
        .to_csv(f"{a.out}/info_request_examples.csv", index=False)
    import json; print(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()
