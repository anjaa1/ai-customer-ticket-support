"""Baut den Foliensatz (project/deck.json, deck.css, slides/*.html) im Stil der Folienvorlage."""
import json
from pathlib import Path

ROOT = Path(__file__).with_name("project")  # deck.css liegt dort und wird nicht erzeugt
(ROOT / "slides").mkdir(parents=True, exist_ok=True)

PH = ["Business Understanding", "Data Understanding", "Data Preparation", "Modeling", "Evaluation", "Deployment"]
STAGE_LBL = {0: "Stufen-Symbol ohne aktive Stufe", 1: "Stufe 1 von 4: 9 Teilaufgaben", 2: "Stufe 2 von 4: Screening",
             3: "Stufe 3 von 4: 3 Vertiefungen", 4: "Stufe 4 von 4: Empfehlung"}
PATHS = ["M0 0 H80 L72 14 H8 Z", "M9 16 H71 L63 30 H17 Z", "M18 32 H62 L54 46 H26 Z", "M27 48 H53 L47 62 H33 Z"]


def top(on, stage):
    crisp = "".join(f'<p class="on">{p}</p>' if p in on else f"<p>{p}</p>" for p in PH)
    svg = "".join(f'<path d="{d}" fill="{"#1F6F7F" if i + 1 == stage else "#D5D9DE"}"/>' for i, d in enumerate(PATHS))
    return (f'<div class="top">\n<div class="crisp">{crisp}</div>\n'
            f'<svg aria-label="{STAGE_LBL[stage]}" width="80" height="64" viewBox="0 0 80 64">{svg}</svg>\n</div>')


def slide(sid, eyebrow, h2, body, foot, notes, on=(), stage=0, cls=""):
    c = f' class="{cls}"' if cls else ""
    html = (f'<section id="{sid}"{c}>\n{top(on, stage)}\n<p class="eyebrow">{eyebrow}</p>\n<h2>{h2}</h2>\n{body}\n'
            f'<div class="foot"><p>{foot}</p><div class="pg"></div></div>\n<aside>{notes}</aside>\n</section>\n')
    (ROOT / "slides" / f"{sid}.html").write_text(html, encoding="utf-8")
    ORDER.append(sid)


def bars(rows, maxv, unit=""):
    """rows: (label, value, text, cls)"""
    out = []
    for lbl, v, txt, k in rows:
        w = max(v / maxv * 82, 1.5)
        out.append(f'<div class="bar {k}"><p class="lbl">{lbl}</p><div class="track"><div class="fill" style="width:{w:.1f}%"></div>'
                   f'<p class="val">{txt}{unit}</p></div></div>')
    return '<div class="bars">' + "".join(out) + "</div>"


def raw(sid, html):
    (ROOT / "slides" / f"{sid}.html").write_text(html, encoding="utf-8")
    ORDER.append(sid)


ORDER = []

# ---------------- Teil 0 ----------------
raw("cover", """<section id="cover" class="cover">
<div class="cover-text">
<p class="eyebrow">KI-CONSULTING-PROJEKT · MASTER, 3. SEMESTER</p>
<h1>Support-Ticket-<br>Optimierung</h1>
<p class="sub">Was KI in der Ticket-Triage leisten kann und ab welchem Volumen es sich lohnt</p>
<p class="who-plain">Sarah · Anja · Marc · Oliver · 274.535 Tickets aus dem Public Jira Dataset · [Datum]</p>
</div>
<svg aria-label="Vier Stufen, die sich nach unten verengen" width="420" height="400" viewBox="0 0 420 400">
<path d="M0 0 H420 L380 88 H40 Z" fill="#1F6F7F"/>
<path d="M44 104 H376 L336 192 H84 Z" fill="#3A8B99"/>
<path d="M88 208 H332 L292 296 H128 Z" fill="#61AAB5"/>
<path d="M132 312 H288 L258 400 H162 Z" fill="#79BAC3"/>
</svg>
<aside>Wir haben untersucht, welche Schritte der Ticket-Triage KI übernehmen kann. Grundlage sind 274.535 öffentliche Tickets von Atlassian. Die vier Stufen rechts zeigen den Weg der Präsentation: 9 Teilaufgaben, Screening, 3 Vertiefungen, Empfehlung. Am Ende steht eine Empfehlung mit Business Case.</aside>
</section>
""")

raw("landkarte", """<section id="landkarte" class="map-slide">
<h2>CRISP-DM gibt die Kapitel vor, die Stufen zeigen den Weg</h2>
<div class="map">
<svg aria-label="Band, das sich über die sechs CRISP-DM-Phasen von links nach rechts verengt" width="1664" height="300" viewBox="0 0 1664 300" style="position:absolute; left:0; top:80px; width:1664px; height:300px;">
<path d="M0 0 L275 15 L275 285 L0 300 Z" fill="#1F6F7F"/>
<path d="M279 15 L553 32 L553 268 L279 285 Z" fill="#2B7D8C"/>
<path d="M557 32 L830 55 L830 245 L557 268 Z" fill="#3A8B99"/>
<path d="M834 55 L1107 80 L1107 220 L834 245 Z" fill="#4C9AA7"/>
<path d="M1111 80 L1385 98 L1385 202 L1111 220 Z" fill="#61AAB5"/>
<path d="M1389 98 L1664 110 L1664 190 L1389 202 Z" fill="#79BAC3"/>
</svg>
<p class="stage" style="left:0;">9 Teilaufgaben</p>
<p class="stage" style="left:277px; width:535px;">Anfangszustand: Was liegt beim Eingang vor?</p>
<p class="stage" style="left:832px;">Screening, dann 3 Vertiefungen</p>
<p class="stage" style="left:1109px;">Bewertung in Euro</p>
<p class="stage" style="left:1387px;">3 + 2 + 4</p>
<div class="col" style="left:0;"><h3>Business Understanding</h3><p>Idee: klassifizieren, priorisieren, routen</p><p class="part">Teil 1 · D, A</p></div>
<div class="col" style="left:277px;"><h3>Data Understanding</h3><p>Datensatz und seine Grenzen</p><p class="part">Teil 2 · B</p></div>
<div class="col" style="left:555px;"><h3>Data Preparation</h3><p>Zeitlicher Test, Anfangszustand</p><p class="part">Teil 2 · B</p></div>
<div class="col" style="left:832px;"><h3>Modeling</h3><p>9 Ideen × 3 Prüffragen, dann 3 Vertiefungen</p><p class="part">Teil 3, 4 · A, C, D, B</p></div>
<div class="col" style="left:1109px;"><h3>Evaluation</h3><p>Kostenmatrix und Business Case</p><p class="part">Teil 5 · A</p></div>
<div class="col" style="left:1387px;"><h3>Deployment</h3><p>Empfehlung, Roadmap, Prototyp</p><p class="part">Teil 5 · A, C</p></div>
<x-connector class="back" x1="1520" y1="640" x2="140" y2="640" head="end"></x-connector>
<p class="back-lbl">Rücksprung: „Was KI kann, hängt am Kontext“ führt zurück zum Business Understanding</p>
</div>
<div class="foot"><p>Überblick · A Anja · B Sarah · C Oliver · D Marc</p><div class="pg"></div></div>
<aside>Wir folgen CRISP-DM, weil das Modell Rücksprünge zwischen Phasen ausdrücklich vorsieht. Die Stufen zeigen, wie aus drei Zielen neun Teilaufgaben, dann drei Vertiefungen und eine Empfehlung werden. Die Buchstaben zeigen, wer welchen Teil verantwortet. Der gestrichelte Pfeil ist der Rücksprung am Schluss.</aside>
</section>
""")

