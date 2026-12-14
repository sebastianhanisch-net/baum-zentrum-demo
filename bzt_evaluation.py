"""Instanz, Kennzahlen und Verdikte der Demo. Jedes Verdikt ist eine reine Funktion `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`.

Zähleinheiten und Zählweise stehen in jedem Verdikt-Satz: Anteile zählen beschriftete Zufallsbäume (Modell, n, Zahl der Bäume genannt), Abstände Kanten,
Zeiten Wanduhr-Sekunden (Median über genannte Läufe, nie exakt zu lesen), Zerlegungen Ebenen bzw. leichte Kanten."""

from __future__ import annotations

import json
import statistics
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import bzt_auswertung as AU
import bzt_baeume as B
import bzt_constants as C
import bzt_gegner as G
import bzt_zentrum as Z
import bzt_zerlegung as ZL
from bzt_median import median
from bzt_rng import SplitMix64

TABELLEN_PFAD = Path(__file__).resolve().parent / "bzt_tables.json"


# --------------------------------------------------------------------------------------------------------------------- Formatierung


def zahl(x: float, nd: int = 0) -> str:
    """Zahl mit deutschem Dezimalkomma und Punkt als Tausendertrenner."""
    s = f"{x:,.{nd}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def sek(x: float) -> str:
    """Zeit in Sekunden als lesbare Einheit (µs, ms, s)."""
    if x < 1e-3:
        return f"{zahl(x * 1e6, 0)} µs"
    if x < 1.0:
        return f"{zahl(x * 1e3, 1 if x < 0.01 else 0)} ms"
    return f"{zahl(x, 1)} s"


def knoten(namen, menge, maxzahl: int = 3) -> str:
    """Namen einer Knotenmenge für einen Satz: „P3“, „P3 und P4“, „P1, P2 und P5“, bei mehr als maxzahl Knoten „P1, P2, P3 … (7 Knoten)“."""
    nm = [namen[v] for v in sorted(menge)]
    if len(nm) == 1:
        return nm[0]
    if len(nm) <= maxzahl:
        return ", ".join(nm[:-1]) + " und " + nm[-1]
    return ", ".join(nm[:maxzahl]) + f" … ({len(nm)} Knoten)"


# --------------------------------------------------------------------------------------------------------------------- Instanz


@dataclass(frozen=True)
class Settings:
    form: str = C.DEFAULT_FORM
    n: int = C.DEFAULT_N
    gewichte: str = C.GEWICHTE[0]
    gross: int = 0  # Gewicht des Knotens GROSS_KNOTEN; 0 = wie gezogen
    laengen: str = C.LAENGEN[0]
    leitung: int = 0  # Länge der Kante LEITUNG_KANTE; 0 = wie gezogen
    seed: int = C.DEFAULT_SEED


@dataclass(frozen=True)
class Instanz:
    form: str
    n: int
    kanten: tuple  # (u, v, l)
    w: tuple  # Knotengewichte (Bedarf)
    namen: tuple
    gross_knoten: int
    leitung_kante: int

    @property
    def gleiche_gewichte(self) -> bool:
        return len(set(self.w)) == 1

    @property
    def gleiche_laengen(self) -> bool:
        return len({k[2] for k in self.kanten}) <= 1


def baue_instanz(s: Settings) -> Instanz:
    """Instanz aus den Einstellungen. Bäume, Längen und Gewichte kommen aus getrennten Strömen desselben Zufalls-Seeds (SplitMix64),
    damit eine Änderung der Längen oder Gewichte den Baum nicht verändert."""
    n = s.n
    kanten = B.erzeuge(s.form, n, SplitMix64(s.seed * 4 + 1))
    if s.laengen != C.LAENGEN[0]:
        kanten = B.laengen_setzen(kanten, B.zufallslaengen(len(kanten), SplitMix64(s.seed * 4 + 2)))
    leitung_kante = min(C.LEITUNG_KANTE, n - 2)
    if s.leitung > 0 and kanten:
        u, v, _ = kanten[leitung_kante]
        kanten[leitung_kante] = (u, v, s.leitung)
    w = B.zufallsgewichte(n, SplitMix64(s.seed * 4 + 3)) if s.gewichte != C.GEWICHTE[0] else [1] * n
    gross_knoten = min(C.GROSS_KNOTEN, n - 1)
    if s.gross > 0:
        w[gross_knoten] = s.gross
    return Instanz(s.form, n, tuple(kanten), tuple(w), tuple(B.knotennamen(s.form, n)), gross_knoten, leitung_kante)


def neutral(inst: Instanz, gewichte: bool = False, laengen: bool = False) -> Instanz:
    """Dieselbe Instanz mit allen Bedarfen 1 (gewichte=True) und/oder allen Längen 1 (laengen=True)."""
    w = tuple([1] * inst.n) if gewichte else inst.w
    kanten = tuple((u, v, 1) for u, v, _ in inst.kanten) if laengen else inst.kanten
    return Instanz(inst.form, inst.n, kanten, w, inst.namen, inst.gross_knoten, inst.leitung_kante)


