"""Erzeugt die Entscheidungsvorlage für den Team-Sync: reports/story_werkstatt.html.

Sechs mögliche Aufgaben werden nach denselben gemessenen Kriterien verglichen (Werte aus den
Notebooks 03–12). Das Team entscheidet je Aufgabe; daraus entstehen Story, Business-Case-Hebel und
Arbeitspakete. Gespeichert wird über die db-Capability des Artifacts (sonst nur lokal).
Aufruf:  uv run python -m jira_eda.story_page
"""
from __future__ import annotations

import json
from datetime import date

from .config import REPORTS
from .results import load_all

TEAM = ["Person A", "Person B", "Person C", "Person D"]

CHOICES = [
    ("kern", "Kern", "Eigenes Modell, Hauptteil der Präsentation (ca. 10–20 min)"),
    ("ergaenzung", "Ergänzung", "Kleines Modell oder Demo, wenige Minuten oder Ausblick"),
    ("grenze", "Als Grenze zeigen", "Kein Modell: Wir zeigen mit Daten, warum KI hier nicht trägt"),
    ("nein", "Nicht verfolgen", "Nicht Teil von Arbeit und Präsentation"),
]

CRITERIA = [
    # id, Name, Erklärung für Leser ohne EDA-Kenntnis, Muss/Soll
    ("d", "Datengrundlage und Label", "Woher kommt die richtige Antwort? Gibt es genau ein eindeutiges Label je Ticket, und welche Eingabe liegt beim Eingang vor?", "Muss"),
    ("n", "Gelabelte Tickets", "Wie viele Beispiele mit bekannter richtiger Antwort gibt es? Schwelle: ≥ 10.000.", "Muss"),
    ("k", "Klassen mit ≥ 500 Tickets", "Wie viele Antwortmöglichkeiten haben genug Beispiele? Schwelle: ≥ 2.", "Muss"),
    ("s", "Label-Stabilität", "Anteil Tickets, deren Label nie von Hand korrigiert wurde. Niedrig = Label unzuverlässig. Schwelle: ≥ 80 %.", "Muss"),
    ("t", "Signal im Ticket-Text", "Gibt es Wörter, die statistisch mit der Antwort zusammenhängen (χ²-Test)? Kein Modell, nur ein Hinweis.", "Muss"),
    ("f", "Füllgrad", "Bei wie vielen Tickets ist das Label überhaupt gesetzt? Schwelle: ≥ 70 %.", "Soll"),
    ("a", "Handarbeit heute", "Manuelle Korrekturen oder Fälle je 100 neue Tickets (2019–2021, ohne automatische Massenänderungen).", "Soll"),
    ("e", "Ersparnis pro Monat (Rechenbeispiel)", "Bei 1.106 Tickets pro Monat und den Annahmen unten. Zeigt die Größenordnung, nicht den Business Case.", "Soll"),
]

SCENARIOS = [
    ("self", "Self-Service", "Wer das Ticket anlegt, wählt Produkt und Komponente selbst (so arbeitet Atlassian). "
     "KI verhindert nur die späteren Korrekturen. Alle Zahlen kommen direkt aus den Daten; der Hebel ist klein."),
    ("zentral", "Zentraler Eingang", "Tickets kommen per E-Mail oder Hotline; ein Support-Mitarbeiter ordnet jedes Ticket zu (typischer Kundensupport). "
     "KI übernimmt dann jede Erst-Zuordnung, nicht nur die Korrekturen. Der Hebel ist groß, die Minuten je Zuordnung sind aber eine Annahme."),
]
# Annahme: Minuten je Erst-Zuordnung im zentralen Eingang (nicht aus den Daten, zu belegen)
ERST_MIN = {"fam": 1.0, "comp": 2.0, "typ": 0.5}

PROPOSAL_TEXT = ("Routing auf Produktfamilie und Komponente als Kern, weil dort die meiste Handarbeit messbar ist "
                 "(44 Korrekturen je 100 Tickets). Ticket-Typ, Duplikate und Rückfragen als Ergänzung, weil sie klein, aber gut "
                 "zeigbar sind. Priorität als Grenze: Die Daten zeigen, warum KI-Priorisierung hier nicht trägt. "
                 "Das ergibt eine Story mit Ja und Nein und vier klar trennbare Teile für vier Personen.")


