"""Orakel: unabhängiger Rechenweg aus der Definition (tests/referenz.py: Floyd-Warshall, Union-Find, Aufzählung), gegen die linearen Verfahren der App.

Geprüft wird nicht nur Gleichheit, sondern auch das, was die Definition über die Verfahren sagt: Schrittformel, Satz „Median = gewichtetes Zentroid“,
Radius-Schranken, Goldman-Lemma. Dazu Fehlerfinder: absichtlich falsche Varianten müssen vom Orakel erkannt werden."""

import itertools
import math
from fractions import Fraction

import numpy as np
import pytest

import bzt_auswertung as AU
import bzt_baeume as B
import bzt_gegner as G
import bzt_pruefer
import bzt_zentrum as Z
import bzt_zerlegung as ZL
from bzt_median import median
from bzt_rng import SplitMix64
from bzt_zentroid import zentroid
from referenz import (
    absoluter_radius,
    alle_baeume,
    definition,
    kanonisch,
    leichte_kanten_max,
    zentroid_tiefen,
)


def zufallsbaum(n, rng, lmax=10):
    kanten = B.gleichverteilt(n, rng)
    return B.laengen_setzen(kanten, B.zufallslaengen(len(kanten), rng, lmax)) if lmax > 1 else kanten


def test_lineare_verfahren_gleich_definition_auf_zufallsbaeumen_mit_laengen_und_bedarfen():
    rng = SplitMix64(777)
    for n in (2, 3, 4, 5, 8, 13, 21, 34):
        for _ in range(20):
            kanten = zufallsbaum(n, rng)
            w = B.zufallsgewichte(n, rng)
            d = definition(n, kanten, w)
            a = AU.analysiere(n, kanten, w)
            assert a.zentrum.menge == d["zentrum"] and a.zentrum.ecc == d["ecc"] and a.zentrum.durchmesser == d["durchmesser"]
            assert a.median.menge == d["median"] and a.median.S == d["S"]
            assert a.zentroid.menge == d["zentroid"] and a.zentroid_w.menge == d["zentroid_w"]
            assert a.zentroid.groesste == d["rest_knoten"] and a.zentroid_w.groesste == d["rest_gewicht"]


def test_satz_median_ist_gewichtetes_zentroid_ohne_ausnahme():
    rng = SplitMix64(4711)
    for n in (2, 3, 6, 11, 25):
        for _ in range(40):
            d = definition(n, zufallsbaum(n, rng), B.zufallsgewichte(n, rng))
            assert d["median"] == d["zentroid_w"]


def test_median_ort_haengt_nicht_an_den_laengen():
    rng = SplitMix64(99)
    for n in (3, 5, 9, 17):
        for _ in range(15):
            kanten = zufallsbaum(n, rng, lmax=1)
            w = B.zufallsgewichte(n, rng)
            orte = {frozenset(definition(n, B.laengen_setzen(kanten, B.zufallslaengen(n - 1, rng, lmax)) if lmax > 1 else kanten, w)["median"])
                    for lmax in (1, 3, 50)}
            assert len(orte) == 1


def test_schrittformel_an_jeder_kante_in_beide_richtungen():
    rng = SplitMix64(31)
    for n in (2, 4, 7, 12):
        for _ in range(15):
            kanten = zufallsbaum(n, rng)
            w = B.zufallsgewichte(n, rng)
            d = definition(n, kanten, w)
            gesamt = sum(w)
            for a, c, l in kanten:
                for p, q in ((a, c), (c, a)):
                    # Bedarf der Seite von q, wenn die Kante (p, q) entfernt wird: Komponente mit q
                    ohne = [(x, y, z) for x, y, z in kanten if {x, y} != {p, q}]
                    seite = {q}
                    stapel = [q]
                    while stapel:
                        x = stapel.pop()
                        for u, v, _ in ohne:
                            for s, t in ((u, v), (v, u)):
                                if s == x and t not in seite:
                                    seite.add(t)
                                    stapel.append(t)
                    assert p not in seite
                    assert d["S"][q] - d["S"][p] == l * (gesamt - 2 * sum(w[x] for x in seite))