# ---------------- Teil 1 ----------------
BU = ("Business Understanding",)
slide("idee", "TEIL 1 · AUSGANGSLAGE", "Die ursprüngliche Idee: KI übernimmt die Triage von Support-Tickets",
      """<div class="stack">
<div class="cards">
<div class="card"><p class="lead">Klassifizieren</p><p>Was für ein Ticket ist das?</p></div>
<div class="card"><p class="lead">Priorisieren</p><p>Wie dringend ist es?</p></div>
<div class="card"><p class="lead">Routen</p><p>Wer ist zuständig?</p></div>
</div>
<div class="quote"><p>„Was kann KI mit unseren Tickets, und lohnt es sich?“</p></div>
<p class="note">Canvas-H1: KI kann Support-Tickets zuverlässig klassifizieren. · H2: Datenmerkmal X verbessert die Vorhersage gegenüber Y. · H3: KI-gestützte Zuordnung kann den Ticketprozess optimieren.</p>
</div>""", "Teil 1 · Rolle D · ~1,5 Min.",
      "Die drei Ziele und die Hypothesen stammen aus unserem Projekt-Canvas vom 2026-10-07. Dazu kommt die Frage nach der Wirtschaftlichkeit: Ab welchem Volumen lohnt sich KI im Ticketsystem? Die Hypothesen nennen wir Canvas-H1 bis H3. Am Schluss beantworten wir jede einzeln.",
      BU, 1)

slide("ist", "TEIL 1 · AUSGANGSLAGE", "Bei 28 % der Tickets korrigiert ein Mensch die Triage",
      '<div class="body"><div class="col-main"><h3>Manuelle Eingriffe je 100 neue Tickets</h3>' +
      bars([("Komponente", 40.2, "40,2", "on"), ("Priorität", 13.5, "13,5", "on"), ("Projekt", 6.2, "6,2", "on"),
            ("Severity", 3.9, "3,9", "on"), ("Ticket-Typ", 3.4, "3,4", "on"), ("Rückfragen", 9.6, "9,6", ""),
            ("Duplikate", 3.9, "3,9", "")], 40.2) +
      '<p class="src">Quelle: EDA, Notebook 12 (2019–2021, ohne Massenänderungen). Petrol = Triage-Felder, zusammen 67,2.</p></div>'
      '<div class="side"><div class="card"><p class="num">1.106</p><p>neue Tickets pro Monat</p></div>'
      '<div class="card"><p class="num">15 Tage</p><p>im Median, bis ein Duplikat erkannt ist</p></div></div></div>',
      "Teil 1 · Rolle D · ~1,5 Min.",
      "Jeden Monat kommen im Schnitt 1.106 neue Tickets. Bei 28 % greift ein Mensch mindestens einmal korrigierend ein, im Schnitt 67 Mal je 100 Tickets. Am häufigsten wird die Komponente umgestellt, am zweithäufigsten die Priorität. Dazu kommen Rückfragen und Duplikate: Ein doppelt gemeldetes Problem fällt im Median erst nach gut zwei Wochen auf.",
      BU, 1)

slide("teilaufgaben", "TEIL 1 · VON DER IDEE ZUR PRÜFBAREN AUFGABE", "Aus drei Zielen werden neun prüfbare Teilaufgaben",
      """<div class="cards">
<div class="card"><p class="lead">Klassifizieren</p><p><span class="id">E1</span> Ticket-Typ: Bug oder Wunsch?</p><p><span class="id">E2</span> Rückfrage: Fehlen Angaben?</p><p><span class="id">E3</span> Duplikat: Gibt es das schon?</p></div>
<div class="card"><p class="lead">Priorisieren</p><p><span class="id">D1</span> Priorität: Wie wichtig im Backlog?</p><p><span class="id">D2</span> Severity: Wie schwer ist der Fehler?</p><p><span class="id">D3</span> Relevanz: Wie viele wollen das?</p></div>
<div class="card"><p class="lead">Routen</p><p><span class="id">R1</span> Produkt: Welches Produkt?</p><p><span class="id">R2</span> Komponente: Welches Team?</p><p><span class="id">R3</span> Bearbeiter: Welche Person?</p></div>
</div>
<p class="src">Jede Teilaufgabe hat ein Label im Datensatz und dieselbe Bewertung: Training 2015–2019, Kalibrierung 2020, Test 2021, Fehlerkosten je 100 Tickets.</p>""",
      "Teil 1 · Rolle A · ~1 Min.",
      "Wir haben jedes Ziel in drei Fragen zerlegt, für die der Datensatz eine Antwort enthält. Damit ist jede Teilaufgabe ein Klassifikationsproblem mit Label. Alle neun bewerten wir gleich: zeitlicher Split und Fehlerkosten je 100 Tickets. Bevor wir prüfen, welche davon KI kann, ein Blick auf die Daten.",
      BU, 1)

