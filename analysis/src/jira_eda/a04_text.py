"""Notebook 04 – Textfelder (CRISP-DM: Explore Data)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2 as chi2_dist
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.feature_selection import chi2

from .loaders import MAIN_TYPES, changes, comments, issues
from .results import Result

PATTERNS = {
    "Jira-Markup (h1.–h6., {panel}, *fett*)": r"(?m)^h[1-6]\.|\{panel|\{color|\{quote|\*[^*\n]{2,40}\*",
    "Code-Block ({code}/{noformat})": r"\{code|\{noformat",
    "Stacktrace": r"(?:\bat [a-zA-Z_$][\w$]*(?:\.[\w$<>]+)+\([^)]*\)|Traceback \(most recent|Exception in thread)",
    "Log-/Fehlermeldung (Exception, ERROR)": r"[A-Za-z]+(?:Exception|Error)\b|\bERROR\b",
    "URL": r"https?://",
    "Versionsnummer": r"\b\d+\.\d+(?:\.\d+)+\b",
    "Vorlage „Steps to reproduce“": r"(?i)steps to reproduce",
    "Vorlage „Expected/Actual Results“": r"(?i)expected result|actual result",
    "Cloud/Server-Hinweis-Panel": r"This (?:suggestion|bug|issue) is for",
    "Bild/Anhang-Verweis (!bild.png!, [^datei])": r"![^!\n]+\.(?:png|jpg|gif)|\[\^",
}
SAMPLE = 40_000


def strip_markup(t: pd.Series) -> pd.Series:
    t = t.fillna("")
    t = t.str.replace(r"\{(code|noformat)[^}]*\}.*?\{\1\}", " ", regex=True, flags=0)
    t = t.str.replace(r"\{panel[^}]*\}.*?\{panel\}", " ", regex=True)
    t = t.str.replace(r"https?://\S+", " ", regex=True)
    t = t.str.replace(r"\{[^}]*\}|(?m)^h[1-6]\.|[*_#\[\]|!]", " ", regex=True)
    return t


def lang_share(texts: pd.Series, n=3000, seed=0) -> pd.Series:
    from langdetect import DetectorFactory, detect

    DetectorFactory.seed = seed
    out = []
    for t in texts.sample(min(n, len(texts)), random_state=seed):
        try:
            out.append(detect(t[:1000]) if len(t.strip()) >= 20 else "zu kurz")
        except Exception:
            out.append("unbekannt")
    return pd.Series(out).value_counts(normalize=True) * 100


def top_terms(text: pd.Series, y: pd.Series, k=8):
    """Begriffe mit dem stärksten Zusammenhang je Klasse (χ²-Test, Einzelwörter + Bigramme)."""
    vec = CountVectorizer(stop_words="english", min_df=20, max_features=30_000, ngram_range=(1, 2),
                          token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]{2,}\b", binary=True)
    X = vec.fit_transform(text)
    terms = np.array(vec.get_feature_names_out())
    out = {}
    for cls in y.value_counts().index[:6]:
        yy = (y == cls).to_numpy()
        sc, p = chi2(X, yy)
        pos = np.asarray(X[yy].mean(0)).ravel() > np.asarray(X[~yy].mean(0)).ravel()
        idx = [i for i in np.argsort(-np.nan_to_num(sc)) if pos[i]][:k]
        out[cls] = ", ".join(terms[idx])
    # Anzahl signifikanter Begriffe (Bonferroni, α = 0,001) über alle Klassen (χ² mit k−1 Freiheitsgraden)
    return out, X, terms


def n_significant(X, y: pd.Series, alpha=1e-3) -> int:
    from scipy.sparse import csr_matrix

    classes = y.value_counts().index
    Y = np.stack([(y == c).to_numpy() for c in classes], axis=1).astype(float)
    obs = (csr_matrix(Y).T @ X).toarray()          # Klassen × Begriffe
    tot = np.asarray(X.sum(0)).ravel()
    exp = np.outer(Y.sum(0) / len(y), tot)
    chi = ((obs - exp) ** 2 / np.where(exp > 0, exp, 1)).sum(0)
    # Abwesenheit mitzählen
    obs0 = Y.sum(0)[:, None] - obs
    exp0 = np.outer(Y.sum(0) / len(y), len(y) - tot)
    chi += ((obs0 - exp0) ** 2 / np.where(exp0 > 0, exp0, 1)).sum(0)
    p = chi2_dist.sf(chi, df=len(classes) - 1)
    return int((p < alpha / X.shape[1]).sum())


def run() -> Result:
    r = Result("04_text", "Textfelder", "Explore Data", ["P1", "P2", "P3", "P5", "P7"],
               "Wie umfangreich, sauber und aussagekräftig sind Titel, Beschreibungen und Kommentare?")
    df = issues()
    n = len(df)
    sl = df["summary"].fillna("").str.len()
    dl = df["description"].fillna("").str.len()
    dw = df["description"].fillna("").str.split().map(len)
    r.metric("summary_empty", "Leere Titel", round((sl == 0).mean() * 100, 2), "%")
    r.metric("desc_empty", "Leere Beschreibungen", round((dl == 0).mean() * 100, 1), "%")
    r.metric("desc_short", "Beschreibungen < 20 Wörter", round((dw < 20).mean() * 100, 1), "%")
    r.metric("summary_median", "Titel: Median Zeichen", int(sl.median()))
    r.metric("desc_median", "Beschreibung: Median Wörter", int(dw.median()))
    r.metric("desc_p95", "Beschreibung: 95. Perzentil Wörter", int(dw.quantile(0.95)))
    r.metric("env_filled", "Feld environment gefüllt", round(df["environment"].notna().mean() * 100, 1), "%")

    bins = [0, 1, 10, 25, 50, 100, 200, 400, 800, 1600, 10**9]
    lab = ["0", "1–9", "10–24", "25–49", "50–99", "100–199", "200–399", "400–799", "800–1599", "≥ 1600"]
    cut = pd.cut(dw, bins=bins, right=False, labels=lab)
    types = list(MAIN_TYPES)
    r.chart("desc_len", "Länge der Beschreibung (Wörter) je Issue-Typ", "bar", lab,
            [{"name": t, "y": (cut[df["issuetype"] == t].value_counts(normalize=True).reindex(lab).fillna(0) * 100).round(2).tolist()}
             for t in types], caption="Anteil Issues je Längenklasse in %, getrennt nach Typ.", ylabel="Anteil in %")

    # Muster in Beschreibungen
    desc = df["description"].fillna("")
    pat = {k: desc.str.contains(v, regex=True).mean() * 100 for k, v in PATTERNS.items()}
    pat_t = pd.DataFrame({"anteil_%": pat}).round(1).sort_values("anteil_%", ascending=False)
    r.chart("patterns", "Inhalte und Markup in Beschreibungen", "barh", pat_t.index.tolist(),
            [{"name": "Anteil Beschreibungen (%)", "y": pat_t["anteil_%"].tolist()}],
            caption="Regex-Heuristiken; zeigen, wie technisch und wie stark formatiert die Texte sind.", xlabel="Anteil in %")
    by_type = pd.DataFrame({t: {k: desc[df["issuetype"] == t].str.contains(v, regex=True).mean() * 100
                                for k, v in PATTERNS.items()} for t in types}).round(1)
    r.table("patterns_type", "Inhalte je Issue-Typ (% der Beschreibungen)", by_type.rename_axis("muster"))

    # Sprache
    ls = lang_share(df["summary"].fillna("") + ". " + strip_markup(df["description"]).str[:800])
    r.chart("lang", "Sprache (Stichprobe 3.000 Issues, langdetect)", "bar", ls.index[:8].tolist(),
            [{"name": "Anteil (%)", "y": ls.round(1).head(8).tolist()}], ylabel="Anteil in %")
    r.metric("lang_en", "Englische Texte (Stichprobe)", round(ls.get("en", 0), 1), "%")

    # Nachträgliche Textänderungen (Leakage-Risiko: Text bei Erstellung ≠ Endzustand)
    ch = changes()
    tx = ch[ch["field"].isin(["description", "summary", "environment"])]
    edited = tx.groupby("field")["issue_key"].nunique() / n * 100
    for f, v in edited.items():
        r.metric(f"edited_{f}", f"Issues mit nachträglich geändertem Feld {f}", round(v, 1), "%")
    de = tx[tx["field"] == "description"].merge(df[["key", "reporter"]], left_on="issue_key", right_on="key")
    top5 = de["author"].value_counts(normalize=True).head(5).sum() * 100
    by_rep = (de["author"] == de["reporter"]).mean() * 100
    panel_added = de["to_string"].fillna("").str.contains("This (?:suggestion|bug|issue) is for", regex=True) & \
        ~de["from_string"].fillna("").str.contains("This (?:suggestion|bug|issue) is for", regex=True)
    r.metric("desc_edit_top5", "Beschreibungsänderungen durch die 5 häufigsten Autoren", round(top5, 1), "%",
             "hoher Wert = Massenänderung (Bot, Migration)")
    r.metric("desc_edit_reporter", "Beschreibungsänderungen durch den Reporter selbst", round(by_rep, 1), "%")
    r.metric("desc_edit_panel", "Beschreibungsänderungen, die das Cloud/Server-Panel einfügen", round(panel_added.mean() * 100, 1), "%")

    # Kommentare
    cm = comments(with_body=True)
    cw = cm["body"].fillna("").str.split().map(len)
    r.metric("comments_n", "Kommentare gesamt", len(cm))
    r.metric("comment_words", "Kommentar: Median Wörter", int(cw.median()))
    r.metric("comment_code", "Kommentare mit Code-Block", round(cm["body"].fillna("").str.contains(r"\{code|\{noformat").mean() * 100, 1), "%")

    # Signal: Begriffe je Klasse (χ²) – nur statistischer Zusammenhang, kein Modell
    rng = np.random.RandomState(0)
    main = df[df["issuetype"].isin(types)]
    s = main.sample(min(SAMPLE, len(main)), random_state=rng)
    text = s["summary"].fillna("") + " " + strip_markup(s["description"]).str[:3000]
    terms, X, _ = top_terms(text, s["issuetype"])
    rows = [{"ziel": "Issue-Typ", "klasse": k, "typische_begriffe": v} for k, v in terms.items()]
    sig = {"Issue-Typ": n_significant(X, s["issuetype"].reset_index(drop=True))}
    b = df[(df["issuetype"] == "Bug") & df["priority"].notna()]
    b = b.sample(min(SAMPLE, len(b)), random_state=rng)
    tb = b["summary"].fillna("") + " " + strip_markup(b["description"]).str[:3000]
    terms, X, _ = top_terms(tb, b["priority"])
    rows += [{"ziel": "Bug-Priorität", "klasse": k, "typische_begriffe": v} for k, v in terms.items()]
    sig["Bug-Priorität"] = n_significant(X, b["priority"].reset_index(drop=True))
    fam_top = df["family"].value_counts().index[:8]
    f = df[df["family"].isin(fam_top)]
    f = f.sample(min(SAMPLE, len(f)), random_state=rng)
    tf = f["summary"].fillna("") + " " + strip_markup(f["description"]).str[:3000]
    terms, X, _ = top_terms(tf, f["family"])
    rows += [{"ziel": "Produktfamilie", "klasse": k, "typische_begriffe": v} for k, v in terms.items()]
    sig["Produktfamilie"] = n_significant(X, f["family"].reset_index(drop=True))
    r.table("terms", "Typische Begriffe je Klasse (χ²-Test, Stichprobe)", pd.DataFrame(rows),
            caption=f"Stichprobe je {SAMPLE:,} Issues; Markup, Code-Blöcke, URLs und Hinweis-Panel entfernt.", max_rows=40)
    for k, v in sig.items():
        r.metric(f"sig_{k}", f"Signifikante Begriffe für {k} (χ², Bonferroni α = 0,001)", v, "Begriffe",
                 "Maß für Textsignal ohne Modell")

    r.befund(f"Texte sind fast vollständig vorhanden: {(dl == 0).mean():.1%} leere Beschreibungen; Median {int(dw.median())} Wörter. "
             f"{ls.get('en', 0):.0f} % der Stichprobe sind Englisch.", ["P1", "P5", "P7"])
    r.befund(f"Die Texte sind technisch: {pat['URL']:.0f} % enthalten URLs, {pat['Code-Block ({code}/{noformat})']:.0f} % Code-Blöcke, "
             f"{pat['Stacktrace']:.0f} % Stacktraces und {pat['Jira-Markup (h1.–h6., {panel}, *fett*)']:.0f} % Jira-Markup. "
             "Eine Textbereinigung ist Pflicht.", ["P5", "P7"])
    r.befund(f"Textsignal (χ²): {sig['Issue-Typ']:,} signifikante Begriffe für den Issue-Typ, {sig['Produktfamilie']:,} für die Produktfamilie, "
             f"{sig['Bug-Priorität']:,} für die Bug-Priorität. Priorität hat das schwächste Textsignal.", ["P1", "P2", "P3", "P5"])
    r.befund("Titel und Beschreibung werden nachträglich bearbeitet: "
             + ", ".join(f"{k} bei {v:.1f} %" for k, v in edited.items())
             + f" der Issues. {top5:.0f} % der Beschreibungsänderungen stammen von nur 5 Konten, {panel_added.mean():.0%} fügen das "
             f"Cloud/Server-Panel ein, {by_rep:.0f} % macht der Reporter selbst. Für Modelle zählt der Text zum Erstellungszeitpunkt; "
             "die Änderungshistorie erlaubt die Rekonstruktion (from_string der ersten Änderung).", ["P1", "P5"])
    r.befund("Die Anzahl signifikanter Begriffe hängt von der Klassenzahl und der Stichprobe ab. Sie zeigt, dass Textsignal vorhanden ist, "
             "ersetzt aber keinen Modellvergleich (Phase Modeling).", ["P5"], "Bewertung")
    return r.save()