def test_radius_schranken_und_zentrenzahl():
    rng = SplitMix64(5)
    for n in (2, 3, 6, 10, 19):
        for _ in range(20):
            kanten = zufallsbaum(n, rng)
            d = definition(n, kanten, [1] * n)
            lmax = max(l for _, _, l in kanten)
            radius = min(d["ecc"])
            assert Fraction(d["durchmesser"], 2) <= radius <= Fraction(d["durchmesser"], 2) + Fraction(lmax, 2)
            einsen = [(u, v, 1) for u, v, _ in kanten]
            e = definition(n, einsen, [1] * n)
            assert min(e["ecc"]) == (e["durchmesser"] + 1) // 2
            assert len(e["zentrum"]) == 1 + e["durchmesser"] % 2  # zwei Zentren genau bei ungeradem Durchmesser


def test_absolutes_zentrum_radius_ist_halber_durchmesser():
    rng = SplitMix64(1234)
    for n in (2, 3, 5, 9, 13):
        for _ in range(8):
            kanten = zufallsbaum(n, rng)
            adj = B.adjazenz(n, kanten)
            z = Z.zentrum(adj)
            u, v, t, radius = Z.absolutes_zentrum(adj, z)
            assert radius == Fraction(z.durchmesser, 2) == absoluter_radius(n, kanten)


def test_goldman_lemma_ein_knoten_mit_halbem_bedarf_liegt_im_median():
    rng = SplitMix64(8)
    for n in (2, 5, 12, 21):
        for _ in range(20):
            kanten = zufallsbaum(n, rng)
            w = B.zufallsgewichte(n, rng)
            schwer = rng.below(n)
            w[schwer] = sum(w) - w[schwer] + 1 + rng.below(5)
            assert schwer in definition(n, kanten, w)["median"]


@pytest.mark.parametrize("n", [3, 4, 5, 6, 7])
def test_alle_beschrifteten_baeume_zwei_aufzaehlungen(n):
    """Aufzählung über Prüfer-Folgen (App) und über Kantenmengen mit Union-Find (hier) geben dieselben Zahlen; die Definition wird auf jeden Baum angewandt."""
    ohne = [0, 0]
    zaehl = [0, 0]
    for k, baeume in enumerate((
        ([(u, v, 1) for u, v in bzt_pruefer.decode(s, n)] for s in itertools.product(range(n), repeat=n - 2)),
        alle_baeume(n),
    )):
        for kanten in baeume:
            zaehl[k] += 1
            d = definition(n, kanten, [1] * n)
            assert d["median"] == d["zentroid"]  # bei Bedarfen 1 ohne Ausnahme
            ohne[k] += not (d["zentrum"] & d["zentroid"])
    assert zaehl == [n ** (n - 2)] * 2
    assert ohne[0] == ohne[1] == AU.aufzaehlung(n)["ohne_gemeinsam"] == (840 if n == 7 else 0)


def test_840_ist_eine_form_mit_sieben_fakultaet_durch_sechs_beschriftungen():
    n = 7
    alle_formen, formen_ohne = set(), set()
    for kanten in alle_baeume(n):
        d = definition(n, kanten, [1] * n)
        f = kanonisch(n, kanten)
        alle_formen.add(f)
        if not (d["zentrum"] & d["zentroid"]):
            formen_ohne.add(f)
    assert len(alle_formen) == 11  # die elf unbeschrifteten Bäume mit 7 Knoten
    assert len(formen_ohne) == 1  # genau eine davon: Knoten vom Grad 4 mit drei Blättern, dessen vierter Nachbar einen Weg aus drei Knoten beginnt
    assert formen_ohne == {kanonisch(7, [(0, 1, 1), (0, 2, 1), (0, 3, 1), (0, 4, 1), (4, 5, 1), (5, 6, 1)])}
    assert 840 == math.factorial(7) // 6  # Automorphismen der Form: die drei Blätter am Grad-4-Knoten


def test_p2_pfad_mit_6_knoten_beste_menge_ohne_1_median():
    n = 6
    kanten = B.pfad(n)
    d = definition(n, kanten, [1] * n)
    assert d["median"] == {2, 3}
    best, paare = G.p_median_aufzaehlung(d["D"], [1] * n, 2)
    assert best == 4 and paare == [(1, 4)]
    assert not set(paare[0]) & d["median"]


