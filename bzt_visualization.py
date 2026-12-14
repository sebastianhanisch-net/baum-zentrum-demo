"""Plotly-Abbildungen (alle Achsen fest, nichts zoombar): Baum mit Markierungen, Durchmesserweg für große Bäume, Anteile, Zeit, Zerlegung."""

from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import bzt_baeume as B
import bzt_constants as C
from bzt_evaluation import Instanz, sek, zahl


def marken_mitten(m) -> list[dict]:
    """Die drei Markierungen der Experimente 1 und 3: Zentrum (Raute), Median (Quadrat), Zentroid nach Knotenzahl (Kreis)."""
    return [
        {"menge": m.zentrum.menge, "name": "Zentrum", "symbol": "diamond-open", "farbe": C.COLOR_ZENTRUM, "groesse": 26},
        {"menge": m.median.menge, "name": "Median", "symbol": "square-open", "farbe": C.COLOR_MEDIAN, "groesse": 20},
        {"menge": m.zentroid.menge, "name": "Zentroid (Knotenzahl)", "symbol": "circle-open", "farbe": C.COLOR_ZENTROID, "groesse": 14},
    ]


def _layout_fest(fig: go.Figure, hoehe: int, titel: str | None = None) -> go.Figure:
    fig.update_layout(
        height=hoehe, margin=dict(l=10, r=10, t=30 if titel else 10, b=10), showlegend=True, title=titel,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0), plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    return fig


def baum_koordinaten(adj, wurzel: int) -> tuple[list[float], list[float]]:
    """Tiefe senkrecht (jede Kante eine Stufe), Blätter von links nach rechts in Reihenfolge des Tiefendurchlaufs, innere Knoten über der Mitte ihrer Kinder."""
    n = len(adj)
    g = B.wurzeln(adj, wurzel)
    kinder: list[list[int]] = [[] for _ in range(n)]
    for u in g.order[1:]:
        kinder[g.par[u]].append(u)
    tiefe = [0] * n
    for u in g.order[1:]:
        tiefe[u] = tiefe[g.par[u]] + 1
    x = [0.0] * n
    naechstes = 0
    stapel = [wurzel]
    vor = []
    while stapel:
        u = stapel.pop()
        vor.append(u)
        stapel.extend(reversed(kinder[u]))
    for u in vor:
        if not kinder[u]:
            x[u] = float(naechstes)
            naechstes += 1
    for u in reversed(vor):
        if kinder[u]:
            x[u] = sum(x[c] for c in kinder[u]) / len(kinder[u])
    return x, [-float(t) for t in tiefe]


def build_baum(inst: Instanz, adj, wurzel: int, marken: list[dict]) -> go.Figure:
    """Baum mit Markierungen. Knotengröße folgt dem Bedarf, wenn die Bedarfe verschieden sind; Namen und Längen ab n > 30 weggelassen."""
    n = inst.n
    x, y = baum_koordinaten(adj, wurzel)
    fig = go.Figure()
    ex, ey = [], []
    for u, v, _ in inst.kanten:
        ex += [x[u], x[v], None]
        ey += [y[u], y[v], None]
    fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color=C.COLOR_KANTE, width=1.5), hoverinfo="skip", showlegend=False))
    wmax = max(inst.w)
    groessen = [8 + 10 * w / wmax for w in inst.w] if not inst.gleiche_gewichte else [10] * n
    klein = n <= 30
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="markers+text" if klein else "markers", text=list(inst.namen) if klein else None, textposition="bottom center",
        marker=dict(size=groessen, color=C.COLOR_KNOTEN, line=dict(width=0)), hovertext=[f"{inst.namen[v]} (Bedarf {inst.w[v]})" for v in range(n)],
        hoverinfo="text", showlegend=False))
    if klein and not inst.gleiche_laengen:
        for u, v, l in inst.kanten:
            fig.add_annotation(x=(x[u] + x[v]) / 2, y=(y[u] + y[v]) / 2, text=str(l), showarrow=False, bgcolor="rgba(255,255,255,0.88)",
                               font=dict(size=10, color="#333"))
    for mk in marken:
        v = sorted(mk["menge"])
        fig.add_trace(go.Scatter(
            x=[x[i] for i in v], y=[y[i] for i in v], mode="markers", name=mk["name"], hoverinfo="skip",
            marker=dict(symbol=mk["symbol"], size=mk["groesse"], color=mk["farbe"], line=dict(width=3, color=mk["farbe"]))))
    hoehe = int(min(520, max(300, 120 + 40 * (-min(y)))))
    return _layout_fest(fig, hoehe)


