"""Kern: jede Einheit gegen die Handrechnung der Mini-Instanzen (conftest.py), Randfälle und Gleichstände (DEMO-PLAYBOOK §1b)."""

from fractions import Fraction

import pytest

import bzt_auswertung as AU
import bzt_baeume as B
import bzt_zentrum as Z
import bzt_zerlegung as ZL
from bzt_median import median
from bzt_zentroid import zentroid


def mitten(n, kanten, w):
    return AU.analysiere(n, kanten, w)


def test_h1_zentrum_von_hand(h1):
    m = mitten(*h1)
    assert m.zentrum.ecc == [6, 5, 4, 3, 4, 5, 6, 6, 6, 6, 6, 6]
    assert m.zentrum.menge == {3} and m.zentrum.durchmesser == 6 and m.zentrum.radius == 3


def test_h1_median_von_hand(h1):
    m = mitten(*h1)
    assert m.median.S == [31, 21, 23, 27, 33, 41, 51, 31, 31, 31, 31, 31]
    assert m.median.menge == {1} and m.median.wert == 21 and m.median.gesamt == 12


def test_h1_zentroid_von_hand(h1):
    n, kanten, w = h1
    m = mitten(n, kanten, w)
    assert m.zentroid.menge == {1} and m.zentroid.groesste[1] == 5
    assert m.zentroid.groesste[2] == 7  # P2 trennt 7 gegen 4: 7 > 6, also kein Zentroid
    assert m.zentroid_w.menge == m.median.menge
    assert m.gemeinsam == frozenset() and m.abstand == 2  # Zentrum P3 und Zentroid P1 liegen zwei Kanten auseinander


def test_h1_absolutes_zentrum_bei_laenge_1(h1):
    n, kanten, w = h1
    m = mitten(n, kanten, w)
    assert Z.absolutes_zentrum(m.adj, m.zentrum)[3] == 3


def test_h1b_grossabnehmer_zieht_den_median(h1b):
    m = mitten(*h1b)
    assert m.median.gesamt == 19
    assert [m.median.S[v] for v in (2, 3, 4, 5)] == [51, 48, 47, 48]
    assert m.median.menge == {4}
    assert m.zentroid_w.menge == {4} and m.zentroid_w.groesste[4] == 9  # Komponenten 9 und 9, 2 * 9 <= 19
    assert m.zentroid.menge == {1} and m.zentrum.menge == {3}  # beide kennen keine Bedarfe


def test_h1c_lange_leitung(h1c):
    m = mitten(*h1c)
    assert m.zentrum.durchmesser == 15 and m.zentrum.ecc[3] == 12 and m.zentrum.ecc[2] == 13 and m.zentrum.ecc[4] == 13
    assert m.zentrum.menge == {3} and m.zentrum.radius == 12
    assert m.median.menge == {1} and m.median.S[1] == 57  # Ort bleibt, Wert wächst von 21 auf 57
    u, v, t, radius = Z.absolutes_zentrum(m.adj, m.zentrum)
    assert radius == Fraction(15, 2) and {u, v} == {2, 3} and t in (Fraction(9, 2), Fraction(11, 2))  # 4,5 von P2 aus (a = Blatt) oder von P3 aus


def test_h2_pfad_mit_langer_kante(h2):
    m = mitten(*h2)
    assert m.zentrum.ecc == [6, 5, 6] and m.zentrum.menge == {1}
    assert m.median.S == [7, 6, 11] and m.median.menge == {1}
    assert Z.absolutes_zentrum(m.adj, m.zentrum)[3] == 3


@pytest.mark.parametrize("n, erwartet", [(4, {1, 2}), (5, {2}), (6, {2, 3}), (7, {3})])
def test_h3_pfade_gleichstaende(n, erwartet):
    m = mitten(n, [(i, i + 1, 1) for i in range(n - 1)], [1] * n)
    assert m.zentrum.menge == m.median.menge == m.zentroid.menge == erwartet
    assert len(m.zentrum.menge) == (2 if m.zentrum.durchmesser % 2 else 1)  # zwei Zentren genau bei ungeradem Durchmesser


def test_stern_und_pfad_alle_drei_mitten_gleich_bei_laenge_und_bedarf_1():
    for n in (3, 4, 9, 20):
        for kanten in (B.stern(n), B.pfad(n)):
            m = mitten(n, kanten, [1] * n)
            assert m.zentrum.menge == m.median.menge == m.zentroid.menge


def test_randfaelle_n1_n2_n3():
    m1 = mitten(1, [], [1])
    assert m1.zentrum.menge == m1.median.menge == m1.zentroid.menge == {0} and m1.zentrum.durchmesser == 0
    m2 = mitten(2, [(0, 1, 4)], [1, 1])
    assert m2.zentrum.menge == {0, 1} and m2.median.menge == {0, 1} and m2.zentroid.menge == {0, 1}  # „höchstens“: n = 2 hat zwei Zentroide
    assert m2.median.S == [4, 4]
    m3 = mitten(3, [(0, 1, 1), (1, 2, 1)], [1, 1, 1])
    assert m3.zentrum.menge == {1}


def test_bedarf_null_ausser_einem_knoten_der_median_ist_dieser_knoten():
    n, kanten, w = 12, [(i, i + 1, 1) for i in range(6)] + [(1, 7 + k, 1) for k in range(5)], [0] * 12
    w[9] = 5
    m = mitten(n, kanten, w)
    assert m.median.menge == {9} and m.median.wert == 0
    assert m.zentroid_w.menge == {9}


def test_gesamtbedarf_null_ist_ein_fehler():
    g = B.wurzeln(B.adjazenz(3, B.pfad(3)), 0)
    with pytest.raises(ValueError):
        zentroid(g, [0, 0, 0])


def test_zerlegung_von_hand():
    # Pfad mit 7 Knoten: 3 Ebenen, 0 leichte Kanten; Binärbaum mit 7: 3 Ebenen, 2 leichte; Stern mit 8: 2 Ebenen, 1 leichte
    for n, kanten, ebenen, leicht in ((7, B.pfad(7), 3, 0), (7, B.binaer(7), 3, 2), (8, B.stern(8), 2, 1), (15, B.binaer(15), 4, 3), (15, B.pfad(15), 4, 0)):
        adj = B.adjazenz(n, kanten)
        assert ZL.zentroid_zerlegung(adj)[0] == ebenen
        assert ZL.heavy_light(B.wurzeln(adj, 0))[0] == leicht


def test_schranken_sind_bitlaengen():
    assert [ZL.schranke_ebenen(n) for n in (1, 2, 3, 4, 7, 8, 100, 1000)] == [1, 2, 2, 3, 3, 4, 7, 10]
    assert [ZL.schranke_leicht(n) for n in (1, 2, 3, 4, 7, 8, 100, 1000)] == [0, 1, 1, 2, 2, 3, 6, 9]


def test_median_ort_haengt_nicht_an_den_laengen(h1):
    n, kanten, w = h1
    w = list(w)
    w[6] = 8
    orte = set()
    for lang in (1, 3, 50):
        k = [(u, v, lang if (u, v) in ((2, 3), (4, 5)) else 1) for u, v, _ in kanten]
        orte.add(median(B.wurzeln(B.adjazenz(n, k), 0), w).menge)
    assert orte == {frozenset({4})}