@dataclass(frozen=True)
class Analyse:
    settings: Settings
    inst: Instanz
    mitten: AU.Mitten
    absolut: tuple  # (u, v, t, radius) des absoluten Zentrums


def mitten_von(inst: Instanz) -> AU.Mitten:
    return AU.analysiere(inst.n, inst.kanten, inst.w)


def analyse(s: Settings) -> Analyse:
    inst = baue_instanz(s)
    m = mitten_von(inst)
    return Analyse(s, inst, m, Z.absolutes_zentrum(m.adj, m.zentrum))


# --------------------------------------------------------------------------------------------------------------------- Tabelle zu Experiment 1 und Verdikt


def groesste_rest(zentroid, menge) -> int:
    """Größte Restkomponente (Knotenzahl oder Gewicht) am besten Knoten der Menge."""
    return min(zentroid.groesste[v] for v in menge)


def absolut_text(inst: Instanz, absolut) -> str:
    u, v, t, radius = absolut
    nm = inst.namen
    if u == v or t == 0:
        ort = f"im Knoten {nm[u]}"
    else:
        ort = f"auf der Leitung {nm[u]}–{nm[v]}, {zahl(float(t), 1) if t.denominator > 1 else zahl(int(t))} von {nm[u]} entfernt"
    return f"Radius D/2 = {zahl(float(radius), 1) if radius.denominator > 1 else zahl(int(radius))}, {ort}"


def tabelle_mitten(a: Analyse) -> list[dict]:
    """Zeilen der Tabelle Kriterium → Wert → Knoten."""
    m, inst = a.mitten, a.inst
    nm = inst.namen
    zeilen = [
        {"Kriterium": "Zentrum (Jordan)", "Wert": f"größter Abstand {zahl(m.zentrum.radius)}", "Knoten": knoten(nm, m.zentrum.menge)},
        {"Kriterium": "Median (Goldman)", "Wert": f"kleinste Abstandssumme {zahl(m.median.wert)}", "Knoten": knoten(nm, m.median.menge)},
        {"Kriterium": "Zentroid nach Knotenzahl", "Wert": f"größte Restkomponente {zahl(groesste_rest(m.zentroid, m.zentroid.menge))} von {zahl(inst.n)} Knoten",
         "Knoten": knoten(nm, m.zentroid.menge)},
        {"Kriterium": "Gewichtetes Zentroid (= Median)",
         "Wert": f"größte Restkomponente {zahl(groesste_rest(m.zentroid_w, m.zentroid_w.menge))} von Gesamtbedarf {zahl(m.median.gesamt)}",
         "Knoten": knoten(nm, m.zentroid_w.menge)},
        {"Kriterium": "Absolutes Zentrum", "Wert": absolut_text(inst, a.absolut), "Knoten": "Punkt auf einer Leitung erlaubt"},
    ]
    return zeilen


def verdict_mitten(a: Analyse) -> tuple[str, str]:
    """Experiment 1: die drei Mitten dieses einen Netzes (ein Netz ist keine Regel; die Häufigkeit steht in Experiment 2)."""
    m, inst = a.mitten, a.inst
    nm = inst.namen
    C_, M_, Z_ = m.zentrum.menge, m.median.menge, m.zentroid.menge
    teile = [f"Zentrum {knoten(nm, C_)} (größter Abstand {zahl(m.zentrum.radius)})"]
    rest = groesste_rest(m.zentroid, Z_)
    if M_ == Z_:
        teile.append(f"Median und Zentroid {knoten(nm, M_)} (Abstandssumme {zahl(m.median.wert)}, größte Restkomponente {zahl(rest)} von {zahl(inst.n)} Knoten)")
    else:
        teile.append(f"Median {knoten(nm, M_)} (Abstandssumme {zahl(m.median.wert)})")
        teile.append(f"Zentroid nach Knotenzahl {knoten(nm, Z_)} (größte Restkomponente {zahl(rest)} von {zahl(inst.n)} Knoten)")
    text = "; ".join(teile) + "."
    if not inst.gleiche_gewichte:
        gleich = "gleich dem Median" if m.zentroid_w.menge == M_ else "NICHT gleich dem Median (Fehler)"
        text += (f" Gewichtetes Zentroid {knoten(nm, m.zentroid_w.menge)} (größte Restkomponente {zahl(groesste_rest(m.zentroid_w, m.zentroid_w.menge))} "
                 f"von Gesamtbedarf {zahl(m.median.gesamt)}), {gleich}.")
    if m.gemeinsam:
        text += " Zentrum und Zentroid nach Knotenzahl haben einen gemeinsamen Knoten."
    else:
        text += f" Zentrum und Zentroid nach Knotenzahl liegen {zahl(m.abstand)} Kanten auseinander."
    return "info", text


# --------------------------------------------------------------------------------------------------------------------- Eingefrorene Tabellen


@lru_cache(maxsize=1)
def lade_tabellen() -> dict:
    return json.loads(TABELLEN_PFAD.read_text(encoding="utf-8"))


