"""Erzeugt die Prüfseite (index.html) aus den Markdown-Dateien in praesentation/ und business_case.json.

Start vom Repo-Ordner:  spike/.venv/Scripts/python.exe praesentation/pruefseite/erzeuge.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

P = Path(__file__).resolve().parents[1]
OUT = Path(__file__).with_name("index.html")


def lies(name: str) -> str:
    return (P / name).read_text(encoding="utf-8")


IDS = set(re.findall(r"^\| ([A-Z][A-Z0-9…\-]+) \|", lies("zahlen.md"), re.M)) - {"ID"}
ID_RE = re.compile(r"\b(" + "|".join(sorted((re.escape(i) for i in IDS), key=len, reverse=True)) + r")\b")


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"(https?://[^\s<)]+)", r'<a href="\1">\1</a>', s)
    # Zahlen-IDs nur außerhalb von Tags verlinken
    teile = re.split(r"(<[^>]+>)", s)
    for k, t in enumerate(teile):
        if not t.startswith("<"):
            teile[k] = ID_RE.sub(r'<a class="zid" href="#zahlen" data-id="\1">\1</a>', t)
    return "".join(teile)


def md(text: str, h_offset: int = 0) -> str:
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not re.match(r"^\|[\s\-|:]+\|$", r)]
            head, body = cells[0], cells[1:]
            t = '<div class="scroll"><table class="stack"><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            for r in body:
                t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table></div>")
            continue
        m = re.match(r"^(#{1,4}) (.+)", l)
        if m:
            n = min(len(m.group(1)) + h_offset, 6)
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); i += 1; continue
        if re.match(r"^\s*[-*] ", l):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                items.append(re.sub(r"^\s*[-*] ", "", lines[i])); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>"); continue
        if re.match(r"^\d+\. ", l):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                items.append(re.sub(r"^\d+\. ", "", lines[i])); i += 1
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>"); continue
        if l.startswith("```"):
            i += 1; code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            i += 1; out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>"); continue
        if l.strip() == "---":
            out.append("<hr>"); i += 1; continue
        if l.startswith(">"):
            out.append(f"<blockquote>{inline(l.lstrip('> '))}</blockquote>"); i += 1; continue
        if l.strip():
            para = [l]; i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||\s*[-*] |\d+\. |```|>)", lines[i]):
                para.append(lines[i]); i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>"); continue
        i += 1
    return "\n".join(out)


def ohne_titel(text: str) -> str:
    return re.sub(r"^# .+\n", "", text, count=1)


# ---------- Folien: Abschnitte "## Folie `id`" aus den teil*-Dateien ----------
folien_dateien = ["teil0_rahmen.md", "teil3_screening.md", "teil5_business_case.md", "teil5_empfehlung.md",
                  "teil6_ruecksprung.md", "teil7_backup.md", "backup_quellen.md"]
folien_html = []
for f in folien_dateien:
    t = ohne_titel(lies(f))
    folien_html.append(f'<section class="datei"><h2>{html.escape(f)}</h2>{md(t, 1)}</section>')

bc = json.loads((P / "nachrechnung" / "business_case.json").read_text(encoding="utf-8"))
faelle = [
    ("Empfehlung: Einführung 30 PT", bc["empfehlung_schlank_30pt"]["break_even_tickets_monat"], "acc"),
    ("Basis: Einführung 60 PT", bc["basisfall"]["break_even_tickets_monat"], ""),
    ("mit Komponenten-Pilot (Zielwert 65 %)", bc["mit_pilot_komponente"]["break_even_tickets_monat"], "sup"),
    ("mit beiden Piloten", bc["mit_beiden_piloten"]["break_even_tickets_monat"], "sup"),
    ("Stundensatz halb", bc["sensitivitaet"]["saetze_halb"]["break_even_tickets_monat"], ""),
    ("Stundensatz doppelt", bc["sensitivitaet"]["saetze_doppelt"]["break_even_tickets_monat"], ""),
    ("Minuten halb", bc["sensitivitaet"]["minuten_halb"]["break_even_tickets_monat"], ""),
    ("Minuten doppelt", bc["sensitivitaet"]["minuten_doppelt"]["break_even_tickets_monat"], ""),
    ("Kosten halb", bc["sensitivitaet"]["kosten_halb"]["break_even_tickets_monat"], ""),
    ("Kosten doppelt", bc["sensitivitaet"]["kosten_doppelt"]["break_even_tickets_monat"], ""),
    ("C1-Szenario S1 (Schaden halbiert)", bc["sensitivitaet"]["c1_ungünstigstes_szenario_S1_geringer_Schaden"]["break_even_tickets_monat"], ""),
    ("ohne Severity", bc["basisfall_ohne_severity"]["break_even_tickets_monat"], ""),
    ("alter Wert Notebook 12", bc["abgleich_notebook_12"]["break_even_tickets_monat"], "alt"),
]
MAXV = 5000
VOL = 1106
fmt = lambda n: f"{n:,}".replace(",", ".")
bars = "".join(
    f'<div class="bar {c}"><span class="bl">{html.escape(n)}</span><span class="bt"><i style="width:{min(v, MAXV) / MAXV * 100:.1f}%"></i>'
    f'<b>{fmt(v)}</b></span></div>' for n, v, c in faelle)
vol_pos = VOL / MAXV * 100

hebel = bc["basisfall"]["hebel_je_ticket_eur"]
hebel_rows = [("Severity-Prüfliste", hebel["severity_pruefliste"]), ("Grobes Routing", hebel["grobes_routing"]), ("Ähnliche Tickets", hebel["aehnliche_tickets"]),
              ("Pilot Komponente (Potenzial)", bc["potenzial_pilot_komponente"]["nutzen_je_ticket_eur"]), ("Pilot Priorität (Potenzial)", bc["potenzial_pilot_prioritaet"]["nutzen_je_ticket_eur"])]
hmax = max(v for _, v in hebel_rows)
hebel_html = "".join(
    f'<div class="bar {"sup" if "Pilot" in n else "acc" if i == 0 else ""}"><span class="bl">{html.escape(n)}</span><span class="bt"><i style="width:{v / hmax * 100:.1f}%"></i>'
    f'<b>{v:.2f} €</b></span></div>'.replace(".", ",", 0) for i, (n, v) in enumerate(hebel_rows))
hebel_html = re.sub(r"<b>(\d+)\.(\d+) €</b>", r"<b>\1,\2 €</b>", hebel_html)

zahlen_html = md(ohne_titel(lies("zahlen.md")), 1)
zahlen_html = re.sub(r'<tr><td><a class="zid" href="#zahlen" data-id="([^"]+)">[^<]+</a></td>',
                     r'<tr id="z-\1" data-id="\1"><td><strong>\1</strong></td>', zahlen_html)

ansichten = [
    ("ueberblick", "Überblick", None),
    ("story", "Story", '<div class="story">' + md(ohne_titel(lies("story.md")), 1) + "</div>"),
    ("folien", "Folieninhalte", "\n".join(folien_html)),
    ("storyline", "Storyline", md(ohne_titel(lies("storyline.md")), 1)),
    ("businesscase", "Business Case", md(ohne_titel(lies("business_case_rechnung.md")), 1)),
    ("zahlen", "Zahlen", zahlen_html),
    ("widersprueche", "Widersprüche", md(ohne_titel(lies("widersprueche.md")), 1)),
    ("quellen", "Quellen", md(ohne_titel(lies("quellen.md")), 1)),
    ("nachrechnung", "Nachrechnung", md(ohne_titel(lies("nachrechnung/README.md")), 1)),
]

ueberblick = f"""
<div class="hero">
 <div class="hero-t">
  <h1>Quick Wins tragen sich ab 1.416 Tickets, mit Kontext ab 527</h1>
  <p class="lead">Empfehlung: Einführung auf 30 Personentage begrenzen, im Schattenbetrieb messen, mit den Piloten den Kontext anbinden. Dann liegt der Break-even bei <strong>986 Tickets pro Monat</strong>, heute kommen 1.106.</p>
  <div class="kpis">
   <div><b>986</b><span>Break-even mit 30 PT Einführung, Tickets/Monat (<a class="zid" href="#zahlen" data-id="BC-BREAKEVEN-SCHLANK">BC-BREAKEVEN-SCHLANK</a>)</span></div>
   <div><b>5,4 min</b><span>Go-Schwelle je Eingriff im Schattenbetrieb (<a class="zid" href="#zahlen" data-id="BC-GO-MINUTEN">BC-GO-MINUTEN</a>)</span></div>
   <div><b>−14,1</b><span>Fehlerkosten Priorität nach 48 h, korrigiert; Go hält (<a class="zid" href="#zahlen" data-id="PRIO-48H-DIFF">PRIO-48H-DIFF</a>)</span></div>
   <div><b>62,6 → 33,1</b><span>Fehlerkosten Severity je 100 Bugs, volle Testmenge (<a class="zid" href="#zahlen" data-id="SEV-K4-VOLL">SEV-K4-VOLL</a>)</span></div>
  </div>
 </div>
 <figure class="chart">
  <figcaption>Break-even in Tickets pro Monat · Linie = heutiges Volumen 1.106</figcaption>
  <div class="bars" style="--vol:{vol_pos:.1f}%">{bars}<div class="vol"><span>1.106 heute</span></div></div>
  <p class="note">Achse bis 5.000; „ohne Severity“ 4.818. Quelle: <code>nachrechnung/business_case.json</code>.</p>
 </figure>