# ---------------- Teil 2 ----------------
slide("daten", "TEIL 2 · DATEN", "Ein öffentlicher Bug-Tracker, kein Posteingang eines Support-Teams",
      """<div class="body"><div class="col-main">
<table class="tbl">
<tr><th style="width:28%">Steckbrief</th><th>Jira von Atlassian</th></tr>
<tr><td>Quelle</td><td>Public Jira Dataset (Montgomery et al., 2022), CC BY 4.0</td></tr>
<tr><td>Umfang</td><td>274.545 Tickets · 5,7 Mio. Änderungen · 779.000 Kommentare</td></tr>
<tr><td>Zeitraum</td><td>2002 bis 01/2022; genutzt ab 2015 (121.100 Tickets)</td></tr>
<tr><td>Inhalt</td><td>24 Produktfamilien; Bugs und Wünsche je etwa die Hälfte</td></tr>
<tr><td>Besonderheit</td><td>vollständige Änderungshistorie je Ticket</td></tr>
</table></div>
<div class="side"><div class="card"><p class="lead">Grenzen</p>
<p><span class="kick">60 %</span> der Tickets legen Bearbeiterkonten an</p>
<p>Englisch, keine Kunden- oder Vertragsdaten</p>
<p>Prozess ändert sich 2019/2020</p>
<p>Einige Labels sind Näherungen</p></div></div></div>""",
      "Teil 2 · Rolle B · ~2,5 Min.",
      "Wir arbeiten mit echten, öffentlichen Tickets eines Software-Herstellers. Der wichtigste Schatz ist die Änderungshistorie: Damit sehen wir auch, was beim Eingang bekannt war. Die erste Grenze ist die wichtigste: 60 % der Tickets aus 2021 legen Konten mit Bearbeiterrolle an. Wir sehen also das Ergebnis einer Erst-Triage, nicht die ursprüngliche Anfrage.",
      ("Data Understanding",), 1)

slide("aufbereitung", "TEIL 2 · AUFBEREITUNG UND BEWERTUNG", "Das Modell sieht nur, was beim Anlegen bekannt war",
      """<div class="stack">
<div class="cards">
<div class="card"><p class="lead">Zukunft vorhersagen</p><p>Training 2015–2019 · Kalibrierung 2020 · Test 2021</p><p>Server-/Cloud-Zwillinge bleiben im selben Teil</p></div>
<div class="card"><p class="lead">Fehler kosten verschieden</p><p>Kritischen Bug als „Minor“ ablegen: 10</p><p>Harmlosen als kritisch markieren: 1</p><p>1 Einheit = 6 min Prüfung = 5,85 €</p></div>
<div class="card"><p class="lead">Sicherheit muss stimmen</p><p>„80 % sicher“ heißt 8 von 10 richtig</p><p>Erst dann gibt das Modell unsichere Fälle an einen Menschen</p></div>
</div>
<p class="src">Anfangszustand aus 5,7 Mio. Änderungen rekonstruiert und unabhängig nachgebaut (B1). Dabei gefundener Fehler in einer Folgeauswertung ist korrigiert.</p>
</div>""",
      "Teil 2 · Rolle B · ~2,5 Min.",
      "Viele Felder ändern sich nach dem Anlegen; der Endzustand würde dem Modell die Antwort verraten. Deshalb haben wir den Anfangszustand jedes Tickets aus der Historie rekonstruiert. Wir bewerten nach drei Regeln: zeitlicher Test, Fehlerkosten statt Trefferquote, kalibrierte Sicherheit. Diese Regeln erklären, warum manche Ergebnisse bescheidener aussehen als eine reine Trefferquote.",
      ("Data Preparation",), 1)

# ---------------- Teil 3 ----------------
rows = [("hl", "Severity (D2)", "ja: 62,6 → 33,1", "ja", "ja", "Quick Win · Vertiefung"),
        ("", "Grobes Routing (R1)", "ja: 81 % richtig", "ja", "ja", "Quick Win"),
        ("", "Ähnliche Tickets (E3)", "teilweise: 55 % Top 5", "ja", "kleiner Hebel", "Quick Win"),
        ("hl", "Priorität (D1)", "nein: 53,1 ≈ 50,9", "ja", "ja", "Pilot · Vertiefung"),
        ("", "Komponente (R2)", "teilweise: 80 % Top 3", "ja", "ja", "Pilot"),
        ("hl", "Ticket-Typ (E1)", "steht schon drin", "ja", "nein", "verworfen · Vertiefung"),
        ("", "Rückfrage (E2)", "teilweise", "nein: 13 von 40", "–", "verworfen"),
        ("", "Bearbeiter (R3)", "nein: 40 %", "–", "–", "verworfen"),
        ("", "Relevanz (D3)", "nein", "nein", "–", "verworfen")]
tr = "".join(f'<tr{" class=\"hl\"" if k else ""}><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td></tr>' for k, a, b, c, d, e in rows)
slide("screening", "TEIL 3 · SCREENING", "Drei Prüffragen trennen: 3 Quick Wins, 2 Piloten, 4 verworfen",
      f"""<table class="tbl compact">
<tr><th style="width:22%">Teilaufgabe</th><th style="width:25%">Antwort im Ticket?</th><th style="width:17%">Label verlässlich?</th><th style="width:14%">Lohnt es?</th><th style="width:22%">Ergebnis</th></tr>
{tr}
</table>
<p class="src">Fehlerkosten je 100 Tickets (Bugs). Priorität: Text 53,1 gegen „immer Low“ 50,9. – = nicht weiter geprüft. Hervorgehoben: die drei Vertiefungen.</p>""",
      "Teil 3 · Rolle A · ~4 Min.",
      "Die erste Frage prüft, ob die Antwort beim Eingang im Ticket steht. Die zweite, ob das Label im Datensatz stimmt; bei Rückfragen trifft das nur in 13 von 40 Fällen zu. Die dritte, ob der Hebel den Aufwand trägt; beim Ticket-Typ nicht, weil 60 % der Tickets von Bearbeitern selbst stammen. Daraus ergeben sich 3 Quick Wins, 2 Piloten und 4 verworfene Ideen. Je Ergebnis sehen wir uns eine Teilaufgabe genauer an.",
      ("Modeling",), 2)

