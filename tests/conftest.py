"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b).

H1: das Stichnetz mit n = 12 (Pfad P0..P6, Knoten 0..6, dazu fünf Blätter L1..L5 = Knoten 7..11 an P1), alle Längen und Bedarfe 1. Handrechnung:
    Exzentrizitäten 6 5 4 3 4 5 6 6 6 6 6 6, Durchmesser 6, Zentrum P3. Abstandssummen 31 21 23 27 33 41 51 und fünfmal 31, Median P1.
    Nach Entfernen von P1 hat die größte Restkomponente 5 Knoten (5 <= 12/2), also ist P1 das Zentroid; nach Entfernen von P2 sind es 7 gegen 4.
H1b: dasselbe Netz, Bedarf 8 an P6 (Gesamtbedarf 19): Median P4 (Summe 47), P3 und P5 haben 48.
H1c: dasselbe Netz mit Länge 10 an der Leitung P2-P3 (Durchmesser 15, Zentrum P3 mit Radius 12, absoluter Radius 7,5).
H2: Pfad A-B-C mit Längen 1 und 5: Exzentrizitäten 6 5 6, Zentrum B, Abstandssummen 7 6 11, absoluter Radius 3."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture
def h1():
    kanten = [(i, i + 1, 1) for i in range(6)] + [(1, 7 + k, 1) for k in range(5)]
    return 12, kanten, [1] * 12


@pytest.fixture
def h1b(h1):
    n, kanten, w = h1
    return n, kanten, [1, 1, 1, 1, 1, 1, 8, 1, 1, 1, 1, 1]


@pytest.fixture
def h1c(h1):
    n, kanten, w = h1
    return n, [(u, v, 10 if (u, v) == (2, 3) else l) for u, v, l in kanten], w


@pytest.fixture
def h2():
    return 3, [(0, 1, 1), (1, 2, 5)], [1, 1, 1]
