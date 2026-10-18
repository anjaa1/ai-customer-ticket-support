"""Notebook 11 – Eignungsbewertung (Ergebnis der EDA).

Wendet die Schwellwerte aus EDA_Plan.md, Abschnitt 7 an. Die Schwellwerte sind ein Vorschlag
und wurden vor der Auswertung festgelegt (Entscheidung Team, 2026-10-18).
"""
from __future__ import annotations

import pandas as pd

from .config import PARQUET, ROOT
from .loaders import MAIN_TYPES, issues
from .results import Result, de_numbers, load_all

THRESHOLDS = {
    "Volumen": (10_000, "Issues mit gültiger Zielvariable ≥ 10.000"),
    "Klassengröße": (500, "≥ 2 Klassen mit ≥ 500 Issues"),
    "Füllgrad": (70, "Anteil mit Wert ≥ 70 %"),
    "Label-Stabilität": (80, "Anteil ohne Umklassifizierung ≥ 80 %"),
    "Signal": (0.1, "Cramér's V ≥ 0,1 für mind. eine Merkmalsgruppe (oder signifikante Textbegriffe)"),
    "Anfangszustand": (95, "Anfangszustand rekonstruierbar ≥ 95 %"),
    "Aufwandsmessung": (90, "Historie mit Zeitstempel und Feldänderungen ≥ 90 %"),
    "Zeitabdeckung": (36, "≥ 36 zusammenhängende Monate"),
}


def metric(res, nb, key):
    for m in res[nb]["metrics"]:
        if m["key"] == key:
            return m["value"]
    return None


def classes_ge(s: pd.Series, k=500) -> int:
    return int((s.value_counts() >= k).sum())