# ---------------- Teil 4 ----------------
ME = ("Modeling", "Evaluation")
slide("v_severity", "TEIL 4 · VERTIEFUNG SEVERITY · QUICK WIN", "Die Schwere eines Fehlers steht im Text",
      '<div class="body"><div class="col-main"><h3>Fehlerkosten je 100 Bugs, Test 2021 (n = 4.020)</h3>' +
      bars([("immer „Minor“", 62.6, "62,6", ""), ("Modell, wahrscheinlichste Klasse", 48.5, "48,5", ""),
            ("Modell, kostenoptimal", 33.1, "33,1", "on")], 62.6) +
      '<p class="src">Hält in allen sechs Kostenszenarien; kleinste Ersparnis 9,7 (KI95 7,5–11,9).</p>'
      '<div class="row"><p class="tag">Grenze</p><p class="src">gemessen gegen „immer Minor“, nicht gegen die heutige Einstufung (W26)</p></div></div>'
      '<div class="side"><div class="card"><p class="num">−47 %</p><p>Fehlerkosten gegen „immer Minor“</p></div>'
      '<div class="card"><p class="num">56 %</p><p>der kritischen Bugs in den 5 % markierten Tickets</p></div></div></div>',
      "Teil 4 · Rolle C · ~5 Min.",
      "Die Severity beschreibt, wie schwer ein Fehler ist, und das steht im Text: Wer einen Absturz beschreibt, schreibt anders als jemand mit einem Schönheitsfehler. Entscheidet das Modell kostenoptimal, sinken die Fehlerkosten von 62,6 auf 33,1 je 100 Bugs. Als Prüfliste markiert es 5 % der Bugs und findet darin 56 % aller kritischen. Der Befund hält in allen sechs Kostenszenarien. Offen ist der Vergleich mit der heutigen Einstufung durch das Team. [Entwurf Rolle A aus den nachgerechneten Zahlen; Folie C2 prüft Oliver.]",
      ME, 3)

slide("v_prioritaet", "TEIL 4 · VERTIEFUNG PRIORITÄT · PILOT", "Die Priorität wird erst mit Support-Fällen vorhersagbar",
      '<div class="body"><div class="col-main"><h3>Fehlerkosten je 100 Bugs, Test 2021</h3>' +
      bars([("immer „Low“", 50.9, "50,9", ""), ("nur Text", 53.1, "53,1", ""), ("+ Kontext beim Eingang", 48.0, "48,0", "on"),
            ("+ Kontext nach 48 h", 39.1, "39,1", "on"), ("+ Kontext nach 7 Tagen", 34.2, "34,2", "on")], 53.1) +
      '<p class="src">Atlassian misst die Priorität seit 2016 nach Auswirkung auf alle Kunden. Werte nach Korrektur K1.</p></div>'
      '<div class="side"><div class="card"><p class="num">−14,1</p><p>nach 48 h gegen nur Text, KI95 −17,2 bis −11,2</p></div>'
      '<div class="card"><p class="num">1,4 → 69 %</p><p>Bugs mit Support-Fall beim Eingang → nach 48 h</p></div></div></div>',
      "Teil 4 · Rolle D · ~5 Min.",
      "Kein Verfahren aus dem Methodenvergleich schlägt die Regel „immer Low“, weil die Priorität misst, wie viele Kunden betroffen sind. Das steht in keinem Ticket-Text. Beim Eingang hilft Kontext kaum, weil erst 1,4 % der Bugs einen Support-Fall haben. Nach 48 Stunden sinken die Fehlerkosten um 14,1 Punkte, nach sieben Tagen um 36 %. Fast der ganze Gewinn kommt aus der Zahl der verknüpften Support-Fälle; für einen Piloten genügt die Anbindung des Support-Systems.",
      ME, 3)

slide("v_tickettyp", "TEIL 4 · VERTIEFUNG TICKET-TYP · VERWORFEN", "Hohe Trefferquote, aber die Entscheidung ist schon gefallen",
      """<div class="stack"><div class="cards">
<div class="card"><p class="num">0,94</p><p class="lead">Bug oder Wunsch?</p><p>Macro-F1 aus dem Text; ohne Vorlagen-Überschriften noch 0,92</p></div>
<div class="card"><p class="num">1,8 %</p><p class="lead">Typ später geändert</p><p>Bearbeiter legen 60 % der Tickets selbst an und wählen den Typ richtig</p></div>
<div class="card"><p class="num">0,64</p><p class="lead">Echter Fehler?</p><p>AUROC; kein Verfahren schlägt „immer echter Bug“, auch kein stärkeres Modell</p></div>
</div>
<div class="quote"><p>Der Filter sitzt schon vor dem Tracker. Eine KI für diese Frage gehört in den Kundenkanal.</p></div></div>""",
      "Teil 4 · Rolle B · ~5 Min.",
      "Das Modell erkennt sehr gut, ob ein Ticket ein Bug oder ein Wunsch ist. Nach dem Anlegen ändert aber kaum jemand den Typ, weil meist Bearbeiter das Ticket anlegen. Die eigentliche Frage wäre: echter Fehler oder Support-Fall? Die lässt sich mit Tracker-Daten nicht beantworten, es liegt nicht am Modell. Die drei Vertiefungen zeigen dasselbe Muster: Information im Text, im Kontext oder schon entschieden.",
      ME, 3)