def zelle(modell: str, n: int, lmax: int = 1, wmax: int = 1) -> dict | None:
    for z in lade_tabellen()["anteile"]:
        if z["modell"] == modell and z["n"] == n and z["lmax"] == lmax and z["wmax"] == wmax:
            return z
    return None


def aufzaehlung_zelle(n: int) -> dict:
    return lade_tabellen()["aufzaehlung"][str(n)]


def summe_bei_gewichten_eins() -> tuple[int, int]:
    """(Bäume, davon mit Median ungleich Zentroid) bei Gewichten 1: alle Zellen der Tabelle mit wmax = 1 und die Aufzählung n = 3..7."""
    t = lade_tabellen()
    baeume = sum(z["baeume"] for z in t["anteile"] if z["wmax"] == 1) + sum(v["baeume"] for v in t["aufzaehlung"].values())
    ungleich = sum(z["mz_ungleich"] for z in t["anteile"] if z["wmax"] == 1) + sum(v["mz_ungleich"] for v in t["aufzaehlung"].values())
    return baeume, ungleich


def beschreibung_zelle(z: dict) -> str:
    gew = "Bedarfe 1" if z["wmax"] == 1 else f"Bedarfe 1 bis {z['wmax']}"
    lan = "Längen 1" if z["lmax"] == 1 else f"Längen 1 bis {z['lmax']}"
    zw = {"Gleichverteilt": "gleichverteilt unter den beschrifteten Bäumen", "Rekursiv": "rekursiv", "Pfadnah": "pfadnah", "Sternnah": "sternnah"}[z["modell"]]
    return f"{zw}, n = {zahl(z['n'])}, {gew}, {lan}"


def verdict_anteile(z: dict, nachmessung: dict | None = None) -> tuple[str, str]:
    """Experiment 2: Anteil der Bäume, in denen Zentrum und Zentroid (nach Knotenzahl) keinen gemeinsamen Knoten haben."""
    beschr = beschreibung_zelle(z)
    text = (f"{beschr[0].upper() + beschr[1:]}: in {zahl(z['anteil'], 3)} (SE {zahl(z['anteil_se'], 3)}, {zahl(z['baeume'])} Bäume) der Bäume haben Zentrum und Zentroid "
            f"keinen gemeinsamen Knoten; mittlerer Abstand {zahl(z['abstand_mittel'], 2)} Kanten (SE {zahl(z['abstand_se'], 2)}, Maximum {zahl(z['abstand_max'])}) "
            f"bei mittlerem Durchmesser {zahl(z['durchmesser_mittel'], 1)}.")
    if nachmessung is not None:
        text += (f" Nachmessung mit anderem Zufalls-Seed: {zahl(nachmessung['anteil'], 3)} (SE {zahl(nachmessung['anteil_se'], 3)}, "
                 f"{zahl(nachmessung['baeume'])} Bäume).")
    n6 = aufzaehlung_zelle(6)
    n7 = aufzaehlung_zelle(7)
    text += (f" Gegenfall: bis n = 6 haben Zentrum und Zentroid in allen {zahl(n6['baeume'])} beschrifteten Bäumen mit 6 Knoten (und in allen kleineren) einen gemeinsamen Knoten; "
             f"bei n = 7 fehlt er in genau {zahl(n7['ohne_gemeinsam'])} von {zahl(n7['baeume'])} beschrifteten Bäumen.")
    return "info", text


# --------------------------------------------------------------------------------------------------------------------- Experiment 3: was hängt woran


FEST_TABELLE = [
    {"Mitte": "Zentrum (Jordan)", "Ort hängt an den Längen": "ja", "Ort hängt an den Bedarfen": "nein", "Wert (die Zahl) hängt an": "Längen (Radius, Durchmesser)"},
    {"Mitte": "Median = gewichtetes Zentroid", "Ort hängt an den Längen": "nein", "Ort hängt an den Bedarfen": "ja", "Wert (die Zahl) hängt an": "Längen und Bedarfen (Abstandssumme)"},
    {"Mitte": "Zentroid nach Knotenzahl", "Ort hängt an den Längen": "nein", "Ort hängt an den Bedarfen": "nein", "Wert (die Zahl) hängt an": "der Form des Baums (größte Restkomponente)"},
]


def variation(inst: Instanz) -> dict:
    """Dieses eine Netz unter drei Stellungen: wie eingestellt, alle Bedarfe 1, alle Längen 1 (Mengen und Werte der drei Mitten)."""
    def werte(i: Instanz) -> dict:
        m = mitten_von(i)
        return {"zentrum": m.zentrum.menge, "radius": m.zentrum.radius, "median": m.median.menge, "S": m.median.wert,
                "zentroid": m.zentroid.menge, "zentroid_w": m.zentroid_w.menge, "mitten": m}
    return {"so": werte(inst), "bedarfe_1": werte(neutral(inst, gewichte=True)), "laengen_1": werte(neutral(inst, laengen=True))}


