"""Business Case Rolle A (Schritt 5): Nutzen der 3 Quick Wins in Euro, laufende Kosten, Break-even, Sensitivität.

Reine Arithmetik, keine Daten. Jede Eingangsgröße trägt die Zahlen-ID aus praesentation/zahlen.md
oder ist als Annahme gekennzeichnet. Ausgabe: business_case.json im selben Ordner.

Start vom Repo-Ordner:  spike/.venv/Scripts/python.exe praesentation/nachrechnung/business_case.py
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "business_case.json"

# ---------- gemessene Raten (zahlen.md) ----------
VOLUMEN = 1106                 # IST-VOLUMEN, Tickets/Monat
ANTEIL_BUG = 0.471             # IST-BUG-ANTEIL
FAMILIE_JE100 = 3.88           # IST-FAMILIE, Familienwechsel je 100 Tickets
DUPLIKAT_JE100 = 3.9           # IST-DUPLIKAT
ROUT_AUTO = 0.775              # ROUT-GROB-AUTO (Schwelle auf Test gewählt, W17)
ROUT_RICHTIG = 0.876           # ROUT-GROB-AUTO-RICHTIG (richtig unter den automatisch entschiedenen, Schwelle 0,725)
DUP_TOP5 = 0.552               # DUP-TOP5
SEV_ANTEIL_BUGS = 4020 / 5103  # SEV-TRAIN / D1 Test: Bugs mit Severity-Label im Test 2021
KOMP_JE100 = 40.2              # IST-KOMP (nur Potenzial)
KOMP_ZIEL_TOP1 = 0.65          # PILOT-KOMP-GO (Zielwert, Annahme D3)

# Severity in KE je 100 Bugs: Mehrheitsregel minus K4 kostenoptimal (C1-Szenarien, Schritt 3)
SEV = json.loads((OUT.parent / "c1_sensitivitaet_voll.json").read_text(encoding="utf-8"))
SEV_S = {r["name"]: r["baseline"] - r["k4_kostenoptimal"] for r in SEV["szenarien"]}

# ---------- Euro-Sätze und Annahmen ----------
BASIS = {
    "stundensatz": 58.5,       # Q3 Destatis, Abschnitt J, 2025, Arbeitskosten je geleistete Stunde (keine Vollkosten)
    "min_eingriff": 6.0,       # Annahme (Notebook 12, Spanne 3–15): Minuten je manuellem Triage-Eingriff
    "min_duplikat": 10.0,      # Annahme (Notebook 12, Spanne 5–20): Minuten je Duplikat, das erst später auffällt
    "min_vorschlag": 0.1,      # Annahme: Minuten je Ticket, um die Top-5-Vorschläge anzusehen (6 s; Spanne 0–0,3)
    "min_ke": 6.0,             # Annahme: 1 KE = eine menschliche Severity-Prüfung = min_eingriff (C1: c_H = 1 KE)
    "vm_monat": 35.99,         # Q19 Hetzner CPX32, €/Monat zzgl. USt.
    "wartung_h_monat": 8.0,    # Annahme: Monitoring, Nachtraining, Fehleranalyse (Spanne 4–16 h)
    "einmal_pt": 60.0,         # Annahme: Integration, Schattenbetrieb, Schulung in Personentagen (Spanne 30–120)
    "h_je_pt": 8.0,
    "abschreibung_monate": 36, # Notebook 12
}


def rechne(a: dict, sev_ke_je100: float, mit_severity: bool = True, volumen: float = VOLUMEN) -> dict:
    eur_min = a["stundensatz"] / 60
    # Minuten je Ticket, jeder Hebel nur auf seinem Feld
    rout_min = FAMILIE_JE100 / 100 * ROUT_AUTO * ROUT_RICHTIG * a["min_eingriff"]
    dup_min = DUPLIKAT_JE100 / 100 * DUP_TOP5 * a["min_duplikat"] - a["min_vorschlag"]
    sev_ke = ANTEIL_BUG * SEV_ANTEIL_BUGS * sev_ke_je100 / 100 if mit_severity else 0.0
    sev_eur = sev_ke * a["min_ke"] * eur_min
    nutzen_ticket = (rout_min + dup_min) * eur_min + sev_eur
    fix = a["vm_monat"] + a["wartung_h_monat"] * a["stundensatz"] + a["einmal_pt"] * a["h_je_pt"] * a["stundensatz"] / a["abschreibung_monate"]
    be = fix / nutzen_ticket if nutzen_ticket > 0 else float("inf")
    return {
        "nutzen_je_ticket_eur": round(nutzen_ticket, 3),
        "hebel_je_ticket_eur": {"grobes_routing": round(rout_min * eur_min, 3), "aehnliche_tickets": round(dup_min * eur_min, 3),
                                "severity_pruefliste": round(sev_eur, 3)},
        "nutzen_monat_eur": round(nutzen_ticket * volumen),
        "laufende_kosten_monat_eur": round(fix),
        "kosten_aufteilung_monat_eur": {"betrieb_vm": round(a["vm_monat"], 2), "wartung": round(a["wartung_h_monat"] * a["stundensatz"]),
                                        "einmalkosten_abgeschrieben": round(a["einmal_pt"] * a["h_je_pt"] * a["stundensatz"] / a["abschreibung_monate"])},
        "einmalkosten_eur": round(a["einmal_pt"] * a["h_je_pt"] * a["stundensatz"]),
        "netto_monat_eur": round(nutzen_ticket * volumen - fix),
        "break_even_tickets_monat": round(be) if be != float("inf") else None,
    }


def variiere(**k):
    return BASIS | k


s0 = SEV_S["S0_Original"]
schlecht = min(SEV_S, key=SEV_S.get)
out = {
    "hinweis": "Euro je Monat bei 1.106 Tickets; Severity in KE aus C1 (volle Testmenge) mit 1 KE = eine Prüfung; Annahmen siehe business_case_rechnung.md",
    "severity_ke_je_100_bugs": {k: round(v, 2) for k, v in SEV_S.items()},
    "basisfall": rechne(BASIS, s0),
    "basisfall_ohne_severity": rechne(BASIS, s0, mit_severity=False),
    "sensitivitaet": {
        "saetze_halb": rechne(variiere(stundensatz=BASIS["stundensatz"] / 2), s0),
        "saetze_doppelt": rechne(variiere(stundensatz=BASIS["stundensatz"] * 2), s0),
        "minuten_halb": rechne(variiere(min_eingriff=3.0, min_duplikat=5.0, min_ke=3.0), s0),
        "minuten_doppelt": rechne(variiere(min_eingriff=12.0, min_duplikat=20.0, min_ke=12.0), s0),
        "kosten_halb": rechne(variiere(vm_monat=BASIS["vm_monat"] / 2, wartung_h_monat=4.0, einmal_pt=30.0), s0),
        "kosten_doppelt": rechne(variiere(vm_monat=BASIS["vm_monat"] * 2, wartung_h_monat=16.0, einmal_pt=120.0), s0),
        f"c1_ungünstigstes_szenario_{schlecht}": rechne(BASIS, SEV_S[schlecht]),
        "vorschlag_ansehen_0_3_min": rechne(variiere(min_vorschlag=0.3), s0),
        "vorschlag_ansehen_0_min": rechne(variiere(min_vorschlag=0.0), s0),
    },
    "potenzial_pilot_komponente": {
        "hinweis": "nur Potenzial, nicht im Basisfall: Zielwert Top-1 65 % (Annahme D3) auf 40,2 Komponenten-Korrekturen je 100 Tickets",
        "nutzen_je_ticket_eur": round(KOMP_JE100 / 100 * KOMP_ZIEL_TOP1 * BASIS["min_eingriff"] * BASIS["stundensatz"] / 60, 3),
        "nutzen_monat_eur": round(KOMP_JE100 / 100 * KOMP_ZIEL_TOP1 * BASIS["min_eingriff"] * BASIS["stundensatz"] / 60 * VOLUMEN),
    },
}
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(out, indent=1, ensure_ascii=False))

# ---------- Ergänzung: Potenzial der Piloten und Abgleich mit Notebook 12 ----------
PRIO_KE_JE100 = 14.1           # PRIO-48H-DIFF (korrigiert), Text + Kontext 48 h gegen nur Text, je 100 Bugs
a = BASIS
eur_min = a["stundensatz"] / 60
komp = KOMP_JE100 / 100 * KOMP_ZIEL_TOP1 * a["min_eingriff"] * eur_min
prio = ANTEIL_BUG * PRIO_KE_JE100 / 100 * a["min_ke"] * eur_min
b = out["basisfall"]
fix = b["laufende_kosten_monat_eur"]
out["potenzial_pilot_prioritaet"] = {
    "hinweis": "nur Potenzial: 14,1 KE je 100 Bugs (PRIO-48H-DIFF, korrigiert), 1 KE = eine Prüfung; Vergleich gegen Text-Modell, nicht gegen heute",
    "nutzen_je_ticket_eur": round(prio, 3), "nutzen_monat_eur": round(prio * VOLUMEN)}
for name, extra in [("mit_pilot_komponente", komp), ("mit_beiden_piloten", komp + prio)]:
    n = b["nutzen_je_ticket_eur"] + extra
    out[name] = {"hinweis": "Annahme: gleiche laufende Kosten wie Basisfall (gleiche VM, gleiche Wartung); Pilot erreicht sein Go-Kriterium",
                 "nutzen_je_ticket_eur": round(n, 3), "nutzen_monat_eur": round(n * VOLUMEN), "netto_monat_eur": round(n * VOLUMEN - fix),
                 "break_even_tickets_monat": round(fix / n)}
# Notebook 12: 60 % aller 67,2 Eingriffe, 30 % der 9,6 Rückfragen, 50 % der 3,9 Duplikate; 65 €/h; 1.500 €/Monat + 30.000 €/36
alt = {"triage": 0.672 * 0.60 * 6, "rueckfrage": 0.096 * 0.30 * 15, "duplikat": 0.039 * 0.50 * 10}
out["abgleich_notebook_12"] = {
    "nutzen_je_ticket_eur": {k: round(v / 60 * 65, 2) for k, v in alt.items()} | {"summe": round(sum(alt.values()) / 60 * 65, 2)},
    "fixkosten_monat_eur": round(1500 + 30000 / 36), "variable_kosten_je_ticket_eur": 0.02,
    "break_even_tickets_monat": round((1500 + 30000 / 36) / (sum(alt.values()) / 60 * 65 - 0.02))}
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: out[k] for k in ["potenzial_pilot_prioritaet", "mit_pilot_komponente", "mit_beiden_piloten", "abgleich_notebook_12"]}, indent=1, ensure_ascii=False))

# ---------- Empfehlung (2026-12-17): schlanke Einführung, wirtschaftliches Go ----------
schlank = variiere(einmal_pt=30.0)
out["empfehlung_schlank_30pt"] = rechne(schlank, s0)


def be_bei_minuten(x: float) -> float:
    r = rechne(variiere(einmal_pt=30.0, min_eingriff=x, min_ke=x, min_duplikat=x * 10 / 6), s0)
    return r["break_even_tickets_monat"] or float("inf")


lo, hi = 0.5, 30.0
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if be_bei_minuten(mid) > VOLUMEN else (lo, mid)
out["go_mindestminuten_je_eingriff"] = {
    "hinweis": "Minuten je Eingriff (Severity-Prüfung gleich, Duplikat × 10/6), ab denen der Break-even bei 30 PT Einführung unter 1.106 Tickets/Monat liegt",
    "minuten": round(hi, 1)}
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: out[k] for k in ["empfehlung_schlank_30pt", "go_mindestminuten_je_eingriff"]}, indent=1, ensure_ascii=False))

# ---------- 2026-12-20: Severity verworfen (W26, sev_ist_einstufung/sev_ist_nach_rolle) ----------
# Gegen die Einstufung beim Anlegen ist K4 schlechter (4,3 gegen 33,1 je 100 Bugs) -> kein Severity-Hebel.
def ohne(a): return rechne(a, s0, mit_severity=False)
o = {}
for name, a in [("60pt", BASIS), ("30pt", variiere(einmal_pt=30.0))]:
    r = ohne(a); n = r["nutzen_je_ticket_eur"]; fix = r["laufende_kosten_monat_eur"]
    o[name] = {"quick_wins": r}
    for pn, extra in [("mit_pilot_komponente", komp), ("mit_beiden_piloten", komp + prio)]:
        m = n + extra
        o[name][pn] = {"nutzen_monat_eur": round(m * VOLUMEN), "netto_monat_eur": round(m * VOLUMEN - fix),
                       "break_even_tickets_monat": round(fix / m)}
o["sensitivitaet_30pt_quick_wins"] = {
    "minuten_doppelt": ohne(variiere(einmal_pt=30.0, min_eingriff=12.0, min_duplikat=20.0)),
    "kosten_halb": ohne(variiere(vm_monat=BASIS["vm_monat"] / 2, wartung_h_monat=4.0, einmal_pt=30.0)),
    "wartung_4h": ohne(variiere(einmal_pt=30.0, wartung_h_monat=4.0)),
}
def be_ohne_kmp(x):
    a = variiere(einmal_pt=30.0, min_eingriff=x, min_duplikat=x * 10 / 6)
    r = ohne(a); m = r["nutzen_je_ticket_eur"] + KOMP_JE100 / 100 * KOMP_ZIEL_TOP1 * x * a["stundensatz"] / 60
    return r["laufende_kosten_monat_eur"] / m
lo, hi = 0.5, 60.0
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if be_ohne_kmp(mid) > VOLUMEN else (lo, mid)
o["go_mindestminuten_mit_komponente_30pt"] = round(hi, 1)
out["ohne_severity"] = o
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(o, indent=1, ensure_ascii=False))
