"""Zentroid: ein Knoten, nach dessen Entfernen jede Restkomponente höchstens die Hälfte hat.

Ohne Gewichte zählt die Knotenzahl (Komponente <= n/2: „höchstens“, damit bei n = 2 beide Knoten Zentroid sind). Mit Gewichten gilt
dasselbe für das Gewicht (Komponente <= W/2, Goldman-Kriterium): das gewichtete Zentroid ist der Median."""

from __future__ import annotations

from typing import NamedTuple

from bzt_baeume import Gewurzelt


class Zentroid(NamedTuple):
    groesste: list  # größte Restkomponente nach Entfernen jedes Knotens (Knotenzahl oder Gewicht)
    menge: frozenset  # Knoten mit 2 * größte <= Gesamt
    gesamt: int  # n bzw. W


def zentroid(g: Gewurzelt, gewichte=None) -> Zentroid:
    """Zentroid nach Knotenzahl (gewichte=None) oder gewichtetes Zentroid. Gesamtgewicht 0 ist nicht erlaubt."""
    n = len(g.order)
    teil = [1] * n if gewichte is None else list(gewichte)
    for u in reversed(g.order[1:]):
        teil[g.par[u]] += teil[u]
    gesamt = teil[0]
    if gesamt <= 0:
        raise ValueError("Gesamtgewicht muss positiv sein")
    mx = [0] * n
    for u in g.order[1:]:
        p = g.par[u]
        if teil[u] > mx[p]:
            mx[p] = teil[u]
        mx[u] = gesamt - teil[u]  # der Rest oberhalb von u (die Kinder von u kommen später dazu, falls größer)
    return Zentroid(mx, frozenset(v for v in range(n) if 2 * mx[v] <= gesamt), gesamt)