def build(preselect: bool = False, out_file=None) -> str:
    """preselect: Vorschläge sind beim Öffnen ausgewählt. out_file: zusätzliche eigenständige Kopie (z. B. fürs Repository)."""
    res = load_all()
    m = lambda nb, k: next((x["value"] for x in res[nb]["metrics"] if x["key"] == k), None)
    bc = res["12_business_case"]["extra"]
    a = {k: v["value"] for k, v in bc["assumptions"].items()}
    vol = bc["volume"]
    rate = {r[0]: r[2] for r in next(t for t in res["12_business_case"]["tables"] if t["id"].endswith("eingriffe"))["rows"]}

    def eur_triage(per100):
        return per100 / 100 * a["auto_triage"] / 100 * a["min_triage"] / 60 * a["stundensatz"] * vol

    eur_rueck = bc["rates"]["rueckfrage"] * a["auto_rueckfrage"] / 100 * a["min_rueckfrage"] / 60 * a["stundensatz"] * vol
    eur_dup = bc["rates"]["duplikat"] * a["auto_duplikat"] / 100 * a["min_duplikat"] / 60 * a["stundensatz"] * vol
    erst = {k: vol * a["auto_triage"] / 100 * v / 60 * a["stundensatz"] for k, v in ERST_MIN.items()}
    de = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    n_issues = m("00_access", "issues") - 10
    dup_n = round(m("08_links", "dup_res") / 100 * n_issues)

    def cell(v, st, note=""):
        return {"v": v, "st": st, "note": note}

    tasks = [
        {"id": "fam", "name": "Routing: Produktfamilie", "kurz": "das Routing auf die Produktfamilie", "frage": "Zu welchem Produkt gehört das Ticket (Jira, Confluence, Bitbucket …)?",
         "vorschlag": "kern", "eda": "geeignet",
         "cells": {"d": cell("Eigenes Feld „Projekt“, genau 1 Wert je Ticket", "ok", f"Eingabe: Titel + Beschreibung. Pflichtfeld beim Anlegen; {de(m('12_business_case', 'reporter_bearbeiter'))} % der neuen Tickets legen Bearbeiter an, der Rest Kunden."), "n": cell("261.831", "ok"), "k": cell("17", "ok"), "s": cell(f"{100 - m('06_changelog', 'moved_family_manual'):.1f} %".replace(".", ","), "ok"),
                   "t": cell(f"{de(m('04_text', 'sig_Produktfamilie'))} Begriffe", "ok", "stärkstes Textsignal"), "f": cell("100 %", "ok"),
                   "a": cell(f"{de(m('12_business_case', 'rate_familie'), 1)} Familienwechsel", "mid",
                             f"Kunden {de(m('12_business_case', 'familie_kunde'), 1)}, Bearbeiter {de(m('12_business_case', 'familie_bearbeiter'), 1)}; Server ↔ Cloud zählt nicht"),
                   "e": cell(f"{de(eur_triage(m('12_business_case', 'rate_familie')))} €", "mid", f"zentraler Eingang: + {de(erst['fam'])} € (Erst-Zuordnung)")},
         "begruendung": ["Alle Muss-Kriterien erfüllt, eindeutiges Label", "Stärkstes Textsignal (4.225 Begriffe)", "Self-Service: wenig Ersparnis, nur 3,9 Familienwechsel je 100 Tickets", "Zentraler Eingang: großer Hebel, KI übernimmt jede Erst-Zuordnung", "Maßstab: Menschen liegen beim ersten Versuch zu rund 96 % richtig", "Stufe 1 für das Komponenten-Routing: erst das Produkt, dann das Team"],
         "risiko": "39 % der Tickets existieren doppelt (Server- und Cloud-Projekt mit gleichem Text). Ohne Gruppierung sieht das Modell zu gut aus.",
         "ap": "Routing"},
        {"id": "comp", "name": "Routing: Komponente", "kurz": "das Routing auf die Komponente", "frage": "Welches Team bzw. welcher Produktbereich ist zuständig (z. B. „Search“, „Dashboard“)?",
         "vorschlag": "kern", "eda": "bedingt geeignet (Füllgrad alter Tickets)",
         "cells": {"d": cell("Eigenes Feld „Komponente“, teils mehrere Werte", "mid", f"Eingabe: Titel + Beschreibung + Produkt. Ab 2019 bei {de(m('12_business_case', 'komp_bei_anlage'))} % schon beim Anlegen gesetzt; {de(m('12_business_case', 'komp_multi_jira'))} % mit mehreren."), "n": cell("47.283", "ok", "Familie Jira"), "k": cell("36", "ok"), "s": cell(f"{m('06_changelog', 'comp_stable_manual'):.1f} %".replace(".", ","), "ok"),
                   "t": cell("nicht gemessen", "na", "Strukturmerkmale: V = 0,56"), "f": cell(f"{de(m('12_business_case', 'komp_fuell_jira'), 1)} % (2019–2021)", "ok", "über alle Jahre 62,9 %: nur ältere Tickets oft ohne Komponente"),
                   "a": cell(f"{de(rate['Component'], 1)} Korrekturen", "ok", f"größter Einzelwert; {de(m('12_business_case', 'komp_aend_bearbeiter'))} % durch Bearbeiter"),
                   "e": cell(f"{de(eur_triage(rate['Component']))} €", "ok", f"zentraler Eingang: + {de(erst['comp'])} € (Erst-Zuordnung)")},
         "begruendung": ["Größte messbare Handarbeit: 40 Korrekturen je 100 Tickets", "98 % der Korrekturen machen Bearbeiter: echte Triage-Arbeit", "Muss-Kriterien erfüllt; Füllgrad ab 2019 bei 96 %", "Mehrere Komponenten (12 %) fangen wir ab: Training auf Tickets mit genau einer Komponente", "Bei Unsicherheit entscheidet ein Mensch"],
         "risiko": "Ältere Tickets haben oft keine Komponente; Training daher auf Tickets ab ca. 2015. 12 % haben mehrere Komponenten. Namen unterscheiden sich je Produkt; wir beschränken uns auf die Familie Jira.",
         "ap": "Routing"},
        {"id": "typ", "name": "Ticket-Typ", "kurz": "die Typ-Erkennung", "frage": "Ist das ein Fehler (Bug) oder ein Wunsch (Suggestion)?",
         "vorschlag": "ergaenzung", "eda": "geeignet",
         "cells": {"d": cell("Eigenes Feld „Typ“, genau 1 Wert je Ticket", "ok", "Eingabe: Titel + Beschreibung. Alte Typen (Improvement, Story) müssen auf Suggestion abgebildet werden."), "n": cell("271.846", "ok"), "k": cell("2 aktiv", "mid", "Support Requests seit 2019: 2"), "s": cell(f"{m('06_changelog', 'type_stable_manual'):.1f} %".replace(".", ","), "ok"),
                   "t": cell(f"{de(m('04_text', 'sig_Issue-Typ'))} Begriffe", "ok"), "f": cell("100 %", "ok"),
                   "a": cell(f"{de(rate['issuetype'], 1)} Korrekturen", "bad", "kaum Handarbeit"),
                   "e": cell(f"{de(eur_triage(rate['issuetype']))} €", "bad", f"zentraler Eingang: + {de(erst['typ'])} € (Erst-Zuordnung)")},
         "begruendung": ["Technisch einfach: eindeutiges Label, starkes Signal", "Kaum Nutzen: 3,4 Korrekturen je 100 Tickets, 147 € pro Monat", "Gut als schneller Einstieg und Baseline für den Verfahrensvergleich", "Nicht als Hauptteil"],
         "risiko": "Leicht lösbar, aber wenig Nutzen: Der Typ ist fast immer richtig gesetzt. Gut als Einstieg und Baseline.",
         "ap": "Eingangs-Prüfung"},
        {"id": "prio", "name": "Priorität (Bugs)", "kurz": "die Priorisierung", "frage": "Wie dringend ist der Fehler (Highest, High, Medium, Low)?",
         "vorschlag": "grenze", "eda": "bedingt geeignet",
         "cells": {"d": cell("Eigenes Feld „Priorität“, 1 Wert, aber fachlich unscharf", "mid", "Eingabe: Titel + Beschreibung. Oft Standardwert „Low“; das Schema wurde ohne Eintrag in der Historie umgestellt."), "n": cell("130.699", "ok"), "k": cell("4", "ok", "57 % „Low“"), "s": cell(f"{m('06_changelog', 'prio_stable_manual_bug'):.1f} %".replace(".", ","), "ok"),
                   "t": cell(f"{de(m('04_text', 'sig_Bug-Priorität'))} Begriffe", "mid", "schwächstes Signal"), "f": cell("99,7 %", "ok"),
                   "a": cell(f"{de(rate['priority'] + rate['Symptom Severity'], 1)} Korrekturen", "mid", "inkl. Severity"),
                   "e": cell(f"{de(eur_triage(rate['priority'] + rate['Symptom Severity']))} €", "mid", "nur wenn das Label trägt")},
         "begruendung": ["Label vorhanden, misst aber keine Dringlichkeit: 57 % Standardwert „Low“", "Schema ohne Historie umgestellt, Anteil „Low“ steigt über die Jahre", "Ein Modell würde Gewohnheiten lernen, nicht Dringlichkeit", "Ergibt eine belegte Beratungsaussage „hier keine KI“", "Die Prüfung verlangt, auch diese Option zu bewerten"],
         "risiko": "Das Label ist schwach: 57 % „Low“, Anteil steigt bis 2021 auf rund 90 %; Atlassian hat das Schema ohne Historie umgestellt. Starke Beratungsaussage: Hier hilft KI nicht.",
         "ap": "Grenzen"},
        {"id": "dup", "name": "Duplikat-Erkennung", "kurz": "die Duplikat-Erkennung", "frage": "Gibt es dieses Problem schon als Ticket?",
         "vorschlag": "ergaenzung", "eda": "nicht in der Matrix",
         "cells": {"d": cell("Kein eigenes Feld; abgeleitet aus Lösung „Duplicate“ + Link aufs Original", "mid", "Eingabe: Text des neuen Tickets gegen alle bisherigen. Paare nur dort eindeutig, wo verlinkt (73 %)."), "n": cell(f"≈ {de(dup_n * m('08_links', 'dup_res_with_link') / 100)} Paare", "ok", f"{de(m('08_links', 'dup_res_with_link'))} % mit verlinktem Original"),
                   "k": cell("2", "ok", "Duplikat ja/nein"), "s": cell("nicht gemessen", "na"), "t": cell("nicht gemessen", "na", "Ähnlichkeitssuche nötig"),
                   "f": cell(f"{de(m('08_links', 'dup_res'), 1)} % Duplikate", "na"),
                   "a": cell(f"{de(m('12_business_case', 'rate_duplikat'), 1)} Fälle", "mid", f"erkannt nach {de(m('12_business_case', 'dup_days'))} Tagen"),
                   "e": cell(f"{de(eur_dup)} €", "mid")},
         "begruendung": ["Label indirekt vorhanden: rund 18.000 verlinkte Paare", "Greifbarer Kundennutzen: Duplikate fallen heute erst nach 15 Tagen auf", "Kleine Ersparnis: 235 € im Beispiel", "Braucht ein anderes Verfahren (Ähnlichkeitssuche oder LLM)", "Gut als Demo für den LLM-Anteil"],
         "risiko": "Braucht ein anderes Verfahren (Ähnlichkeitssuche, Embeddings oder LLM). Gut zeigbar, Ersparnis klein.",
         "ap": "Eingangs-Prüfung"},
        {"id": "rueck", "name": "Vollständigkeit / Rückfrage", "kurz": "die Vollständigkeitsprüfung", "frage": "Fehlen Angaben, nach denen jemand später fragen muss (Schritte, Version, Logs)?",
         "vorschlag": "ergaenzung", "eda": "nicht in der Matrix",
         "cells": {"d": cell("Kein Feld; Label muss aus Kommentartexten abgeleitet werden", "bad", "Eingabe: Titel + Beschreibung. Ob eine Rückfrage nötig war, erkennen wir nur per Heuristik (Frage in einem Kommentar)."), "n": cell(f"≈ {de(m('07_comments', 'questions') / 100 * n_issues)} Fälle", "mid", "Label aus Kommentaren abgeleitet"),
                   "k": cell("2", "ok", "Rückfrage ja/nein"), "s": cell("nicht gemessen", "na"), "t": cell("nicht gemessen", "na"),
                   "f": cell("–", "na"),
                   "a": cell(f"{de(m('12_business_case', 'rate_rueckfrage'), 1)} Rückfragen", "mid"), "e": cell(f"{de(eur_rueck)} €", "mid")},
         "begruendung": ["Zweitgrößter Geldhebel: 9,6 Rückfragen je 100 Tickets, 518 € im Beispiel", "Kein eindeutiges Label, nur aus Kommentaren ableitbar", "Deshalb nur als Ergänzung, z. B. LLM-Prüfung auf fehlende Angaben", "Im Self-Service-Szenario entscheidet sie mit darüber, ob das Netto positiv wird"],
         "risiko": "Das Label muss erst gebaut werden (Heuristik über Fragen in Kommentaren) und ist unsicher. Rückfragen kosten Arbeitszeit, verlängern die Lösung aber nachweislich nicht.",
         "ap": "Eingangs-Prüfung"},
    ]

    context = {
        "projekt": "Wir prüfen, ob KI Support-Tickets automatisch einordnen kann (Typ, Priorität, zuständiges Team) und ab welchem Volumen sich das lohnt.",
        "daten": (f"Datensatz: öffentlicher Ticket-Tracker von Atlassian (jira.atlassian.com) aus dem Public Jira Dataset, {de(n_issues)} Tickets von 2002 bis Januar 2022. "
                  f"Kunden und Atlassian-Mitarbeiter melden dort Fehler und Wünsche zu Jira, Confluence, Bitbucket und weiteren Produkten "
                  f"(rund {de(m('12_business_case', 'reporter_bearbeiter'))} % der neuen Tickets legen Konten mit Bearbeiterrolle an). Zu jedem Ticket gibt es Text, Labels, "
                  "die komplette Änderungshistorie und Kommentare."),
        "gepruft": ("Wir haben den Datensatz in einer explorativen Analyse (13 Notebooks) auf Eignung geprüft: Gibt es genug Beispiele, sind die Labels "
                    "zuverlässig, steckt Information im Text, und wie viel Handarbeit entsteht heute?"),
        "urteil": "Ergebnis: Der Datensatz trägt das Projekt, aber nicht jede Aufgabe gleich gut. Darum geht es heute.",
    }
    facts = [
        (de(n_issues), "Tickets insgesamt"),
        (de(vol), "neue Tickets pro Monat (2019–2021)"),
        (f"{de(m('12_business_case', 'triage_tickets'))} %", "der neuen Tickets werden nachträglich von Hand umsortiert"),
        (f"{de(m('12_business_case', 'rate_triage'))}", "manuelle Korrekturen je 100 neue Tickets"),
    ]
    glossary = [
        ("Triage", "Erstes Sichten und Einordnen eines Tickets: Typ, Priorität, zuständiges Team."),
        ("Routing", "Das Ticket an die richtige Stelle schicken; hier: Produktfamilie (grob) und Komponente (fein)."),
        ("Label", "Die richtige Antwort, die ein Mensch gesetzt hat und aus der ein Modell lernt."),
        ("Label-Stabilität", "Anteil der Tickets, deren Label nie von Hand korrigiert wurde."),
        ("Massenänderung", "Automatische Änderungen an vielen Tickets (Migration, Bot). 67 % der Historie; zählen nicht als Handarbeit."),
        ("Leakage", "Ein Modell nutzt Informationen, die es beim Eingang eines Tickets noch nicht gäbe; das täuscht gute Ergebnisse vor."),
    ]
    common = [
        ("Datenaufbereitung", "Doppelte Tickets gruppieren, Daten zum Eingangszeitpunkt verwenden, Texte bereinigen. Gilt für jede Aufgabe; Basis liegt aus der EDA vor."),
        ("Zeitlicher Test", "Training auf älteren, Test auf neueren Tickets, weil sich die Verteilungen über die Jahre verschieben."),
        ("Verfahrensvergleich", "Je Aufgabe Regel gegen klassisches ML gegen LLM, damit die Empfehlung fair begründet ist."),
        ("Business Case", "Nur Arbeitszeit zählt. Eine Verzögerung durch falsches Routing ließ sich nicht belegen (7-Tage-Test). Kosten und Minuten sind Annahmen und müssen belegt werden."),
    ]
    assumptions = (f"Rechenbeispiel: {a['min_triage']} min je Korrektur, {a['min_rueckfrage']} min je Rückfrage, {a['min_duplikat']} min je Duplikat, "
                   f"{a['stundensatz']} €/h, automatisierbar: Korrekturen {a['auto_triage']} %, Rückfragen {a['auto_rueckfrage']} %, Duplikate {a['auto_duplikat']} %. "
                   f"Laufende KI-Kosten im Beispiel: {de(a['kosten_fix'] + a['kosten_einmal'] / a['laufzeit'])} € pro Monat plus {de(a['kosten_var'], 2)} € je Ticket.")
    payload = {"team": TEAM, "choices": CHOICES, "criteria": CRITERIA, "tasks": tasks, "context": context, "facts": facts,
               "glossary": glossary, "common": common, "assumptions": assumptions, "proposal": PROPOSAL_TEXT,
               "kosten_monat": a["kosten_fix"] + a["kosten_einmal"] / a["laufzeit"] + a["kosten_var"] * vol,
               "euro": {t["id"]: float(t["cells"]["e"]["v"].replace(" €", "").replace(".", "")) for t in tasks},
               "generated": date.today().isoformat(), "scenarios": SCENARIOS, "erst": erst, "erst_text": f"Annahme für den zentralen Eingang: Erst-Zuordnung Produkt {ERST_MIN['fam']:.0f} min, Komponente {ERST_MIN['comp']:.0f} min, Typ 0,5 min je Ticket, davon {a['auto_triage']} % automatisierbar. Nicht aus den Daten; zu belegen."}
    payload["preselect"] = preselect
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    page = TEMPLATE.replace("__DATA__", data)
    doc = ('<!doctype html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
           + page.replace("</style>\n", "</style>\n</head>\n<body>\n", 1) + "\n</body>\n</html>\n")
    if out_file is not None:
        # Eigenständige Kopie, z. B. für das Repository; berührt die Dateien unter reports/ nicht
        from pathlib import Path
        Path(out_file).parent.mkdir(parents=True, exist_ok=True)
        Path(out_file).write_text(doc, encoding="utf-8")
        print(f"Entscheidungsvorlage geschrieben: {out_file} ({Path(out_file).stat().st_size / 1e3:.0f} kB)")
        return str(out_file)
    out = REPORTS / "story_werkstatt.html"
    out.write_text(doc, encoding="utf-8")
    (REPORTS / "cache").mkdir(exist_ok=True)
    (REPORTS / "cache" / "story_werkstatt_artifact.html").write_text(page, encoding="utf-8")
    print(f"Entscheidungsvorlage geschrieben: {out} ({out.stat().st_size / 1e3:.0f} kB)")
    return str(out)


