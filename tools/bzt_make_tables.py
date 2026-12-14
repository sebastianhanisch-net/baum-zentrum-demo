"""Erzeuger der eingefrorenen Tabellen `bzt_tables.json` (Experimente 2, 4, 6 und die Aufzählung kleiner Bäume).

    python tools/bzt_make_tables.py --write aufzaehlung|anteile|zerlegung|zeit|alles
    python tools/bzt_make_tables.py --check          # rechnet die deterministischen Teile neu und vergleicht sie mit der Datei (etwa 1 bis 2 Minuten)

ENTSCHEIDUNGSKRITERIEN (vor dem ersten Lauf festgelegt, 2026-12-13; die Kernaussagen werden an ihnen gemessen, nicht umgekehrt):
  K1  Satz „Median = Zentroid bei Bedarfen 1“: gilt als bestätigt, wenn in der Aufzählung n = 3..7 und in allen Zellen mit Bedarfen 1 die Zahl
      „Median ungleich Zentroid“ 0 ist. Eine einzige Ausnahme kippt die Kernbotschaft, und die README sagt es.
  K2  Satz „Median = gewichtetes Zentroid (Goldman)“: gilt als bestätigt, wenn „mzw_ungleich“ in allen Zellen mit Bedarfen 1 bis 10 gleich 0 ist.
  K3  Gegenfall „bis n = 6 haben Zentrum und Zentroid immer einen gemeinsamen Knoten“: gilt, wenn die Aufzählung für n = 3..6 genau 0 Bäume ohne
      gemeinsamen Knoten zählt; für n = 7 wird die Zahl berichtet, wie sie ist (erwartet 840 von 16.807).
  K4  Anteile gelten nur als Zahl mit Modell, n, Zahl der Bäume und Standardfehler (SE = sqrt(p (1 - p) / Bäume)); eine Rangfolge der Modelle wird
      nur genannt, wenn die Unterschiede mehr als drei SE betragen.
  K5  Zerlegung: Schranken (Ebenen <= floor(log2 n) + 1, leichte Kanten <= floor(log2 n)) gelten als bestätigt bei 0 Verstößen in allen Zellen.
  K6  Zeit: nur die gemessene Einstellung (scipy.optimize.milp und linprog, threads nicht einstellbar) wird beschrieben; Zeiten sind nie Testgrößen.
      Gleichheit der Zielwerte: jeder bis zum Ende gerechnete Löserlauf muss den Zielwert des linearen Verfahrens haben.

ZUFALLS-SEEDS: Zelle (Modell i, n, lmax, wmax): TABELLE_SEED + 100003 * i + 7919 * n + 17 * lmax + 31 * wmax. Bäume, Längen und Bedarfe kommen aus drei
getrennten Strömen (siehe bzt_auswertung.messung). Die App zeigt Instanzen mit anderen Zufalls-Seeds (Seitenleiste) und misst nach mit NACHMESS_SEED."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import bzt_auswertung as AU  # noqa: E402
import bzt_baeume as B  # noqa: E402
import bzt_constants as C  # noqa: E402
import bzt_evaluation as EV  # noqa: E402
from bzt_rng import SplitMix64  # noqa: E402
from bzt_zerlegung import schranke_ebenen, schranke_leicht  # noqa: E402

DATEI = ROOT / "bzt_tables.json"
VERSION = 1


def zell_seed(modell: str, n: int, lmax: int, wmax: int) -> int:
    return C.TABELLE_SEED + 100003 * AU.MODELLE.index(modell) + 7919 * n + 17 * lmax + 31 * wmax


def anteile() -> list[dict]:
    zellen = []
    for modell in AU.MODELLE:
        for n in C.ANTEIL_N:
            zellen.append(AU.messung(modell, n, C.ANTEIL_BAEUME[n], zell_seed(modell, n, 1, 1)))
    # Varianten für Gleichverteilt: Längen 1 bis 10 (Zentrum ändert sich, Median nicht) und Bedarfe 1 bis 10 (Median gegen Zentroid nach Knotenzahl)
    for n in (100, 1000):
        zellen.append(AU.messung("Gleichverteilt", n, C.ANTEIL_BAEUME[n], zell_seed("Gleichverteilt", n, 10, 1), lmax=10))
        zellen.append(AU.messung("Gleichverteilt", n, C.ANTEIL_BAEUME[n], zell_seed("Gleichverteilt", n, 1, 10), wmax=10))
    return zellen


def aufzaehlung() -> dict:
    return {str(n): AU.aufzaehlung(n) for n in range(3, 8)}


def zerlegung() -> list[dict]:
    zeilen = []
    for modell in AU.MODELLE:
        for n in C.ZERLEGUNG_N:
            zeilen.append(zerlegung_zelle(modell, n))
    return zeilen


def zerlegung_zelle(modell: str, n: int) -> dict:
    anzahl = C.ZERLEGUNG_BAEUME[n]
    rng = SplitMix64(C.TABELLE_SEED + 100003 * AU.MODELLE.index(modell) + 7919 * n + 5)
    ebenen, leicht = [], []
    verstoesse = 0
    for _ in range(anzahl):
        r = EV.zerlegung_von(n, B.erzeuge(modell, n, rng))
        ebenen.append(r["ebenen"])
        leicht.append(r["leicht"])
        verstoesse += r["ebenen"] > r["schranke_ebenen"] or r["leicht"] > r["schranke_leicht"]
    e_mu, e_se = AU.mittel_se(ebenen)
    l_mu, l_se = AU.mittel_se(leicht)
    return {"modell": modell, "n": n, "baeume": anzahl, "ebenen_mittel": e_mu, "ebenen_se": e_se, "ebenen_max": max(ebenen),
            "schranke_ebenen": schranke_ebenen(n), "leicht_mittel": l_mu, "leicht_se": l_se, "leicht_max": max(leicht),
            "schranke_leicht": schranke_leicht(n), "verstoesse": verstoesse}


def zeit() -> tuple[list[dict], list[dict]]:
    linear = []
    for n in C.ZEIT_LINEAR_N:
        rng = SplitMix64(C.ZEIT_SEED + n)
        lauf = {"linear_s": [], "python_s": [], "scipy_s": []}
        ok = True
        for _ in range(C.ZEIT_LINEAR_LAEUFE):
            kanten, w = EV.zeit_instanz(n, rng)
            r = EV.zeit_linear_lauf(n, kanten, w)
            ok = ok and r["ok"]
            for k in lauf:
                lauf[k].append(r[k])
        linear.append({"n": n, "laeufe": C.ZEIT_LINEAR_LAEUFE, "ziel_gleich": ok,
                       **{k: statistics.median(v) for k, v in lauf.items()}, **{k + "_alle": v for k, v in lauf.items()}})
        print("zeit linear", n, linear[-1]["linear_s"], linear[-1]["python_s"], flush=True)
    loeser = []
    for n in C.ZEIT_TABELLE_N:
        rng = SplitMix64(C.ZEIT_SEED + 1000 + n)
        lauf = {"lp_ds_s": [], "lp_ipm_s": [], "mip_s": []}
        ok = True
        limit = 0
        for _ in range(C.ZEIT_TABELLE_LAEUFE[n]):
            kanten, w = EV.zeit_instanz(n, rng)
            wert = EV.zeit_linear_lauf(n, kanten, w)["wert"]
            r = EV.zeit_loeser_lauf(n, kanten, w, wert, C.TABELLE_MIP_ZEITLIMIT)
            ok = ok and r["ok"]
            limit += r["mip_limit"]
            for k in lauf:
                lauf[k].append(r[k])
            print("zeit loeser", n, {k: round(v[-1], 3) for k, v in lauf.items()}, "limit", limit, flush=True)
        loeser.append({"n": n, "laeufe": C.ZEIT_TABELLE_LAEUFE[n], "zeitlimit": C.TABELLE_MIP_ZEITLIMIT, "mip_limit": limit, "ziel_gleich": ok,
                       **{k: statistics.median(v) for k, v in lauf.items()}, **{k + "_alle": v for k, v in lauf.items()}})
    return linear, loeser


def lesen() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {"version": VERSION}


def schreiben(daten: dict) -> None:
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def kriterien(daten: dict) -> list[str]:
    """Prüft K1 bis K3 und K5 an der Datei; Rückgabe: Liste der verletzten Kriterien (leer = alle bestätigt)."""
    probleme = []
    if any(v["mz_ungleich"] for v in daten["aufzaehlung"].values()):
        probleme.append("K1: Aufzählung mit Median != Zentroid")
    for z in daten["anteile"]:
        if z["wmax"] == 1 and z["mz_ungleich"]:
            probleme.append(f"K1: {z['modell']} n={z['n']} lmax={z['lmax']}: {z['mz_ungleich']} Bäume mit Median != Zentroid")
        if z["wmax"] > 1 and z["mzw_ungleich"]:
            probleme.append(f"K2: {z['modell']} n={z['n']}: {z['mzw_ungleich']} Bäume mit Median != gewichtetes Zentroid")
    if any(daten["aufzaehlung"][str(n)]["ohne_gemeinsam"] for n in range(3, 7)):
        probleme.append("K3: Baum ohne gemeinsamen Knoten bei n <= 6")
    if any(z["verstoesse"] for z in daten["zerlegung"]):
        probleme.append("K5: Schranke verletzt")
    return probleme


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", choices=["aufzaehlung", "anteile", "zerlegung", "zeit", "alles"])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.write:
        daten = lesen()
        daten["version"] = VERSION
        t0 = time.time()
        if args.write in ("aufzaehlung", "alles"):
            daten["aufzaehlung"] = aufzaehlung()
        if args.write in ("anteile", "alles"):
            daten["anteile"] = anteile()
        if args.write in ("zerlegung", "alles"):
            daten["zerlegung"] = zerlegung()
        if args.write in ("zeit", "alles"):
            daten["zeit_linear"], daten["zeit_loeser"] = zeit()
        schreiben(daten)
        print(f"geschrieben: {DATEI.name} ({time.time() - t0:.0f} s)")
        if all(k in daten for k in ("aufzaehlung", "anteile", "zerlegung")):
            p = kriterien(daten)
            print("Kriterien K1 bis K3 und K5:", "alle bestätigt" if not p else p)
        return 0
    if args.check:
        daten = lesen()
        fehler = 0
        neu = {"aufzaehlung": aufzaehlung(), "anteile": anteile(), "zerlegung": zerlegung()}
        for k, v in neu.items():
            if daten.get(k) != v:
                fehler += 1
                print("ABWEICHUNG in", k)
        for k in ("zeit_linear", "zeit_loeser"):
            for r in daten.get(k, []):
                if not r["ziel_gleich"]:
                    fehler += 1
                    print("Zielwerte verschieden in", k, r["n"])
        p = kriterien(daten)
        fehler += len(p)
        print(f"GESAMT: {len(neu) + 2} Prüfungen, {fehler} Fehler" + (f" ({p})" if p else ""))
        return 1 if fehler else 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
