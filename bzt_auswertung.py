"""Auswertung: die drei Mitten eines Baums, Aufzählung kleiner Bäume, Messreihen über viele Zufallsbäume.

Zähleinheiten (immer mitnennen): Anteile zählen Bäume; Abstände zählen Kanten (jede Kante 1, unabhängig von ihrer Länge); der Durchmesser zählt
Längeneinheiten; Zeiten stehen in `bzt_gegner`."""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import bzt_baeume as B
import bzt_pruefer
from bzt_median import Median, median
from bzt_rng import SplitMix64
from bzt_zentroid import Zentroid, zentroid
from bzt_zentrum import Zentrum, zentrum

MODELLE = ("Gleichverteilt", "Rekursiv", "Pfadnah", "Sternnah")


@dataclass(frozen=True)
class Mitten:
    """Die drei Mitten eines Baums (Mengen von Knoten, weil Gleichstände vorkommen)."""

    n: int
    adj: list
    wurzel: B.Gewurzelt
    zentrum: Zentrum
    median: Median
    zentroid: Zentroid  # nach Knotenzahl
    zentroid_w: Zentroid | None  # nach Gewicht (Goldman-Kriterium); None, wenn nicht berechnet
    gemeinsam: frozenset  # Knoten, die Zentrum und Zentroid (nach Knotenzahl) gemeinsam haben
    abstand: int  # kürzester Abstand in Kanten zwischen Zentrum und Zentroid (0 = gemeinsamer Knoten)


def analysiere(n: int, kanten, w, gewichtetes: bool = True) -> Mitten:
    adj = B.adjazenz(n, kanten)
    g = B.wurzeln(adj, 0)
    z = zentrum(adj)
    m = median(g, w)
    zt = zentroid(g)
    zw = zentroid(g, w) if gewichtetes else None
    gemeinsam = z.menge & zt.menge
    if gemeinsam:
        abstand = 0
    else:
        d = B.hop_abstaende_von_menge(adj, z.menge)
        abstand = min(d[v] for v in zt.menge)
    return Mitten(n, adj, g, z, m, zt, zw, gemeinsam, abstand)


def aufzaehlung(n: int) -> dict:
    """Alle n^(n-2) beschrifteten Bäume (Längen 1, Gewichte 1) über alle Prüfer-Folgen: Zählung der Fälle ohne gemeinsamen Knoten von Zentrum
    und Zentroid, der Bäume mit Median != Zentroid und der Bäume mit zwei Zentren. Für n = 2: ein Baum, n = 1: ein Baum."""
    w = [1] * n
    if n <= 2:
        kanten = [(0, 1, 1)] if n == 2 else []
        a = analysiere(n, kanten, w, gewichtetes=False)
        return {"n": n, "baeume": 1, "ohne_gemeinsam": int(not a.gemeinsam), "mz_ungleich": int(a.median.menge != a.zentroid.menge),
                "zwei_zentren": int(len(a.zentrum.menge) == 2)}
    baeume = ohne = mz = zwei = 0
    for seq in itertools.product(range(n), repeat=n - 2):
        kanten = [(u, v, 1) for u, v in bzt_pruefer.decode(seq, n)]
        a = analysiere(n, kanten, w, gewichtetes=False)
        baeume += 1
        ohne += not a.gemeinsam
        mz += a.median.menge != a.zentroid.menge
        zwei += len(a.zentrum.menge) == 2
    return {"n": n, "baeume": baeume, "ohne_gemeinsam": ohne, "mz_ungleich": mz, "zwei_zentren": zwei}


def _quantil(sortiert: list[int], q: float) -> int:
    """Kleinster Wert, unter dem oder bei dem mindestens der Anteil q der Bäume liegt."""
    k = max(1, math.ceil(q * len(sortiert)))
    return sortiert[k - 1]


def mittel_se(werte: list[int]) -> tuple[float, float]:
    m = len(werte)
    mu = sum(werte) / m
    if m < 2:
        return mu, float("nan")
    var = sum((x - mu) ** 2 for x in werte) / (m - 1)
    return mu, math.sqrt(var / m)


def messung(modell: str, n: int, anzahl: int, seed: int, lmax: int = 1, wmax: int = 1, pruefung: int = 50) -> dict:
    """Messreihe über `anzahl` Zufallsbäume des Modells (Zufalls-Seed `seed`; Bäume, Längen und Gewichte aus getrennten Strömen).

    lmax > 1: Kantenlängen gleichverteilt in 1..lmax; wmax > 1: Knotengewichte gleichverteilt in 1..wmax.
    Gezählt werden: Bäume ohne gemeinsamen Knoten von Zentrum und Zentroid (nach Knotenzahl), Bäume mit Median != Zentroid (nach Knotenzahl),
    Bäume mit Median != gewichtetes Zentroid (Goldman, muss 0 sein), der Abstand Zentrum-Zentroid in Kanten und der Durchmesser.
    `pruefung`: dieselben Zählungen für die ersten Bäume der Reihe (eine Teilmenge lässt sich in Tests schnell nachrechnen)."""
    rng_baum = SplitMix64(seed)
    rng_l = SplitMix64(seed ^ 0x4C4C4C4C)
    rng_w = SplitMix64(seed ^ 0x57575757)
    ohne = mz = mzw = 0
    ohne_p = 0
    abstaende, durchmesser = [], []
    for i in range(anzahl):
        kanten = B.erzeuge(modell, n, rng_baum)
        if lmax > 1:
            kanten = B.laengen_setzen(kanten, B.zufallslaengen(n - 1, rng_l, lmax))
        w = B.zufallsgewichte(n, rng_w, wmax) if wmax > 1 else [1] * n
        a = analysiere(n, kanten, w, gewichtetes=wmax > 1)
        schlecht = not a.gemeinsam
        ohne += schlecht
        if i < pruefung:
            ohne_p += schlecht
        mz += a.median.menge != a.zentroid.menge
        if a.zentroid_w is not None:
            mzw += a.median.menge != a.zentroid_w.menge
        abstaende.append(a.abstand)
        durchmesser.append(a.zentrum.durchmesser)
    p = ohne / anzahl
    ab_mu, ab_se = mittel_se(abstaende)
    d_mu, d_se = mittel_se(durchmesser)
    sortiert = sorted(abstaende)
    return {
        "modell": modell, "n": n, "baeume": anzahl, "seed": seed, "lmax": lmax, "wmax": wmax,
        "ohne_gemeinsam": ohne, "anteil": p, "anteil_se": math.sqrt(p * (1 - p) / anzahl),
        "mz_ungleich": mz, "mzw_ungleich": mzw,
        "abstand_mittel": ab_mu, "abstand_se": ab_se, "abstand_median": _quantil(sortiert, 0.5), "abstand_q90": _quantil(sortiert, 0.9),
        "abstand_max": sortiert[-1], "durchmesser_mittel": d_mu, "durchmesser_se": d_se,
        "pruefung": {"baeume": min(pruefung, anzahl), "ohne_gemeinsam": ohne_p},
    }
