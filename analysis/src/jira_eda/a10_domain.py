"""Notebook 10 – Domänentransfer zu Customer Support (CRISP-DM: Explore Data)."""
from __future__ import annotations

import json
import re

import pandas as pd

from .config import RESULTS
from .loaders import changes, field_names, issues, metadata
from .results import Result

# Annahme: Zuordnung der Jira-Issue-Typen zu typischen Ticketkategorien im Customer Support
SUPPORT_CATEGORY = {
    "Bug": "Störung / Fehlermeldung",
    "Suggestion": "Funktionswunsch / Feedback",
    "Support Request": "Anfrage / Service Request",
    "Public Security Vulnerability": "Sicherheitsmeldung",
}
# Annahme: Zuordnung der Lösungen zu Support-Ergebnissen
SUPPORT_OUTCOME = {
    "Answered": "Anfrage beantwortet", "Handled by Support": "Anfrage beantwortet",
    "Fixed": "Fehler behoben", "Done": "Fehler behoben", "Resolved Locally": "Fehler behoben",
    "Duplicate": "Duplikat", "Timed out": "Keine Rückmeldung", "Incomplete": "Keine Rückmeldung",
    "Won't Fix": "Abgelehnt", "Won't Do": "Abgelehnt", "Not a bug": "Abgelehnt", "Obsolete": "Abgelehnt",
    "Cannot Reproduce": "Nicht reproduzierbar", "Tracked Elsewhere": "Weitergeleitet",
}
# Felder, die ein Customer-Support-System üblicherweise hat (Suchmuster auf Feldnamen)
SUPPORT_FIELDS = {
    "Kanal (E-Mail, Telefon, Portal)": r"channel|source|origin",
    "SLA / Zielzeiten": r"\bsla\b|time to (first )?response|time to resolution",
    "Kunde / Organisation / Segment": r"customer|organi[sz]ation|account|segment",
    "Request Type (Service-Katalog)": r"request type|customer request",
    "Kundenzufriedenheit (CSAT)": r"satisfaction|csat|rating",
    "Kosten / Aufwand": r"cost|time spent|worklog|effort",
    "Schweregrad / Auswirkung": r"severity|impact|urgency",
    "Support-Referenzen (Anzahl Kundenfälle)": r"support reference",
}


