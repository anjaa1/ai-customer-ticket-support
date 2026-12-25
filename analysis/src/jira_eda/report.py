"""Erzeugt den interaktiven HTML-Bericht reports/eda_bericht.html aus reports/results/*.json.

Aufruf:  uv run python -m jira_eda.report
Der Bericht ist eine einzelne HTML-Datei; Plotly.js wird vom CDN (cdnjs) geladen.
"""
from __future__ import annotations

import html
import json
from datetime import date

from .config import REPORTS
from .results import PROBLEMKLASSEN, de_numbers, load_all

PLOTLY = "https://cdnjs.cloudflare.com/ajax/libs/plotly.js/2.34.0/plotly.min.js"

PREP = [
    ("Duplikate entfernen", "10 doppelt geladene Issues (gleicher key) löschen.", "02"),
    ("Zwillinge gruppieren", "Server/Cloud-Zwillinge (JRA, CONF, JSW, JSD mit gleicher Nummer) erhalten eine gemeinsame group_id und landen im selben Split.", "02"),
    ("Anfangszustand verwenden", "Merkmale und Texte zum Erstellungszeitpunkt aus der Änderungshistorie rekonstruieren; Ergebnis liegt in issues_initial_state.parquet.", "06"),
    ("Alte Schemata abbilden", "Issue-Typen (Improvement, New Feature, Story, Task → Suggestion) und Prioritäten (Blocker→Highest, Critical→High, Major→Medium, Minor/Trivial→Low) vereinheitlichen.", "06"),
    ("Massenänderungen trennen", "Änderungen mit ≥ 100 Einträgen je Feld, Konto und Tag nicht als manuellen Aufwand zählen.", "06"),
    ("Texte bereinigen", "Cloud/Server-Hinweis-Panel, Jira-Markup, Code-Blöcke, URLs und Stacktraces entfernen oder als eigene Merkmale codieren.", "04"),
    ("Leakage-Merkmale ausschließen", "Lösung, Status, Kommentare, Votes, Assignee, Fix-Version, Labels und nachträglich gesetzte Versionen sind keine Eingaben beim Ticketeingang.", "09"),
    ("Zeitbasiert aufteilen", "Training auf älteren, Test auf jüngeren Tickets, weil sich Typ- und Prioritätsverteilungen über die Jahre verschieben.", "05"),
    ("Duplikate verknüpfen", "„Duplicate“-Issues und ihre Originale in denselben Split legen; die 73 % verlinkten Paare sind Trainingsdaten für eine Duplikaterkennung.", "08"),
]
OPEN = [
    ("Zuordnung zu Support-Kategorien prüfen", "Die Abbildung der Issue-Typen und Lösungen auf Support-Begriffe ist eine Annahme dieser EDA (Notebook 10)."),
    ("Prioritäts-Zielvariable wählen", "Priorität (Bugs, 4 Stufen, 57 % „Low“) oder Symptom Severity (42 % der Bugs gefüllt) – oder beide getrennt untersuchen."),
    ("Externe Kostenannahmen beschaffen", "Minuten je Triage-Schritt und Stundensatz aus Literatur oder Praxisquellen, weil der Datensatz keine Arbeitszeiten enthält (timespent bei 1,8 %)."),
    ("Schwellwerte bestätigen", "Die Bewertung nutzt die Vorschlagswerte aus EDA_Plan.md, Abschnitt 7."),
]


