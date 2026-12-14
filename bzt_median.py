"""Median (Goldman, 1-Median) durch Umwurzeln: kleinste gewichtete Abstandssumme S(v) = sum_u w_u d(v, u), in zwei Durchläufen.

Schrittformel für eine Kante (Vater a, Kind c, Länge l):  S(c) = S(a) + l * (W - 2 * W_c),  W_c = Gewicht des Teilbaums von c.
Die Subtraktion ist erlaubt, weil die Summe umkehrbar ist (bei Maximum oder Faltungen wäre ein Ausschluss des Kindes nötig)."""

from __future__ import annotations

from typing import NamedTuple

from bzt_baeume import Gewurzelt


class Median(NamedTuple):
    S: list[int]  # Abstandssumme jedes Knotens
    menge: frozenset  # Knoten mit kleinster Abstandssumme
    wert: int  # kleinste Abstandssumme
    teil: list[int]  # Gewicht des Teilbaums jedes Knotens (Wurzel 0)
    gesamt: int  # W


def median(g: Gewurzelt, w) -> Median:
    n = len(g.order)
    teil = list(w)
    for u in reversed(g.order[1:]):
        teil[g.par[u]] += teil[u]
    W = teil[0]
    tiefe = [0] * n
    for u in g.order[1:]:
        tiefe[u] = tiefe[g.par[u]] + g.pl[u]
    S = [0] * n
    S[0] = sum(wi * ti for wi, ti in zip(w, tiefe))
    for u in g.order[1:]:
        S[u] = S[g.par[u]] + g.pl[u] * (W - 2 * teil[u])
    kleinste = min(S)
    return Median(S, frozenset(v for v, s in enumerate(S) if s == kleinste), kleinste, teil, W)