</div>
<section class="band">
 <h2>Nutzen je Ticket nach Hebel</h2>
 <div class="bars small">{hebel_html}</div>
 <p class="note">Quick Wins gemessen, Piloten als Potenzial mit Zielwert (nicht im Basisfall). 1 KE = 6 min × 58,5 €/h = 5,85 €.</p>
</section>
<section class="cols">
 <div>
  <h2>Was entschieden ist</h2>
  <ul>
   <li>W1: Priorität mit Fix K1 nachgerechnet. Go „≥ 10 Punkte“ hält nach 48 h (−14,1), beim Eingang nicht (−5,1).</li>
   <li>W17: 78 % automatisch hält mit Schwelle aus der Kalibrierung (77,7 / 79,6 %).</li>
   <li>W7: Olis Routing-Werte sind anders gemessen (Test 2018–2021, Endtext), nicht falsch.</li>
   <li>W30: Empfehlung „schlank starten, messen, mit Kontext ausbauen“, von Anja angenommen.</li>
  </ul>
 </div>
 <div>
  <h2>Was das Team noch entscheidet</h2>
  <ul>
   <li>Zustimmung zur Empfehlung zu W30 und zu den Euro-Annahmen (58,5 €/h, 6 min, 30 PT, 8 h Wartung).</li>
   <li>W25: Grobes Routing nur im Kundenkanal oder als Prüfhinweis.</li>
   <li>W26: Severity gegen die heutige Einstufung messen.</li>
   <li>W2: Kernzahl Severity (Stichprobe oder volle Menge).</li>
   <li>Lücken: C2 <code>v_severity</code>, C3 <code>demo</code>, Z1 <code>lessons</code>.</li>
  </ul>
 </div>