TEMPLATE = r"""<title>Entscheidung Projektfokus</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@500;600&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap">
<style>
/* Layout: Entscheidungsvorlage – Kontext, Entscheidung + Vorschlag, eine Vergleichstabelle mit gleichen Kriterien, daraus abgeleitetes Ergebnis. */
:root {
  --bg: #f6f7f9; --surface: #ffffff; --sunken: #eef0f4;
  --ink: #12161d; --ink-2: #4a5160; --ink-3: #7c8494;
  --line: #dde1e8; --line-strong: #c4cad5;
  --accent: #1d5fb8; --accent-soft: #e3ecf8;
  --good: #0f7d32; --good-bg: #e2f3e7; --warn: #8a5a00; --warn-bg: #fdf0d2; --crit: #b42828; --crit-bg: #fbe3e3;
  --f-display: "IBM Plex Sans Condensed", "Arial Narrow", system-ui, sans-serif;
  --f-body: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  --f-mono: "IBM Plex Mono", ui-monospace, "Cascadia Mono", Consolas, monospace;
  --r: 6px;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #0f1216; --surface: #171b21; --sunken: #1e232b; --ink: #eef1f5; --ink-2: #b4bbc7; --ink-3: #8a92a0;
  --line: #2a3039; --line-strong: #3a414c; --accent: #6aa5ef; --accent-soft: #1b2b42;
  --good: #4cc56f; --good-bg: #163222; --warn: #f2b84b; --warn-bg: #3a2c0f; --crit: #f07a7a; --crit-bg: #3d1a1a; color-scheme: dark; } }
:root[data-theme="dark"] {
  --bg: #0f1216; --surface: #171b21; --sunken: #1e232b; --ink: #eef1f5; --ink-2: #b4bbc7; --ink-3: #8a92a0;
  --line: #2a3039; --line-strong: #3a414c; --accent: #6aa5ef; --accent-soft: #1b2b42;
  --good: #4cc56f; --good-bg: #163222; --warn: #f2b84b; --warn-bg: #3a2c0f; --crit: #f07a7a; --crit-bg: #3d1a1a; color-scheme: dark; }
* { box-sizing: border-box; }
body { background: var(--bg); color: var(--ink); font-family: var(--f-body); font-size: 15px; line-height: 1.5; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.wrap { max-width: 1240px; margin: 0 auto; padding-inline: 20px; padding-block: 28px 80px; display: grid; grid-template-columns: minmax(0, 1fr); gap: 40px; }
.wrap > * { min-width: 0; }
.eyebrow { font: 600 12px/1.3 var(--f-display); letter-spacing: .12em; text-transform: uppercase; color: var(--accent); overflow-wrap: anywhere; }
h1 { font: 600 clamp(28px, 4vw, 40px)/1.1 var(--f-display); margin: 0; text-wrap: balance; }
h2 { font: 600 22px/1.2 var(--f-display); margin: 0; display: flex; gap: 10px; align-items: baseline; }
h2 .no { font: 500 14px var(--f-mono); color: var(--accent); }
h3 { font: 600 15px/1.3 var(--f-display); margin: 0; }
p { margin: 0; max-width: 78ch; }
.lead { color: var(--ink-2); }
.note { font-size: 12.5px; color: var(--ink-3); }
section, header { display: grid; gap: 14px; }

.ctx { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 20px; align-items: start; }
.ctx .text { display: grid; gap: 8px; }
.facts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.fact { background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 12px 14px; display: grid; gap: 2px; }
.fact .v { font: 500 26px/1.1 var(--f-display); }
.fact .l { font-size: 13px; color: var(--ink-2); }
details { font-size: 14px; }
details summary { cursor: pointer; color: var(--accent); font-weight: 500; }
dl.gloss { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 6px 16px; margin: 10px 0 0; }
dl.gloss dt { font-weight: 600; } dl.gloss dd { margin: 0; color: var(--ink-2); }

.decision { background: var(--surface); border: 1px solid var(--line); border-left: 4px solid var(--accent); border-radius: var(--r); padding: 16px 18px; display: grid; gap: 10px; }
.decision .q { font: 600 18px/1.3 var(--f-display); }
.decision .prop { color: var(--ink-2); }
.decision .prop b { color: var(--ink); }

.bar { position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; background: var(--bg); border-bottom: 1px solid var(--line); padding-block: 8px; display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; font-size: 13px; color: var(--ink-2); }
.legend { display: flex; flex-wrap: wrap; gap: 12px; }
.sync { margin-left: auto; display: inline-flex; gap: 6px; align-items: center; color: var(--ink-3); }
.sync i { width: 8px; height: 8px; border-radius: 50%; background: var(--ink-3); }
.sync.live i { background: var(--good); }

.tablewrap { overflow-x: auto; border: 1px solid var(--line); border-radius: var(--r); background: var(--surface); }
table.cmp { border-collapse: collapse; width: 100%; min-width: 1180px; font-size: 13.5px; }
.cmp th, .cmp td { padding: 9px 10px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
.cmp thead th { background: var(--sunken); vertical-align: bottom; }
.cmp thead th .tn { font: 600 15px/1.25 var(--f-display); color: var(--ink); display: block; }
.cmp thead th .tq { font-weight: 400; font-size: 12.5px; color: var(--ink-2); display: block; margin-top: 3px; }
.cmp th.rowh { width: 200px; background: var(--sunken); font-weight: 600; }
.cmp th.rowh small { display: block; font-weight: 400; font-size: 12px; color: var(--ink-3); margin-top: 2px; }
.cmp th.rowh .muss { font: 600 10.5px var(--f-display); letter-spacing: .06em; text-transform: uppercase; color: var(--accent); margin-left: 4px; }
.cmp td .val { display: flex; gap: 6px; align-items: baseline; font-variant-numeric: tabular-nums; }
.cmp td small { display: block; color: var(--ink-3); font-size: 12px; }
.cmp tr.risk td { font-size: 13px; color: var(--ink-2); }
.cmp tr.dec td { background: var(--sunken); }
.cmp td.chosen-kern { box-shadow: inset 0 3px 0 var(--good); }
.mk { font-weight: 700; width: 14px; display: inline-block; text-align: center; flex: none; }
.mk.ok { color: var(--good); } .mk.mid { color: var(--warn); } .mk.bad { color: var(--crit); } .mk.na { color: var(--ink-3); }
.badge { display: inline-block; font: 600 11.5px/1 var(--f-body); padding: 4px 7px; border-radius: 4px; }
.badge.ok { color: var(--good); background: var(--good-bg); } .badge.mid { color: var(--warn); background: var(--warn-bg); } .badge.na { color: var(--ink-3); background: var(--surface); border: 1px solid var(--line); }
.prop-tag { font-size: 12px; color: var(--ink-3); margin-bottom: 6px; }
.prop-tag b { color: var(--accent); }
.choices { display: grid; gap: 4px; }
.choices button { font: 500 12.5px/1.2 var(--f-body); text-align: left; border: 1px solid var(--line-strong); background: var(--surface); color: var(--ink); padding: 6px 8px; border-radius: 4px; cursor: pointer; }
.choices button.suggested { border-style: dashed; border-color: var(--accent); }
.choices button b { display: block; font-weight: 600; }
.choices button small { display: block; font-size: 11.5px; color: var(--ink-3); margin-top: 2px; font-weight: 400; }
.choices button[aria-pressed="true"] small { color: var(--surface); opacity: .9; }
.cmp tr.why td { font-size: 13px; color: var(--ink); background: var(--accent-soft); }
.cmp tr.why th.rowh { background: var(--accent-soft); }
.why-list { margin: 0; padding-left: 16px; display: grid; gap: 4px; }
.choices button[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: var(--surface); }
.choices button:disabled { cursor: not-allowed; opacity: .6; }

.common { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
.common div { background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 12px 14px; display: grid; gap: 4px; font-size: 13.5px; color: var(--ink-2); }
.common b { color: var(--ink); font-size: 14px; }

/* Feste Kopfzeile und feste Kriterienspalte: die Tabelle scrollt in ihrem eigenen Bereich */
.cmpwrap { max-height: calc(100vh - 120px); overflow: auto; overscroll-behavior: contain; }
.cmp thead th { position: sticky; top: 0; z-index: 2; box-shadow: inset 0 -2px 0 var(--line-strong); }
.cmp th.rowh { position: sticky; left: 0; z-index: 1; box-shadow: inset -1px 0 0 var(--line-strong); }
.cmp thead th.rowh { z-index: 3; }
@media (max-width: 560px) {
  .cmp th.rowh { width: 120px; min-width: 120px; font-size: 12.5px; padding: 8px 8px; }
  .cmp th.rowh small { font-size: 11px; }
  .cmpwrap { max-height: calc(100vh - 160px); }
}
.scen { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.scen button { text-align: left; font: 14px/1.45 var(--f-body); color: var(--ink-2); background: var(--surface); border: 1px solid var(--line-strong); border-radius: var(--r); padding: 12px 14px; cursor: pointer; display: grid; gap: 4px; }
.scen button b { font: 600 15px var(--f-display); color: var(--ink); }
.scen button[aria-pressed="true"] { border-color: var(--accent); box-shadow: inset 0 0 0 1px var(--accent); background: var(--accent-soft); }
@media (max-width: 640px) { .scen { grid-template-columns: minmax(0, 1fr); } }
.result { display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px; align-items: start; }
.panel.live { border: 1px solid var(--accent); box-shadow: inset 4px 0 0 var(--accent); }
.panel { background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 16px; display: grid; gap: 10px; min-width: 0; }
.panel ul { margin: 0; padding-left: 18px; display: grid; gap: 4px; }
.story { font: 500 16px/1.45 var(--f-body); }
.sum { display: flex; flex-wrap: wrap; gap: 8px 20px; }
.sum div { display: grid; }
.sum .x { font: 500 22px/1.1 var(--f-display); font-variant-numeric: tabular-nums; }
.sum .k { font-size: 12.5px; color: var(--ink-3); }
.aps { display: grid; gap: 8px; }
.ap { display: grid; grid-template-columns: minmax(0, 1fr) 140px; gap: 10px; align-items: center; padding: 8px 10px; border: 1px solid var(--line); border-radius: var(--r); }
.ap b { display: block; } .ap span { font-size: 12.5px; color: var(--ink-3); }
.ap select { font: 500 13.5px var(--f-body); padding: 6px; border-radius: var(--r); border: 1px solid var(--line-strong); background: var(--surface); color: var(--ink); width: 100%; }
.protocol { font: 12.5px/1.55 var(--f-mono); white-space: pre-wrap; background: var(--sunken); border-radius: var(--r); padding: 12px; overflow-x: auto; }
button.primary { font: 600 13.5px var(--f-body); padding: 8px 14px; border-radius: var(--r); border: 1px solid var(--accent); background: var(--accent); color: var(--surface); cursor: pointer; width: fit-content; }
.empty { color: var(--ink-3); font-size: 13.5px; }
footer { font-size: 12.5px; color: var(--ink-3); border-top: 1px solid var(--line); padding-top: 14px; }
@media (max-width: 900px) { .ctx, .result { grid-template-columns: minmax(0, 1fr); } .common { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 560px) { .wrap { padding-inline: 16px; } .facts, .common { grid-template-columns: minmax(0, 1fr); } .ap { grid-template-columns: minmax(0, 1fr); } dl.gloss { grid-template-columns: minmax(0, 1fr); } }
</style>

<div class="wrap">
  <header>
    <div class="eyebrow">Entscheidungsvorlage · Team-Sync · Support Ticket Optimierung</div>
    <h1>Welche Aufgaben verfolgen wir weiter?</h1>
  </header>

  <section id="kontext">
    <h2><span class="no">1</span>Worum es geht</h2>
    <div class="ctx">
      <div class="text" id="ctx-text"></div>
      <div class="facts" id="facts"></div>
    </div>
    <details><summary>Begriffe kurz erklärt</summary><dl class="gloss" id="gloss"></dl></details>
  </section>

  <section id="entscheidung">
    <h2><span class="no">2</span>Was wir heute entscheiden</h2>
    <div class="decision">
      <div class="q">Für jede der sechs Aufgaben unten: Kern, Ergänzung, als Grenze zeigen oder nicht verfolgen?</div>
      <p class="prop" id="proposal"></p>
      <div class="q" style="font-size:16px;margin-top:6px">Und: Für welches Einsatzszenario rechnen wir den Business Case?</div>
      <div class="scen" id="szenario"></div>
      <p class="note" id="erst-text"></p>
      <p class="note">Je Aufgabe gibt es vier Möglichkeiten; was sie für Arbeit und Präsentation bedeuten, steht direkt auf den Knöpfen. Der Vorschlag ist gestrichelt markiert, die Zeile „Warum dieser Vorschlag“ begründet ihn mit Zahlen. Ihr entscheidet.</p>
    </div>
  </section>

  <section id="vergleich">
    <h2><span class="no">3</span>Die sechs Aufgaben im Vergleich</h2>
    <p class="lead">Alle Werte sind aus den Daten gemessen. Jede Zeile ist ein Kriterium mit Schwelle; „Muss“-Kriterien entscheiden, ob eine Aufgabe überhaupt machbar ist.</p>
    <div class="bar">
      <span class="legend"><span><span class="mk ok">✓</span> Schwelle erfüllt</span><span><span class="mk mid">◐</span> eingeschränkt</span><span><span class="mk bad">✗</span> verfehlt</span><span><span class="mk na">–</span> nicht gemessen</span></span>
      <span class="sync" id="sync"><i></i><span>Verbinde …</span></span>
    </div>
    <div class="tablewrap cmpwrap" tabindex="0" aria-label="Vergleichstabelle, scrollbar"><table class="cmp" id="cmp"></table></div>
    <div class="panel live" id="res-story" aria-live="polite"></div>
    <p class="note" id="assumptions"></p>
  </section>

  <section id="gemeinsam">
    <h2><span class="no">4</span>Was für jede Aufgabe gilt</h2>
    <div class="common" id="common"></div>
  </section>

  <section id="ergebnis">
    <h2><span class="no">5</span>Ergebnis der Entscheidung</h2>
    <p class="lead">Füllt sich automatisch aus den Entscheidungen in Abschnitt 3; die Story steht direkt unter der Tabelle.</p>
    <div class="result">
      <div class="panel"><h3>Arbeitspakete und Verantwortliche</h3><div class="aps" id="aps"></div></div>
    </div>
    <div class="panel"><h3>Protokoll</h3><button type="button" class="primary" id="copy">Protokoll kopieren</button><div class="protocol" id="protocol" tabindex="0"></div></div>
  </section>

  <footer id="footer"></footer>
</div>

<script id="data" type="application/json">__DATA__</script>
<script>
(() => {
  const D = JSON.parse(document.getElementById("data").textContent);
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const nf = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 0 });
  const MK = { ok: "✓", mid: "◐", bad: "✗", na: "–" };
  const CH = Object.fromEntries(D.choices.map(c => [c[0], c[1]]));
  const S = { tasks: {}, owners: {}, settings: {} };
  let db = null, readOnly = false;

  // 1 Kontext
  const c = D.context;
  document.getElementById("ctx-text").innerHTML = [c.projekt, c.daten, c.gepruft].map(t => `<p>${esc(t)}</p>`).join("") + `<p><b>${esc(c.urteil)}</b></p>`;
  document.getElementById("facts").innerHTML = D.facts.map(([v, l]) => `<div class="fact"><div class="v">${esc(v)}</div><div class="l">${esc(l)}</div></div>`).join("");
  document.getElementById("gloss").innerHTML = D.glossary.map(([t, d]) => `<dt>${esc(t)}</dt><dd>${esc(d)}</dd>`).join("");
  document.getElementById("proposal").innerHTML = "<b>Vorschlag:</b> " + esc(D.proposal);
  document.getElementById("erst-text").textContent = D.erst_text;
  const renderScenario = () => {
    const v = S.settings.szenario || "";
    document.getElementById("szenario").innerHTML = D.scenarios.map(([k, l, d]) =>
      `<button type="button" data-s="${k}" aria-pressed="${v === k}" ${readOnly ? "disabled" : ""}><b>${esc(l)}</b><span>${esc(d)}</span></button>`).join("");
  };
  document.getElementById("szenario").addEventListener("click", e => {
    const b = e.target.closest("button[data-s]"); if (!b || readOnly) return;
    S.settings.szenario = S.settings.szenario === b.dataset.s ? "" : b.dataset.s;
    save("settings", "szenario", { value: S.settings.szenario }); renderAll();
  });
  document.getElementById("assumptions").textContent = D.assumptions;
  document.getElementById("common").innerHTML = D.common.map(([t, d]) => `<div><b>${esc(t)}</b>${esc(d)}</div>`).join("");

  // 3 Vergleichstabelle
  const renderTable = () => {
    const head = `<thead><tr><th class="rowh">Kriterium</th>${D.tasks.map(t => `<th><span class="tn">${esc(t.name)}</span><span class="tq">${esc(t.frage)}</span></th>`).join("")}</tr></thead>`;
    const rows = D.criteria.map(([id, name, expl, typ]) => `<tr><th class="rowh">${esc(name)}<span class="muss">${typ}</span><small>${esc(expl)}</small></th>${D.tasks.map(t => {
      const x = t.cells[id];
      return `<td><div class="val"><span class="mk ${x.st}" aria-label="${x.st}">${MK[x.st]}</span><span>${esc(x.v)}</span></div>${x.note ? `<small>${esc(x.note)}</small>` : ""}</td>`;
    }).join("")}</tr>`).join("");
    const eda = `<tr><th class="rowh">Urteil der EDA<small>Gesamtbewertung aus der Eignungsmatrix</small></th>${D.tasks.map(t =>
      `<td><span class="badge ${t.eda === "geeignet" ? "ok" : t.eda === "bedingt geeignet" ? "mid" : "na"}">${esc(t.eda)}</span></td>`).join("")}</tr>`;
    const risk = `<tr class="risk"><th class="rowh">Hauptrisiko</th>${D.tasks.map(t => `<td>${esc(t.risiko)}</td>`).join("")}</tr>`;
    const why = `<tr class="why"><th class="rowh">Warum dieser Vorschlag<small>Begründung aus den Werten oben</small></th>${D.tasks.map(t =>
      `<td><div class="prop-tag">Vorschlag: <b>${esc(CH[t.vorschlag])}</b></div><ul class="why-list">${t.begruendung.map(b => `<li>${esc(b)}</li>`).join("")}</ul></td>`).join("")}</tr>`;
    const dec = `<tr class="dec"><th class="rowh">Unsere Entscheidung<small>gestrichelt = Vorschlag</small></th>${D.tasks.map(t => {
      const v = S.tasks[t.id] || "";
      return `<td class="${v === "kern" ? "chosen-kern" : ""}"><div class="choices" role="group" aria-label="Entscheidung ${esc(t.name)}">${D.choices.map(([k, l, d]) =>
        `<button type="button" data-t="${t.id}" data-v="${k}" class="${k === t.vorschlag ? "suggested" : ""}" aria-pressed="${v === k}" ${readOnly ? "disabled" : ""}><b>${esc(l)}</b><small>${esc(d)}</small></button>`).join("")}</div></td>`;
    }).join("")}</tr>`;
    document.getElementById("cmp").innerHTML = head + "<tbody>" + rows + eda + risk + why + dec + "</tbody>";
  };
  document.getElementById("cmp").addEventListener("click", e => {
    const b = e.target.closest("button[data-t]"); if (!b || readOnly) return;
    const id = b.dataset.t; S.tasks[id] = S.tasks[id] === b.dataset.v ? "" : b.dataset.v;
    save("tasks", id, { choice: S.tasks[id] }); renderAll();
  });

  // 5 Ergebnis
  const byChoice = k => D.tasks.filter(t => S.tasks[t.id] === k);
  const apList = () => {
    const aps = [{ id: "prep", name: "Datenaufbereitung", what: "gemeinsame Basis für alle Modelle" }];
    const seen = new Set();
    [...byChoice("kern"), ...byChoice("ergaenzung")].forEach(t => {
      if (seen.has(t.ap)) return; seen.add(t.ap);
      const members = [...byChoice("kern"), ...byChoice("ergaenzung")].filter(x => x.ap === t.ap).map(x => x.name);
      aps.push({ id: t.ap.toLowerCase().replace(/[^a-z]/g, ""), name: t.ap, what: members.join(", ") });
    });
    const grenzen = byChoice("grenze").map(t => t.name);
    aps.push({ id: "bc", name: "Business Case und Empfehlung", what: "Annahmen belegen, Break-even, Go/No-Go" + (grenzen.length ? "; Grenzen: " + grenzen.join(", ") : "") });
    return aps;
  };
  const renderResult = () => {
    const kern = byChoice("kern"), erg = byChoice("ergaenzung"), gr = byChoice("grenze"), nein = byChoice("nein");
    const open = D.tasks.filter(t => !S.tasks[t.id]);
    const zentral = S.settings.szenario === "zentral";
    const euro = [...kern, ...erg].reduce((s, t) => s + D.euro[t.id] + (zentral ? (D.erst[t.id] || 0) : 0), 0);
    const scenLabel = (D.scenarios.find(x => x[0] === S.settings.szenario) || [, "noch offen, gerechnet wird Self-Service"])[1];
    const net = euro - D.kosten_monat;
    let story;
    const join = ts => ts.length > 1 ? ts.slice(0, -1).join(", ") + " und " + ts.at(-1) : ts[0];
    if (!kern.length) story = '<p class="empty">Noch keine Aufgabe als „Kern“ markiert.</p>';
    else story = `<p class="story">„KI übernimmt beim Eingang ${esc(join(kern.map(t => t.kurz)))}${erg.length ? ", ergänzt um " + esc(join(erg.map(t => t.kurz))) : ""}.${gr.length ? " Für " + esc(join(gr.map(t => t.kurz))) + " zeigen die Daten, warum KI dort nicht trägt." : ""}“</p>`;
    document.getElementById("res-story").innerHTML = `<h3>Story in einem Satz <span class="note" style="font-weight:400">aktualisiert sich bei jeder Auswahl</span></h3>${story}
      <p class="note">Szenario: <b>${esc(scenLabel)}</b></p>
      <div class="sum"><div><span class="x">${nf.format(euro)} €</span><span class="k">Ersparnis pro Monat (Rechenbeispiel)</span></div>
      <div><span class="x" style="color:var(${net >= 0 ? "--good" : "--crit"})">${net >= 0 ? "" : "−"}${nf.format(Math.abs(net))} €</span><span class="k">nach KI-Kosten von ${nf.format(D.kosten_monat)} € pro Monat</span></div></div>
      <ul>${[["Kern", kern], ["Ergänzung", erg], ["Als Grenze", gr], ["Nicht verfolgt", nein], ["Noch offen", open]].filter(x => x[1].length).map(([l, ts]) => `<li><b>${l}:</b> ${esc(ts.map(t => t.name).join(", "))}</li>`).join("")}</ul>
      <p class="note">Die Ersparnis ist ein Rechenbeispiel mit den Annahmen unter der Tabelle. Sie zeigt, ob die gewählten Aufgaben zusammen überhaupt einen Business Case tragen.</p>`;
    const aps = apList();
    document.getElementById("aps").innerHTML = aps.map(ap => `<div class="ap"><div><b>${esc(ap.name)}</b><span>${esc(ap.what)}</span></div>
      <select id="own_${ap.id}" data-ap="${ap.id}" aria-label="Verantwortlich für ${esc(ap.name)}" ${readOnly ? "disabled" : ""}><option value="">offen</option>${D.team.map(n => `<option ${S.owners[ap.id] === n ? "selected" : ""}>${n}</option>`).join("")}</select></div>`).join("") +
      (aps.length !== 4 ? `<p class="note">${aps.length} Arbeitspakete für 4 Personen: ${aps.length < 4 ? "eine Person kann ein Paket teilen oder die Präsentation verantworten." : "Pakete zusammenlegen oder eine Aufgabe zurückstufen."}</p>` : "");
    const lines = [`Entscheidung Projektfokus, ${new Date().toLocaleDateString("de-DE")}`, ""];
    D.tasks.forEach(t => lines.push(`${t.name}: ${CH[S.tasks[t.id]] || "offen"} (Vorschlag: ${CH[t.vorschlag]})`));
    lines.push("", `Szenario: ${scenLabel}`, `Ersparnis (Rechenbeispiel): ${nf.format(euro)} € pro Monat, netto ${net >= 0 ? "" : "−"}${nf.format(Math.abs(net))} €`, "", "Arbeitspakete:");
    aps.forEach(ap => lines.push(`  ${ap.name} (${ap.what}) → ${S.owners[ap.id] || "offen"}`));
    document.getElementById("protocol").textContent = lines.join("\n");
  };
  document.getElementById("aps").addEventListener("change", e => {
    const id = e.target.dataset.ap; if (!id) return;
    S.owners[id] = e.target.value; save("owners", id, { owner: e.target.value }); renderResult();
  });
  document.getElementById("copy").addEventListener("click", async e => {
    const text = document.getElementById("protocol").textContent;
    try { await navigator.clipboard.writeText(text); e.target.textContent = "Kopiert"; }
    catch (err) { const r = document.createRange(); r.selectNodeContents(document.getElementById("protocol")); const s = getSelection(); s.removeAllRanges(); s.addRange(r); e.target.textContent = "Text markiert, mit Strg+C kopieren"; }
    setTimeout(() => e.target.textContent = "Protokoll kopieren", 2500);
  });

  // Speichern
  const renderAll = () => { renderScenario(); renderTable(); renderResult(); };
  const setSync = (live, t) => { const s = document.getElementById("sync"); s.classList.toggle("live", live); s.querySelector("span").textContent = t; };
  const save = async (coll, id, body) => {
    try { localStorage.setItem("fokus-state", JSON.stringify(S)); } catch (e) {}
    if (!db) return;
    try { await db.doc(`${coll}/${id}`).set(body); }
    catch (e) { if (e && e.code === "invalid_argument") { readOnly = true; renderAll(); setSync(false, "Nur lesen"); } }
  };
  try { const s = JSON.parse(localStorage.getItem("fokus-state") || "null"); if (s) Object.assign(S, s); } catch (e) {}
  // Fassung mit vorausgewählten Empfehlungen: gilt, solange im Browser noch nichts gewählt wurde
  if (D.preselect && !Object.values(S.tasks || {}).some(Boolean)) D.tasks.forEach(t => { S.tasks[t.id] = t.vorschlag; });
  renderAll(); setSync(false, "Auswahl nur in diesem Browser gespeichert");
  (async () => {
    if (!window.claude || !window.claude.use) return;
    db = await window.claude.use("db"); if (!db) return;
    try { const u = await window.claude.use("user"); if (u && (await u.can("data.write")) === false) readOnly = true; } catch (e) {}
    const sub = (coll, key, field) => db.collection(coll).onSnapshot(snap => {
      S[key] = {}; snap.docs.forEach(d => { if (d.exists) S[key][d.id] = d.data()[field]; });
      renderAll(); setSync(true, readOnly ? "Live, nur lesen" : "Live: Auswahl gilt für alle");
    }, () => setSync(false, "Verbindung unterbrochen"));
    sub("tasks", "tasks", "choice"); sub("owners", "owners", "owner"); sub("settings", "settings", "value");
  })();
  document.getElementById("footer").textContent = `Quelle: EDA des Public Jira Dataset (Montgomery, Lüders, Maalej 2022; CC BY 4.0), Instanz Jira; Werte aus den Notebooks 03–12. Erzeugt am ${D.generated}.${D.preselect ? " Die Empfehlungen sind vorausgewählt; jede Auswahl lässt sich ändern und wird nur in diesem Browser gespeichert." : ""}`;
})();
</script>
"""


if __name__ == "__main__":
    build()
