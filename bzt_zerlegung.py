"""Zerlegungen: Zentroid-Zerlegung (Tiefe in Ebenen) und Heavy-Light (leichte Kanten auf einem Weg zur Wurzel).

Beide Kennzahlen haben eine Schranke in n: Ebenen der Zentroid-Zerlegung <= floor(log2 n) + 1 (jede Komponente hat höchstens die Hälfte
der vorigen), leichte Kanten auf einem Weg von der Wurzel <= floor(log2 n) (eine leichte Kante halbiert mindestens die Teilbaumgröße).
Ob eine Schranke erreicht wird, hängt an der Baumform: die Demo misst es (Pfad und Binärbaum sind die Gegenpole)."""

from __future__ import annotations

from bzt_baeume import Gewurzelt


def schranke_ebenen(n: int) -> int:
    """floor(log2 n) + 1 (= Bitlänge von n)."""
    return n.bit_length()


def schranke_leicht(n: int) -> int:
    """floor(log2 n)."""
    return n.bit_length() - 1


def zentroid_zerlegung(adj):
    """Zentroid-Zerlegung. Rückgabe (Ebenen, Zentroid-Ebene je Knoten): Ebene 1 ist das Zentroid des ganzen Baums,
    in jeder Restkomponente wird wieder ein Zentroid entfernt. Ein Knoten pro Ebene und Komponente."""
    n = len(adj)
    entfernt = [False] * n
    par = [-1] * n
    groesse = [0] * n
    ebene_von = [0] * n
    stapel = [(0, 1)]
    ebenen = 0
    while stapel:
        start, ebene = stapel.pop()
        order = [start]
        par[start] = -1
        for u in order:
            for v, _ in adj[u]:
                if v != par[u] and not entfernt[v]:
                    par[v] = u
                    order.append(v)
        for u in order:
            groesse[u] = 1
        for u in reversed(order):
            if par[u] >= 0:
                groesse[par[u]] += groesse[u]
        gesamt = len(order)
        c = start
        while True:
            weiter = -1
            for v, _ in adj[c]:
                if v != par[c] and not entfernt[v] and 2 * groesse[v] > gesamt:
                    weiter = v
                    break
            if weiter < 0:
                break
            c = weiter
        entfernt[c] = True
        ebene_von[c] = ebene
        if ebene > ebenen:
            ebenen = ebene
        for v, _ in adj[c]:
            if not entfernt[v]:
                stapel.append((v, ebene + 1))
    return ebenen, ebene_von


def heavy_light(g: Gewurzelt):
    """Heavy-Light-Zerlegung bei Wurzel g.order[0]: Rückgabe (größte Zahl leichter Kanten auf einem Weg von der Wurzel, Zahl der Ketten).

    Schwerer Sohn = Kind mit dem größten Teilbaum (Gleichstand: kleinster Index); jede andere Kante zum Kind ist leicht."""
    n = len(g.order)
    groesse = [1] * n
    for u in reversed(g.order[1:]):
        groesse[g.par[u]] += groesse[u]
    schwer = [-1] * n
    for u in g.order[1:]:
        p = g.par[u]
        s = schwer[p]
        if s < 0 or groesse[u] > groesse[s] or (groesse[u] == groesse[s] and u < s):
            schwer[p] = u
    leicht = [0] * n
    ketten = 1
    for u in g.order[1:]:
        if schwer[g.par[u]] == u:
            leicht[u] = leicht[g.par[u]]
        else:
            leicht[u] = leicht[g.par[u]] + 1
            ketten += 1
    return max(leicht), ketten