def tabelle_variation(inst: Instanz, v: dict) -> list[dict]:
    nm = inst.namen

    def zeile(name, key, wert=None):
        z = {"Mitte": name, "wie eingestellt": knoten(nm, v["so"][key]), "alle Bedarfe 1": knoten(nm, v["bedarfe_1"][key]),
             "alle Längen 1": knoten(nm, v["laengen_1"][key])}
        return z
    return [zeile("Zentrum", "zentrum"), zeile("Median", "median"), zeile("Zentroid nach Knotenzahl", "zentroid"), zeile("Gewichtetes Zentroid", "zentroid_w")]


def verdict_haengt_an(inst: Instanz, v: dict) -> tuple[str, str]:
    """Experiment 3: was sich an DIESEM Netz ändert, wenn Bedarfe oder Längen auf 1 gesetzt werden. „Bleibt“ heißt nur: hier unverändert; der
    allgemeine Satz steht in der festen Tabelle darüber (das Zentrum hängt im Allgemeinen an den Längen, auch wenn es hier bleibt)."""
    nm = inst.namen
    so = v["so"]
    sätze = []
    if not inst.gleiche_gewichte:
        b1 = v["bedarfe_1"]
        if so["median"] != b1["median"]:
            alt = next(iter(sorted(b1["median"])))
            s_alt = so["mitten"].median.S[alt]
            sätze.append(f"Der Median wandert von {knoten(nm, b1['median'])} (alle Bedarfe 1) nach {knoten(nm, so['median'])} "
                         f"(Abstandssumme {zahl(so['S'])} dort gegen {zahl(s_alt)} am alten Median)")
        else:
            sätze.append(f"Der Median bleibt {knoten(nm, so['median'])}")
        bleibt = []
        if so["zentrum"] == b1["zentrum"]:
            bleibt.append(f"Zentrum {knoten(nm, so['zentrum'])}")
        if so["zentroid"] == b1["zentroid"]:
            bleibt.append(f"Zentroid nach Knotenzahl {knoten(nm, so['zentroid'])}")
        if bleibt:
            sätze[-1] += "; " + " und ".join(bleibt) + " bleiben"
    if not inst.gleiche_laengen:
        l1 = v["laengen_1"]
        if so["zentrum"] == l1["zentrum"]:
            s = (f"Das Zentrum bleibt hier {knoten(nm, so['zentrum'])} (im Allgemeinen hängt es an den Längen: Radius {zahl(so['radius'])} statt {zahl(l1['radius'])})")
        else:
            s = f"Das Zentrum wandert von {knoten(nm, l1['zentrum'])} (alle Längen 1) nach {knoten(nm, so['zentrum'])} (Radius {zahl(so['radius'])} statt {zahl(l1['radius'])})"
        if so["median"] == l1["median"]:
            s += f"; der Median bleibt {knoten(nm, so['median'])} (Abstandssumme {zahl(so['S'])} statt {zahl(l1['S'])})"
        else:
            s += f"; der Median wandert von {knoten(nm, l1['median'])} nach {knoten(nm, so['median'])} (Abstandssumme {zahl(so['S'])} statt {zahl(l1['S'])}): hier greifen Längen und Bedarfe zugleich"
        sätze.append(s)
    if not sätze:
        return "info", ("Alle Längen und alle Bedarfe sind 1: hier gibt es nichts zu variieren. Median und Zentroid nach Knotenzahl sind in diesem Fall dieselbe Menge "
                        "(Satz, in Experiment 2 an allen gezählten Bäumen ohne Ausnahme geprüft).")
    return "info", ". ".join(sätze) + "."


def satz_gewichte_eins() -> str:
    """Zählung aus der Tabelle: Median ungleich Zentroid bei Bedarfen 1."""
    baeume, ungleich = summe_bei_gewichten_eins()
    n7 = sum(v["baeume"] for v in lade_tabellen()["aufzaehlung"].values())
    return (f"Bei Bedarfen 1 ist Median ungleich Zentroid nach Knotenzahl in {zahl(ungleich)} von {zahl(baeume)} gezählten Bäumen "
            f"(davon {zahl(n7)} beschriftete Bäume mit 3 bis 7 Knoten vollständig aufgezählt, der Rest Zufallsbäume der Tabelle in Experiment 2): "
            "die erwarteten „drei verschiedenen Knoten“ gibt es nicht.")


# --------------------------------------------------------------------------------------------------------------------- Experiment 4: Zeit


ZEIT_NAMEN = {"linear_s": "linear (Umwurzeln)", "python_s": "Alle-Paare, Python", "scipy_s": "Alle-Paare, scipy-Dijkstra",
              "lp_ds_s": "LP (Simplex)", "lp_ipm_s": "LP (Innere Punkte)", "mip_s": "Standard-MIP"}


