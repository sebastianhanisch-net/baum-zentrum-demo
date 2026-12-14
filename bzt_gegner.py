"""Gegner des linearen Verfahrens beim 1-Median und Hilfen für p >= 2: Alle-Paare (Python und scipy), LP-Relaxation, Standard-MIP.

Alle Löser rechnen über `scipy` (HiGHS): `linprog` (Simplex `highs-ds`, Innere Punkte `highs-ipm`) und `milp`. `milp` hat keinen Schalter für die
Zahl der Threads; Zeiten schwanken deshalb mit der Last der Maschine und sind nie Testgröße. Gemessen wird jeweils von der Kantenliste bis zum
Zielwert (Abstandsmatrix und Modellaufbau gehören dazu).

Standard-MIP der p-Median-Aufgabe (Variablen x_j binär, y_ij in [0, 1]):  min sum w_i d_ij y_ij,  sum_j y_ij = 1,  y_ij <= x_j,  sum_j x_j = p.
`status == 0` heißt bei `milp` „optimal beendet“ (mip_rel_gap = 0), `status == 1` Zeitlimit oder Iterationsgrenze: dann ist nichts bewiesen, und ein
fehlender Wert heißt nicht „unzulässig“."""

from __future__ import annotations

import itertools
import time
from typing import NamedTuple

import numpy as np

from bzt_baeume import abstaende


class LoeserLauf(NamedTuple):
    wert: float | None  # Zielwert, None wenn der Löser keine Lösung meldet
    bewiesen: bool  # nur wahr bei Status 0 (optimal beendet)
    status: int
    zeit: float  # Sekunden, von der Kantenliste bis zum Zielwert
    text: str  # Statusmeldung in Worten


def alle_paare_python(adj) -> list[list[int]]:
    """Abstandsmatrix durch n Durchläufe (reines Python, gleiche Sprache wie das lineare Verfahren)."""
    return [abstaende(adj, s) for s in range(len(adj))]


def abstandssummen(D, w) -> list[int]:
    return [sum(wi * d for wi, d in zip(w, zeile)) for zeile in D]


def alle_paare_scipy(n: int, kanten) -> np.ndarray:
    """Abstandsmatrix mit scipy (Dijkstra von jedem Knoten, C-Code)."""
    from scipy.sparse import coo_array
    from scipy.sparse.csgraph import dijkstra

    u = np.array([k[0] for k in kanten], dtype=np.int64)
    v = np.array([k[1] for k in kanten], dtype=np.int64)
    l = np.array([k[2] for k in kanten], dtype=np.float64)
    graph = coo_array((l, (u, v)), shape=(n, n))
    return dijkstra(graph, directed=False)


def _modell(D, w, p: int):
    """Sparse Form des p-Median-Modells: Zielvektor c, Gleichungen (A_eq, b_eq), Ungleichungen (A_ub), Variablenzahl."""
    from scipy.sparse import coo_array, vstack

    n = len(w)
    nv = n + n * n  # x_0..x_{n-1}, dann y_ij an Position n + i*n + j
    c = np.zeros(nv)
    c[n:] = (np.asarray(w, dtype=float)[:, None] * np.asarray(D, dtype=float)).ravel()
    zeilen = np.repeat(np.arange(n), n)
    spalten = n + np.arange(n * n)
    a_zuordnung = coo_array((np.ones(n * n), (zeilen, spalten)), shape=(n, nv))  # sum_j y_ij = 1
    a_summe = coo_array((np.ones(n), (np.zeros(n, dtype=int), np.arange(n))), shape=(1, nv))  # sum_j x_j = p
    a_eq = vstack([a_zuordnung, a_summe]).tocsr()
    b_eq = np.concatenate([np.ones(n), [float(p)]])
    zeile = np.arange(n * n)
    a_ub = coo_array(
        (np.concatenate([np.ones(n * n), -np.ones(n * n)]),
         (np.concatenate([zeile, zeile]), np.concatenate([n + zeile, np.tile(np.arange(n), n)]))),
        shape=(n * n, nv),
    ).tocsr()  # y_ij - x_j <= 0
    return c, a_eq, b_eq, a_ub, nv


def lp_relaxation(n: int, kanten, w, methode: str = "highs-ds", p: int = 1) -> LoeserLauf:
    """LP-Relaxation des Standard-Modells (x_j in [0, 1]); bei p = 1 ist sie ganzzahlig."""
    from scipy.optimize import linprog

    t0 = time.perf_counter()
    D = alle_paare_scipy(n, kanten)
    c, a_eq, b_eq, a_ub, nv = _modell(D, w, p)
    res = linprog(c, A_ub=a_ub, b_ub=np.zeros(n * n), A_eq=a_eq, b_eq=b_eq, bounds=(0, 1), method=methode)
    zeit = time.perf_counter() - t0
    return LoeserLauf(None if res.x is None else float(res.fun), res.status == 0, int(res.status), zeit, str(res.message))


def standard_mip(n: int, kanten, w, zeitlimit: float = 30.0, p: int = 1) -> LoeserLauf:
    """Standard-MIP mit `scipy.optimize.milp` (HiGHS), mip_rel_gap = 0, Zeitlimit in Sekunden."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import vstack

    t0 = time.perf_counter()
    D = alle_paare_scipy(n, kanten)
    c, a_eq, b_eq, a_ub, nv = _modell(D, w, p)
    a = vstack([a_eq, a_ub]).tocsr()
    lb = np.concatenate([b_eq, np.full(n * n, -np.inf)])
    ub = np.concatenate([b_eq, np.zeros(n * n)])
    integrality = np.concatenate([np.ones(n), np.zeros(n * n)])
    res = milp(c, constraints=LinearConstraint(a, lb, ub), integrality=integrality, bounds=Bounds(0, 1),
               options={"mip_rel_gap": 0.0, "time_limit": float(zeitlimit), "disp": False})
    zeit = time.perf_counter() - t0
    return LoeserLauf(None if res.x is None else float(res.fun), res.status == 0, int(res.status), zeit, str(res.message))


def p_median_aufzaehlung(D, w, p: int):
    """Bester Wert und alle optimalen p-Mengen durch Aufzählung aller p-Teilmengen (D: Abstandsmatrix als Listen)."""
    n = len(w)
    bester = None
    mengen: list[tuple[int, ...]] = []
    for menge in itertools.combinations(range(n), p):
        s = sum(w[i] * min(D[i][j] for j in menge) for i in range(n))
        if bester is None or s < bester:
            bester, mengen = s, [menge]
        elif s == bester:
            mengen.append(menge)
    return bester, mengen