</section>
<section class="band light">
 <h2>So prüfst du</h2>
 <ol>
  <li><strong>Foliensatz</strong>: <a href="https://claude.ai/artifact/T8K5SxPxYXN1wus59sSXuX">Foliensatz Ticket-Triage · Entwurf Rolle A</a> (28 Folien im Stil der Vorlage, Quelle <code>praesentation/folien/</code>).</li>
  <li><strong>Story</strong>: die ganze Präsentation als Text zum Durchlesen, mit den Stellen, die den roten Faden gefährden.</li>
  <li><strong>Folieninhalte</strong>: je Folie Kernsatz, Inhalt, Grafik-Idee, Sprechernotiz, Zahlen-IDs, Quellen. Daraus entstehen die Folien.</li>
  <li>Jede blau unterstrichene ID öffnet ihre Zeile in <strong>Zahlen</strong>, mit Menge, Quelldatei und Status.</li>
  <li><strong>Business Case</strong> zeigt den Rechenweg; jede Zeile lässt sich mit dem Taschenrechner nachrechnen.</li>
  <li><strong>Widersprüche</strong> nennt Befund, Beleg, Wirkung und Adressat; unten die Fragen ans Team.</li>
 </ol>
 <p class="note">Stand 2026-12-17 · Branch <code>praesentation/rolle_a</code>, lokal, nicht gepusht. Erzeugt aus den Markdown-Dateien durch <code>praesentation/pruefseite/erzeuge.py</code>.</p>