def zeit_live(n: int, wiederholungen: int, seed: int, zeitlimit: float) -> dict:
    """Misst auf `wiederholungen` gleichverteilten Bäumen (Längen und Bedarfe 1 bis 10) alle Verfahren; Rückgabe Mediane und Zielwert-Vergleich.
    Das lineare Verfahren und die Alle-Paare-Gegner rechnen Median (Abstandssummen) und Zentrum; die Löser den 1-Median."""
    zeiten = {k: [] for k in ZEIT_NAMEN}
    ziel_gleich = True
    mip_limit = 0
    rng = SplitMix64(seed)
    for _ in range(wiederholungen):
        kanten, w = zeit_instanz(n, rng)
        lin = zeit_linear_lauf(n, kanten, w)
        loe = zeit_loeser_lauf(n, kanten, w, lin["wert"], zeitlimit)
        for k in ("linear_s", "python_s", "scipy_s"):
            zeiten[k].append(lin[k])
        for k in ("lp_ds_s", "lp_ipm_s", "mip_s"):
            zeiten[k].append(loe[k])
        mip_limit += loe["mip_limit"]
        ziel_gleich = ziel_gleich and lin["ok"] and loe["ok"]
    return {"n": n, "laeufe": wiederholungen, "zeitlimit": zeitlimit, "mip_limit": mip_limit, "ziel_gleich": ziel_gleich,
            **{k: statistics.median(v) for k, v in zeiten.items()}}


def zeit_instanz(n: int, rng):
    """Ein gleichverteilter Baum mit Längen und Bedarfen 1 bis 10 (Zeitmessungen)."""
    kanten = B.laengen_setzen(B.gleichverteilt(n, rng), B.zufallslaengen(n - 1, rng))
    return kanten, B.zufallsgewichte(n, rng)


def zeit_linear_lauf(n: int, kanten, w) -> dict:
    """Ein Lauf des linearen Verfahrens (Median und Zentrum) und der beiden Alle-Paare-Gegner; `ok`: alle drei geben dieselbe Abstandssumme."""
    t0 = time.perf_counter()
    adj = B.adjazenz(n, kanten)
    wert_linear = median(B.wurzeln(adj, 0), w).wert
    Z.zentrum(adj)
    t_linear = time.perf_counter() - t0
    t0 = time.perf_counter()
    adj = B.adjazenz(n, kanten)
    D = G.alle_paare_python(adj)
    wert_python = min(G.abstandssummen(D, w))
    [max(zeile) for zeile in D]
    t_python = time.perf_counter() - t0
    t0 = time.perf_counter()
    Ds = G.alle_paare_scipy(n, kanten)
    wert_scipy = float((Ds @ np.asarray(w, dtype=float)).min())
    t_scipy = time.perf_counter() - t0
    ok = wert_python == wert_linear and abs(wert_scipy - wert_linear) < 1e-6
    return {"linear_s": t_linear, "python_s": t_python, "scipy_s": t_scipy, "wert": wert_linear, "ok": ok}


def zeit_loeser_lauf(n: int, kanten, w, wert_linear: int, zeitlimit: float) -> dict:
    """Ein Lauf der beiden LP-Relaxationen und des Standard-MIP; `ok`: jeder zu Ende gerechnete (bewiesene) Lauf hat den Zielwert des linearen Verfahrens."""
    lp1 = G.lp_relaxation(n, kanten, w, "highs-ds")
    lp2 = G.lp_relaxation(n, kanten, w, "highs-ipm")
    mip = G.standard_mip(n, kanten, w, zeitlimit)
    ok = all(abs(lauf.wert - wert_linear) < 1e-6 for lauf in (lp1, lp2, mip) if lauf.bewiesen)
    return {"lp_ds_s": lp1.zeit, "lp_ipm_s": lp2.zeit, "mip_s": mip.zeit, "mip_limit": int(not mip.bewiesen), "ok": ok}


def verdict_zeit(r: dict) -> tuple[str, str]:
    """Experiment 4: Median der Wanduhrzeiten (Zeile r mit linear_s, python_s, scipy_s, lp_ds_s, lp_ipm_s, mip_s, laeufe, mip_limit, zeitlimit, ziel_gleich)."""
    n, k = r["n"], r["laeufe"]
    mip = (f"Standard-MIP {sek(r['mip_s'])}" if r["mip_limit"] == 0 else
           f"Standard-MIP erreichte in {r['mip_limit']} von {k} Läufen das Zeitlimit von {zahl(r['zeitlimit'])} s (nichts bewiesen)")
    text = (f"n = {zahl(n)} (gleichverteilte Bäume, Längen und Bedarfe 1 bis 10, Median über {k} Läufe, Wanduhr einschließlich Abstandsmatrix und Modellaufbau): "
            f"linear {sek(r['linear_s'])}, Alle-Paare in Python {sek(r['python_s'])}, Alle-Paare mit scipy {sek(r['scipy_s'])}, LP-Relaxation (Simplex) {sek(r['lp_ds_s'])}, "
            f"LP-Relaxation (Innere Punkte) {sek(r['lp_ipm_s'])}, {mip}. ")
    text += ("Jeder zu Ende gerechnete Löserlauf hat den Zielwert des linearen Verfahrens. " if r["ziel_gleich"] else "ACHTUNG: ein Zielwert weicht ab. ")
    if r["mip_limit"] == 0:
        text += (f"Das Standard-MIP braucht das {zahl(r['mip_s'] / r['lp_ds_s'], 1)}-Fache der LP-Zeit (Simplex) desselben Modells; bei p = 1 ist die LP-Relaxation "
                 "ganzzahlig, das MIP löst also dieselbe Aufgabe mit mehr Aufwand. ")
    else:
        text += ("Wo das Zeitlimit erreicht wurde, ist nichts bewiesen und „unzulässig“ nicht gemeint; die LP-Relaxation desselben Modells ist bei p = 1 ganzzahlig "
                 f"und brauchte {sek(r['lp_ds_s'])} (Simplex). ")
    text += (f"Gleiche Sprache gegen gleiche Sprache: Alle-Paare in Python braucht das {zahl(r['python_s'] / r['linear_s'], 0)}-Fache des linearen Verfahrens "
             "(ebenfalls Python). Löser und scipy rechnen in kompiliertem Code und mit n + n² Variablen gegen n Knoten: ihr Abstand zum linearen Verfahren "
             "vergleicht Modellgröße und Sprache, nicht die Verfahren allein.")
    return "info", text


