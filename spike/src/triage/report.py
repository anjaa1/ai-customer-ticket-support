"""Fasst alle Ergebnisse zusammen: /work/results/zusammenfassung.json und .md.

Vergleichsbasis ist die Stichprobe (1.000 Test-Tickets je Aufgabe), auf der alle Verfahren laufen.
Aufruf:  python -m triage.report
"""
from __future__ import annotations

import json

from . import config as C
from .run import PLAN


def esk(r, s=0.9):
    e = next((x for x in r.get("eskalation_nach_scaling", r.get("eskalation", [])) if x["schwelle"] == s), None)
    return e or {}


def row(task, method, res):
    r = res.get("stichprobe") or {}
    if not r:
        return None
    k = r.get("kosten", {})
    d = r.get("dringend") or {}
    d5 = next((x for x in d.get("nach_anteil_markiert", []) if x["markiert_%"] == 5.0), {})
    e = esk(r)
    full = res.get("test") or {}
    return {
        "aufgabe": task, "verfahren": method, "n": r.get("n_test"),
        "macro_f1": r.get("macro_f1"), "accuracy": r.get("accuracy"), "top3": r.get("top3"),
        "macro_f1_ganzer_test": full.get("macro_f1"),
        "ece": r["kalibrierung"].get("ece"), "ece_scaling": r["kalibrierung"].get("ece_nach_scaling"),
        "auroc_konfidenz": r["kalibrierung"].get("auroc_konfidenz"),
        "kosten_mehrheit": r.get("kosten_mehrheit_je_100"), "kosten_modell": k.get("kosten_je_100_wahrscheinlichste_klasse"),
        "kosten_optimal": k.get("kosten_je_100_kostenoptimal"), "kosten_mit_mensch": k.get("kosten_je_100_mit_mensch"),
        "an_mensch_%": k.get("an_mensch_%"),
        "auto_%_bei_0_9": e.get("automatisch_%"), "treffer_auto_%_bei_0_9": e.get("trefferquote_automatisch_%"),
        "esk_berechtigt_%_bei_0_9": e.get("davon_berechtigt_%"), "verpasst_je_100_bei_0_9": e.get("verpasste_fehler_je_100"),
        "dringend_auroc": d.get("auroc"), "dringend_precision_5%": d5.get("berechtigt_precision_%"),
        "dringend_recall_5%": d5.get("erkannt_recall_%"),
        "ms_je_ticket": res.get("laufzeit", {}).get("ms_je_ticket"), "fit_s": res.get("laufzeit", {}).get("fit_s"),
        "fehlgeschlagen": res.get("info", {}).get("fehlgeschlagen"),
    }


def main():
    rows, missing, e3 = [], [], []
    for t, methods in PLAN.items():
        for m in methods:
            p = C.RESULTS / t / f"{m}.json"
            if not p.exists():
                missing.append(f"{t}/{m}"); continue
            r = row(t, m, json.loads(p.read_text(encoding="utf-8")))
            if r: rows.append(r)
    for p in sorted((C.RESULTS / "E3").glob("*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        e3.append({"verfahren": j["method"], **j["alle"], "laufzeit_s": j.get("laufzeit_s")})
    out = {"klassifikation": rows, "duplikate": e3, "offen": missing}
    (C.RESULTS / "zusammenfassung.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["# Spike-Ergebnisse (Stichprobe je 1.000 Test-Tickets)", ""]
    for t in PLAN:
        rs = [r for r in rows if r["aufgabe"] == t]
        if not rs: continue
        lines += [f"## {t}", "", "| Verfahren | Macro-F1 | Acc | Top-3 | ECE→Scaling | Kosten Mehrheit/Modell/optimal/Mensch | auto@0,9 (Treffer) | dringend AUROC | ms/Ticket |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            lines.append(f"| {r['verfahren']} | {r['macro_f1']} | {r['accuracy']} | {r['top3'] or '–'} | {r['ece']}→{r['ece_scaling']} | "
                         f"{r['kosten_mehrheit']}/{r['kosten_modell']}/{r['kosten_optimal']}/{r['kosten_mit_mensch']} | "
                         f"{r['auto_%_bei_0_9']} % ({r['treffer_auto_%_bei_0_9']} %) | {r['dringend_auroc'] or '–'} | {r['ms_je_ticket']} |")
        lines.append("")
    if e3:
        lines += ["## E3 Duplikate", "", "| Verfahren | R@1 | R@5 | R@10 | R@50 | MRR | Top-1 trennt (AUROC) |", "|---|---|---|---|---|---|---|"]
        for r in e3:
            lines.append(f"| {r['verfahren']} | {r['recall@1']} | {r['recall@5']} | {r['recall@10']} | {r['recall@50']} | {r['mrr']} | {r.get('top1_score_trennt_auroc', '–')} |")
    lines += ["", f"Offen: {', '.join(missing) or '–'}"]
    (C.RESULTS / "zusammenfassung.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