# ---------------- Teil 5 ----------------
slide("businesscase", "TEIL 5 · BEWERTUNG IN EURO", "Quick Wins tragen sich ab 1.416 Tickets, mit Kontext ab 527",
      '<div class="body"><div class="col-main">'
      '<table class="tbl"><tr><th style="width:30%">Quick Win</th><th style="width:46%">Gemessen</th><th>Nutzen/Monat</th></tr>'
      '<tr><td>Severity-Prüfliste</td><td>Fehlerkosten 62,6 → 33,1</td><td>708 €</td></tr>'
      '<tr><td>Grobes Routing</td><td>78 % automatisch, 88 % davon richtig</td><td>170 €</td></tr>'
      '<tr><td>Ähnliche Tickets</td><td>Original bei 55 % unter Top 5</td><td>124 €</td></tr>'
      '<tr class="hl"><td><b>Summe</b></td><td>Kosten 1.284 € (60 PT) · 894 € (30 PT)</td><td><b>1.003 €</b></td></tr></table>'
      '<div class="row"><p class="tag">vorläufig</p><p class="src">gegen einfache Regeln gemessen, nicht gegen den heutigen Prozess (W25, W26)</p></div></div>'
      '<div class="side"><h3>Break-even in Tickets pro Monat</h3>' +
      bars([("60 PT Einführung", 1416, "1.416", ""), ("30 PT Einführung", 986, "986", "on"), ("mit Komponenten-Pilot", 527, "527", "on"),
            ("heute", 1106, "1.106", "ink")], 1416, "") +
      '</div></div>',
      "Teil 5 · Rolle A · ~2 Min.",
      "Wir bewerten nur gemessene Quoten; eine Kosteneinheit ist eine Prüfung von 6 Minuten zu 58,5 € je Stunde. Die drei Quick Wins sparen 0,91 € je Ticket, bei 1.106 Tickets 1.003 € im Monat. Bei 60 Personentagen Einführung kosten Einführung, Wartung und Betrieb 1.284 € im Monat, es fehlen 281 €. Mit 30 Personentagen liegt der Break-even bei 986 Tickets, es bleiben 109 € im Monat. Erreicht der Komponenten-Pilot sein Ziel, sinkt der Break-even auf 527 Tickets.",
      ("Evaluation",), 4)

slide("empfehlung", "TEIL 5 · EMPFEHLUNG", "Schlank starten, im Schattenbetrieb messen, mit Kontext ausbauen",
      """<div class="stack">
<div class="band"><p><b>Budget 30 Personentage</b> · Break-even 986 Tickets pro Monat · heute 1.106</p></div>
<div class="cards">
<div class="card qw"><p class="lead">3 Quick Wins aus dem Text</p><p>Severity-Prüfliste: −47 % Fehlerkosten</p><p>Grobes Routing: 78 % automatisch</p><p>Ähnliche Tickets: 55 % Top 5</p></div>
<div class="card pi"><p class="lead">2 Piloten mit Kontext</p><p>Priorität + Support-Fälle: −36 % nach 7 Tagen</p><p>Komponente + alte Tickets: 24 → 49 %</p></div>
<div class="card vw"><p class="lead">4 verworfen</p><p>Ticket-Typ · Rückfrage · Bearbeiter · Relevanz</p><p>Es fehlen Information oder ein verlässliches Label</p></div>
</div>
<p class="src">Support-Leitung entscheidet · Triage-Team bewertet im Schattenbetrieb · IT betreibt die VM</p>
</div>""",
      "Teil 5 · Rolle A · ~1 Min.",
      "Drei Aufgaben lassen sich aus dem Ticket-Text lösen; sie tragen sich aber nur, wenn die Einführung schlank bleibt. Mit 30 statt 60 Personentagen liegt der Break-even bei 986 Tickets, also unter dem heutigen Volumen. Der Schattenbetrieb misst, ob ein Eingriff wirklich mindestens 5,4 Minuten kostet. Den größeren Hebel haben die Piloten mit Kontext; mit der Komponente sinkt der Break-even auf 527. Vier Ideen verwerfen wir, weil Information oder ein verlässliches Label fehlt.",
      ("Deployment",), 4)

slide("roadmap", "TEIL 5 · ROADMAP", "Jede Phase endet mit einem messbaren Go/No-Go",
      """<div class="stack">
<div class="cards">
<div class="card"><p class="kick">Phase 1 · Woche 1–6</p><p>Quick Wins im Schattenbetrieb, Budget 30 PT</p><p><b>Go:</b> Qualität erreicht und ≥ 5,4 min je Eingriff</p></div>
<div class="card"><p class="kick">Phase 2 · ab Woche 7</p><p>Piloten mit Support-System und Ticket-Historie</p><p>Datenschutz und AI Act vorher prüfen</p></div>
<div class="card"><p class="kick">Phase 3 · Betrieb</p><p>Nur bei erreichtem Go; Nachtraining bei Drift („Low“ 61 → 87 %)</p></div>
</div>
<table class="tbl compact">
<tr><th style="width:18%">Pilot</th><th style="width:44%">Go / No-Go</th><th>Stand</th></tr>
<tr><td>Priorität</td><td>≥ 10 Punkte unter Text-Modell nach 48 h / &lt; 5</td><td>−14,1 (KI95 −17,2 bis −11,2)</td></tr>
<tr><td>Komponente</td><td>Top-1 ≥ 65 %, Top-3 ≥ 90 % / Top-3 &lt; 85 %</td><td>Top-3 80 % aus dem Text</td></tr>
</table>
<p class="src">Testgrundlage je 4–6 Wochen neue Tickets; gepaarter Bootstrap bzw. Wilson-KI95.</p>
</div>""",
      "Teil 5 · Rolle A · ~1 Min.",
      "Phase 1 startet die Quick Wins ohne Eingriff in den Prozess; das Team sieht nur Vorschläge. Dabei messen wir die Minuten je Eingriff, weil die Quick Wins sich erst ab 5,4 Minuten tragen, und die Severity gegen die heutige Einstufung. Die Piloten bekommen je ein Go/No-Go mit Kennzahl, Schwelle, Testgrundlage, Prüfverfahren und Geltungsbereich. Die Priorität erreicht ihr Kriterium mit korrigierten Daten nach 48 h, beim Eingang nicht.",
      ("Deployment",), 4)

slide("demo", "TEIL 5 · PROTOTYP", "[Prototyp: ein Quick Win an einem Ticket aus dem Testjahr]",
      """<div class="body"><div class="slot main"><p>[Screenshot oder Live-Demo des Prototyps, C3]</p></div>
<div class="side"><div class="slot"><h3>Was die Demo zeigt</h3><p>[Ticket rein → Vorschlag mit Sicherheit → Abgabe an Menschen bei Unsicherheit]</p></div></div></div>""",
      "Teil 5 · Rolle C · ~1,5 Min.", "Platzhalter: Prototyp und Folie baut Oliver (C3).", ("Deployment",), 4)

