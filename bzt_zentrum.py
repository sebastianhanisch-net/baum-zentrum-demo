"""Zentrum (Jordan-Zentrum), Durchmesser und absolutes Zentrum: drei Durchläufe 0 -> a -> b, Exzentrizität = max(d_a, d_b)."""

from __future__ import annotations

from fractions import Fraction
from typing import NamedTuple

from bzt_baeume import abstaende


class Zentrum(NamedTuple):
    ecc: list[int]  # Exzentrizität jedes Knotens: größter Abstand zu einem Knoten
    durchmesser: int  # D
    menge: frozenset  # Knoten mit kleinster Exzentrizität (ein oder zwei)
    radius: int  # kleinste Exzentrizität (Knotenzentrum)
    a: int  # ein Ende des Durchmessers
    b: int  # das andere Ende
    d_a: list[int]  # Abstände von a (für das absolute Zentrum)


def zentrum(adj) -> Zentrum:
    """Zentrum nach dem Doppeldurchlauf: a = fernster Knoten von Knoten 0, b = fernster von a, ecc(v) = max(d(v, a), d(v, b)).

    Gleichstand beim fernsten Knoten: der kleinste Index; die Mengen und Durchmesser hängen davon nicht ab."""
    d0 = abstaende(adj, 0)
    a = max(range(len(adj)), key=lambda v: (d0[v], -v))
    da = abstaende(adj, a)
    b = max(range(len(adj)), key=lambda v: (da[v], -v))
    db = abstaende(adj, b)
    ecc = [x if x > y else y for x, y in zip(da, db)]
    rad = min(ecc)
    return Zentrum(ecc, da[b], frozenset(v for v, e in enumerate(ecc) if e == rad), rad, a, b, da)


def absolutes_zentrum(adj, z: Zentrum):
    """Absolutes Zentrum (ein Punkt darf auf einer Kante liegen): Radius D/2, Punkt auf dem Durchmesserweg im Abstand D/2 von a.

    Rückgabe (u, v, t, radius): der Punkt liegt auf der Kante u-v im Abstand t (Bruch, 0 <= t < Länge) von u; t = 0 heißt „im Knoten u“."""
    n = len(adj)
    par = [-1] * n
    d = [-1] * n
    d[z.a] = 0
    stapel = [z.a]
    while stapel:
        u = stapel.pop()
        for v, l in adj[u]:
            if d[v] < 0:
                d[v] = d[u] + l
                par[v] = u
                stapel.append(v)
    weg = [z.b]
    while weg[-1] != z.a:
        weg.append(par[weg[-1]])
    weg.reverse()  # a ... b
    halb = Fraction(z.durchmesser, 2)
    for u, v in zip(weg, weg[1:]):
        if d[v] > halb:
            return u, v, halb - d[u], halb
    return z.b, z.b, Fraction(0), halb  # n = 1
