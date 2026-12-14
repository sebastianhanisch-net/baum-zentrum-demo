"""Bäume erzeugen und durchlaufen: Erzeuger der acht Baumformen, Kantenlängen, Knotengewichte, Durchläufe.

Ein Baum ist eine Liste von Kanten (u, v, l) mit Knoten 0..n-1 und ganzzahligen Längen l >= 1. Knotengewichte sind eine eigene Liste.
Zufall nur über einen übergebenen SplitMix64 (`bzt_rng`). Zählweise der Zufallsbäume (immer mitnennen):
  gleichverteilt = unter allen n^(n-2) beschrifteten Bäumen gleichverteilt (Prüfer-Folge),
  rekursiv       = Knoten i hängt an einem unter den früheren Knoten 0..i-1 gleichverteilt gezogenen Vater,
  pfadnah        = Vater i-1 mit Wahrscheinlichkeit 0,9, sonst gleichverteilt unter 0..i-1 (einschließlich i-1),
  sternnah       = Vater 0 mit Wahrscheinlichkeit 0,9, sonst gleichverteilt unter 0..i-1 (einschließlich 0)."""

from __future__ import annotations

from typing import NamedTuple

import bzt_pruefer

Kante = tuple[int, int, int]

P_NAH = 0.9  # Wahrscheinlichkeit des bevorzugten Vaters bei „pfadnah“ und „sternnah“
STICHNETZ_PFAD = 7  # Pfad P0..P6; die übrigen Knoten sind Blätter am Knoten P1 (n = 12: das Handbeispiel mit fünf Blättern)


def gleichverteilt(n: int, rng) -> list[Kante]:
    if n < 2:
        return []
    if n == 2:
        return [(0, 1, 1)]
    return [(u, v, 1) for u, v in bzt_pruefer.decode([rng.below(n) for _ in range(n - 2)], n)]


def rekursiv(n: int, rng) -> list[Kante]:
    return [(rng.below(i), i, 1) for i in range(1, n)]


def pfadnah(n: int, rng) -> list[Kante]:
    kanten = []
    for i in range(1, n):
        vater = i - 1 if rng.random() < P_NAH else rng.below(i)
        kanten.append((vater, i, 1))
    return kanten


def sternnah(n: int, rng) -> list[Kante]:
    kanten = []
    for i in range(1, n):
        vater = 0 if rng.random() < P_NAH else rng.below(i)
        kanten.append((vater, i, 1))
    return kanten


def pfad(n: int, rng=None) -> list[Kante]:
    return [(i, i + 1, 1) for i in range(n - 1)]


def stern(n: int, rng=None) -> list[Kante]:
    return [(0, i, 1) for i in range(1, n)]


def binaer(n: int, rng=None) -> list[Kante]:
    return [((i - 1) // 2, i, 1) for i in range(1, n)]


def stichnetz(n: int, rng=None) -> list[Kante]:
    """Pfad P0..P6 (Knoten 0..6) mit n - 7 Blättern am Knoten P1; für n <= 7 nur ein Pfad aus n Knoten."""
    pfadlaenge = min(n, STICHNETZ_PFAD)
    kanten = [(i, i + 1, 1) for i in range(pfadlaenge - 1)]
    kanten += [(1, i, 1) for i in range(pfadlaenge, n)]
    return kanten


ERZEUGER = {
    "Stichnetz": stichnetz,
    "Gleichverteilt": gleichverteilt,
    "Rekursiv": rekursiv,
    "Pfadnah": pfadnah,
    "Sternnah": sternnah,
    "Pfad": pfad,
    "Stern": stern,
    "Binärbaum": binaer,
}


def erzeuge(form: str, n: int, rng) -> list[Kante]:
    return ERZEUGER[form](n, rng)


def laengen_setzen(kanten: list[Kante], laengen) -> list[Kante]:
    return [(u, v, int(l)) for (u, v, _), l in zip(kanten, laengen)]


def zufallslaengen(m: int, rng, lmax: int = 10) -> list[int]:
    """m Längen, gleichverteilt in 1..lmax."""
    return [1 + rng.below(lmax) for _ in range(m)]


def zufallsgewichte(n: int, rng, wmax: int = 10) -> list[int]:
    """n Gewichte, gleichverteilt in 1..wmax."""
    return [1 + rng.below(wmax) for _ in range(n)]


def knotennamen(form: str, n: int) -> list[str]:
    """Namen der Knoten: im Stichnetz P0..P6 für den Pfad und L1.. für die Blätter, sonst die Nummer."""
    if form == "Stichnetz":
        pfadlaenge = min(n, STICHNETZ_PFAD)
        return [f"P{i}" for i in range(pfadlaenge)] + [f"L{i - pfadlaenge + 1}" for i in range(pfadlaenge, n)]
    return [str(i) for i in range(n)]


def adjazenz(n: int, kanten) -> list[list[tuple[int, int]]]:
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, l in kanten:
        adj[u].append((v, l))
        adj[v].append((u, l))
    return adj


class Gewurzelt(NamedTuple):
    """Breitendurchlauf von einer Wurzel: Reihenfolge (Eltern vor Kindern), Vater (-1 bei der Wurzel), Länge der Vaterkante."""

    order: list[int]
    par: list[int]
    pl: list[int]


def wurzeln(adj, wurzel: int = 0) -> Gewurzelt:
    n = len(adj)
    par = [-1] * n
    pl = [0] * n
    gesehen = [False] * n
    gesehen[wurzel] = True
    order = [wurzel]
    for u in order:
        for v, l in adj[u]:
            if not gesehen[v]:
                gesehen[v] = True
                par[v] = u
                pl[v] = l
                order.append(v)
    if len(order) != len(adj):
        raise ValueError("kein zusammenhängender Baum")
    return Gewurzelt(order, par, pl)


def abstaende(adj, s: int) -> list[int]:
    """Abstand (Summe der Längen) von s zu jedem Knoten, ein Durchlauf."""
    d = [-1] * len(adj)
    d[s] = 0
    stapel = [s]
    while stapel:
        u = stapel.pop()
        du = d[u]
        for v, l in adj[u]:
            if d[v] < 0:
                d[v] = du + l
                stapel.append(v)
    return d


def hop_abstaende_von_menge(adj, quellen) -> list[int]:
    """Abstand in Kanten (jede Kante zählt 1) von der Knotenmenge `quellen` zu jedem Knoten."""
    d = [-1] * len(adj)
    front = list(quellen)
    for q in front:
        d[q] = 0
    for u in front:
        for v, _ in adj[u]:
            if d[v] < 0:
                d[v] = d[u] + 1
                front.append(v)
    return d