# ---------------- Teil 6 ----------------
slide("ruecksprung", "TEIL 6 · RÜCKSPRUNG", "Was KI kann, hängt am Kontext, den man ihr gibt",
      """<div class="stack"><div class="cards">
<div class="card"><p class="num">−36 %</p><p class="lead">Priorität</p><p>Fehlerkosten mit Support-Fällen nach 7 Tagen (53,1 → 34,2)</p></div>
<div class="card"><p class="num">24 → 49 %</p><p class="lead">Komponente</p><p>LLM ohne / mit ähnlichen alten Tickets</p></div>
<div class="card"><p class="num">1.106</p><p class="lead">Volumen heute</p><p>Break-even 1.416 (60 PT) · 986 (30 PT) · 527 mit Pilot</p></div>
</div>
<p class="note">Canvas-H1 teilweise · H2 bestätigt (Support-Fälle gegen nur Text) · H3 teilweise · Annahme „Labels zuverlässig“ teilweise widerlegt</p>
<div class="band"><p><b>Nächster Durchlauf:</b> Business Understanding für ein Integrationsprojekt mit Support-System, CRM und Doku</p></div>
</div>""",
      "Teil 6 · Rolle A · ~1 Min.",
      "Aus dem Text allein gelingen nur die Aufgaben, deren Antwort im Ticket steht. Wo Information im Support-System oder in der Historie liegt, bringt Kontext −36 % Fehlerkosten bei der Priorität und eine doppelte Trefferquote bei der Komponente. Die Labels des Trackers sind teils Näherungen; das begrenzt jede Messung. Deshalb führt der nächste Durchlauf zurück zum Business Understanding, diesmal als Integrationsprojekt.",
      ("Business Understanding",), 0, "dark")

slide("lessons", "TEIL 6 · LESSONS LEARNED", "Was wir aus dem Projekt mitnehmen",
      """<div class="grid2">
<div class="slot"><h3>[Name]</h3><p>[z. B. Erst prüfen, ob die Aufgabe richtig gestellt ist: 0,94 F1 beantwortet beim Ticket-Typ eine Frage, die niemand stellt.]</p></div>
<div class="slot"><h3>[Name]</h3><p>[z. B. Auch die eigene Analyse kann Zukunftswissen enthalten: Frühsignale „beim Anlegen“ enthielten spätere Werte.]</p></div>
<div class="slot"><h3>[Name]</h3><p>[z. B. Daten verändern sich mit dem Prozess: „Low“ stieg von 61 % auf 87 %.]</p></div>
<div class="slot"><h3>[Name]</h3><p>[z. B. Fehlerkosten statt Trefferquote verändern, welche Idee gewinnt.]</p></div>
</div>""",
      "Teil 6 · alle · ~2 Min.", "Platzhalter: je Person eine Erkenntnis in einem Satz (Z1). Die Beispiele stammen aus den Entwürfen von Rolle B und A.", (), 0)

Q1 = ["Anvik, J., Hiew, L. & Murphy, G. C. (2006). Who should fix this bug? ICSE ’06, 361–370.",
      "Brynjolfsson, E., Li, D. & Raymond, L. R. (2025). Generative AI at work. QJE, 140(2), 889–942.",
      "Chapman, P. et al. (2000). CRISP-DM 1.0: Step-by-step data mining guide. SPSS.",
      "Efron, B. & Tibshirani, R. J. (1993). An introduction to the bootstrap. Chapman & Hall.",
      "Elkan, C. (2001). The foundations of cost-sensitive learning. IJCAI-01, 973–978.",
      "Gama, J. et al. (2014). A survey on concept drift adaptation. ACM Computing Surveys, 46(4), 44.",
      "Geifman, Y. & El-Yaniv, R. (2017). Selective classification for deep neural networks. NeurIPS 30.",
      "Guo, C. et al. (2017). On calibration of modern neural networks. ICML, PMLR 70.",
      "Herzig, K., Just, S. & Zeller, A. (2013). It’s not a bug, it’s a feature. ICSE ’13, 392–401.",
      "Hetzner Online GmbH (o. J.). Cloud – Regular Performance [Preisliste].",
      "Kaufman, S. et al. (2012). Leakage in data mining. ACM TKDD, 6(4), 15."]
Q2 = ["Martínez-Plumed, F. et al. (2021). CRISP-DM twenty years later. IEEE TKDE, 33(8).",
      "Montgomery, L., Lüders, C. & Maalej, W. (2022). An alternative issue tracking dataset of public Jira repositories. MSR ’22, 73–77.",
      "Mozannar, H. & Sontag, D. (2020). Consistent estimators for learning to defer to an expert. ICML, PMLR 119.",
      "Paleyes, A., Urma, R.-G. & Lawrence, N. D. (2022). Challenges in deploying machine learning. ACM Computing Surveys, 55(6), 114.",
      "Schröer, C., Kruse, F. & Marx Gómez, J. (2021). A systematic literature review on applying CRISP-DM. Procedia CS, 181, 526–534.",
      "Sculley, D. et al. (2015). Hidden technical debt in machine learning systems. NeurIPS 28.",
      "Statistisches Bundesamt (2026). Eine Arbeitsstunde kostete 2025 durchschnittlich 45,00 Euro (PM Nr. 148).",
      "Waldhör, K. (2026). KI Consulting Projekt – LE01 Einführung [Vorlesungsfolien]. FOM Hochschule.",
      "Wirth, R. & Hipp, J. (2000). CRISP-DM: Towards a standard process model for data mining. PADD, 29–39.",
      "Projekt-Canvas „Support Ticket Optimierung“ (2026-10-07), nach Waldhör & Müller (2018)."]
for sid, qs, lbl in (("quellen", Q1, "QUELLEN (1/2)"), ("quellen2", Q2, "QUELLEN (2/2)")):
    half = (len(qs) + 1) // 2
    cols = "".join('<div class="refs">' + "".join(f"<p>{q}</p>" for q in part) + "</div>" for part in (qs[:half], qs[half:]))
    slide(sid, lbl, "Quellen", f'<div class="grid2">{cols}</div>', "Quellen · vollständig mit DOI in quellen.md",
          "Nur zeigen, nicht sprechen. Graue Literatur: Hetzner (Preisliste), Statistisches Bundesamt (Pressemitteilung).", (), 0)