def tabelle_zeit_eingefroren() -> list[dict]:
    t = lade_tabellen()["zeit_loeser"]
    zeilen = []
    def bereich(r, key):
        alle = r[key + "_alle"]
        return f"{sek(r[key])} ({sek(min(alle))} bis {sek(max(alle))})"

    for r in t:
        mip = bereich(r, "mip_s") + (f", Zeitlimit {zahl(r['zeitlimit'])} s in {r['mip_limit']} von {r['laeufe']}" if r["mip_limit"] else "")
        zeilen.append({"n": r["n"], "Läufe": r["laeufe"], "LP (Simplex)": bereich(r, "lp_ds_s"), "LP (Innere Punkte)": bereich(r, "lp_ipm_s"),
                       "Standard-MIP": mip, "MIP ÷ LP-Simplex": zahl(r["mip_s"] / r["lp_ds_s"], 1), "gleicher Zielwert": "ja" if r["ziel_gleich"] else "nein"})
    return zeilen


def tabelle_zeit_linear() -> list[dict]:
    zeilen = []
    for r in lade_tabellen()["zeit_linear"]:
        zeilen.append({"n": r["n"], "linear": sek(r["linear_s"]), "Alle-Paare Python": sek(r["python_s"]), "Alle-Paare scipy": sek(r["scipy_s"]),
                       "Python ÷ linear": zahl(r["python_s"] / r["linear_s"], 0)})
    return zeilen


# --------------------------------------------------------------------------------------------------------------------- Experiment 5: p = 2


def p2_analyse(inst: Instanz) -> dict:
    adj = B.adjazenz(inst.n, inst.kanten)
    D = G.alle_paare_python(adj)
    summen = G.abstandssummen(D, list(inst.w))
    m1 = frozenset(v for v, s in enumerate(summen) if s == min(summen))
    best1 = min(summen)
    best2, paare = G.p_median_aufzaehlung(D, list(inst.w), 2)
    geschachtelt = any(set(p) & m1 for p in paare)
    return {"median1": m1, "wert1": best1, "wert2": best2, "paare": paare, "geschachtelt": geschachtelt, "n": inst.n}


def verdict_p2(r: dict, namen) -> tuple[str, str]:
    paare = r["paare"]
    zeig = "; ".join("{" + ", ".join(namen[v] for v in p) + "}" for p in paare[:3])
    if len(paare) > 3:
        zeig += f" … ({len(paare)} beste Paare)"
    text = f"1-Median {{{', '.join(namen[v] for v in sorted(r['median1']))}}} (Summe {zahl(r['wert1'])}); bestes Paar {zeig} (Summe {zahl(r['wert2'])}): "
    if r["geschachtelt"]:
        text += "ein bestes Paar enthält einen 1-Median. In diesem Netz gilt die Schachtelung; eine Häufigkeit folgt daraus nicht."
        return "info", text
    text += "kein bestes Paar enthält einen 1-Median. Der Median für p = 1 ist hier kein Baustein der Lösung für p = 2."
    return "warning", text


def p2_zaehlung(n: int, baeume: int, seed: int) -> dict:
    """Zählt unter `baeume` gleichverteilten beschrifteten Bäumen mit n Knoten (Längen und Bedarfe 1), in wie vielen kein bestes Paar einen 1-Median enthält."""
    rng = SplitMix64(seed)
    ohne = 0
    for _ in range(baeume):
        kanten = B.gleichverteilt(n, rng)
        inst = Instanz("Gleichverteilt", n, tuple(kanten), tuple([1] * n), tuple(str(i) for i in range(n)), 0, 0)
        ohne += not p2_analyse(inst)["geschachtelt"]
    return {"n": n, "baeume": baeume, "ohne": ohne}


def satz_p2_zaehlung(z: dict) -> str:
    return (f"Zählung: unter {zahl(z['baeume'])} gleichverteilt gezogenen beschrifteten Bäumen mit {z['n']} Knoten (alle Längen und Bedarfe 1) enthält in "
            f"{zahl(z['ohne'])} kein bestes Paar einen 1-Median.")


# --------------------------------------------------------------------------------------------------------------------- Experiment 6: Zerlegungen