</section>
"""
ansichten[0] = ("ueberblick", "Überblick", ueberblick)

nav = "".join(f'<a href="#{k}" data-v="{k}">{html.escape(n)}</a>' for k, n, _ in ansichten)
views = "".join(f'<main id="v-{k}" class="view" hidden>{c}</main>' for k, n, c in ansichten)

seite = f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Prüfseite Rolle A</title>
<meta name="claude:search" content="Prüfseite für die Präsentation zur KI-gestützten Ticket-Triage: Ergebnisse, Folieninhalte, Zahlentabelle mit Quellen, Business Case mit Break-even und Sensitivität, Widersprüche und Quellenverzeichnis. Man liest die Folienkerne, klickt Zahlen-IDs an und filtert die Zahlentabelle. Hellblaues Kopfband mit Balkendiagramm, darunter Reiter für die einzelnen Teile. Arbeitsstand, Review-Dokument, Faktencheck.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#0b1726);--ink:light-dark(#10223a,#e8f0f8);--sky:light-dark(#4fb3e8,#16466b);--sky2:light-dark(#e6f4fc,#112a42);--acc:#ff7a1a;--mut:light-dark(#4a5b70,#9fb2c6);--line:light-dark(#d5e3ee,#24405e);--sup:light-dark(#10223a,#9fd3f2)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
pre,.scroll{{overflow-x:auto}}code{{overflow-wrap:anywhere;font-size:.9em;background:var(--sky2);padding:0 .25em;border-radius:3px}}html{{scroll-padding-top:72px}}
h1,h2,h3,h4,h5{{font-family:Outfit,Inter,sans-serif;font-weight:600;line-height:1.15}}
h1{{font-size:clamp(30px,4.4vw,50px);line-height:1.05;margin:0 0 .4em}}
h2{{font-size:clamp(22px,2.6vw,30px);margin:1.6em 0 .5em}}h3{{font-size:21px;margin:1.4em 0 .4em}}h4{{font-size:18px}}
a{{color:inherit}}
header{{position:sticky;top:0;z-index:5;background:var(--ink);color:var(--bg)}}
header nav{{display:flex;gap:4px;overflow-x:auto;max-width:1240px;margin:auto;padding:8px 16px}}
header nav a{{flex:none;text-decoration:none;padding:10px 14px;border-radius:8px;font-weight:600;font-size:15px;min-height:44px;display:flex;align-items:center}}
header nav a[aria-current]{{background:var(--acc);color:#10223a}}
header nav a:focus-visible,button:focus-visible,input:focus-visible{{outline:3px solid var(--acc);outline-offset:2px}}
.view{{max-width:1240px;margin:auto;padding:0 16px 64px}}
#v-ueberblick{{max-width:none;padding:0}}
#v-ueberblick>section{{max-width:1240px;margin:auto;padding:8px 16px}}
.hero{{background:var(--sky);display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:32px;padding:40px max(16px,calc((100% - 1240px)/2 + 16px))}}
.hero .lead{{font-size:18px;max-width:60ch}}
.kpis{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-top:20px}}
.kpis b{{display:block;font:600 clamp(28px,3vw,38px)/1.1 Outfit,sans-serif}}.kpis span{{font-size:14px}}
.kpis div:first-child b{{color:light-dark(#10223a,#ffb37a)}}
.chart{{margin:0;background:var(--bg);border-radius:12px;padding:20px}}
figcaption{{font-weight:600;margin-bottom:12px}}
.bars{{position:relative;display:grid;gap:6px;font-size:14px}}
.bar{{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr);gap:10px;align-items:center;font-size:14px}}
.bt{{display:flex;align-items:center;gap:8px}}.bt b{{flex:none}}.bt i{{max-width:calc(100% - 4.5em)}}.bt i{{display:block;height:18px;background:var(--line);border-radius:3px}}
.bar.acc i{{background:var(--acc)}}.bar.sup i{{background:var(--sup)}}.bar.alt i{{background:repeating-linear-gradient(45deg,var(--line) 0 6px,transparent 6px 10px)}}
.bar.acc b{{color:light-dark(#c4520a,#ffb37a)}}
.vol{{position:absolute;top:-6px;bottom:-6px;left:calc(13em + 10px + (100% - 13em - 10px) * var(--vol) / 100%);border-left:2px dashed var(--ink)}}
.bars .vol{{left:calc(13em + 10px + (100% - 13em - 10px) * {vol_pos/100:.4f})}}
.vol span{{position:absolute;top:-22px;left:4px;font-size:12px;white-space:nowrap;font-weight:600}}
.bars{{padding-top:20px}}
.small .bar{{grid-template-columns:minmax(0,15em) minmax(0,1fr)}}
.note{{color:var(--mut);font-size:14px}}
.cols{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:32px}}
.band.light{{background:var(--sky2);border-radius:12px;margin-top:24px!important;padding:8px 24px 16px!important}}
table{{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0}}
th,td{{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--line)}}
th{{background:var(--sky2);font-weight:600}}
.story{{max-width:72ch;font-size:17px}}.story h3{{margin-top:2em}}.story>ol li{{margin-bottom:.6em}}
.datei{{border-top:4px solid var(--sky);margin-top:40px}}
.datei>h2{{font-size:15px;color:var(--mut);font-family:Inter,sans-serif;margin:.6em 0}}
.datei h3{{font-size:26px;margin-top:1.2em;padding-top:.6em;border-top:1px solid var(--line)}}
a.zid{{color:light-dark(#0d6fa8,#7cc8f2);text-decoration-thickness:1px;text-underline-offset:2px;white-space:nowrap}}
tr.hit{{background:light-dark(#fff1e5,#3a2410)}}
.filter{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:20px 0 4px}}
.filter input{{font-size:16px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);min-height:44px;flex:1 1 260px}}
.filter button{{font:inherit;min-height:44px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:var(--sky2);color:var(--ink);cursor:pointer}}
blockquote{{border-left:4px solid var(--acc);margin:12px 0;padding:4px 14px}}
@media(max-width:900px){{.hero,.cols{{grid-template-columns:minmax(0,1fr)}}}}
@media(max-width:600px){{.bar,.small .bar{{grid-template-columns:minmax(0,1fr)}}.vol{{display:none}}.kpis{{grid-template-columns:minmax(0,1fr)}}table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;font-weight:600}}.stack td:empty{{display:none}}}}
@media(prefers-reduced-motion:no-preference){{html{{scroll-behavior:smooth}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<header><nav aria-label="Teile">{nav}</nav></header>
{views}
<script>
{{
const V=[...document.querySelectorAll('.view')],N=[...document.querySelectorAll('header nav a')];
const zv=document.getElementById('v-zahlen');
const box=document.createElement('div');box.className='filter';
box.innerHTML='<input id="zq" type="search" placeholder="Zahlen filtern: ID, Wort oder Wert, z. B. BC- oder Severity" aria-label="Zahlen filtern"><button id="zx" type="button">Alle zeigen</button><span id="zn" class="note"></span>';
zv.prepend(box);
const q=document.getElementById('zq'),n=document.getElementById('zn');
const rows=()=>[...zv.querySelectorAll('tbody tr')];
function filt(s){{s=s.trim().toLowerCase();let k=0;for(const r of rows()){{const on=!s||r.textContent.toLowerCase().includes(s);r.hidden=!on;if(on)k++}}n.textContent=k+' Zeilen'}}
q.addEventListener('input',()=>filt(q.value));
document.getElementById('zx').addEventListener('click',()=>{{q.value='';filt('');for(const r of rows())r.classList.remove('hit')}});
function show(){{const h=location.hash.slice(1)||'ueberblick';const id=V.some(v=>v.id==='v-'+h)?h:'ueberblick';
 for(const v of V)v.hidden=v.id!=='v-'+id;for(const a of N)a.toggleAttribute('aria-current',a.dataset.v===id)}}
let keep=0;addEventListener('hashchange',()=>{{show();if(keep){{keep=0;return}}scrollTo(0,0)}});
document.addEventListener('click',e=>{{const a=e.target.closest('a.zid');if(!a)return;e.preventDefault();
 const id=a.dataset.id;if(location.hash!=='#zahlen'){{keep=1;location.hash='zahlen'}}show();q.value='';filt('');
 for(const r of rows())r.classList.toggle('hit',r.dataset.id===id);
 const r=document.getElementById('z-'+id);if(r)r.scrollIntoView({{block:'center'}})}});
show();filt('');
addEventListener('claude:export',e=>e.detail.setRows('#v-zahlen table',rows().map(r=>{{const c=r.cells;return{{ID:c[0]?.textContent,Aussage:c[1]?.textContent,Wert:c[2]?.textContent,Einheit:c[3]?.textContent,Menge:c[4]?.textContent,Quelle:c[5]?.textContent,Status:c[6]?.textContent,Folie:c[7]?.textContent}}}})));
}}
</script>
</body></html>
"""
OUT.write_text(seite, encoding="utf-8")
print(OUT, len(seite) // 1024, "KB", len(IDS), "IDs")