# ---------------- Backup ----------------
raw("backup", """<section id="backup" class="divider">
<p class="eyebrow">BACKUP</p>
<h1>Für Rückfragen</h1>
<p class="sub">Sensitivität des Business Case, die sechs nicht vertieften Teilaufgaben, die Canvas-Hypothesen</p>
<aside>Trennfolie. Danach Sensitivität, je eine Folie zu den sechs nicht vertieften Teilaufgaben und die Canvas-Hypothesen im Detail.</aside>
</section>
""")

slide("b_businesscase", "BACKUP · BUSINESS CASE", "Minuten und Einführungskosten bestimmen den Break-even, nicht der Stundensatz",
      '<div class="body"><div class="col-main"><h3>Break-even in Tickets pro Monat (Basis 1.416, heute 1.106)</h3>' +
      bars([("Minuten je Eingriff halb", 3174, "3.174", ""), ("Kosten doppelt", 2833, "2.833", ""), ("Schaden halbiert (C1-S1)", 2693, "2.693", ""),
            ("Stundensatz halb", 1456, "1.456", ""), ("Basis", 1416, "1.416", "ink"), ("Stundensatz doppelt", 1396, "1.396", ""),
            ("Einführung 30 PT", 986, "986", "on"), ("Kosten halb", 708, "708", "on"), ("Minuten doppelt", 672, "672", "on")], 3174) +
      '</div><div class="side"><div class="card"><p class="num">5,4 min</p><p>je Eingriff: ab hier tragen sich die Quick Wins bei 30 PT</p></div>'
      '<div class="card"><p class="lead">Annahmen</p><p>58,5 €/h · 6 min je Eingriff · 60 PT Einführung über 36 Monate · 8 h Wartung/Monat</p></div></div></div>',
      "Backup · Rolle A",
      "Der Stundensatz wirkt auf Nutzen und Wartung gleich und verschiebt den Break-even kaum. Halbieren sich die Minuten je Eingriff, steigt er auf 3.174 Tickets. Halbieren sich die Einführungskosten, fällt er auf 708. Die Minuten je Eingriff sind nicht gemessen; deshalb misst der Schattenbetrieb sie zuerst.",
      ("Evaluation",), 4)

M = ("Modeling",)
slide("b_routing", "BACKUP · GROBES ROUTING (R1) · QUICK WIN", "Grobes Routing: 78 % der Tickets laufen automatisch",
      """<div class="stack"><div class="cards">
<div class="card"><p class="num">81 %</p><p class="lead">Richtig</p><p>Grobzuordnung: Jira-Familie oder anderes Produkt</p></div>
<div class="card"><p class="num">78 %</p><p class="lead">Automatisch</p><p>davon 88 % richtig; unsichere Fälle gehen an einen Menschen</p></div>
<div class="card"><p class="num">96 %</p><p class="lead">Heute</p><p>wählen die Meldenden die Familie selbst richtig</p></div>
</div>
<p class="note">Feinzuordnung innerhalb der Familie: 63 %. Andere Messungen im Team (84–89 %) testen 2018–2021 mit dem Endtext.</p>
<div class="row"><p class="tag">W25</p><p class="src">Routing lohnt dort, wo heute niemand vorsortiert, z. B. im Kundenkanal.</p></div></div>""",
      "Backup · Rolle A",
      "Die Grobzuordnung trifft 81 %, die Feinzuordnung nur 63 %, weil Firmenwissen über Produktgrenzen fehlt. Ab einer Konfidenz von 0,725 entscheidet das Modell 78 % allein. Andere Messungen im Team kommen auf 84 bis 89 %, testen aber auf 2018 bis 2021 mit dem Endtext. Heute wählen die Meldenden die Familie zu 96 % richtig; das Modell lohnt daher im Kundenkanal ohne Vorsortierung.",
      M, 2)

slide("b_aehnlich", "BACKUP · ÄHNLICHE TICKETS (E3) · QUICK WIN", "Ähnliche Tickets: kleiner Hebel, ab dem ersten Tag nutzbar",
      """<div class="stack"><div class="cards">
<div class="card"><p class="num">55 %</p><p class="lead">Top 5</p><p>Original unter den fünf ähnlichsten Tickets (65 % Top 10)</p></div>
<div class="card"><p class="num">15 Tage</p><p class="lead">Heute</p><p>im Median, bis ein Duplikat erkannt ist; 21 % am ersten Tag</p></div>
<div class="card"><p class="num">124 €</p><p class="lead">Nutzen</p><p>pro Monat bei 1.106 Tickets; 3,9 Duplikate je 100 Tickets</p></div>
</div>
<p class="note">Cross-Encoder nachtrainiert, 426 Duplikat-Anfragen 2020 bis 09/2021. Ein LLM mit 8 Mrd. Parametern ist kaum besser (56 %).</p></div>""",
      "Backup · Rolle A",
      "Ein nachtrainierter Cross-Encoder findet das Original in 55 % der Fälle unter den ersten fünf Vorschlägen. Heute dauert es im Median 15 Tage, bis ein Duplikat auffällt. Der Hebel ist klein, weil nur 3,9 von 100 Tickets Duplikate sind. Das System schlägt vor, die Bearbeiter entscheiden.",
      M, 2)

slide("b_komponente", "BACKUP · KOMPONENTE (R2) · PILOT", "Komponente: aus dem Text nur Vorschläge, mit Kontext doppelt so gut",
      '<div class="body"><div class="col-main"><h3>Trefferquote eines LLM (Top-1)</h3>' +
      bars([("ohne Kontext", 23.6, "24 %", ""), ("mit 10 ähnlichen alten Tickets", 49.2, "49 %", "on"), ("Go-Kriterium Pilot", 65, "65 %", "ink")], 65) +
      '<p class="src">Aus dem Text: richtige Komponente in 80 % unter den Top 3. Go: Top-1 ≥ 65 %, Top-3 ≥ 90 %.</p></div>'
      '<div class="side"><div class="card"><p class="num">40,2</p><p>Korrekturen der Komponente je 100 Tickets, der größte Posten der Handarbeit</p></div></div></div>',
      "Backup · Rolle A",
      "Die Komponente ist der größte manuelle Posten mit 40 Korrekturen je 100 Tickets. Aus dem Text allein liegt die richtige Komponente in 80 % der Fälle unter den ersten drei. Ähnliche alte Tickets verdoppeln die Trefferquote eines LLM. Zuständigkeitsregeln und interne Doku konnten wir nicht testen; sie sind Teil des Piloten.",
      M, 2)