def zerlegung_von(n: int, kanten) -> dict:
    adj = B.adjazenz(n, kanten)
    ebenen, _ = ZL.zentroid_zerlegung(adj)
    leicht, ketten = ZL.heavy_light(B.wurzeln(adj, 0))
    return {"n": n, "ebenen": ebenen, "schranke_ebenen": ZL.schranke_ebenen(n), "leicht": leicht, "schranke_leicht": ZL.schranke_leicht(n), "ketten": ketten}


def gegenpole(n: int) -> dict:
    """Pfad (Wurzel am Ende), Binärbaum und Stern mit n Knoten: Ebenen und leichte Kanten."""
    return {name: zerlegung_von(n, B.erzeuge(name, n, None)) for name in ("Pfad", "Binärbaum", "Stern")}


def zerlegung_zelle(modell: str, n: int) -> dict | None:
    for z in lade_tabellen()["zerlegung"]:
        if z["modell"] == modell and z["n"] == n:
            return z
    return None


def verdict_zerlegung(z: dict | None, live: dict, pole: dict) -> tuple[str, str]:
    """Experiment 6: Ebenen der Zentroid-Zerlegung und leichte Kanten (Heavy-Light, Wurzel Knoten 0) gegen die Schranken. Pfad: Wurzel am Ende."""
    n = live["n"]
    text = (f"Dieses Netz (n = {zahl(n)}): {zahl(live['ebenen'])} Ebenen der Zentroid-Zerlegung (Schranke {zahl(live['schranke_ebenen'])}), "
            f"{zahl(live['leicht'])} leichte Kanten auf dem ungünstigsten Weg von der Wurzel (Schranke {zahl(live['schranke_leicht'])}). ")
    if z is not None:
        text += (f"Tabelle ({z['modell'].lower()}, n = {zahl(z['n'])}, {zahl(z['baeume'])} Bäume): mittlere Ebenenzahl {zahl(z['ebenen_mittel'], 2)} (SE {zahl(z['ebenen_se'], 2)}), "
                 f"mittlere größte Zahl leichter Kanten {zahl(z['leicht_mittel'], 2)} (SE {zahl(z['leicht_se'], 2)}). ")
    p = pole
    text += (f"Gegenpole mit n = {zahl(n)}: Pfad (Wurzel am Ende) {p['Pfad']['ebenen']} Ebenen und {p['Pfad']['leicht']} leichte Kanten, "
             f"Binärbaum {p['Binärbaum']['ebenen']} und {p['Binärbaum']['leicht']}, Stern {p['Stern']['ebenen']} und {p['Stern']['leicht']}.")
    return "info", text


# --------------------------------------------------------------------------------------------------------------------- Nachmessung und Tabellen


def nachmessung_anzahl(n: int) -> int:
    """Zahl der Bäume je Klick auf „Nachmessen“: bei großem n weniger (O(n) je Baum)."""
    return C.NACHMESS_BAEUME if n <= C.NACHMESS_GROSS else C.NACHMESS_BAEUME_GROSS


def nachmessung(modell: str, n: int) -> dict:
    """Dieselbe Messung wie in der eingefrorenen Tabelle (Bedarfe 1, Längen 1), mit eigenem Zufalls-Seed und weniger Bäumen."""
    return AU.messung(modell, n, nachmessung_anzahl(n), C.NACHMESS_SEED + n, pruefung=0)


def tabelle_anteile() -> list[dict]:
    zeilen = []
    for z in lade_tabellen()["anteile"]:
        zeilen.append({"Modell": z["modell"], "n": z["n"], "Bäume": z["baeume"], "Bedarfe": "1" if z["wmax"] == 1 else f"1 bis {z['wmax']}",
                       "Längen": "1" if z["lmax"] == 1 else f"1 bis {z['lmax']}", "Anteil ohne gemeinsamen Knoten": zahl(z["anteil"], 3),
                       "SE": zahl(z["anteil_se"], 3), "mittlerer Abstand (Kanten)": zahl(z["abstand_mittel"], 2),
                       "Maximum": z["abstand_max"], "Median ≠ Zentroid": z["mz_ungleich"]})
    return zeilen


def tabelle_zerlegung() -> list[dict]:
    zeilen = []
    for z in lade_tabellen()["zerlegung"]:
        zeilen.append({"Modell": z["modell"], "n": z["n"], "Bäume": z["baeume"], "Ebenen (Mittel)": zahl(z["ebenen_mittel"], 2), "SE Ebenen": zahl(z["ebenen_se"], 2),
                       "Ebenen (Maximum)": z["ebenen_max"], "Schranke Ebenen": z["schranke_ebenen"], "leichte Kanten (Mittel)": zahl(z["leicht_mittel"], 2),
                       "SE leichte Kanten": zahl(z["leicht_se"], 2), "leichte Kanten (Maximum)": z["leicht_max"], "Schranke leichte Kanten": z["schranke_leicht"],
                       "Schranke verletzt": z["verstoesse"]})
    return zeilen


# --------------------------------------------------------------------------------------------------------------------- Texte der Grenzen