def build_weg(inst: Instanz, m, marken: list[dict]) -> go.Figure:
    """Für große Bäume: der Durchmesserweg waagerecht (x = Abstand vom einen Ende), Markierungen außerhalb des Wegs hängen im Abstand ihrer Kanten darunter."""
    adj = m.adj
    z = m.zentrum
    g = B.wurzeln(adj, z.a)
    weg = [z.b]
    while weg[-1] != z.a:
        weg.append(g.par[weg[-1]])
    weg.reverse()
    auf_weg = {v: i for i, v in enumerate(weg)}
    # nächster Wegknoten und Abstand in Kanten für jeden Knoten
    quelle = {v: v for v in weg}
    hop = {v: 0 for v in weg}
    front = list(weg)
    for u in front:
        for v, _ in adj[u]:
            if v not in hop:
                hop[v] = hop[u] + 1
                quelle[v] = quelle[u]
                front.append(v)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[z.d_a[v] for v in weg], y=[0] * len(weg), mode="lines+markers", line=dict(color=C.COLOR_KANTE, width=2),
                             marker=dict(size=5, color=C.COLOR_KNOTEN), name="Durchmesserweg", hoverinfo="skip"))
    tiefste = 0
    for mk in marken:
        punkte = sorted(mk["menge"])
        xs = [z.d_a[quelle[v]] for v in punkte]
        ys = [-float(hop[v]) for v in punkte]
        tiefste = max(tiefste, max(hop[v] for v in punkte))
        for v, xv, yv in zip(punkte, xs, ys):
            if v not in auf_weg:
                fig.add_trace(go.Scatter(x=[xv, xv], y=[0, yv], mode="lines", line=dict(color=mk["farbe"], dash="dot", width=1), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers", name=mk["name"], hovertext=[f"Knoten {v}: {hop[v]} Kanten vom Durchmesserweg" for v in punkte],
                                 hoverinfo="text", marker=dict(symbol=mk["symbol"], size=mk["groesse"], color=mk["farbe"], line=dict(width=3, color=mk["farbe"]))))
    fig = _layout_fest(fig, 260 + 14 * min(tiefste, 10))
    return fig


def build_anteile(zellen: list[dict]) -> go.Figure:
    """Anteil der Bäume ohne gemeinsamen Knoten von Zentrum und Zentroid: je Modell eine Balkenreihe über n (Bedarfe 1, Längen 1), Fehlerbalken = SE."""
    from bzt_auswertung import MODELLE

    fig = go.Figure()
    ns = sorted({z["n"] for z in zellen if z["lmax"] == 1 and z["wmax"] == 1})
    for i, modell in enumerate(MODELLE):
        reihe = {z["n"]: z for z in zellen if z["modell"] == modell and z["lmax"] == 1 and z["wmax"] == 1}
        fig.add_trace(go.Bar(
            x=[f"n = {zahl(n)}" for n in ns], y=[reihe[n]["anteil"] for n in ns], name=modell, marker_color=C.COLOR_BALKEN[i],
            error_y=dict(type="data", array=[reihe[n]["anteil_se"] for n in ns], visible=True),
            hovertext=[f"{zahl(reihe[n]['baeume'])} Bäume" for n in ns], hoverinfo="text+y"))
    fig.update_layout(barmode="group", height=340, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
                      yaxis=dict(range=[0, 1.05], title="Anteil ohne gemeinsamen Knoten", fixedrange=True), xaxis=dict(fixedrange=True))
    return fig


def build_zeit(linear: list[dict], loeser: list[dict]) -> go.Figure:
    """Wanduhrzeit (Median, beide Achsen logarithmisch) der sechs Verfahren über n. Ein Zeitlimit-Lauf ist als Kreuz markiert."""
    fig = go.Figure()
    reihen = [("linear_s", "linear (Umwurzeln)", linear, C.COLOR_BALKEN[2]), ("python_s", "Alle-Paare, Python", linear, C.COLOR_BALKEN[1]),
              ("scipy_s", "Alle-Paare, scipy", linear, C.COLOR_BALKEN[0]), ("lp_ds_s", "LP (Simplex)", loeser, C.COLOR_BALKEN[3]),
              ("lp_ipm_s", "LP (Innere Punkte)", loeser, "#8c6bb1"), ("mip_s", "Standard-MIP", loeser, "#c0392b")]
    for key, name, quelle, farbe in reihen:
        symbole = ["x" if (key == "mip_s" and r["mip_limit"] > 0) else "circle" for r in quelle]
        fig.add_trace(go.Scatter(x=[r["n"] for r in quelle], y=[r[key] for r in quelle], mode="lines+markers", name=name, line=dict(color=farbe),
                                 marker=dict(symbol=symbole, size=9), hovertext=[sek(r[key]) for r in quelle], hoverinfo="text"))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
                      xaxis=dict(type="log", title="Knoten n", fixedrange=True), yaxis=dict(type="log", title="Sekunden (Wanduhr)", fixedrange=True))
    return fig


def build_zerlegung(zellen: list[dict]) -> go.Figure:
    """Mittlere Ebenenzahl der Zentroid-Zerlegung und mittlere größte Zahl leichter Kanten, je geteilt durch ihre Schranke (1 = Schranke erreicht)."""
    from bzt_auswertung import MODELLE

    fig = make_subplots(rows=1, cols=2, subplot_titles=("Ebenen ÷ Schranke", "leichte Kanten ÷ Schranke"), horizontal_spacing=0.08)
    ns = sorted({z["n"] for z in zellen})
    for i, modell in enumerate(MODELLE):
        reihe = {z["n"]: z for z in zellen if z["modell"] == modell}
        for col, (mu, schranke) in enumerate((("ebenen_mittel", "schranke_ebenen"), ("leicht_mittel", "schranke_leicht")), start=1):
            fig.add_trace(go.Bar(x=[f"n = {zahl(n)}" for n in ns], y=[reihe[n][mu] / reihe[n][schranke] for n in ns], name=modell, marker_color=C.COLOR_BALKEN[i],
                                 showlegend=(col == 1), legendgroup=modell), row=1, col=col)
    fig.update_layout(barmode="group", height=320, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.08, x=0))
    fig.update_yaxes(range=[0, 1.05], fixedrange=True)
    fig.update_xaxes(fixedrange=True)
    return fig