def build() -> str:
    res = load_all()
    order = sorted(res)
    a00, a05, a06 = res["00_access"], res["05_time"], res["06_changelog"]
    m = lambda nb, k: next((x["value"] for x in res[nb]["metrics"] if x["key"] == k), None)
    n_issues = m("00_access", "issues") - (m("02_quality", "dup_key") or 0)
    tiles = [
        ("Issues", n_issues, "", "Instanz Jira (Atlassian), ohne 10 Dubletten"),
        ("Änderungseinträge", m("00_access", "changelog_items"), "", "vollständige Historie, keine Kürzung"),
        ("Kommentare", m("00_access", "comments"), "", f"bei {m('07_comments', 'with_comment')} % der Issues"),
        ("Neue Issues pro Monat", m("05_time", "vol_month_1921"), "", "Durchschnitt 2019–2021"),
        ("Server/Cloud-Zwillinge", m("02_quality", "twin_share"), "%", "gleicher Text in zwei Projekten"),
        ("Massenänderungen", m("06_changelog", "bulk_share"), "%", "der Historie, kein manueller Aufwand"),
    ]
    tiles = [(a, b, c, de_numbers(d)) for a, b, c, d in tiles]
    payload = {"results": {k: res[k] for k in order}, "klassen": PROBLEMKLASSEN, "tiles": tiles,
               "prep": PREP, "open": OPEN, "generated": date.today().isoformat()}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    page = TEMPLATE.replace("__DATA__", data).replace("__PLOTLY__", PLOTLY)
    # Eigenständige Datei für das Repository (vollständiges HTML-Dokument)
    out = REPORTS / "eda_bericht.html"
    out.write_text('<!doctype html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n'
                   '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                   + page.replace("</style>\n", "</style>\n</head>\n<body>\n", 1) + "\n</body>\n</html>\n", encoding="utf-8")
    # Seiteninhalt ohne Dokumentgerüst (für die Veröffentlichung als Artifact)
    (REPORTS / "cache").mkdir(exist_ok=True)
    (REPORTS / "cache" / "eda_bericht_artifact.html").write_text(page, encoding="utf-8")
    print(f"Bericht geschrieben: {out} ({out.stat().st_size / 1e6:.2f} MB)")
    return str(out)


TEMPLATE = r"""<title>Jira-Datensatz-Prüfung</title>
<meta name="description" content="Explorative Datenanalyse: Eignung der Instanz Jira (Atlassian) aus dem Public Jira Dataset für die Support-Ticket-Optimierung">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@500;600&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap">
<style>
/* Layout: Prüfprotokoll – feste Notebook-Navigation links (00–11 = echte Reihenfolge), Inhalt rechts; Übersicht vor Detail. */
:root {
  --bg: #f6f7f9; --surface: #ffffff; --sunken: #eef0f4;
  --ink: #12161d; --ink-2: #4a5160; --ink-3: #7c8494;
  --line: #dde1e8; --line-strong: #c4cad5;
  --accent: #1d5fb8; --accent-soft: #e3ecf8;
  --good: #0f7d32; --good-bg: #e2f3e7; --warn: #8a5a00; --warn-bg: #fdf0d2; --crit: #b42828; --crit-bg: #fbe3e3;
  --s1: #2a78d6; --s2: #eb6834; --s3: #1baf7a; --s4: #eda100; --s5: #e87ba4; --s6: #008300; --s7: #4a3aa7; --s8: #e34948;
  --q1: #cde2fb; --q2: #86b6ef; --q3: #3987e5; --q4: #1c5cab; --q5: #0d366b;
  --grid: #e7e9ee; --axis: #c4cad5;
  --f-display: "IBM Plex Sans Condensed", "Arial Narrow", system-ui, sans-serif;
  --f-body: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  --f-mono: "IBM Plex Mono", ui-monospace, "Cascadia Mono", Consolas, monospace;
  --r: 6px;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #0f1216; --surface: #171b21; --sunken: #1e232b;
  --ink: #eef1f5; --ink-2: #b4bbc7; --ink-3: #8a92a0;
  --line: #2a3039; --line-strong: #3a414c;
  --accent: #6aa5ef; --accent-soft: #1b2b42;
  --good: #4cc56f; --good-bg: #163222; --warn: #f2b84b; --warn-bg: #3a2c0f; --crit: #f07a7a; --crit-bg: #3d1a1a;
  --s1: #3987e5; --s2: #d95926; --s3: #199e70; --s4: #c98500; --s5: #d55181; --s6: #008300; --s7: #9085e9; --s8: #e66767;
  --q1: #184f95; --q2: #256abf; --q3: #3987e5; --q4: #86b6ef; --q5: #cde2fb;
  --grid: #252a32; --axis: #3a414c; color-scheme: dark; } }
:root[data-theme="dark"] {
  --bg: #0f1216; --surface: #171b21; --sunken: #1e232b;
  --ink: #eef1f5; --ink-2: #b4bbc7; --ink-3: #8a92a0;
  --line: #2a3039; --line-strong: #3a414c;
  --accent: #6aa5ef; --accent-soft: #1b2b42;
  --good: #4cc56f; --good-bg: #163222; --warn: #f2b84b; --warn-bg: #3a2c0f; --crit: #f07a7a; --crit-bg: #3d1a1a;
  --s1: #3987e5; --s2: #d95926; --s3: #199e70; --s4: #c98500; --s5: #d55181; --s6: #008300; --s7: #9085e9; --s8: #e66767;
  --q1: #184f95; --q2: #256abf; --q3: #3987e5; --q4: #86b6ef; --q5: #cde2fb;
  --grid: #252a32; --axis: #3a414c; color-scheme: dark; }

* { box-sizing: border-box; }
body { background: var(--bg); color: var(--ink); font-family: var(--f-body); font-size: 15px; line-height: 1.55; }
a { color: var(--accent); }
code { font-family: var(--f-mono); font-size: .86em; background: var(--sunken); padding: .1em .35em; border-radius: 4px; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

.shell { display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 40px; max-width: 1320px; margin: 0 auto; padding-inline: 24px; padding-block: 28px 80px; }
nav.toc { position: sticky; top: calc(env(safe-area-inset-top, 0px) + 20px); align-self: start; max-height: calc(100vh - 40px); overflow-y: auto; font-size: 13.5px; }
.toc h2 { font: 600 11px/1 var(--f-display); letter-spacing: .1em; text-transform: uppercase; color: var(--ink-3); margin: 0 0 10px; }
.toc ol { list-style: none; margin: 0 0 22px; padding: 0; display: grid; gap: 1px; }
.toc a { display: grid; grid-template-columns: 26px 1fr; gap: 6px; padding: 5px 8px; border-radius: var(--r); color: var(--ink-2); text-decoration: none; }
.toc a .no { font-family: var(--f-mono); color: var(--ink-3); font-size: 12px; padding-top: 1px; }
.toc a:hover { background: var(--sunken); color: var(--ink); }
.toc a.active { background: var(--accent-soft); color: var(--ink); }
.toc a.dim { opacity: .38; }
main { min-width: 0; display: grid; grid-template-columns: minmax(0, 1fr); gap: 56px; }
#notebooks { grid-template-columns: minmax(0, 1fr); }
main > *, #notebooks > *, section.nb > * { min-width: 0; }

header.hero { display: grid; gap: 14px; padding-bottom: 8px; border-bottom: 1px solid var(--line); }
.eyebrow { overflow-wrap: anywhere; font: 600 12px/1.2 var(--f-display); letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
h1 { font: 600 clamp(30px, 4.2vw, 44px)/1.08 var(--f-display); margin: 0; text-wrap: balance; letter-spacing: -.01em; }
.lede { font-size: 17px; color: var(--ink-2); max-width: 68ch; margin: 0; }
.meta { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 13px; color: var(--ink-3); }
.meta span b { color: var(--ink-2); font-weight: 500; }

h2.sec { font: 600 26px/1.15 var(--f-display); margin: 0; text-wrap: balance; }
h3 { font: 600 17px/1.3 var(--f-display); margin: 0; letter-spacing: .01em; }
.sec-head { display: grid; gap: 8px; }
.sec-head .kicker { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 13px; color: var(--ink-3); }
.sec-head .no { font-family: var(--f-mono); font-size: 13px; color: var(--accent); }
.frage { font-size: 16px; color: var(--ink-2); margin: 0; max-width: 72ch; font-style: italic; }
section.nb { display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; scroll-margin-top: 24px; transition: opacity .2s; }
section.nb.dim { opacity: .35; }

.tiles { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 1100px) { .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.tile { background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 14px 16px; display: grid; gap: 4px; align-content: start; }
.tile .v { font: 500 28px/1.1 var(--f-display); }
.tile .v small { font-size: 16px; color: var(--ink-2); margin-left: 2px; }
.tile .l { font-size: 13px; font-weight: 500; }
.tile .n { font-size: 12px; color: var(--ink-3); }

.verdict { background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 20px 22px; display: grid; gap: 12px; }
.verdict p { margin: 0; max-width: 75ch; }

.chips { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.chip { font: 500 12px/1 var(--f-body); border: 1px solid var(--line-strong); background: var(--surface); color: var(--ink-2); padding: 6px 10px; border-radius: 999px; cursor: pointer; }
.chip b { font-family: var(--f-mono); font-weight: 500; margin-right: 4px; color: var(--ink); }
.chip[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: var(--surface); }
.chip[aria-pressed="true"] b { color: var(--surface); }
.chip.static { cursor: default; padding: 3px 7px; font-size: 11.5px; }
.filterbar { position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; background: var(--bg); padding-block: 10px; border-bottom: 1px solid var(--line); display: grid; gap: 6px; }
.filterbar .hint { font-size: 12.5px; color: var(--ink-3); }

.badge { display: inline-flex; align-items: center; gap: 6px; font: 600 12.5px/1 var(--f-body); padding: 5px 9px; border-radius: 4px; white-space: nowrap; }
.badge.good { color: var(--good); background: var(--good-bg); }
.badge.warn { color: var(--warn); background: var(--warn-bg); }
.badge.crit { color: var(--crit); background: var(--crit-bg); }
.badge svg { width: 13px; height: 13px; }

.tablewrap { overflow-x: auto; border: 1px solid var(--line); border-radius: var(--r); background: var(--surface); }
table { border-collapse: collapse; width: 100%; font-size: 13.5px; }
th, td { text-align: left; padding: 8px 12px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font: 600 11.5px/1.2 var(--f-display); letter-spacing: .06em; text-transform: uppercase; color: var(--ink-3); background: var(--sunken); position: sticky; top: 0; }
td.num { text-align: right; font-variant-numeric: tabular-nums; font-family: var(--f-mono); font-size: 12.5px; white-space: nowrap; }
tr:last-child td { border-bottom: 0; }
.matrix td:first-child { font-family: var(--f-mono); color: var(--accent); }

.metrics { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 0 28px; }
.metric { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--line); font-size: 13.5px; }
.metric .lbl { color: var(--ink-2); min-width: 0; }
.metric .lbl small { display: block; color: var(--ink-3); font-size: 12px; }
.metric .val { font-family: var(--f-mono); font-variant-numeric: tabular-nums; text-align: right; white-space: nowrap; }

.charts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 460px), 1fr)); gap: 18px; }
figure.chart { margin: 0; background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 14px 14px 10px; display: grid; gap: 6px; min-width: 0; }
figure.chart.wide { grid-column: 1 / -1; }
figure.chart figcaption { font-size: 12.5px; color: var(--ink-3); }
.plot { width: 100%; min-height: 300px; }
details { font-size: 13px; }
details > summary { cursor: pointer; color: var(--accent); font-weight: 500; padding: 4px 0; }
details[open] > summary { margin-bottom: 8px; }

.befunde { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
.befund { display: grid; grid-template-columns: 92px minmax(0, 1fr); gap: 14px; background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 12px 14px; }
.befund .art { font: 600 11px/1.3 var(--f-display); letter-spacing: .08em; text-transform: uppercase; color: var(--ink-3); padding-top: 3px; }
.befund.Bewertung .art { color: var(--accent); }
.befund.Annahme .art { color: var(--warn); }
.befund p { margin: 0 0 6px; }
.befund[hidden] { display: none; }
.prep { counter-reset: s; list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }
.prep li { display: grid; grid-template-columns: 30px minmax(0, 1fr); gap: 10px; }
.prep li::before { counter-increment: s; content: counter(s); font-family: var(--f-mono); color: var(--accent); font-size: 13px; padding-top: 2px; }
.prep b { font-weight: 600; }
.prep .src { font-size: 12px; color: var(--ink-3); }
.two { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); gap: 28px; }
.crisp { display: flex; flex-wrap: wrap; gap: 6px; font-size: 12.5px; }
.crisp span { padding: 4px 9px; border-radius: 4px; background: var(--sunken); color: var(--ink-3); }
.crisp span.on { background: var(--accent); color: var(--surface); }
.empty { color: var(--ink-3); font-size: 13px; }
footer { font-size: 12.5px; color: var(--ink-3); border-top: 1px solid var(--line); padding-top: 16px; }

@media (max-width: 900px) {
  .shell { grid-template-columns: minmax(0, 1fr); padding-inline: 16px; gap: 24px; }
  nav.toc { position: static; max-height: none; }
  .toc ol { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
  .befund { grid-template-columns: minmax(0, 1fr); gap: 4px; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; scroll-behavior: auto !important; } }
</style>

<div class="shell">
  <nav class="toc" aria-label="Inhalt">
    <h2>Bericht</h2>
    <ol id="toc-top"></ol>
    <h2>Notebooks</h2>
    <ol id="toc-nb"></ol>
  </nav>
  <main id="main">
    <header class="hero" id="top">
      <div class="eyebrow">EDA · CRISP-DM Data Understanding · Support Ticket Optimierung</div>
      <h1>Taugt der Jira-Datensatz für unsere Forschungsfragen?</h1>
      <p class="lede">Prüfung der Instanz <b>Jira</b> (jira.atlassian.com) aus dem Public Jira Dataset von Montgomery, Lüders und Maalej (MSR 2022): 12 Notebooks, alle Issues, die vollständige Änderungshistorie, Kommentare und Links.</p>
      <div class="meta" id="meta"></div>
    </header>

    <section class="nb" id="uebersicht">
      <div class="sec-head"><h2 class="sec">Übersicht</h2></div>
      <div class="tiles" id="tiles"></div>
      <div class="verdict" id="verdict"></div>
    </section>

    <section class="nb" id="matrix">
      <div class="sec-head"><span class="no">Notebook 11</span><h2 class="sec">Eignungsmatrix</h2>
        <p class="frage">Bewertung je Problemklasse mit den Schwellwerten aus dem EDA-Plan (Abschnitt 7), vor der Auswertung festgelegt.</p></div>
      <div id="matrix-body"></div>
    </section>

    <section class="nb" id="naechste-schritte">
      <div class="sec-head"><h2 class="sec">Übergabe an Data Preparation</h2>
        <p class="frage">Was vor jeder Modellierung passieren muss, und was das Team noch entscheidet.</p></div>
      <div class="two">
        <div><h3>Pflichtschritte</h3><ol class="prep" id="prep"></ol></div>
        <div><h3>Offene Punkte für das Team</h3><ol class="prep" id="open"></ol></div>
      </div>
    </section>

    <div class="filterbar" id="filterbar">
      <div class="chips" id="chips"></div>
      <div class="hint" id="hint">Problemklasse wählen, um nur die passenden Befunde und Notebooks hervorzuheben.</div>
    </div>
    <div id="notebooks" style="display:grid;gap:64px"></div>

    <footer id="footer"></footer>
  </main>
</div>

<script src="__PLOTLY__"></script>
<script id="data" type="application/json">__DATA__</script>
<script>
(() => {
  const D = JSON.parse(document.getElementById("data").textContent);
  const R = D.results, K = D.klassen;
  const NB = Object.keys(R).filter(k => k !== "11_evaluation");
  const nf = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 2 });
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = v => (typeof v === "number" ? nf.format(v) : esc(v ?? "—"));
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const ICON = {
    good: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3 3 7-7" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
    warn: '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 2a6 6 0 0 1 0 12z" fill="currentColor"/></svg>',
    crit: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" stroke-width="2"/></svg>',
  };
  const badge = r => {
    const k = r === "geeignet" ? "good" : r === "ungeeignet" ? "crit" : "warn";
    return `<span class="badge ${k}">${ICON[k]}${esc(r)}</span>`;
  };
  const kchip = k => `<span class="chip static" title="${esc(K[k])}"><b>${k}</b>${esc(K[k])}</span>`;

  // Kopf
  document.getElementById("meta").innerHTML = [
    ["Datenstand", "Download Januar 2022, letztes Issue " + (R["02_quality"].metrics.find(m => m.key === "created_max") || {}).value],
    ["Lizenz", "CC BY 4.0"], ["Erzeugt", D.generated], ["Team", "KI-Consulting-Projekt, 4 Personen"]
  ].map(([a, b]) => `<span>${a}: <b>${esc(b)}</b></span>`).join("");

  // Kacheln
  document.getElementById("tiles").innerHTML = D.tiles.map(([l, v, u, n]) =>
    `<div class="tile"><div class="v">${fmt(v)}${u ? `<small>${u}</small>` : ""}</div><div class="l">${esc(l)}</div><div class="n">${esc(n)}</div></div>`).join("");

  // Eignungsmatrix
  const E = R["11_evaluation"];
  const mt = E.tables.find(t => t.id.endsWith("matrix")), ct = E.tables.find(t => t.id.endsWith("criteria"));
  const counts = { geeignet: 0, "bedingt geeignet": 0, ungeeignet: 0 };
  mt.rows.forEach(r => counts[r[2]] = (counts[r[2]] || 0) + 1);
  const good = mt.rows.filter(r => r[2] === "geeignet").map(r => r[1]);
  const cond = mt.rows.filter(r => r[2] === "bedingt geeignet").map(r => `${r[1]} (${r[4]})`);
  document.getElementById("verdict").innerHTML = `
    <h3>Ergebnis</h3>
    <p>Der Datensatz ist für die Forschungsfragen <b>geeignet, mit Einschränkungen</b>. ${counts.geeignet} Zielgrößen erfüllen alle Kriterien: ${esc(good.join(", "))}. ${counts["bedingt geeignet"]} sind bedingt geeignet: ${esc(cond.join("; "))}.${counts.ungeeignet ? ` ${counts.ungeeignet} sind ungeeignet.` : " Keine Zielgröße ist ungeeignet."}</p>
    <p>Die wichtigsten Einschränkungen: Felder zeigen den Endzustand (Leakage), 39 % der Issues sind Server/Cloud-Zwillinge, zwei Drittel der Historie sind Massenänderungen, und Kosten, Arbeitszeiten und SLAs fehlen. Alle vier lassen sich in der Data Preparation behandeln oder als Annahme offenlegen.</p>
    <div class="chips">${badge("geeignet")} ${badge("bedingt geeignet")} ${badge("ungeeignet")}</div>`;
  const crit = ct.rows;
  document.getElementById("matrix-body").innerHTML = `
    <div class="tablewrap"><table class="matrix"><thead><tr><th>Klasse</th><th>Zielgröße</th><th>Bewertung</th><th>erfüllt</th><th>nicht erfüllt / Begründung</th></tr></thead><tbody>
    ${mt.rows.map(r => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${badge(r[2])}</td><td class="num">${esc(r[3])}</td><td>${esc(r[4])}</td></tr>`).join("")}
    </tbody></table></div>
    <details><summary>Kriterien im Detail (${crit.length})</summary>
    <div class="tablewrap"><table><thead><tr><th>Klasse</th><th>Zielgröße</th><th>Kriterium</th><th>Schwellwert</th><th>Wert</th><th>erfüllt</th></tr></thead><tbody>
    ${crit.map(r => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td>${esc(r[3])}</td><td>${esc(r[4])}</td><td>${r[5] === "✓" ? badge("geeignet").replace("geeignet", "ja") : `<span class="badge crit">${ICON.crit}nein</span>`}</td></tr>`).join("")}
    </tbody></table></div></details>`;

  // Data Preparation
  document.getElementById("prep").innerHTML = D.prep.map(([t, d, nb]) => `<li><div><b>${esc(t)}.</b> ${esc(d)} <span class="src">Notebook ${nb}</span></div></li>`).join("");
  document.getElementById("open").innerHTML = D.open.map(([t, d]) => `<li><div><b>${esc(t)}.</b> ${esc(d)}</div></li>`).join("");

  // Navigation
  document.getElementById("toc-top").innerHTML = [["uebersicht", "Übersicht"], ["matrix", "Eignungsmatrix"], ["naechste-schritte", "Data Preparation"]]
    .map(([id, t], i) => `<li><a href="#${id}" data-target="${id}"><span class="no">·</span><span>${t}</span></a></li>`).join("");
  document.getElementById("toc-nb").innerHTML = NB.map(k => `<li><a href="#nb${k.slice(0, 2)}" data-target="nb${k.slice(0, 2)}" data-nb="${k}"><span class="no">${k.slice(0, 2)}</span><span>${esc(R[k].title)}</span></a></li>`).join("");

  // Notebooks
  const PHASES = ["Collect Initial Data", "Describe Data", "Explore Data", "Verify Data Quality"];
  const chartsToDraw = [];
  const tableHTML = (t, numericCols) => `
    <div class="tablewrap"><table><thead><tr>${t.columns.map(c => `<th>${esc(c.replace(/_/g, " "))}</th>`).join("")}</tr></thead><tbody>
    ${t.rows.map(r => `<tr>${r.map(v => `<td class="${typeof v === "number" ? "num" : ""}">${fmt(v)}</td>`).join("")}</tr>`).join("")}
    </tbody></table></div>${t.n_total > t.rows.length ? `<div class="empty">${t.rows.length} von ${nf.format(t.n_total)} Zeilen gezeigt.</div>` : ""}`;
  const dataTable = c => {
    if (c.kind === "heatmap") {
      const s = c.series[0];
      return tableHTML({ columns: ["", ...c.x], rows: s.y.map((y, i) => [y, ...s.z[i]]), n_total: s.y.length });
    }
    return tableHTML({ columns: [c.xlabel || "Kategorie", ...c.series.map(s => s.name)], rows: c.x.map((x, i) => [x, ...c.series.map(s => s.y[i])]), n_total: c.x.length });
  };
  document.getElementById("notebooks").innerHTML = NB.map(k => {
    const r = R[k], no = k.slice(0, 2);
    const metrics = r.metrics.filter(m => !String(m.key).startsWith("rows_"));
    return `<section class="nb" id="nb${no}" data-klassen="${r.bezug.join(" ")}">
      <div class="sec-head">
        <div class="kicker"><span class="no">Notebook ${no}</span><span>·</span><span>CRISP-DM: ${esc(r.crisp)}</span><span>·</span>${r.bezug.map(kchip).join(" ")}</div>
        <h2 class="sec">${esc(r.title)}</h2>
        <p class="frage">${esc(r.frage)}</p>
      </div>
      <div><h3 style="margin-bottom:10px">Befunde</h3><ul class="befunde">${r.befunde.map(b => `
        <li class="befund ${esc(b.art)}" data-klassen="${b.klassen.join(" ")}"><div class="art">${esc(b.art)}</div>
        <div><p>${esc(b.text)}</p><div class="chips">${b.klassen.map(kchip).join(" ")}</div></div></li>`).join("")}</ul></div>
      ${r.charts.length ? `<div class="charts">${r.charts.map(c => {
        chartsToDraw.push(c);
        const wide = (c.kind === "line" || c.x.length > 14 || c.kind === "heatmap" && c.x.length > 5) ? " wide" : "";
        return `<figure class="chart${wide}"><h3>${esc(c.title)}</h3>
          <div class="plot" id="p_${c.id}" role="img" aria-label="${esc(c.title)}"></div>
          ${c.caption ? `<figcaption>${esc(c.caption)}</figcaption>` : ""}
          <details><summary>Daten als Tabelle</summary>${dataTable(c)}</details></figure>`; }).join("")}</div>` : ""}
      ${metrics.length ? `<details ${no === "00" ? "open" : ""}><summary>Kennzahlen (${metrics.length})</summary><div class="metrics">${metrics.map(m => `
        <div class="metric"><div class="lbl">${esc(m.label)}${m.note ? `<small>${esc(m.note)}</small>` : ""}</div><div class="val">${fmt(m.value)}${m.unit ? " " + esc(m.unit) : ""}</div></div>`).join("")}</div></details>` : ""}
      ${r.tables.map(t => `<details><summary>${esc(t.title)}</summary>${t.caption ? `<p class="empty">${esc(t.caption)}</p>` : ""}${tableHTML(t)}</details>`).join("")}
    </section>`;
  }).join("");

  // Diagramme (Plotly), Farben aus den Theme-Tokens
  const SER = () => ["--s1", "--s2", "--s3", "--s4", "--s5", "--s6", "--s7", "--s8"].map(css);
  const layoutBase = c => {
    const ink = css("--ink-2"), grid = css("--grid"), axis = css("--axis");
    const ax = { gridcolor: grid, linecolor: axis, zerolinecolor: axis, tickfont: { color: ink, size: 11 }, title: { font: { color: ink, size: 12 } }, automargin: true };
    return {
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { family: css("--f-body"), color: ink, size: 12 },
      margin: { l: 10, r: 10, t: 10, b: 10 }, bargap: .28, bargroupgap: .06,
      legend: { orientation: "h", y: -0.18, x: 0, traceorder: "normal", font: { size: 11.5, color: ink } },
      hoverlabel: { bgcolor: css("--surface"), bordercolor: css("--line-strong"), font: { color: css("--ink"), family: css("--f-body") } },
      xaxis: { ...ax, title: { ...ax.title, text: c.xlabel || "" } }, yaxis: { ...ax, title: { ...ax.title, text: c.ylabel || "" } },
      separators: ",.",
    };
  };
  const draw = c => {
    const el = document.getElementById("p_" + c.id); if (!el || !window.Plotly) return;
    const col = SER(), L = layoutBase(c), surf = css("--surface");
    const horiz = c.kind === "barh" || c.kind === "stackedh";
    let traces;
    if (c.kind === "heatmap") {
      const s = c.series[0];
      traces = [{ type: "heatmap", x: c.x, y: s.y, z: s.z, colorscale: [[0, css("--q1")], [.25, css("--q2")], [.5, css("--q3")], [.75, css("--q4")], [1, css("--q5")]],
        xgap: 2, ygap: 2, hovertemplate: "%{y} → %{x}: %{z:,.3~f}<extra></extra>", colorbar: { thickness: 10, tickfont: { color: css("--ink-2") }, outlinewidth: 0 } }];
      L.yaxis.autorange = "reversed"; L.yaxis.gridcolor = "rgba(0,0,0,0)"; L.xaxis.gridcolor = "rgba(0,0,0,0)";
    } else if (c.kind === "line") {
      traces = c.series.map((s, i) => ({ type: "scatter", mode: "lines", name: s.name, x: c.x, y: s.y, line: { width: 2, color: col[i % 8] },
        hovertemplate: "%{x}: %{y:,}<extra>" + s.name + "</extra>" }));
      L.hovermode = "x unified";
    } else {
      traces = c.series.map((s, i) => ({ type: "bar", name: s.name, orientation: horiz ? "h" : "v",
        x: horiz ? s.y : c.x, y: horiz ? c.x : s.y, marker: { color: col[i % 8], line: { color: surf, width: c.kind.startsWith("stacked") ? 1 : 0 } },
        hovertemplate: (horiz ? "%{y}: %{x:,}" : "%{x}: %{y:,}") + "<extra>" + s.name + "</extra>" }));
      if (c.kind.startsWith("stacked")) L.barmode = "stack";
      if (horiz) { L.yaxis.autorange = "reversed"; L.yaxis.gridcolor = "rgba(0,0,0,0)"; } else { L.xaxis.gridcolor = "rgba(0,0,0,0)"; }
    }
    if (c.logy) Object.assign(horiz ? L.xaxis : L.yaxis, { type: "log", dtick: 1, exponentformat: "power" });
    if (c.series.length < 2 || c.kind === "heatmap") L.showlegend = false;
    const n = c.kind === "heatmap" ? c.series[0].y.length : c.x.length;
    const h = c.height || (horiz ? Math.max(260, 24 * n + 70) : c.kind === "heatmap" ? Math.max(300, 30 * n + 110) : 340);
    L.height = Math.min(h, 1100);
    el.style.minHeight = L.height + "px";
    Plotly.react(el, traces, L, { displayModeBar: false, responsive: true, locale: "de" });
  };
  const drawAll = () => chartsToDraw.forEach(draw);
  if (window.Plotly) drawAll(); else document.querySelectorAll(".plot").forEach(p => p.innerHTML = '<p class="empty">Diagramm konnte nicht geladen werden; die Daten stehen in der Tabelle darunter.</p>');
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawAll);
  new MutationObserver(drawAll).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  // Filter nach Problemklasse
  const active = new Set();
  document.getElementById("chips").innerHTML = '<span class="hint" style="margin-right:4px">Problemklasse:</span>' +
    Object.entries(K).map(([k, v]) => `<button type="button" class="chip" id="f_${k}" data-k="${k}" aria-pressed="false"><b>${k}</b>${esc(v)}</button>`).join("") +
    '<button type="button" class="chip" id="f_reset">alle</button>';
  const apply = () => {
    const on = active.size > 0;
    document.querySelectorAll("#notebooks section.nb").forEach(s => {
      const ks = s.dataset.klassen.split(" ");
      const hit = !on || ks.some(k => active.has(k));
      s.classList.toggle("dim", !hit);
      let shown = 0;
      s.querySelectorAll(".befund").forEach(b => { const ok = !on || b.dataset.klassen.split(" ").some(k => active.has(k)); b.hidden = !ok; shown += ok; });
      const a = document.querySelector(`.toc a[data-target="${s.id}"]`); if (a) a.classList.toggle("dim", !hit || shown === 0);
    });
    const n = document.querySelectorAll("#notebooks .befund:not([hidden])").length;
    document.getElementById("hint").textContent = on ? `${n} Befunde zu ${[...active].map(k => k + " " + K[k]).join(", ")}.` : "Problemklasse wählen, um nur die passenden Befunde und Notebooks hervorzuheben.";
    try { localStorage.setItem("jira-eda-filter", JSON.stringify([...active])); } catch (e) {}
  };
  document.getElementById("chips").addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.id === "f_reset") { active.clear(); document.querySelectorAll("#chips .chip[data-k]").forEach(x => x.setAttribute("aria-pressed", "false")); }
    else { const k = b.dataset.k; active.has(k) ? active.delete(k) : active.add(k); b.setAttribute("aria-pressed", active.has(k)); }
    apply();
  });
  try { JSON.parse(localStorage.getItem("jira-eda-filter") || "[]").forEach(k => { if (K[k]) { active.add(k); document.getElementById("f_" + k).setAttribute("aria-pressed", "true"); } }); } catch (e) {}
  apply();

  // Aktiver Abschnitt in der Navigation
  const links = [...document.querySelectorAll(".toc a")];
  const io = new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) links.forEach(a => a.classList.toggle("active", a.dataset.target === en.target.id)); }), { rootMargin: "-20% 0px -70% 0px" });
  document.querySelectorAll("section.nb").forEach(s => io.observe(s));

  document.getElementById("footer").innerHTML = `Quelle: Montgomery L., Lüders C., Maalej W. (2022): An Alternative Issue Tracking Dataset of Public Jira Repositories. MSR 2022, S. 73–77. Daten: Zenodo 15719919, CC BY 4.0. Personen sind im Datensatz durch UUIDs ersetzt; dieser Bericht zeigt nur Kennzahlen, keine Ticket-Texte. Erzeugt mit <code>uv run python -m jira_eda.report</code> aus <code>reports/results/</code>.`;
})();
</script>
"""


if __name__ == "__main__":
    build()