slide("b_rueckfrage", "BACKUP · RÜCKFRAGE (E2) · VERWORFEN", "Rückfrage-Bedarf: Es fehlt ein verlässliches Label",
      """<div class="stack"><div class="cards">
<div class="card"><p class="num">13 / 40</p><p class="lead">Handprüfung</p><p>der markierten Fälle sind echte Rückfragen</p></div>
<div class="card"><p class="num">0,63</p><p class="lead">AUROC</p><p>aus dem Text, auf einem unzuverlässigen Label</p></div>
<div class="card"><p class="num">9,6</p><p class="lead">Rückfragen</p><p>je 100 Tickets</p></div>
</div>
<p class="note">Vor jedem Modell braucht es ein von Hand bewertetes Label.</p></div>""",
      "Backup · Rolle A",
      "Ob nachgefragt wird, leiten wir aus Kommentaren ab. Die Handprüfung zeigt: Zwei Drittel dieser Labels sind keine echten Rückfragen. Mit diesem Label ist keine faire Messung möglich.",
      M, 2)

slide("b_bearbeiter", "BACKUP · BEARBEITER (R3) · VERWORFEN", "Zuweisung an Personen braucht Daten, die nicht im Ticket stehen",
      """<div class="stack"><div class="cards">
<div class="card"><p class="num">40 %</p><p class="lead">Richtig</p><p>aus dem Text; 64 % unter den Top 3</p></div>
<div class="card"><p class="lead">Es fehlen</p><p>Kapazität · Urlaub · Fähigkeiten der Personen</p></div>
<div class="card"><p class="lead">Alternative</p><p>Zuweisung auf Team-Ebene über die Komponente</p></div>
</div></div>""",
      "Backup · Rolle A",
      "Das Text-Modell trifft den Bearbeiter zu 40 %. Wer ein Ticket übernimmt, hängt an Auslastung und Erfahrung, nicht am Text. Diese Daten liegen nicht im Tracker. Die Komponente ist der bessere Hebel, weil sie das Team bestimmt.",
      M, 2)

slide("b_relevanz", "BACKUP · RELEVANZ (D3) · VERWORFEN", "Relevanz von Wünschen braucht Kunden- und Nutzungsdaten",
      """<div class="stack"><div class="cards">
<div class="card"><p class="num">11,8</p><p class="lead">Mehrheitsregel</p><p>Fehlerkosten je 100; kein Modell ist besser</p></div>
<div class="card"><p class="lead">Votes und Watches</p><p>zeigen nur die lauten Nutzer</p></div>
<div class="card"><p class="lead">Es fehlt</p><p>Kundenzahl · Vertragsstufe · Nutzung</p></div>
</div>
<p class="note">Idee für einen späteren Durchlauf: Wünsche bündeln und mit CRM-Daten gewichten.</p></div>""",
      "Backup · Rolle A",
      "Kein Verfahren ist besser als „immer nicht relevant“. Wie wichtig ein Wunsch ist, entscheidet sich an Kunden und Produktstrategie. Diese Daten stehen nicht im Ticket.",
      M, 2)

slide("b_canvas", "BACKUP · CANVAS-HYPOTHESEN", "Zwei Hypothesen gelten teilweise, eine ist bestätigt",
      """<table class="tbl">
<tr><th style="width:36%">Hypothese</th><th style="width:16%">Urteil</th><th>Beleg</th></tr>
<tr><td>H1: KI kann Tickets zuverlässig klassifizieren</td><td>teilweise</td><td>Ticket-Typ 0,94 F1, aber schon entschieden; „echter Fehler?“ 0,64; Produkt fein 63 %</td></tr>
<tr class="hl"><td>H2: Merkmal X verbessert gegenüber Y</td><td>bestätigt</td><td>X = Support-Fälle nach 48 h, Y = nur Text: −14,1 (KI95 −17,2 bis −11,2)</td></tr>
<tr><td>H3: KI-Zuordnung optimiert den Prozess</td><td>teilweise</td><td>78 % automatisch bei 88 % richtig; Meldende heute 96 % richtig</td></tr>
<tr><td>Annahme: Labels zuverlässig</td><td>teilweise widerlegt</td><td>Rückfrage 13 von 40; „kein Bug“ 22,8 → 8,0 %; 60 % von Bearbeitern</td></tr>
</table>""",
      "Backup · Rolle A",
      "Canvas-H1 gilt teilweise: KI klassifiziert gut, wo die Antwort schon im Ticket steht, und schwach bei feinen Klassen. H2 ist bestätigt mit X gleich Support-Fälle nach 48 Stunden. H3 gilt teilweise, weil die Meldenden heute schon gut vorsortieren. Die Annahme zuverlässiger Labels ist teilweise widerlegt.",
      ("Evaluation",), 0)

# ---------------- Index und CSS ----------------
deck = {"v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-17T21:56:07Z"}, "lists": "css",
        "format": {"v": 1, "shared": ["project/deck.css"]}, "title": "Foliensatz Ticket-Triage · Entwurf Rolle A",
        "order": ORDER, "cover": "cover",
        "sections": {
            "s1": {"description": "Einstieg: Titel und Landkarte", "start": "cover"},
            "s2": {"description": "Ausgangslage: Idee, Ist-Triage, neun Teilaufgaben", "start": "idee"},
            "s3": {"description": "Daten und Vorgehen: Datensatz, Grenzen, fairer Test", "start": "daten"},
            "s4": {"description": "Screening der neun Teilaufgaben", "start": "screening"},
            "s5": {"description": "Drei Vertiefungen: Severity, Priorität, Ticket-Typ", "start": "v_severity"},
            "s6": {"description": "Business Case, Empfehlung, Roadmap, Prototyp", "start": "businesscase"},
            "s7": {"description": "Rücksprung, Lessons Learned, Quellen", "start": "ruecksprung"},
            "s8": {"description": "Backup für Rückfragen", "start": "backup"}},
        "faces": {"space-grotesk": {"family": "Space Grotesk", "href": "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&display=swap"},
                  "inter": {"family": "Inter", "href": "https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap"}},
        "designSystems": []}
(ROOT / "deck.json").write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(ORDER), "Folien:", ", ".join(ORDER))