def grenzen_markdown() -> str:
    return f"""
* **Nur Bäume.** Ein Netz mit Ring oder Masche hat andere Mitten; die Verfahren hier (Weglänge eindeutig, Umwurzeln) gelten nur ohne Ring.
* **Abstand ist die Weglänge.** Keine Kapazitäten, keine Hydraulik, keine Verluste; Bedarf und Länge sind ganze Zahlen (Bedarf ≥ 0, Länge > 0). Die Mitte eines echten Netzes
  hängt an viel mehr als diesen beiden Größen.
* **Die Zahlen gelten je Baummodell.** „Zufallsbaum“ ist keine einzelne Verteilung: gleichverteilt (alle beschrifteten Bäume gleich wahrscheinlich, Prüfer-Folge), rekursiv (jeder
  Knoten hängt gleichverteilt an einem früheren), pfadnah und sternnah (mit Wahrscheinlichkeit 0,9 am vorigen Knoten bzw. am Knoten 0, sonst gleichverteilt unter den früheren).
  Dass der Anteil in einem Modell klein, im anderen groß ist, zeigt, dass die Antwort an der Verteilung hängt; ein echtes Netz ist keines davon.
* **Ein Netz ist keine Regel.** Das Verdikt zur Kernfrage gilt für das eingestellte Netz; die Häufigkeiten stehen in der Tabelle mit Zahl der Bäume und Standardfehler.
* **Median und Zentroid nach Knotenzahl sind bei Bedarfen 1 gleich** (Satz mit Herleitung, in allen gezählten Bäumen bestätigt). Mit ungleichen Bedarfen ist der Median das
  *gewichtete* Zentroid, das Zentroid nach Knotenzahl kann abweichen; die Demo zeigt beide.
* **Zeiten sind Wanduhrzeiten** auf einem Rechner, ohne feste Thread-Zahl der Löser, mit wenigen Läufen (n = 150 drei, n = 300 zwei Läufe); sie schwanken mit der Last der
  Maschine, Verhältnisse sind grob. Das Standard-MIP ist bei p = 1 ein schwacher Gegner und kein Maß dafür, wie schwer das Problem ist.
* **Zwei Standorte** werden nur durch Aufzählung aller Paare für n ≤ {C.P2_N_MAX} gelöst; die Zählung über Zufallsbäume gilt für n = {C.P2_ZAEHLUNG_N} und das gleichverteilte Modell.
* **Heavy-Light** wird hier nur als Schranke für leichte Kanten gezählt, nicht als Anfrageverfahren gebaut.
"""


def annahmen_markdown() -> str:
    return f"""
**Annahmen**
* Alle Daten sind erfunden. Das Fernwärme-Stichnetz ist eine Kulisse: ein Pfad P0 bis P6 mit Blättern an P1 (bei n = 12 das Handbeispiel).
* Zentrum nach Jordan (kleinste größte Entfernung zu einem Knoten, Knoten statt Punkte), Median nach Goldman (kleinste gewichtete Entfernungssumme, nur an Knoten gesucht),
  Zentroid nach Knotenzahl (jede Restkomponente höchstens n/2 Knoten) und gewichtet (höchstens W/2).
* Gleichstände bleiben als Menge erhalten: eine Mitte ist ein Knoten oder zwei benachbarte Knoten (Zentrum, Zentroid), beim Median beliebig viele mit gleicher Summe.
* Bei der Zentroid-Zerlegung ist bei zwei Zentroiden die Wahl frei und ändert die Ebenenzahl; die Demo nimmt das beim Abstieg vom Startknoten zuerst erreichte, die Schranke gilt für jede Wahl.
* Das **absolute Zentrum** (Punkt darf auf einer Leitung liegen) hat den Radius D/2 und wird nur in der Tabelle zu Experiment 1 genannt.
* Zufalls-Seed und Netz: ein Zufalls-Seed bestimmt Baum, Längen und Bedarfe aus getrennten Strömen; die Stellung „Längen alle 1“ oder „Bedarfe alle 1“ ändert den Baum nicht.
* Die Regler „Bedarf des Knotens Nr. {C.GROSS_KNOTEN}“ und „Länge der Leitung Nr. {C.LEITUNG_KANTE}“ stehen auf 0, wenn sie nichts ändern sollen.

**Bekannte Probleme und offene Punkte**
* Die eingefrorenen Tabellen entstehen mit `tools/bzt_make_tables.py` (feste Zufalls-Seeds); die Zeit-Tabellen hängen an einem Rechner und werden beim Neuerzeugen anders.
* Warum das Standard-MIP gegenüber der LP-Relaxation länger braucht, ist nicht untersucht.
* Jordan (1869) und Goldman (1971) sind nur aus Suchtreffern und Zusammenfassungen gelesen, nicht an den Originalen geprüft; die Demo behauptet keine Neuheit.
* Die Klick-Experimente (Nachmessen, Zeiten messen) dauern etwa eine Sekunde und nennen das in ihrem Spinner; auf einem langsameren Rechner dauern sie länger.
* Kein PDF-Export (bewusst nicht umgesetzt).
"""
