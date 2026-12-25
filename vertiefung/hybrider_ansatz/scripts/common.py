"""Shared loading and feature helpers for the Jira analysis scripts."""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

CORE_TYPES = ["Bug", "Suggestion", "Support Request"]
# Resolutions meaning "filed as Bug, but really a support case / user error / question"
SUPPORT_LIKE_RES = {"Support Request", "Handled by Support", "Not a bug", "Answered",
                    "Resolved Locally", "Invalid"}
BULK_DAY_MIN = 50  # changelog days with >= this many changes of one field = migration, not triage


def load(data_dir: str | Path, verbose: bool = True):
    """Load the four tables. Issues stored more than once in MongoDB are kept once
    (the most recently updated copy); comments, links and changelog are de-duplicated to match."""
    d = Path(data_dir)
    t = {n: pd.read_parquet(d / f"{n}.parquet") for n in ("issues", "comments", "links", "changelog")}
    issues = t["issues"]
    n0 = len(issues)
    issues = (issues.sort_values("updated", na_position="first")
                    .drop_duplicates("key", keep="last").sort_index().reset_index(drop=True))
    comments = t["comments"].drop_duplicates(["issue_key", "comment_id", "created", "body"])
    links = t["links"].drop_duplicates()
    changelog = t["changelog"].drop_duplicates()
    if verbose and n0 != len(issues):
        print(f"[load] {n0 - len(issues):,} duplicate issue rows removed "
              f"({n0:,} -> {len(issues):,}); comments {len(t['comments']):,} -> {len(comments):,}, "
              f"links {len(t['links']):,} -> {len(links):,}, changelog {len(t['changelog']):,} -> {len(changelog):,}")
    return issues, comments, links, changelog


def staff_accounts(issues, changelog, min_actions: int = 1) -> set:
    """Accounts that moved other people's tickets through the workflow at least `min_actions` times."""
    wf = changelog[changelog["field"].isin(["status", "resolution"])]
    wf = wf.merge(issues[["key", "reporter"]], left_on="issue_key", right_on="key")
    counts = wf.loc[wf["author"] != wf["reporter"], "author"].dropna().value_counts()
    return set(counts[counts >= min_actions].index)


def bulk_days(changelog, field) -> set:
    ch = changelog[changelog["field"] == field]
    vc = ch["created"].dt.date.value_counts()
    return set(vc[vc >= BULK_DAY_MIN].index)


# Staff-inserted banner (Server/Cloud split, ~2017) that literally names the issue type:
# {panel:bgColor=...} *NOTE:* This suggestion is for *X*. Using *Y*? [See the corresponding suggestion|...]. {panel}
_TYPE_BANNER = re.compile(r"\{panel[^}]*\}(?:(?!\{panel\}).){0,600}?corresponding (?:bug report|suggestion)"
                          r"(?:(?!\{panel\}).){0,300}\{panel\}", re.I | re.S)


def clean_text(s: pd.Series) -> pd.Series:
    """Remove text that leaks the label (type banners)."""
    return s.fillna("").str.replace(_TYPE_BANNER, " ", regex=True)


def text_col(issues, prefer_original=True) -> pd.Series:
    """summary + description (cleaned), preferring the originally submitted text when exported."""
    s = "summary_original" if prefer_original and "summary_original" in issues else "summary"
    d = "description_original" if prefer_original and "description_original" in issues else "description"
    return issues[s].fillna("") + "\n" + clean_text(issues[d])


# ---- description quality features (computed on the text as submitted) -------------------
PATTERNS = {
    "has_steps": r"steps? to reproduce|to reproduce|repro steps|\n\s*(?:#|\d+[.)])\s+\w",
    "has_expected_actual": r"expected (?:result|behaviou?r)|actual (?:result|behaviou?r)",
    "has_stacktrace": r"(?:exception|error)[:\s].{0,200}\n\s*at [\w.$]+\(|traceback \(most recent",
    "has_code_block": r"\{code|\{noformat|```",
    "has_version_mention": r"\b(?:v(?:ersion)?\s?)?\d+\.\d+(?:\.\d+)?\b",
    "has_url": r"https?://",
    "has_browser_os": r"\b(?:chrome|firefox|safari|edge|internet explorer|ie\s?\d+|windows|mac ?os|os x|linux|ubuntu)\b",
    "has_db_mention": r"\b(?:postgres|mysql|oracle|sql ?server|mssql|h2|hsql)\b",
    "has_image_ref": r"![^!\n]+\.(?:png|jpe?g|gif)|screenshot|screen shot",
}
_COMPILED = {k: re.compile(v, re.I | re.S) for k, v in PATTERNS.items()}


def quality_features(issues, prefer_original=True) -> pd.DataFrame:
    d = issues["description_original" if prefer_original and "description_original" in issues
               else "description"].fillna("")
    env = issues["environment_original" if prefer_original and "environment_original" in issues
                 else "environment"].fillna("")
    f = pd.DataFrame(index=issues.index)
    f["desc_len"] = d.str.len()
    f["desc_empty"] = d.str.strip().eq("")
    f["env_filled"] = env.str.strip().ne("")
    f["versions_filled"] = issues["versions"].map(lambda v: v is not None and len(v) > 0)
    f["components_filled"] = issues["components"].map(lambda v: v is not None and len(v) > 0)
    for k, rx in _COMPILED.items():
        f[k] = d.map(lambda s, rx=rx: bool(rx.search(s)))
    return f


def save_json(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, default=_default), encoding="utf-8")


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return str(o)
