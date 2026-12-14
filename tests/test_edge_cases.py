"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): n = 1 und n = 2, Gleichstände, Grenzen inklusive, größter Baum, Tabellenform."""

import time

import pytest

import bzt_auswertung as AU
import bzt_baeume as B
import bzt_constants as C
import bzt_evaluation as ev
import bzt_zentrum as Z
from bzt_rng import SplitMix64


def test_genau_zwei_knoten_hat_zwei_zentroide_und_zwei_mitten():
    """n = 2 ist der kleinste Fall mit einer Kante: „höchstens n/2“ gilt für beide Knoten, die Zweige `n < 2` greifen nicht."""
    for form in C.FORMEN:
        inst = ev.baue_instanz(ev.Settings(form=form, n=2, seed=1))
        m = ev.mitten_von(inst)
        assert m.zentrum.menge == m.zentroid.menge == m.median.menge == {0, 1}


def test_ein_knoten_ist_definiert():
    m = AU.analysiere(1, [], [1])
    assert m.zentrum.menge == m.median.menge == m.zentroid.menge == {0} and m.abstand == 0
    assert Z.absolutes_zentrum(m.adj, m.zentrum)[3] == 0


def test_gleichstaende_bleiben_mengen_und_sind_geordnet():
    m = AU.analysiere(4, B.pfad(4), [1] * 4)
    assert m.zentrum.menge == frozenset({1, 2}) and ev.knoten(("a", "b", "c", "d"), m.zentrum.menge) == "b und c"


def test_grenzen_der_regler_sind_inklusive():
    for n in (C.N_MIN, C.N_MAX):
        a = ev.analyse(ev.Settings(form="Gleichverteilt", n=n, gross=C.GROSS_MAX, leitung=C.LEITUNG_MAX))
        assert a.inst.n == n and max(a.inst.w) == C.GROSS_MAX and max(k[2] for k in a.inst.kanten) == C.LEITUNG_MAX


def test_bedarf_0_heisst_unveraendert_und_ist_kein_bedarf_null():
    inst = ev.baue_instanz(ev.Settings(gross=0))
    assert min(inst.w) == 1


def test_laengen_aendern_den_baum_nicht():
    """Baum, Längen und Bedarfe kommen aus getrennten Strömen desselben Zufalls-Seeds."""
    a = ev.baue_instanz(ev.Settings(form="Gleichverteilt", n=30, seed=5))
    b = ev.baue_instanz(ev.Settings(form="Gleichverteilt", n=30, seed=5, laengen=C.LAENGEN[1], gewichte=C.GEWICHTE[1]))
    assert [(u, v) for u, v, _ in a.kanten] == [(u, v) for u, v, _ in b.kanten]


def test_zufalls_seed_bestimmt_den_baum():
    a = ev.baue_instanz(ev.Settings(form="Rekursiv", n=50, seed=1))
    assert a == ev.baue_instanz(ev.Settings(form="Rekursiv", n=50, seed=1))
    assert a != ev.baue_instanz(ev.Settings(form="Rekursiv", n=50, seed=2))


def test_stichnetz_fuer_jedes_n():
    for n in (2, 3, 6, 7, 8, 12, 100):
        kanten = B.stichnetz(n)
        assert len(kanten) == n - 1
        assert len(B.knotennamen("Stichnetz", n)) == n
    assert B.knotennamen("Stichnetz", 12)[:8] == ["P0", "P1", "P2", "P3", "P4", "P5", "P6", "L1"]


def test_groesster_baum_in_wenigen_sekunden():
    """Budget (bzt_constants): n = 3000 in jeder Form, alle drei Mitten; gemessen etwa 7 ms je Netz, die Grenze hier ist großzügig (kein Laufzeittest der Verfahren)."""
    t0 = time.perf_counter()
    for form in C.FORMEN:
        ev.analyse(ev.Settings(form=form, n=C.N_MAX))
    assert time.perf_counter() - t0 < 20


def test_pfad_mit_zehntausend_knoten_ohne_rekursionsfehler():
    n = 10_000
    adj = B.adjazenz(n, B.pfad(n))
    assert len(Z.zentrum(adj).menge) == 2


def test_tabellen_haben_die_erwartete_form():
    t = ev.lade_tabellen()
    assert [z["n"] for z in t["anteile"] if z["modell"] == "Gleichverteilt" and z["lmax"] == z["wmax"] == 1] == list(C.ANTEIL_N)
    assert sorted(int(k) for k in t["aufzaehlung"]) == [3, 4, 5, 6, 7]
    assert [r["n"] for r in t["zeit_loeser"]] == list(C.ZEIT_TABELLE_N) and [r["n"] for r in t["zeit_linear"]] == list(C.ZEIT_LINEAR_N)
    assert [z["n"] for z in t["zerlegung"] if z["modell"] == "Pfadnah"] == list(C.ZERLEGUNG_N)


def test_splitmix_bereich():
    rng = SplitMix64(1)
    assert all(0 <= rng.below(7) < 7 for _ in range(1000))
    assert all(0.0 <= rng.random() < 1.0 for _ in range(1000))


@pytest.mark.parametrize("modell", AU.MODELLE)
def test_messung_ist_mit_gleichem_zufalls_seed_gleich(modell):
    assert AU.messung(modell, 30, 20, 99) == AU.messung(modell, 30, 20, 99)
