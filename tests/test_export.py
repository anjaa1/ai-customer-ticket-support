import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "scripts"))
import export_jira as ej
import pandas as pd

def doc(i, comment_style):
    f = {"project": {"key": "JRASERVER", "name": "Jira Server"},
         "issuetype": {"name": "Bug" if i % 2 else "Suggestion"},
         "status": {"name": "Closed", "statusCategory": {"name": "Done"}},
         "resolution": {"name": "Duplicate"} if i == 1 else None,
         "priority": None, "created": "2015-03-02T10:11:12.000+0000",
         "updated": "2016-01-01T00:00:00.000+0000", "resolutiondate": None,
         "summary": f"Issue {i}", "description": "Steps to reproduce: ...", "environment": None,
         "components": [{"name": "Email"}], "labels": ["perf"], "versions": [], "fixVersions": [],
         "reporter": "uuid-rep", "creator": "uuid-rep", "assignee": None,
         "votes": {"votes": 3}, "watches": {"watchCount": 5},
         "customfield_10250": "msg" if i % 2 else None,
         "issuelinks": [{"type": {"name": "Duplicate", "inward": "is duplicated by", "outward": "duplicates"},
                         "outwardIssue": {"key": "JRASERVER-1"}}]}
    comments = [{"id": "c1", "author": {"accountId": "uuid-tech"}, "created": "2015-03-03T09:00:00.000+0000",
                 "body": "Which version are you on?"},
                {"id": "c2", "author": "uuid-rep", "created": "2015-03-04T09:00:00.000+0000", "body": "8.1"}]
    if comment_style == "flat": f["comments"] = comments
    else: f["comment"] = {"comments": comments}
    return {"key": f"JRASERVER-{i}", "id": i, "fields": f,
            "changelog": {"histories": [{"created": "2015-03-03T09:05:00.000+0000", "author": "uuid-tech",
               "items": [{"field": "status", "fromString": "Open", "toString": "Needs Information"},
                         {"field": "description", "fromString": "x", "toString": "longer text"},
                         {"field": "Rank", "fromString": "a", "toString": "b"}]}]}}

docs = [doc(i, "flat" if i % 2 else "nested") for i in range(1, 501)]
docs.append({"key": "EMPTY-1", "fields": {}})  # degenerate doc must not crash
issue, cm, ln, ch = ej.transform(docs[0])
assert issue["votes"] == 3 and issue["watches"] == 5 and issue["components"] == ["Email"]
assert issue["has_cf10250_bug_msg"] is True and len(cm) == 2 and cm[1]["is_reporter"] and not cm[0]["is_reporter"]
assert ln[0]["relation"] == "duplicates" and ln[0]["other_key"] == "JRASERVER-1"
assert [c["field"] for c in ch] == ["status", "description"] and ch[1]["to_string"] is None and ch[1]["to_length"] == 11
assert len(ej.transform(docs[1])[1]) == 2  # nested comment style

with tempfile.TemporaryDirectory() as d:
    out = Path(d); w = ej.Writers(out)
    for k, dd in enumerate(docs):
        a, b, c, e = ej.transform(dd); w.add("issues", a); w.add("comments", b); w.add("links", c); w.add("changelog", e)
        if (k + 1) % 100 == 0: w.flush()
    w.close()
    ej.summarize(out, w.counts)
    ej.make_sample(out, 50)
    iss = pd.read_parquet(out / "issues.parquet")
    assert len(iss) == 501 and str(iss["created"].dtype) == "datetime64[us, UTC]" and iss["created"].notna().sum() == 500
    assert len(pd.read_parquet(out / "sample" / "comments.parquet")) == 100
print("ALL TESTS PASSED")
d = doc(3, "flat"); iss = ej.transform(d)[0]
assert iss["description_original"] == "x" and iss["description"].startswith("Steps") and iss["n_description_edits"] == 1
assert iss["summary_original"] == iss["summary"]
print("ORIGINAL-TEXT TEST PASSED")
