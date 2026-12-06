"""Notebook 12 – Business Case (CRISP-DM: Business Understanding ↔ Data Understanding).

Raten je 100 neue Tickets kommen aus den Daten (2019–2021, ohne Massenänderungen).
Minuten, Stundensatz, Automatisierungsgrad und KI-Kosten sind ANNAHMEN mit Spannweite;
das Team ersetzt sie durch belegte Werte (Quelle) und durch die Modellgüte aus der Modellierung.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PARQUET
from .loaders import changes, comments, issues
from .results import Result

LO, HI, MONTHS = "2019-01-01", "2022-01-01", 36
BULK = 100
TRIAGE_FIELDS = ["Component", "priority", "issuetype", "Key", "Symptom Severity"]

# Annahmen: Standardwert, untere und obere Grenze. Alle Werte sind zu belegen.
ASSUMPTIONS = {
    "min_triage": {"label": "Minuten je manuellem Triage-Eingriff", "unit": "min", "value": 6, "low": 3, "high": 15},
    "min_rueckfrage": {"label": "Minuten je Rückfrage-Zyklus", "unit": "min", "value": 15, "low": 5, "high": 30},
    "min_duplikat": {"label": "Minuten je Duplikat (prüfen, verlinken, schließen)", "unit": "min", "value": 10, "low": 5, "high": 20},
    "stundensatz": {"label": "Stundensatz Support/Triage", "unit": "€/h", "value": 65, "low": 45, "high": 90},
    "auto_triage": {"label": "Automatisierbarer Anteil Triage", "unit": "%", "value": 60, "low": 30, "high": 80},
    "auto_rueckfrage": {"label": "Vermeidbare Rückfragen", "unit": "%", "value": 30, "low": 10, "high": 50},
    "auto_duplikat": {"label": "Beim Eingang erkannte Duplikate", "unit": "%", "value": 50, "low": 20, "high": 70},
    "kosten_fix": {"label": "Laufende KI-Kosten (Betrieb, Monitoring, Nachtraining)", "unit": "€/Monat", "value": 1500, "low": 800, "high": 3000},
    "kosten_var": {"label": "Variable Kosten je Ticket (Inferenz, LLM-API)", "unit": "€/Ticket", "value": 0.02, "low": 0.005, "high": 0.08},
    "kosten_einmal": {"label": "Einmalige Entwicklung und Einführung", "unit": "€", "value": 30000, "low": 15000, "high": 60000},
    "laufzeit": {"label": "Abschreibung der Einmalkosten über", "unit": "Monate", "value": 36, "low": 24, "high": 48},
}


def is_empty(s: pd.Series) -> pd.Series:
    return s.isna() | s.astype(str).str.strip().isin(["", "None", "null"])


def economics(rates: dict, a: dict, volume: float) -> dict:
    """Ersparnis und Kosten pro Monat bei gegebenem Volumen."""
    per_ticket = (rates["triage"] * a["auto_triage"] / 100 * a["min_triage"]
                  + rates["rueckfrage"] * a["auto_rueckfrage"] / 100 * a["min_rueckfrage"]
                  + rates["duplikat"] * a["auto_duplikat"] / 100 * a["min_duplikat"]) / 60 * a["stundensatz"]
    fixed = a["kosten_fix"] + a["kosten_einmal"] / a["laufzeit"]
    saving = volume * per_ticket
    cost = fixed + volume * a["kosten_var"]
    margin = per_ticket - a["kosten_var"]
    return {"ersparnis_je_ticket": per_ticket, "ersparnis": saving, "kosten": cost, "netto": saving - cost,
            "break_even": fixed / margin if margin > 0 else float("inf"),
            "stunden": volume * per_ticket / a["stundensatz"]}


def run() -> Result:
    r = Result("12_business_case", "Business Case", "Business Understanding ↔ Data Understanding", ["P4", "P6", "P3", "P1"],
               "Wie viel manuelle Arbeit fällt messbar an, was ist sie wert, und ab welchem Ticketvolumen lohnt sich KI?")
    lo, hi = pd.Timestamp(LO, tz="UTC"), pd.Timestamp(HI, tz="UTC")
    df = issues()
    ch = changes()
    ch = ch.merge(df.set_index("key")["created"].rename("c0"), left_on="issue_key", right_index=True, how="left")
    ch["hours"] = (ch["created"] - ch["c0"]).dt.total_seconds() / 3600
    ch["bulk"] = ch.groupby(["field", "author", ch["created"].dt.floor("D")])["issue_key"].transform("size") >= BULK
    win = ch[(ch["created"] >= lo) & (ch["created"] < hi) & ~ch["bulk"]]
    new = df[(df["created"] >= lo) & (df["created"] < hi)].copy()
    vol = len(new) / MONTHS

    # --- Hebel aus den Daten ---
    tri = win[win["field"].isin(TRIAGE_FIELDS)]
    cm = comments(with_body=True).merge(df[["key", "reporter"]], left_on="issue_key", right_on="key")
    q = (cm["author"] != cm["reporter"]) & cm["body"].fillna("").str.contains(
        r"\?\s*$|\?\s*\n|could you|can you|please (?:provide|attach|share)", case=False, regex=True)
    new["rueckfrage"] = new["key"].isin(set(cm.loc[q, "issue_key"]))
    dup = new[new["resolution"] == "Duplicate"]
    dup_days = (dup["resolutiondate"] - dup["created"]).dt.total_seconds() / 86400
    rates = {"triage": len(tri) / len(new), "rueckfrage": new["rueckfrage"].mean(), "duplikat": len(dup) / len(new)}

    r.metric("volumen", "Neue Tickets pro Monat (2019–2021)", round(vol), "Tickets")
    r.metric("anteil_bug", "davon Bugs", round((new["issuetype"] == "Bug").mean() * 100, 1), "%")
    r.metric("anteil_suggestion", "davon Suggestions", round((new["issuetype"] == "Suggestion").mean() * 100, 1), "%")
    r.metric("support_requests", "Support Requests 2019–2021", int((new["issuetype"] == "Support Request").sum()), "Tickets",
             "Typ wird seit 2019 praktisch nicht mehr genutzt")
    r.metric("rate_triage", "Manuelle Triage-Eingriffe je 100 neue Tickets", round(rates["triage"] * 100, 1), "",
             "Komponente, Priorität, Typ, Projekt, Severity; ohne Massenänderungen")
    r.metric("triage_tickets", "Tickets mit manueller Triage", round(tri["issue_key"].nunique() / len(new) * 100, 1), "%")
    r.metric("rate_rueckfrage", "Rückfragen je 100 neue Tickets", round(rates["rueckfrage"] * 100, 1))
    r.metric("rate_duplikat", "Duplikate je 100 neue Tickets", round(rates["duplikat"] * 100, 1))
    r.metric("dup_days", "Median Tage bis ein Duplikat erkannt ist", round(dup_days.median(), 1), "Tage")
    r.metric("dup_1day", "Duplikate am ersten Tag erkannt", round((dup_days <= 1).mean() * 100, 1), "%")

    rows = []
    for f in TRIAGE_FIELDS + ["assignee"]:
        c = win[win["field"] == f]
        rows.append({"eingriff": f, "je_monat": len(c) / MONTHS, "je_100_tickets": len(c) / len(new) * 100,
                     "korrektur_%": (~is_empty(c["from_string"])).mean() * 100,
                     "median_stunden_nach_eingang": c["hours"].median(), "in_7_tagen_%": (c["hours"] <= 168).mean() * 100})
    t = pd.DataFrame(rows).round(1)
    r.table("eingriffe", "Manuelle Eingriffe 2019–2021 (ohne Massenänderungen)", t,
            caption="Korrektur = vorher war ein anderer Wert gesetzt. Assignee zählt nicht zur Triage-Rate.")
    r.chart("eingriffe", "Manuelle Triage-Eingriffe je 100 neue Tickets", "barh", t["eingriff"].tolist(),
            [{"name": "je 100 Tickets", "y": t["je_100_tickets"].tolist()}], xlabel="Eingriffe je 100 neue Tickets")

    # --- Hebel 2: Verzögerung, 7-Tage-Test gegen umgekehrte Kausalität ---
    b = new[new["issuetype"] == "Bug"].copy()
    b["tage"] = (b["resolutiondate"] - b["created"]).dt.total_seconds() / 86400
    early = win[win["field"].isin(["Component", "Key"]) & (win["hours"] <= 168)]
    corr = set(early.loc[~is_empty(early["from_string"]) | (early["field"] == "Key"), "issue_key"])
    added = set(early.loc[is_empty(early["from_string"]) & (early["field"] == "Component"), "issue_key"]) - corr
    b["gruppe"] = np.where(b["key"].isin(corr), "in 7 Tagen korrigiert/verschoben",
                           np.where(b["key"].isin(added), "in 7 Tagen Komponente ergänzt", "ohne frühe Umsortierung"))
    # nur Bugs, die an Tag 7 noch offen waren: gleiche Startbedingung für alle Gruppen
    open7 = b[b["resolutiondate"].isna() | (b["tage"] > 7)]
    g = open7.groupby("gruppe").agg(bugs=("key", "size"), gelöst_=("tage", lambda s: s.notna().mean() * 100),
                                    median_tage=("tage", "median"), p75_tage=("tage", lambda s: s.quantile(.75))).round(1)
    g = g.rename(columns={"gelöst_": "gelöst_%"})
    r.table("delay", "Bugs, die an Tag 7 noch offen waren: Bearbeitungszeit nach früher Umsortierung", g,
            caption="Nur Umsortierungen in den ersten 7 Tagen zählen; damit scheidet „lange offen, daher öfter umsortiert“ als Erklärung weitgehend aus.")
    r.chart("delay", "Median Tage bis zur Lösung (Bugs, an Tag 7 noch offen)", "bar", g.index.tolist(),
            [{"name": "Median Tage", "y": g["median_tage"].tolist()}], ylabel="Tage")
    base = g.loc["ohne frühe Umsortierung", "median_tage"]
    diff = g.loc["in 7 Tagen korrigiert/verschoben", "median_tage"] - base if "in 7 Tagen korrigiert/verschoben" in g.index else np.nan
    r.metric("delay_diff", "Mehr Tage bis zur Lösung bei früher Korrektur (Median)", round(diff, 1), "Tage", "Korrelation, keine bewiesene Ursache")
    rq = b[b["tage"].notna()].groupby(new.set_index("key")["rueckfrage"].reindex(b.loc[b["tage"].notna(), "key"]).values)["tage"].median()
    r.metric("rueck_delay", "Median Tage Bugs mit / ohne Rückfrage (alle gelösten)", f"{rq.get(True, np.nan):.0f} / {rq.get(False, np.nan):.0f}", "Tage")
    # derselbe Test für Rückfragen: nur Bugs, deren erste Rückfrage in den ersten 7 Tagen kam und die an Tag 7 offen waren
    fq = cm[q].groupby("issue_key")["created"].min()
    b["rueck7"] = ((fq.reindex(b["key"]).values - b["created"].values) <= np.timedelta64(7, "D"))
    o7 = b[b["resolutiondate"].isna() | (b["tage"] > 7)]
    rq7 = o7.groupby("rueck7")["tage"].median()
    rueck_diff = rq7.get(True, np.nan) - rq7.get(False, np.nan)
    r.metric("rueck_delay7", "Median Tage, an Tag 7 offen: frühe Rückfrage / keine", f"{rq7.get(True, np.nan):.0f} / {rq7.get(False, np.nan):.0f}", "Tage",
             "gleiche Startbedingung wie beim Umsortier-Test")

    # --- Wer vergibt Labels? (Self-Service vs. Bearbeiter) ---
    from .loaders import product_family

    own = ch.merge(df[["key", "reporter"]], left_on="issue_key", right_on="key", how="left", suffixes=("", "_i"))
    staff = set(own.loc[own["field"].isin(["status", "resolution", "Component", "priority", "assignee", "issuetype"])
                        & (own["author"] != own["reporter"]), "author"].dropna()) | set(df["assignee"].dropna())
    new["bearbeiter"] = new["reporter"].isin(staff)
    k = win[(win["field"] == "Key") & win["issue_key"].isin(new["key"])].copy()
    fam_of = lambda s: product_family(s.str.extract(r"^([A-Z0-9]+)-\d+$")[0])
    k["fam_change"] = fam_of(k["from_string"].fillna("")).values != fam_of(k["to_string"].fillna("")).values
    new["familie_gewechselt"] = new["key"].isin(set(k.loc[k["fam_change"], "issue_key"]))
    new["projekt_gewechselt"] = new["key"].isin(set(k["issue_key"]))
    r.metric("reporter_bearbeiter", "Neue Tickets, angelegt von Konten mit Bearbeiterrolle", round(new["bearbeiter"].mean() * 100, 1), "%",
             "Näherung: ändert Status, Lösung, Komponente … an fremden Tickets oder ist Assignee")
    r.metric("rate_familie", "Familienwechsel je 100 neue Tickets", round(new["familie_gewechselt"].mean() * 100, 2), "",
             "ohne Server ↔ Cloud innerhalb derselben Familie")
    r.metric("rate_projekt", "Projektwechsel je 100 neue Tickets (inkl. Server ↔ Cloud)", round(new["projekt_gewechselt"].mean() * 100, 2))
    r.metric("familie_kunde", "Familienwechsel je 100 Tickets von Kunden", round(new.loc[~new["bearbeiter"], "familie_gewechselt"].mean() * 100, 2))
    r.metric("familie_bearbeiter", "Familienwechsel je 100 Tickets von Bearbeitern", round(new.loc[new["bearbeiter"], "familie_gewechselt"].mean() * 100, 2))
    init = pd.read_parquet(PARQUET / "issues_initial_state.parquet")
    new = new.join(init["components_initial"], on="key")
    r.metric("komp_bei_anlage", "Neue Tickets mit Komponente schon bei Anlage", round(new["components_initial"].map(lambda x: len(x) > 0).mean() * 100, 1), "%")
    jira = new[new["family"] == "Jira"]
    r.metric("komp_fuell_jira", "Füllgrad Komponente, Familie Jira, neue Tickets", round((jira["components"].map(len) > 0).mean() * 100, 1), "%",
             "über alle Jahre: 62,9 %")
    r.metric("komp_multi_jira", "davon mit mehreren Komponenten", round((jira["components"].map(len) > 1).mean() / max(1e-9, (jira["components"].map(len) > 0).mean()) * 100, 1), "%")
    cc = win[(win["field"] == "Component") & win["issue_key"].isin(new["key"])]
    r.metric("komp_aend_bearbeiter", "Komponenten-Änderungen durch Bearbeiter", round(cc["author"].isin(staff).mean() * 100, 1), "%")
    r.befund(f"{new['bearbeiter'].mean():.0%} der neuen Tickets legen Konten mit Bearbeiterrolle an, {1 - new['bearbeiter'].mean():.0%} Kunden. "
             f"Die Produktfamilie wechselt bei {new['familie_gewechselt'].mean() * 100:.1f} von 100 Tickets "
             f"(Kunden {new.loc[~new['bearbeiter'], 'familie_gewechselt'].mean() * 100:.1f}, Bearbeiter {new.loc[new['bearbeiter'], 'familie_gewechselt'].mean() * 100:.1f}). "
             "Das Produkt ist ein Pflichtfeld beim Anlegen; die Daten messen also die Fehlerquote der Erst-Zuordnung, nicht ihren Zeitaufwand.",
             ["P3", "P4", "P7"])
    r.befund(f"Ab 2019 ist die Komponente bei {new['components_initial'].map(lambda x: len(x) > 0).mean():.0%} der neuen Tickets schon bei Anlage gesetzt; "
             f"in der Familie Jira haben {(jira['components'].map(len) > 0).mean():.0%} eine Komponente (über alle Jahre 62,9 %). "
             f"{cc['author'].isin(staff).mean():.0%} der Komponenten-Änderungen machen Bearbeiter. Der schwache Füllgrad betrifft vor allem ältere Tickets.",
             ["P3", "P4"])

    # --- Wirtschaftlichkeit mit Annahmen ---
    a = {k: v["value"] for k, v in ASSUMPTIONS.items()}
    e = economics(rates, a, vol)
    r.metric("ersparnis_ticket", "Ersparnis je Ticket (Standardannahmen)", round(e["ersparnis_je_ticket"], 2), "€")
    r.metric("stunden", "Eingesparte Stunden pro Monat", round(e["stunden"]), "h")
    r.metric("ersparnis_monat", "Ersparnis pro Monat bei 1.106 Tickets", round(e["ersparnis"]), "€")
    r.metric("kosten_monat", "KI-Kosten pro Monat", round(e["kosten"]), "€")
    r.metric("netto_monat", "Netto pro Monat", round(e["netto"]), "€")
    r.metric("break_even", "Break-even-Volumen", round(e["break_even"]), "Tickets/Monat")
    r.table("annahmen", "Annahmen (Standardwert und Spannweite, zu belegen)",
            pd.DataFrame([{"parameter": v["label"], "wert": v["value"], "von": v["low"], "bis": v["high"], "einheit": v["unit"]}
                          for v in ASSUMPTIONS.values()]))

    # Sensitivität: Netto bei 1.106 Tickets, je ein Parameter auf low/high
    sens = []
    for k, v in ASSUMPTIONS.items():
        lo_ = economics(rates, {**a, k: v["low"]}, vol)["netto"]
        hi_ = economics(rates, {**a, k: v["high"]}, vol)["netto"]
        sens.append({"parameter": v["label"], "netto_bei_untergrenze": lo_, "netto_bei_obergrenze": hi_, "spanne": abs(hi_ - lo_)})
    s = pd.DataFrame(sens).sort_values("spanne", ascending=False).round(0)
    r.table("sens", "Sensitivität: Netto pro Monat, je ein Parameter an seiner Grenze", s)
    r.chart("sens", f"Netto pro Monat (Standard: {e['netto']:,.0f} €) je Parameter an Unter- und Obergrenze".replace(",", "."),
            "barh", s["parameter"].tolist(),
            [{"name": "Untergrenze", "y": s["netto_bei_untergrenze"].tolist()}, {"name": "Obergrenze", "y": s["netto_bei_obergrenze"].tolist()}],
            xlabel="Netto € pro Monat", height=460)

    # Break-even-Kurve
    vols = list(range(0, 5001, 250))
    r.chart("breakeven", "Ersparnis und Kosten nach Ticketvolumen (Standardannahmen)", "line", vols,
            [{"name": "Ersparnis €/Monat", "y": [round(economics(rates, a, v)["ersparnis"]) for v in vols]},
             {"name": "KI-Kosten €/Monat", "y": [round(economics(rates, a, v)["kosten"]) for v in vols]}],
            xlabel="neue Tickets pro Monat", ylabel="€ pro Monat",
            caption="Schnittpunkt = Break-even. Pessimistisch (alle Annahmen ungünstig) und optimistisch siehe Kennzahlen.")
    worst = {k: (v["low"] if k.startswith(("min_", "auto_", "stunden", "laufzeit")) else v["high"]) for k, v in ASSUMPTIONS.items()}
    best = {k: (v["high"] if k.startswith(("min_", "auto_", "stunden", "laufzeit")) else v["low"]) for k, v in ASSUMPTIONS.items()}
    ew, eb = economics(rates, worst, vol), economics(rates, best, vol)
    r.metric("break_even_pess", "Break-even pessimistisch", round(ew["break_even"]) if np.isfinite(ew["break_even"]) else "nie", "Tickets/Monat")
    r.metric("break_even_opt", "Break-even optimistisch", round(eb["break_even"]), "Tickets/Monat")
    r.metric("netto_pess", "Netto pessimistisch bei 1.106 Tickets", round(ew["netto"]), "€/Monat")
    r.metric("netto_opt", "Netto optimistisch bei 1.106 Tickets", round(eb["netto"]), "€/Monat")

    # Daten für die Sync-Seite (Rechnung im Browser)
    r.extra = {"rates": rates, "volume": vol, "assumptions": ASSUMPTIONS, "delay": g.reset_index().to_dict("records")}

    r.befund(f"Pro 100 neue Tickets fallen {rates['triage'] * 100:.0f} manuelle Triage-Eingriffe, {rates['rueckfrage'] * 100:.0f} Rückfragen und "
             f"{rates['duplikat'] * 100:.1f} Duplikate an (2019–2021, Massenänderungen herausgerechnet). Diese Raten sind die Datenbasis des Business Case.",
             ["P4", "P6"])
    if diff > 7:
        r.befund(f"Bugs, die in den ersten 7 Tagen umsortiert wurden und an Tag 7 noch offen waren, brauchen im Median {diff:.0f} Tage länger. "
                 "Der Zusammenhang hält auch bei gleicher Startbedingung; ein Kausalbeweis ist es nicht.", ["P4", "P3"])
    else:
        r.befund(f"Der 7-Tage-Test widerlegt den Verzögerungs-Hebel: Früh umsortierte Bugs (an Tag 7 noch offen) brauchen im Median "
                 f"{g.loc['in 7 Tagen korrigiert/verschoben', 'median_tage']:.0f} Tage, die übrigen {base:.0f} Tage. Der Unterschied über alle Tickets "
                 "(118 gegen 62 Tage) entsteht, weil lange offene Tickets öfter umsortiert werden. Verzögerung durch Fehlrouting ist "
                 "kein belastbarer Geldhebel und bleibt aus der Rechnung.", ["P4", "P3", "P6"])
    r.befund(f"Rückfragen: über alle gelösten Bugs {rq.get(True, np.nan):.0f} gegen {rq.get(False, np.nan):.0f} Tage; bei gleicher Startbedingung "
             f"(an Tag 7 offen, Rückfrage in den ersten 7 Tagen) {rq7.get(True, np.nan):.0f} gegen {rq7.get(False, np.nan):.0f} Tage. "
             + ("Früh nachgefragte Tickets werden sogar schneller gelöst: Eine Rückfrage zeigt aktive Bearbeitung, keinen Stau. "
                "Rückfragen zählen deshalb nur als Arbeitszeit, nicht als Verzögerung." if rueck_diff < -7 else
                "Auch hier bleibt kein belastbarer Zeitvorteil; Rückfragen zählen nur als Arbeitszeit." if rueck_diff <= 7 else
                "Der Unterschied bleibt bestehen; Rückfragen kosten Arbeitszeit und verlängern die Bearbeitung."), ["P4", "P6"])
    r.befund(f"Mit den Standardannahmen spart KI {e['ersparnis_je_ticket']:.2f} € je Ticket, also {e['ersparnis']:,.0f} € pro Monat bei {vol:,.0f} Tickets; "
             f"netto bleiben {e['netto']:,.0f} €. Break-even ab {e['break_even']:,.0f} Tickets pro Monat "
             f"(optimistisch {eb['break_even']:,.0f}, pessimistisch "
             + (f"{ew['break_even']:,.0f}" if np.isfinite(ew["break_even"]) else "nie") + ").", ["P6"], "Annahme")
    top = s.iloc[0]["parameter"]
    r.befund(f"Den größten Einfluss hat „{top}“. Diesen Wert muss das Team zuerst belegen.", ["P6"], "Bewertung")
    r.befund("Seit 2019 gibt es praktisch keine Support Requests mehr; die Typ-Klassifikation ist in aktuellen Daten Bug gegen Suggestion. "
             "Der Business Case stützt sich daher auf Routing, Rückfragen und Duplikate, nicht auf die Typ-Klassifikation.", ["P1", "P6"], "Bewertung")
    return r.save()
