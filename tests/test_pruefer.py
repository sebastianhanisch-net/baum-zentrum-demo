"""Prüfer-Folgen (eigene Kopie ohne Quelldatei, nur über Handwerte geprüft) und die Kopie des Zufallsgenerators SplitMix64."""

import hashlib
import itertools
from pathlib import Path

import pytest

import bzt_pruefer as P
from bzt_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent


def kodiere(n, kanten):
    """Prüfer-Folge aus einem Baum (naive Umkehrung: n - 2 mal das kleinste Blatt entfernen und seinen Nachbarn notieren)."""
    adj = {v: set() for v in range(n)}
    for u, v in kanten:
        adj[u].add(v)
        adj[v].add(u)
    folge = []
    for _ in range(n - 2):
        blatt = min(v for v in adj if len(adj[v]) == 1)
        nachbar = next(iter(adj[blatt]))
        folge.append(nachbar)
        adj[nachbar].discard(blatt)
        del adj[blatt]
    return folge


def test_handwert_aus_dem_plan():
    # Folge (2, 2, 3, 3), n = 6: Kanten 0-2, 1-2, 2-3, 3-4, 3-5 (von Hand: kleinstes Blatt 0 an 2, Blatt 1 an 2, Blatt 2 an 3, Blatt 4 an 3, Rest 3-5)
    assert sorted(tuple(sorted(e)) for e in P.decode((2, 2, 3, 3), 6)) == [(0, 2), (1, 2), (2, 3), (3, 4), (3, 5)]


def test_zwei_knoten_und_drei_knoten():
    assert P.decode((), 2) == [(0, 1)]
    assert sorted(tuple(sorted(e)) for e in P.decode((1,), 3)) == [(0, 1), (1, 2)]


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_alle_folgen_geben_verschiedene_baeume_und_die_umkehrung_stimmt(n):
    gesehen = set()
    for folge in itertools.product(range(n), repeat=n - 2):
        kanten = P.decode(folge, n)
        assert len(kanten) == n - 1
        assert kodiere(n, kanten) == list(folge)
        gesehen.add(frozenset(frozenset(e) for e in kanten))
    assert len(gesehen) == n ** (n - 2)  # 1296 für n = 6


def test_ungueltige_eingaben():
    with pytest.raises(ValueError):
        P.decode((0, 0), 3)
    with pytest.raises(ValueError):
        P.decode((), 1)


def test_splitmix64_ankerwerte():
    # Referenzfolge des Verfahrens (Vigna) für den Startwert 0
    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_kopie_gleich_der_vorlage_im_website_repo_vom_stand_der_demo():
    """Die Quelle der Kopie ist `tools/templates/rng_splitmix64_exact.py` des Website-Repos; hier steht ihr Hash (Zeilenenden auf LF vereinheitlicht)."""
    quelle = (ROOT / "bzt_rng.py").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(quelle).hexdigest() == "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"
