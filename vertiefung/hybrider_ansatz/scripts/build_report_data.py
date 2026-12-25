"""Aggregate analysis results into small CSV tables for the report dashboard (no free text, no names).

    python scripts/build_report_data.py --data data/sample --results results --summary data/summary.json --out report_data
"""
import argparse
import json
from pathlib import Path

import pandas as pd

from common import load, quality_features, staff_accounts, bulk_days
from missing_info import classify_response


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/sample")
    ap.add_argument("--results", default="results")
    ap.add_argument("--summary", default="data/summary.json")
    ap.add_argument("--out", default="report_data")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    R = lambda n: json.loads(Path(a.results, n).read_text(encoding="utf-8"))
    cls, dup, mi = R("classify.json"), R("duplicates.json"), R("missing_info.json")
    summ = json.loads(Path(a.summary).read_text(encoding="utf-8"))
    i, c, l, ch = load(a.data)
    staff = staff_accounts(i, ch)

    # --- KPIs -------------------------------------------------------------------------------
    it = ch[ch["field"] == "issuetype"]
    it = it[~it["created"].dt.date.isin(bulk_days(ch, "issuetype"))]
    core = ["Bug", "Suggestion", "Support Request"]
    flips = it[it["from_string"].isin(core) & it["to_string"].isin(core)]["issue_key"].nunique()
    banner = i["description"].fillna("").str.contains(r"corresponding (?:bug report|suggestion)", case=False).mean()
    kpi = [
        ("issues_total", summ["rows"]["issues"], "Issues in the Jira instance"),
        ("issues_sample", len(i), "Issues in the analysed sample"),
        ("comments_total", summ["rows"]["comments"], "Comments in the Jira instance"),
        ("share_bug_suggestion", round((summ["issuetype"]["Bug"] + summ["issuetype"]["Suggestion"]) / summ["rows"]["issues"], 3), "Share Bug + Suggestion"),
        ("share_staff_reported", mi["share_issues_reported_by_staff"], "Tickets filed by staff accounts"),
        ("genuine_type_flips", round(flips / i["issuetype"].isin(core).sum(), 4), "Real reclassifications (not bulk migrations)"),
        ("type_banner_share", round(banner, 3), "Descriptions with a type-naming banner"),
        ("acc_text_project", cls["task_a_bug_vs_suggestion"]["variants"]["text+project"]["accuracy"], "Bug vs Suggestion accuracy"),
        ("auc_support_case", cls["task_b_bug_vs_support_case"]["roc_auc"], "ROC-AUC misfiled support case"),
        ("dup_recall10", dup["tfidf_same_project"]["recall@10"], "Duplicate Recall@10"),
        ("dup_pairs", dup["n_duplicate_pairs"], "Duplicate pairs in sample"),
        ("ask_rate_bug", mi["info_request_rate"]["by_type"]["Bug"], "Customer bugs with a staff info request"),
        ("reply_rate", mi["after_question"]["reporter_replied_ever"], "Reporters who answer the question"),
        ("median_reply_days", mi["after_question"]["median_reply_days"], "Median days to reporter reply"),
        ("completeness_auc", mi["completeness_model_auc_bug"]["quality_features_only"], "Completeness model ROC-AUC"),
    ]
    pd.DataFrame(kpi, columns=["metric", "value", "label"]).to_csv(out / "kpis.csv", index=False)

    # --- data overview ------------------------------------------------------------------------
    ty = pd.crosstab(i["created"].dt.year, i["issuetype"])[core].reset_index().rename(columns={"created": "year"})
    ty = ty[(ty["year"] >= 2002) & (ty["year"] <= 2021)]   # a few tickets carry impossible dates
    ty.to_csv(out / "type_by_year.csv", index=False)
    res = pd.crosstab(i["resolution"].fillna("(unresolved)"), i["issuetype"])[["Bug", "Suggestion"]]
    res = res.assign(total=res.sum(axis=1)).sort_values("total", ascending=False).head(14).drop(columns="total")
    res.reset_index().rename(columns={"resolution": "resolution"}).to_csv(out / "resolution_by_type.csv", index=False)
    leak = [("customfield_14830", "PM Suggestion Message", "has_cf14830_pm_suggestion"),
            ("customfield_10200", "Support Request Message", "has_cf10200_support_msg"),
            ("customfield_19330", "Bug Fix Policy", "has_cf19330_bugfix_policy"),
            ("customfield_14930", "Feedback Policy", "has_cf14930_feedback_policy"),
            ("customfield_10250", "Support Request Message (Bug)", "has_cf10250_bug_msg")]
    rows = []
    for fid, name, col in leak:
        g = i[i["issuetype"].isin(core)].groupby("issuetype")[col].mean()
        rows.append({"field": f"{fid} {name}", "Bug": round(g["Bug"], 3), "Suggestion": round(g["Suggestion"], 3),
                     "Support Request": round(g["Support Request"], 3)})
    pd.DataFrame(rows).to_csv(out / "leak_fields.csv", index=False)

    # --- classifier -----------------------------------------------------------------------------
    v = cls["task_a_bug_vs_suggestion"]["variants"]
    names = {"project_only": "Project only", "summary_only": "Summary only", "text_only": "Summary + description",
             "text+project": "Summary + description + project", "LEAKY text+project+customfields": "+ custom fields (leaky)"}
    pd.DataFrame([{"variant": names[k], "accuracy": x["accuracy"], "macro_f1": x["macro_f1"], "roc_auc": x["roc_auc"]}
                  for k, x in v.items()]).to_csv(out / "classifier_variants.csv", index=False)
    tf = cls["task_a_bug_vs_suggestion"]["top_features"]
    pd.DataFrame({"rank": range(1, 13), "Bug": tf["Bug"][:12], "Suggestion": tf["Suggestion"][:12]}) \
        .to_csv(out / "classifier_top_terms.csv", index=False)

    # --- duplicates -------------------------------------------------------------------------------
    drows = []
    for key, label in [("tfidf_all_projects", "TF-IDF, all projects"), ("tfidf_same_project", "TF-IDF, same project"),
                       ("bm25_all_projects", "BM25, all projects")]:
        if key in dup:
            for k in (1, 5, 10, 20):
                drows.append({"method": label, "k": k, "recall": dup[key][f"recall@{k}"]})
    pd.DataFrame(drows).to_csv(out / "dup_recall.csv", index=False)
    pd.DataFrame([{"link_type": k, **{m: x[m] for m in ("p25", "median", "p75")}, "n": x["n"]}
                  for k, x in dup["cosine_similarity_by_link_type"].items()]).to_csv(out / "dup_similarity.csv", index=False)

    # --- missing info -----------------------------------------------------------------------------
    mix = pd.DataFrame(mi["first_staff_response_mix"]).fillna(0).reset_index().rename(columns={"index": "response"})
    labels = {"other": "Other (explanation, update)", "redirect_support": "Redirect to support",
              "info_request": "Asks for information", "closure_notice": "Closure / policy notice",
              "duplicate": "Duplicate", "fix_released": "Fix released"}
    mix["response"] = mix["response"].map(labels)
    mix.to_csv(out / "first_response_mix.csv", index=False)
    yr = pd.Series(mi["info_request_rate"]["by_year_bug"]).rename_axis("year").rename("ask_rate").reset_index()
    yr["year"] = yr["year"].astype(int)
    yr[(yr["year"] >= 2003) & (yr["year"] <= 2021)].to_csv(out / "ask_rate_by_year.csv", index=False)
    tl = {"example_data": "Example, file or URL", "version": "Version", "environment": "Environment (browser, OS, DB, Java)",
          "config_setup": "Configuration / setup", "steps_to_reproduce": "Steps / reproduction",
          "clarification": "Clarification / use case", "screenshot_video": "Screenshot / video",
          "error_message": "Error message", "logs_stacktrace": "Logs / stack trace", "support_zip_sysinfo": "Support zip"}
    tp = pd.DataFrame(mi["ask_topics_share_of_info_requests"]).fillna(0).reset_index().rename(columns={"index": "topic"})
    tp = tp[tp["topic"] != "support_zip_sysinfo"]
    tp["topic"] = tp["topic"].map(tl)
    tp.sort_values("Bug", ascending=False).to_csv(out / "ask_topics.csv", index=False)

    # era-stratified lift (2010+), customer bugs that got a staff comment
    cust = i[~i["reporter"].isin(staff) & (i["issuetype"] == "Bug")]
    sc = c[c["author"].isin(staff) & ~c["is_reporter"] & c["issue_key"].isin(cust["key"])].copy()
    sc["r"] = sc["body"].map(classify_response)
    b = cust[cust["key"].isin(sc["issue_key"]) & (cust["created"] >= "2010-01-01")].copy()
    b["asked"] = b["key"].isin(sc.loc[sc["r"] == "info_request", "issue_key"])
    q = quality_features(b)
    fl = {"has_expected_actual": "Expected vs actual result", "has_steps": "Steps to reproduce",
          "has_code_block": "Code / noformat block", "has_image_ref": "Screenshot referenced",
          "has_url": "Contains a URL", "has_stacktrace": "Stack trace", "env_filled": "Environment field filled*",
          "versions_filled": "Affects Version filled*"}
    lrows = [{"feature": lab, "with": round(b.loc[q[f], "asked"].mean(), 3), "without": round(b.loc[~q[f], "asked"].mean(), 3),
              "share_with": round(q[f].mean(), 3)} for f, lab in fl.items()]
    pd.DataFrame(lrows).to_csv(out / "feature_lift.csv", index=False)

    g = mi["bug_resolution_by_group"]
    pd.DataFrame([{"group": k, **{r: g[k][r] for r in ["Fixed", "Timed out", "Cannot Reproduce", "(unresolved)"]},
                   "n": mi["bug_group_sizes"][k]} for k in ["not asked", "asked, reporter replied", "asked, no reply"]]) \
        .to_csv(out / "after_question.csv", index=False)
    print("wrote", sorted(p.name for p in out.glob("*.csv")))


if __name__ == "__main__":
    main()
