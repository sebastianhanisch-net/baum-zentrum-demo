"""Unabhängiger Rechenweg für die Tests: alles aus der Definition, ohne ein Modul der App (nur Standardbibliothek).

Die App rechnet Zentrum in drei Durchläufen, Median durch Umwurzeln und Zentroid aus Teilbaumgrößen. Hier stehen die Definitionen selbst:
Paarabstände (Floyd-Warshall), Exzentrizität, Abstandssumme und Restkomponenten nach dem Entfernen eines Knotens (Vereinigungsmenge per Union-Find)."""

from __future__ import annotations

import itertools
from fractions import Fraction

INF = float("inf")


def abstandsmatrix(n: int, kanten) -> list[list]:
    """Floyd-Warshall über die Kantenliste (u, v, l)."""
    d = [[INF] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for u, v, l in kanten:
        d[u][v] = d[v][u] = min(d[u][v], l)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


def komponenten_ohne(n: int, kanten, v: int) -> list[list[int]]:
    """Zusammenhangskomponenten des Baums nach Entfernen des Knotens v (Union-Find)."""
    uf = list(range(n))

    def find(x):
        while uf[x] != x:
            uf[x] = uf[uf[x]]
            x = uf[x]
        return x
    for a, b, _ in kanten:
        if a != v and b != v:
            uf[find(a)] = find(b)
    gruppen: dict[int, list[int]] = {}
    for x in range(n):
        if x != v:
            gruppen.setdefault(find(x), []).append(x)
    return list(gruppen.values())


def definition(n: int, kanten, w) -> dict:
    """Zentrum, Median, Zentroid (Knotenzahl), gewichtetes Zentroid, jeweils als Menge, dazu Exzentrizitäten, Abstandssummen, Durchmesser."""
    d = abstandsmatrix(n, kanten)
    ecc = [max(r) for r in d]
    s = [sum(w[u] * d[v][u] for u in range(n)) for v in range(n)]
    gesamt = sum(w)
    rest_knoten = [max([len(c) for c in komponenten_ohne(n, kanten, v)] or [0]) for v in range(n)]
    rest_gewicht = [max([sum(w[u] for u in c) for c in komponenten_ohne(n, kanten, v)] or [0]) for v in range(n)]
    return {
        "ecc": ecc, "S": s, "durchmesser": max(ecc),
        "zentrum": {v for v in range(n) if ecc[v] == min(ecc)},
        "median": {v for v in range(n) if s[v] == min(s)},
        "zentroid": {v for v in range(n) if 2 * rest_knoten[v] <= n},
        "zentroid_w": {v for v in range(n) if 2 * rest_gewicht[v] <= gesamt},
        "rest_knoten": rest_knoten, "rest_gewicht": rest_gewicht, "D": d,
    }


def absoluter_radius(n: int, kanten) -> Fraction:
    """Kleinster größter Abstand eines Punktes (auch mitten auf einer Kante) zu allen Knoten; Raster in halben Längeneinheiten (ganze Längen)."""
    d = abstandsmatrix(n, kanten)
    bester = None
    for u, v, l in kanten:
        for t2 in range(2 * l + 1):
            t = Fraction(t2, 2)
            wert = max(min(d[u][x] + t, d[v][x] + l - t) for x in range(n))
            if bester is None or wert < bester:
                bester = wert
    return bester


def alle_baeume(n: int):
    """Alle beschrifteten Bäume mit n Knoten als Kantenmengen, über (n-1)-elementige Teilmengen der Kanten des vollständigen Graphen (Union-Find
    prüft Kreisfreiheit): ein zweiter Weg neben der Prüfer-Folge der App."""
    alle = list(itertools.combinations(range(n), 2))
    for teil in itertools.combinations(alle, n - 1):
        uf = list(range(n))

        def find(x):
            while uf[x] != x:
                uf[x] = uf[uf[x]]
                x = uf[x]
            return x
        ok = True
        for a, b in teil:
            ra, rb = find(a), find(b)
            if ra == rb:
                ok = False
                break
            uf[ra] = rb
        if ok:
            yield [(a, b, 1) for a, b in teil]


def zentroid_tiefen(n: int, kanten) -> tuple[int, int]:
    """Kleinste und größte Ebenenzahl der Zentroid-Zerlegung über ALLE Wahlen des Zentroids (bei zwei Zentroiden ist die Wahl frei und ändert die Tiefe);
    naiv aus der Definition, mit Zwischenspeicher je Knotenmenge."""
    adj = [[] for _ in range(n)]
    for u, v, _ in kanten:
        adj[u].append(v)
        adj[v].append(u)
    speicher: dict = {}

    def tiefen(knoten: frozenset) -> tuple[int, int]:
        if knoten in speicher:
            return speicher[knoten]
        if len(knoten) == 1:
            return 1, 1
        kleinste, groesste = None, 0
        for v in sorted(knoten):
            rest = set(knoten) - {v}
            teile = []
            while rest:
                s = rest.pop()
                comp = {s}
                st = [s]
                while st:
                    u = st.pop()
                    for x in adj[u]:
                        if x in rest:
                            rest.discard(x)
                            comp.add(x)
                            st.append(x)
                teile.append(frozenset(comp))
            if 2 * max(len(c) for c in teile) <= len(knoten):
                unter = [tiefen(c) for c in teile]
                lo, hi = 1 + max(t[0] for t in unter), 1 + max(t[1] for t in unter)
                kleinste = lo if kleinste is None else min(kleinste, lo)
                groesste = max(groesste, hi)
        speicher[knoten] = (kleinste, groesste)
        return speicher[knoten]
    return tiefen(frozenset(range(n)))


def leichte_kanten_max(n: int, kanten, wurzel: int = 0) -> int:
    """Größte Zahl leichter Kanten auf einem Weg von der Wurzel; schwerer Sohn = größter Teilbaum, Gleichstand kleinster Index; naiv rekursiv."""
    adj = [[] for _ in range(n)]
    for u, v, _ in kanten:
        adj[u].append(v)
        adj[v].append(u)
    par = [-1] * n
    order = [wurzel]
    for u in order:
        for v in adj[u]:
            if v != par[u]:
                par[v] = u
                order.append(v)

    def groesse(v):
        return 1 + sum(groesse(c) for c in range(n) if par[c] == v)
    beste = 0
    for v in range(n):
        zahl = 0
        x = v
        while x != wurzel:
            p = par[x]
            geschwister = sorted((-groesse(c), c) for c in range(n) if par[c] == p)
            zahl += geschwister[0][1] != x
            x = p
        beste = max(beste, zahl)
    return beste


def kanonisch(n: int, kanten) -> str:
    """Kanonische Form eines unbeschrifteten Baums (AHU-Klammerform, am kleineren Ergebnis der Zentren, bei zwei Zentren beide Wurzeln probiert)."""
    adj = [[] for _ in range(n)]
    for u, v, _ in kanten:
        adj[u].append(v)
        adj[v].append(u)

    def form(v: int, vater: int) -> str:
        return "(" + "".join(sorted(form(c, v) for c in adj[v] if c != vater)) + ")"
    return min(form(v, -1) for v in range(n))