def run() -> Result:
    r = Result("10_domain", "Domänentransfer zu Customer Support", "Explore Data", ["P7"],
               "Wie gut lassen sich Ergebnisse aus einem öffentlichen Bug- und Feature-Tracker auf Customer Support übertragen?")
    df = issues()
    n = len(df)

    theme = metadata("jira_issuetype_thematic_analysis").get("Jira", {})
    df["thema"] = df["issuetype"].map(lambda t: (theme.get(t) or {}).get("theme", "nicht zugeordnet"))
    th = df["thema"].value_counts(normalize=True) * 100
    r.chart("themes", "Issue-Typen nach Themen der Datensatz-Autoren", "barh", th.index.tolist(),
            [{"name": "Anteil Issues (%)", "y": th.round(1).tolist()}], xlabel="Anteil in %",
            caption="Quelle: jira_issuetype_thematic_analysis.json (Montgomery et al. 2022).")

    df["support_kategorie"] = df["issuetype"].map(SUPPORT_CATEGORY).fillna("ohne Entsprechung (interne Entwicklung)")
    sk = df["support_kategorie"].value_counts(normalize=True) * 100
    r.chart("support_cat", "Zuordnung zu Support-Kategorien (Annahme)", "barh", sk.index.tolist(),
            [{"name": "Anteil Issues (%)", "y": sk.round(1).tolist()}], xlabel="Anteil in %",
            caption="Annahme der Autoren dieser EDA; vom Team zu prüfen.")
    mapped = df["issuetype"].isin(SUPPORT_CATEGORY)
    r.metric("mapped_share", "Issues mit Entsprechung im Customer Support", round(mapped.mean() * 100, 1), "%", "Annahme-Zuordnung")
    r.metric("support_request", "Echte Support Requests", int((df["issuetype"] == "Support Request").sum()), "Issues")
    types_mapped = sum(1 for t in df["issuetype"].unique() if t in SUPPORT_CATEGORY)
    r.metric("types_mapped", "Issue-Typen mit Entsprechung", f"{types_mapped} von {df['issuetype'].nunique()}")

    out = df["resolution"].map(SUPPORT_OUTCOME).fillna(df["resolution"].map(lambda x: "offen" if pd.isna(x) else "sonstige"))
    oc = out.value_counts(normalize=True) * 100
    r.chart("outcomes", "Ergebnisse, übersetzt in Support-Begriffe (Annahme)", "barh", oc.index.tolist(),
            [{"name": "Anteil Issues (%)", "y": oc.round(1).tolist()}], xlabel="Anteil in %")

    # Reporter: Kunde oder Mitarbeiter? Näherung über Bearbeiterrollen der UUID
    ch = changes()
    staff_fields = ["status", "resolution", "Component", "priority", "assignee", "issuetype"]
    own = ch.merge(df[["key", "reporter"]], left_on="issue_key", right_on="key", how="left")
    foreign = own[own["field"].isin(staff_fields) & (own["author"] != own["reporter"])]
    staff = set(foreign["author"].dropna()) | set(df["assignee"].dropna())
    r.metric("staff_accounts", "Konten mit Bearbeiterrolle", len(staff), "", "ändern Status, Lösung, Komponente … an fremden Tickets oder sind Assignee")
    rep = df["reporter"]
    overlap = rep.dropna().isin(set(ch["author"].dropna())).mean()
    r.metric("uuid_overlap", "Reporter-UUIDs, die auch als Änderungsautor vorkommen", round(overlap * 100, 1), "%",
             "Prüft, ob die Anonymisierung personenübergreifend konsistent ist")
    by_staff = rep.isin(staff)
    r.metric("reported_by_staff", "Issues von Reportern mit Bearbeiterrolle (Näherung „intern“)", round(by_staff.mean() * 100, 1), "%",
             "Bearbeiterrolle = ändert Status, Lösung, Komponente, Priorität, Typ oder Assignee an fremden Tickets oder ist Assignee")
    st = pd.crosstab(df["issuetype"], by_staff.map({True: "Bearbeiterrolle", False: "nur Reporter"}), normalize="index") * 100
    st = st.loc[df["issuetype"].value_counts().index[:5]]
    r.chart("staff_type", "Reporter mit Bearbeiterrolle je Typ", "stackedh", st.index.tolist(),
            [{"name": c, "y": st[c].round(1).tolist()} for c in st.columns], xlabel="Anteil in %")

    # Technische Tiefe (aus Notebook 04)
    t04 = json.loads((RESULTS / "04_text.json").read_text(encoding="utf-8")) if (RESULTS / "04_text.json").exists() else None
    if t04:
        pats = t04["charts"][1]
        tech = dict(zip(pats["x"], pats["series"][0]["y"]))
        r.metric("tech_stack", "Beschreibungen mit Stacktrace", tech.get("Stacktrace"), "%")
        r.metric("tech_code", "Beschreibungen mit Code-Block", tech.get("Code-Block ({code}/{noformat})"), "%")

    # Typische Support-Felder vorhanden?
    names = field_names()
    s01 = json.loads((RESULTS / "schema_paths.json").read_text(encoding="utf-8"))
    fill = {p["path"].removeprefix("fields."): p["nonempty"] / s01["n_docs"] * 100 for p in s01["paths"]
            if re.match(r"^fields\.[^.\[]+$", p["path"])}
    rows = []
    for need, pat in SUPPORT_FIELDS.items():
        hits = [(fid, nm, fill.get(fid, 0)) for fid, nm in names.items() if re.search(pat, nm, re.I) and fid in fill]
        hits = sorted(hits, key=lambda h: -h[2])
        best = hits[0] if hits else None
        rows.append({"support_feld": need, "vorhanden": "ja" if best and best[2] >= 10 else ("kaum" if best else "nein"),
                     "bestes_feld": f"{best[1]} ({best[0]})" if best else "—", "füllgrad_%": round(best[2], 1) if best else 0})
    sf = pd.DataFrame(rows)
    r.table("support_fields", "Typische Support-Felder im Datensatz", sf,
            caption="Suche über Feldnamen der Instanz; „ja“ = Füllgrad ≥ 10 %.")

    last = df["created"].max()
    r.metric("data_age", "Letztes Issue im Datensatz", last.date().isoformat(), "", "Download Januar 2022")

    r.befund(f"{mapped.mean():.0%} der Issues haben eine plausible Entsprechung im Customer Support (Annahme-Zuordnung). "
             f"Echte Support Requests sind mit {(df['issuetype'] == 'Support Request').sum():,} Issues selten.", ["P7"])
    r.befund(f"{by_staff.mean():.0%} der Issues stammen von Reportern, die auch Bearbeiterrollen haben (Näherung für intern erstellte Tickets). "
             "Ein Customer-Support-System enthält überwiegend Kundentickets.", ["P7"])
    r.befund("Es fehlen typische Support-Felder: " + ", ".join(sf.loc[sf["vorhanden"] != "ja", "support_feld"]) +
             ". Kennzahlen zu Kanal, SLA und Kosten müssen aus externen Annahmen kommen.", ["P7", "P6"])
    r.befund("Übertragbar sind: Textklassifikation nach Typ und Produkt, Routing auf Teams/Komponenten, Duplikaterkennung, "
             "Messung von Umklassifizierungen. Nicht übertragbar sind: Bearbeitungszeiten, Prioritätslogik eines Herstellers, "
             "Kundensprache (die Texte sind technischer als typische Kundenanfragen).", ["P7"], "Bewertung")
    return r.save()
