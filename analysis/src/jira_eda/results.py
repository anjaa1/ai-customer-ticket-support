"""Einheitliches Ergebnisformat der Notebooks: Kennzahlen, Diagramme, Tabellen, Befunde.

Jedes Notebook erzeugt ein `Result` und speichert es als reports/results/<id>.json.
Der HTML-Bericht (report.py) liest nur diese Dateien. Diagramme sind schlichte Specs
(Form + Daten), damit Notebook (Plotly in Python) und Bericht (Plotly.js) dasselbe zeigen.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from .config import RESULTS

PROBLEMKLASSEN = {
    "P1": "Klassifikation", "P2": "Priorisierung", "P3": "Routing", "P4": "Manueller Aufwand",
    "P5": "Merkmale", "P6": "Wirtschaftlichkeit, Volumen", "P7": "Limitationen, Domänentransfer",
}


def de_numbers(text: str) -> str:
    """'1,142' → '1.142' und '7.6' → '7,6' (nur zwischen Ziffern, nicht in Datumsangaben)."""
    import re

    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "\x00", text)
    text = re.sub(r"(?<=\d)\.(?=\d)", ",", text)
    text = re.sub(r"(?<=\d)%", " %", text)
    return text.replace("\x00", ".")


def clean(v):
    """Macht numpy/pandas-Werte JSON-tauglich."""
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray, pd.Index, pd.Series)):
        return [clean(x) for x in list(v)]
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if math.isnan(v) or math.isinf(v) else round(float(v), 4)
    if isinstance(v, (pd.Timestamp,)):
        return v.isoformat()
    if v is pd.NA or v is pd.NaT:
        return None
    return v


@dataclass
class Result:
    id: str
    title: str
    crisp: str
    bezug: list[str]
    frage: str
    metrics: list[dict] = field(default_factory=list)
    charts: list[dict] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)
    befunde: list[dict] = field(default_factory=list)
    extra: dict = field(default_factory=dict)  # Rohdaten für interaktive Seiten (z. B. Business-Case-Rechner)

    def metric(self, key, label, value, unit="", note=""):
        self.metrics.append({"key": key, "label": label, "value": clean(value), "unit": unit, "note": note})
        return value

    def chart(self, id, title, kind, x, series, caption="", xlabel="", ylabel="", **opts):
        """kind: bar | barh | stacked | stackedh | line | heatmap | hist (x = Klassengrenzen)."""
        self.charts.append(clean({"id": f"{self.id}_{id}", "title": title, "kind": kind, "x": list(x),
                                  "series": series, "caption": caption, "xlabel": xlabel, "ylabel": ylabel,
                                  **opts}))

    def table(self, id, title, df: pd.DataFrame, caption="", max_rows=40):
        d = df.head(max_rows).reset_index() if df.index.name or isinstance(df.index, pd.MultiIndex) else df.head(max_rows)
        self.tables.append({"id": f"{self.id}_{id}", "title": title, "caption": caption,
                            "columns": [str(c) for c in d.columns], "rows": clean(d.values.tolist()),
                            "n_total": int(len(df))})

    def befund(self, text, klassen, art="Fakt"):
        """art: Fakt | Bewertung | Annahme | Offen. Zahlen aus f-Strings werden in deutsche Schreibweise umgesetzt."""
        self.befunde.append({"text": de_numbers(text), "klassen": klassen, "art": art})

    def save(self):
        self.extra = clean(self.extra)
        (RESULTS / f"{self.id}.json").write_text(json.dumps(asdict(self), ensure_ascii=False, indent=1),
                                                 encoding="utf-8")
        return self

    def show(self):
        """Darstellung im Notebook."""
        from IPython.display import HTML, Markdown, display

        display(Markdown(f"### Kennzahlen"))
        display(pd.DataFrame(self.metrics)[["label", "value", "unit", "note"]])
        for c in self.charts:
            display(Markdown(f"**{c['title']}** — {c.get('caption', '')}"))
            figure(c).show()
        for t in self.tables:
            display(Markdown(f"**{t['title']}** ({t['n_total']} Zeilen) — {t.get('caption', '')}"))
            display(pd.DataFrame(t["rows"], columns=t["columns"]))
        display(Markdown("### Befunde\n" + "\n".join(
            f"- **[{b['art']}; {', '.join(b['klassen'])}]** {b['text']}" for b in self.befunde)))


PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]


def figure(spec):
    """Spec → plotly.graph_objects.Figure (für die Notebooks)."""
    import plotly.graph_objects as go

    k, x = spec["kind"], spec["x"]
    fig = go.Figure()
    if k == "heatmap":
        s = spec["series"][0]
        fig.add_trace(go.Heatmap(z=s["z"], x=x, y=s["y"], colorscale="Blues"))
    else:
        for i, s in enumerate(spec["series"]):
            color = PALETTE[i % len(PALETTE)]
            if k in ("line",):
                fig.add_trace(go.Scatter(x=x, y=s["y"], name=s["name"], mode="lines", line=dict(width=2, color=color)))
            elif k in ("barh", "stackedh"):
                fig.add_trace(go.Bar(y=x, x=s["y"], name=s["name"], orientation="h", marker_color=color))
            else:
                fig.add_trace(go.Bar(x=x, y=s["y"], name=s["name"], marker_color=color))
        if k.startswith("stacked"):
            fig.update_layout(barmode="stack")
        if k in ("barh", "stackedh"):
            fig.update_yaxes(autorange="reversed")
    if spec.get("logy"):
        fig.update_yaxes(type="log") if k not in ("barh", "stackedh") else fig.update_xaxes(type="log")
    fig.update_layout(title=spec["title"], template="simple_white", height=420,
                      xaxis_title=spec.get("xlabel"), yaxis_title=spec.get("ylabel"))
    return fig


def load_all():
    out = {}
    for p in sorted(RESULTS.glob("[0-9][0-9]_*.json")):
        out[p.stem] = json.loads(p.read_text(encoding="utf-8"))
    return out