def run() -> Result:
    r = Result("11_evaluation", "Eignungsbewertung", "Data Understanding → Ergebnis", ["P1", "P2", "P3", "P4", "P5", "P6", "P7"],
               "Ist der Datensatz für die Forschungsfragen geeignet, und unter welchen Bedingungen?")
    res = load_all()
    df = issues()
    init = pd.read_parquet(PARQUET / "issues_initial_state.parquet")
    n = len(df)
    trunc_ok = 100 - metric(res, "02_quality", "changelog_trunc") / n * 100
    cons = {"issuetype": metric(res, "06_changelog", "consistent_issuetype"),
            "priority": metric(res, "06_changelog", "consistent_priority_mapped")}
    sig = lambda t: metric(res, "09_associations", f"maxv_{t}")
    txt = lambda t: metric(res, "04_text", f"sig_{t}")

    types3 = list(MAIN_TYPES)
    bugs = df[(df["issuetype"] == "Bug") & df["priority"].notna()]
    fam = df["family"]
    top_fam = fam.value_counts().index[0]
    comp1 = df[(df["family"] == top_fam) & (df["components"].map(len) >= 1)]

    rows = []

    def add(pk, ziel, krit, wert, ok, anzeige=None):
        rows.append({"Problemklasse": pk, "Zielvariable": ziel, "Kriterium": krit, "Schwellwert": THRESHOLDS[krit][1],
                     "Wert": de_numbers(str(anzeige if anzeige is not None else wert)), "erfüllt": bool(ok)})

    # P1 Issue-Typ
    v = df["issuetype"].isin(types3).sum()
    add("P1", "Issue-Typ", "Volumen", v, v >= 10_000, f"{v:,}")
    k = classes_ge(df["issuetype"]); add("P1", "Issue-Typ", "Klassengröße", k, k >= 2, f"{k} Klassen ≥ 500")
    add("P1", "Issue-Typ", "Füllgrad", 100, True, "100 %")
    st = metric(res, "06_changelog", "type_stable_manual"); add("P1", "Issue-Typ", "Label-Stabilität", st, st >= 80, f"{st} % ohne manuelle Umklassifizierung")
    add("P1", "Issue-Typ", "Signal", sig("Issue-Typ"), (sig("Issue-Typ") or 0) >= 0.1 or (txt("Issue-Typ") or 0) > 0,
        f"V = {sig('Issue-Typ')}; {txt('Issue-Typ'):,} Textbegriffe")
    a = min(cons["issuetype"], trunc_ok); add("P1", "Issue-Typ", "Anfangszustand", a, a >= 95, f"{a:.1f} %")

    # P2 Bug-Priorität
    v = len(bugs); add("P2", "Bug-Priorität", "Volumen", v, v >= 10_000, f"{v:,}")
    k = classes_ge(bugs["priority"]); add("P2", "Bug-Priorität", "Klassengröße", k, k >= 2, f"{k} Klassen ≥ 500")
    f = metric(res, "03_categorical", "bug_prio_filled"); add("P2", "Bug-Priorität", "Füllgrad", f, f >= 70, f"{f} % der Bugs")
    st = metric(res, "06_changelog", "prio_stable_manual_bug"); add("P2", "Bug-Priorität", "Label-Stabilität", st, st >= 80, f"{st} % ohne manuelle Änderung")
    add("P2", "Bug-Priorität", "Signal", sig("Bug-Priorität"), (sig("Bug-Priorität") or 0) >= 0.1,
        f"V = {sig('Bug-Priorität')}; {txt('Bug-Priorität'):,} Textbegriffe")
    a = min(cons["priority"], trunc_ok); add("P2", "Bug-Priorität", "Anfangszustand", a, a >= 95, f"{a:.1f} %")

    # P2 Alternative: Symptom Severity (Customfield, nur Bugs)
    a09 = res["09_associations"]
    sev_fill = metric(res, "09_associations", "sev_fill")
    if sev_fill is not None:
        rc = next(t for t in res["06_changelog"]["tables"] if t["id"].endswith("reclass"))
        row = dict(zip(rc["columns"], next(x for x in rc["rows"] if x[0] == "Symptom Severity")))
        share_sev = sev_fill / 100 * (df["issuetype"] == "Bug").mean() * 100  # Anteil aller Issues mit Severity
        z = "Bug: Symptom Severity"
        v = int(round(sev_fill / 100 * (df["issuetype"] == "Bug").sum()))
        add("P2", z, "Volumen", v, v >= 10_000, f"{v:,}")
        add("P2", z, "Füllgrad", sev_fill, sev_fill >= 70, f"{sev_fill} % der Bugs")
        st = round(100 - row["manuell_geändert_%"] / share_sev * 100, 1)
        add("P2", z, "Label-Stabilität", st, st >= 80, f"{st} % ohne manuelle Änderung")
        sv = sig("Bug: Symptom Severity")
        add("P2", z, "Signal", sv, (sv or 0) >= 0.1, f"V = {sv}")
        bulk = row["anteil_massenänderung_%"]
        add("P2", z, "Anfangszustand", trunc_ok, trunc_ok >= 95, f"{trunc_ok:.1f} % (Historie vollständig; {bulk:.0f} % der Änderungen sind Massenänderungen)")

    # P3 Produktfamilie
    top10 = fam.value_counts().index[:10]
    v = fam.isin(top10).sum(); add("P3", "Produktfamilie", "Volumen", v, v >= 10_000, f"{v:,}")
    k = classes_ge(fam); add("P3", "Produktfamilie", "Klassengröße", k, k >= 2, f"{k} Klassen ≥ 500")
    add("P3", "Produktfamilie", "Füllgrad", 100, True, "100 %")
    st = round(100 - (metric(res, "06_changelog", "moved_family_manual") or 0), 1)
    add("P3", "Produktfamilie", "Label-Stabilität", st, st >= 80, f"{st} % ohne manuellen Familienwechsel")
    add("P3", "Produktfamilie", "Signal", txt("Produktfamilie"), (txt("Produktfamilie") or 0) > 0,
        f"{txt('Produktfamilie'):,} Textbegriffe")
    add("P3", "Produktfamilie", "Anfangszustand", trunc_ok, trunc_ok >= 95, f"{trunc_ok:.1f} % (Key-Historie)")

    # P3 Komponente (größte Familie)
    ct = f"Komponente {top_fam}"
    v = len(comp1); add("P3", ct, "Volumen", v, v >= 10_000, f"{v:,}")
    k = classes_ge(comp1["components"].explode()); add("P3", ct, "Klassengröße", k, k >= 2, f"{k} Klassen ≥ 500")
    f = (df.loc[df["family"] == top_fam, "components"].map(len) > 0).mean() * 100
    add("P3", ct, "Füllgrad", f, f >= 70, f"{f:.1f} %")
    st = metric(res, "06_changelog", "comp_stable_manual"); add("P3", ct, "Label-Stabilität", st, st >= 80, f"{st} % ohne manuelle Korrektur (alle Issues)")
    sv = sig(f"Komponente {top_fam} (Top 20)")
    add("P3", ct, "Signal", sv, (sv or 0) >= 0.1, f"V = {sv}")
    add("P3", ct, "Anfangszustand", trunc_ok, trunc_ok >= 95, f"{trunc_ok:.1f} %")

    # P4 Aufwand
    add("P4", "Umklassifizierungen, Neuzuweisungen", "Aufwandsmessung", trunc_ok, trunc_ok >= 90, f"{trunc_ok:.1f} % vollständige Historie")
    v = metric(res, "06_changelog", "n_items"); add("P4", "Umklassifizierungen, Neuzuweisungen", "Volumen", v, v >= 10_000, f"{v:,} Änderungen")

    # P6 Volumen
    mc = metric(res, "05_time", "months_contig"); add("P6", "Ticketvolumen pro Monat", "Zeitabdeckung", mc, mc >= 36, f"{mc} Monate")

    M = pd.DataFrame(rows)

    def rating(g):
        crit = {r_["Kriterium"]: r_["erfüllt"] for _, r_ in g.iterrows()}
        if all(crit.values()):
            return "geeignet"
        if not crit.get("Volumen", True) or not crit.get("Signal", True):
            return "ungeeignet" if sum(crit.values()) < len(crit) / 2 else "bedingt geeignet"
        return "bedingt geeignet"

    summary = M.groupby(["Problemklasse", "Zielvariable"], sort=False).apply(
        lambda g: pd.Series({"Bewertung": rating(g), "erfüllt": f"{int(g['erfüllt'].sum())}/{len(g)}",
                             "nicht erfüllt": ", ".join(g.loc[~g["erfüllt"], "Kriterium"]) or "—"})).reset_index()
    # P5 und P7: qualitative Bewertung
    summary = pd.concat([summary, pd.DataFrame([
        {"Problemklasse": "P5", "Zielvariable": "Merkmale (H2)", "Bewertung": "geeignet", "erfüllt": "–",
         "nicht erfüllt": "Text, Struktur- und Leakage-Merkmale sind getrennt messbar"},
        {"Problemklasse": "P6", "Zielvariable": "Kosten / Wirtschaftlichkeit", "Bewertung": "bedingt geeignet", "erfüllt": "–",
         "nicht erfüllt": "keine Kosten und Arbeitszeiten → externe Annahmen nötig"},
        {"Problemklasse": "P7", "Zielvariable": "Übertragbarkeit auf Customer Support", "Bewertung": "bedingt geeignet", "erfüllt": "–",
         "nicht erfüllt": "Domänenabstand (Bug-/Feature-Tracker), siehe Notebook 10"},
    ])], ignore_index=True)

    r.table("matrix", "Eignungsmatrix", summary, max_rows=50,
            caption="Bewertung: alle Kriterien erfüllt = geeignet; einzelne Kriterien verfehlt = bedingt geeignet; "
                    "Volumen oder Signal verfehlt und Mehrheit der Kriterien verfehlt = ungeeignet.")
    r.table("criteria", "Kriterien im Detail", M.assign(erfüllt=M["erfüllt"].map({True: "✓", False: "✗"})), max_rows=80)
    for _, s in summary.iterrows():
        r.metric(f"rating_{s['Problemklasse']}_{s['Zielvariable']}", f"{s['Problemklasse']} {s['Zielvariable']}", s["Bewertung"])
    r.befund("Die Eignungsmatrix fasst die Kennzahlen aus den Notebooks 01–10 zusammen; die Schwellwerte stammen aus dem Plan "
             "(Vorschlag, vom Team bestätigt).", ["P1", "P2", "P3", "P4", "P5", "P6", "P7"])

    # Markdown für docs/
    lines = ["# Eignungsbewertung – Public Jira Dataset, Instanz Jira", "",
             "Erzeugt von `notebooks/11_eignungsbewertung.ipynb`. Schwellwerte: `EDA_Plan.md`, Abschnitt 7.", "",
             "| Problemklasse | Zielvariable | Bewertung | erfüllt | nicht erfüllt |", "|---|---|---|---|---|"]
    lines += [f"| {s['Problemklasse']} | {s['Zielvariable']} | **{s['Bewertung']}** | {s['erfüllt']} | {s['nicht erfüllt']} |"
              for _, s in summary.iterrows()]
    lines += ["", "## Kriterien im Detail", "", "| Problemklasse | Zielvariable | Kriterium | Schwellwert | Wert | erfüllt |",
              "|---|---|---|---|---|---|"]
    lines += [f"| {x['Problemklasse']} | {x['Zielvariable']} | {x['Kriterium']} | {x['Schwellwert']} | {x['Wert']} | {'✓' if x['erfüllt'] else '✗'} |"
              for _, x in M.iterrows()]
    (ROOT / "docs" / "eignungsbewertung.md").write_text("\n".join(lines), encoding="utf-8")
    return r.save()