def test_loeser_gegen_aufzaehlung_und_linear():
    rng = SplitMix64(31337)
    for _ in range(4):
        n = 9
        kanten = zufallsbaum(n, rng)
        w = B.zufallsgewichte(n, rng)
        d = definition(n, kanten, w)
        linear = min(AU.analysiere(n, kanten, w).median.S)
        assert linear == min(d["S"])
        for lauf in (G.standard_mip(n, kanten, w, 20.0), G.lp_relaxation(n, kanten, w, "highs-ds"), G.lp_relaxation(n, kanten, w, "highs-ipm")):
            assert lauf.wert is not None and abs(lauf.wert - linear) < 1e-6
        # Status 0 ist kein Beweis: zweites Verfahren, die Aufzählung für p = 2
        aufzaehlung, _ = G.p_median_aufzaehlung(d["D"], w, 2)
        mip2 = G.standard_mip(n, kanten, w, 20.0, p=2)
        assert mip2.wert is not None and abs(mip2.wert - aufzaehlung) < 1e-6
        assert np.allclose(G.alle_paare_scipy(n, kanten), np.array(d["D"], dtype=float))


def test_zerlegung_gegen_naive_rekursion_und_schranken():
    rng = SplitMix64(99)
    for n in (2, 3, 5, 8, 13, 21, 34):
        for _ in range(10):
            kanten = B.gleichverteilt(n, rng)
            adj = B.adjazenz(n, kanten)
            ebenen = ZL.zentroid_zerlegung(adj)[0]
            leicht = ZL.heavy_light(B.wurzeln(adj, 0))[0]
            lo, hi = zentroid_tiefen(n, kanten)  # bei zwei Zentroiden ist die Wahl frei und ändert die Tiefe
            assert lo <= ebenen <= hi <= ZL.schranke_ebenen(n)
            assert leicht == leichte_kanten_max(n, kanten) <= ZL.schranke_leicht(n)


def test_schranke_ist_bitlaenge():
    for n in range(1, 5000):
        assert n.bit_length() == int(math.log2(n)) + 1 == math.ceil(math.log2(n + 1))


# --- Fehlerfinder: absichtlich falsche Varianten müssen vom Orakel erkannt werden -----------------------------------------------------------


def test_fehlerfinder_zentroid_nach_knotenzahl_ist_bei_ungleichen_bedarfen_nicht_der_median(h1b):
    n, kanten, w = h1b
    d = definition(n, kanten, w)
    assert d["median"] != d["zentroid"] and d["median"] == d["zentroid_w"]


def test_fehlerfinder_strenges_kleiner_beim_zentroid_zaehlt_den_pfad_mit_zwei_knoten_falsch():
    n, kanten = 2, [(0, 1, 1)]
    d = definition(n, kanten, [1, 1])
    streng = {v for v in range(n) if 2 * d["rest_knoten"][v] < n}
    assert streng == set() and d["zentroid"] == {0, 1}  # die Variante „<“ findet keinen Zentroid, „höchstens“ findet beide


def test_fehlerfinder_schrittformel_ohne_die_laenge_ist_falsch(h1c):
    n, kanten, w = h1c
    g = B.wurzeln(B.adjazenz(n, kanten), 0)
    richtig = median(g, w).S
    gesamt, teil = sum(w), median(g, w).teil
    falsch = [0] * n
    falsch[0] = richtig[0]
    for u in g.order[1:]:
        falsch[u] = falsch[g.par[u]] + (gesamt - 2 * teil[u])  # Länge vergessen
    assert falsch != richtig and richtig == definition(n, kanten, w)["S"]


def test_fehlerfinder_exzentrizitaet_nur_von_einem_ende_ist_falsch(h1):
    """ecc(v) = max(d(v, a), d(v, b)) braucht BEIDE Enden des Durchmessers; nur d(v, a) ist es nicht."""
    n, kanten, w = h1
    d = definition(n, kanten, w)
    z = Z.zentrum(B.adjazenz(n, kanten))
    assert z.ecc == d["ecc"] and z.d_a != d["ecc"]


def test_zentroid_funktion_mit_gewichten_gleich_definition():
    rng = SplitMix64(2)
    for n in (4, 9):
        kanten = zufallsbaum(n, rng)
        w = B.zufallsgewichte(n, rng)
        g = B.wurzeln(B.adjazenz(n, kanten), 0)
        assert zentroid(g, w).menge == definition(n, kanten, w)["zentroid_w"]
