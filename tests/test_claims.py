"""Behauptungen der README: jede Zahl steht hier, aus `bzt_tables.json` abgelesen und für kleine Zellen von Grund auf neu gerechnet (DEMO-PLAYBOOK §4).

Drei Stufen: (1) die README enthält genau die Zeichenketten, die sich aus der Tabelle ergeben; (2) die Tabelle ist reproduzierbar: die ersten 50 Bäume jeder Zelle und
die kleinen Zellen ganz werden mit demselben Zufalls-Seed neu gerechnet (exakte Ganzzahlen, plattformgleich durch SplitMix64); (3) die Sätze (Median, Zentrum bei Längen 1)
werden an Familien von Bäumen geprüft. Zeiten sind Wanduhrzeiten und werden nicht neu gemessen, nur ihre Form und ihre Verhältnisse gelesen."""

import importlib.util
from pathlib import Path

import pytest

import bzt_auswertung as AU
import bzt_baeume as B
import bzt_constants as C
import bzt_evaluation as ev
from bzt_zerlegung import schranke_ebenen, schranke_leicht

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
T = ev.lade_tabellen()
Z = ev.zahl


def zelle(modell, n, lmax=1, wmax=1):
    z = ev.zelle(modell, n, lmax, wmax)
    assert z is not None
    return z


def tabellen_werkzeug():
    spec = importlib.util.spec_from_file_location("bzt_make_tables", ROOT / "tools" / "bzt_make_tables.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


# --- (1) README gegen Tabelle ---------------------------------------------------------------------------------------------------------------


def test_readme_anteile_je_modell_und_n():
    for modell in AU.MODELLE:
        teile = []
        for n in C.ANTEIL_N:
            z = zelle(modell, n)
            teile.append(f"n = {Z(n)}: {Z(z['anteil'], 3)} (SE {Z(z['anteil_se'], 3)}")
        zeile = next(line for line in README.splitlines() if line.startswith(f"| {modell.lower()} |") or (modell == "Gleichverteilt" and "Zufallsbäumen, gleichverteilt" in line))
        for teil in teile:
            assert teil in zeile, (modell, teil)


def test_readme_zahl_der_baeume_je_zelle():
    z = {n: zelle("Gleichverteilt", n) for n in C.ANTEIL_N}
    assert [z[n]["baeume"] for n in C.ANTEIL_N] == [10000, 5000, 1000, 300]
    for text in ("10.000 Bäume", "5.000)", "1.000)", "300)"):
        assert text in README
    # Baumzahl je Zelle steht in jeder Modellzeile (nicht nur bei gleichverteilt) und ist in allen vier Modellen gleich
    for modell in AU.MODELLE:
        zeile = next(line for line in README.splitlines() if line.startswith(f"| {modell.lower()} |") or (modell == "Gleichverteilt" and "Zufallsbäumen, gleichverteilt" in line))
        for n, baeume in zip(C.ANTEIL_N, (10000, 5000, 1000, 300)):
            assert zelle(modell, n)["baeume"] == baeume
            assert f"n = {Z(n)}: {Z(zelle(modell, n)['anteil'], 3)} (SE {Z(zelle(modell, n)['anteil_se'], 3)}, {Z(baeume)}" in zeile, (modell, n)


def test_readme_laengen_und_bedarfe_varianten():
    l100, l1000 = zelle("Gleichverteilt", 100, lmax=10), zelle("Gleichverteilt", 1000, lmax=10)
    assert f"n = 100: {Z(l100['anteil'], 3)} (SE {Z(l100['anteil_se'], 3)}, 5.000 Bäume); n = 1.000: {Z(l1000['anteil'], 3)} (SE {Z(l1000['anteil_se'], 3)}, 1.000 Bäume)" in README
    w100, w1000 = zelle("Gleichverteilt", 100, wmax=10), zelle("Gleichverteilt", 1000, wmax=10)
    assert (w100["mz_ungleich"], w100["baeume"], w1000["mz_ungleich"], w1000["baeume"]) == (1438, 5000, 161, 1000)
    assert f"n = 100 in {Z(w100['mz_ungleich'])} von 5.000 Bäumen ({Z(w100['mz_ungleich'] / w100['baeume'], 3)}); n = 1.000 in {Z(w1000['mz_ungleich'])} von 1.000 ({Z(w1000['mz_ungleich'] / w1000['baeume'], 3)})" in README
    assert w100["mzw_ungleich"] == w1000["mzw_ungleich"] == 0 and "Median ungleich gewichtetes Zentroid: in 0 dieser Bäume" in README


def test_readme_aufzaehlung_summen_und_840():
    a = T["aufzaehlung"]
    assert [a[str(n)]["baeume"] for n in range(3, 8)] == [3, 16, 125, 1296, 16807] == [n ** (n - 2) for n in range(3, 8)]
    assert sum(v["baeume"] for v in a.values()) == 18247
    assert [a[str(n)]["ohne_gemeinsam"] for n in range(3, 8)] == [0, 0, 0, 0, 840]
    assert all(v["mz_ungleich"] == 0 for v in a.values())
    assert round(840 / 16807, 3) == 0.050
    for text in ("18.247", "3 + 16 + 125 + 1.296 + 16.807", "840 von 16.807", "(0,050)", "7!/3! = 840", "einer von 11 unbeschrifteten Formen"):
        assert text in README


def test_readme_gezaehlte_baeume_ohne_ausnahme():
    baeume, ungleich = ev.summe_bei_gewichten_eins()
    assert (baeume, ungleich) == (89447, 0)
    assert "In 0 von 89.447 gezählten Bäumen" in README and "kein Gegenbeispiel in 89.447" in README


def test_readme_stichnetz_zahlen():
    a = ev.analyse(ev.Settings())
    assert (a.mitten.zentrum.radius, a.mitten.median.wert, a.mitten.zentroid.groesste[1], a.mitten.abstand) == (3, 21, 5, 2)
    g = ev.analyse(ev.Settings(gross=8))
    assert g.mitten.median.wert == 47 and g.mitten.median.gesamt == 19
    lang = ev.analyse(ev.Settings(leitung=10))
    assert (lang.mitten.zentrum.radius, lang.mitten.median.wert) == (12, 57)
    for text in ("Abstandssumme 21, größte Restkomponente 5 von 12", "Median P4 (Summe 47)", "Radius 12 statt 3", "Summe 57 statt 21"):
        assert text in README


def test_readme_zeiten_sind_aus_der_tabelle_gelesen():
    lin = {r["n"]: r for r in T["zeit_linear"]}
    loe = {r["n"]: r for r in T["zeit_loeser"]}
    r = {**lin[100], **loe[100]}
    erwartet = (f"linear {ev.sek(r['linear_s'])}, Alle-Paare in Python {ev.sek(r['python_s'])} (das {Z(r['python_s'] / r['linear_s'])}-Fache; Verhältnis der ungerundeten Mediane {Z(r['python_s'] / r['linear_s'], 1)}), "
                f"Alle-Paare mit scipy {ev.sek(r['scipy_s'])}, LP (Simplex) {ev.sek(r['lp_ds_s'])}, LP (Innere Punkte) {ev.sek(r['lp_ipm_s'])}, Standard-MIP {ev.sek(r['mip_s'])}.")
    assert erwartet in README
    assert "gleichverteilte Bäume, Kantenlängen und Bedarfe zufällig 1 bis 10" in README and ev.zeit_instanz.__doc__ and "Längen und Bedarfen 1 bis 10" in ev.zeit_instanz.__doc__
    for n, wort in ((50, "7-Fache"), (500, "72-Fache"), (2000, "373-Fache")):
        assert f"{Z(lin[n]['python_s'] / lin[n]['linear_s'])}-Fache" == wort and f"n = {Z(n)} das {wort}" in README
    assert f"{ev.sek(lin[2000]['python_s'])} gegen {ev.sek(lin[2000]['linear_s'])}" in README
    assert [r_["laeufe"] for r_ in T["zeit_loeser"]] == [5, 5, 3, 2] and [r_["laeufe"] for r_ in T["zeit_linear"]] == [5] * 6
    assert all(r_["mip_limit"] == 0 and r_["ziel_gleich"] for r_ in T["zeit_loeser"])
    assert f"{ev.sek(loe[50]['mip_s'])} (n = 50), {ev.sek(loe[150]['mip_s'])} (n = 150, 3 Läufe), {ev.sek(loe[300]['mip_s'])} (n = 300, 2 Läufe)" in README
    assert "in keinem Lauf das Zeitlimit von 30 s" in README and C.TABELLE_MIP_ZEITLIMIT == 30.0
    assert "n = 50 das 7-Fache" in README


def test_zeit_tabelle_hat_die_form_die_die_app_liest():
    for r in T["zeit_loeser"]:
        for key in ("lp_ds_s", "lp_ipm_s", "mip_s"):
            alle = r[key + "_alle"]
            assert len(alle) == r["laeufe"] and min(alle) <= r[key] <= max(alle)
        assert r["zeitlimit"] == C.TABELLE_MIP_ZEITLIMIT
    lin = {r["n"]: r for r in T["zeit_linear"]}
    for r in T["zeit_linear"]:
        assert r["linear_s"] < r["scipy_s"] < r["python_s"]
    for r in T["zeit_loeser"]:  # die Löser sind langsamer als das Alle-Paare-Verfahren in Python (wo beide gemessen sind)
        if r["n"] in lin:
            assert r["lp_ds_s"] > lin[r["n"]]["python_s"]
            assert r["mip_s"] > r["lp_ds_s"]


def test_readme_zerlegung_tabelle_und_gegenpole():
    zz = {(z["modell"], z["n"]): z for z in T["zerlegung"]}
    for n in C.ZERLEGUNG_N:
        z = zz[("Gleichverteilt", n)]
        assert z["schranke_ebenen"] == schranke_ebenen(n) and z["schranke_leicht"] == schranke_leicht(n) and z["verstoesse"] == 0
        assert z["ebenen_max"] <= z["schranke_ebenen"] and z["leicht_max"] <= z["schranke_leicht"]
    assert [Z(zz[("Gleichverteilt", n)]["ebenen_mittel"], 2) for n in C.ZERLEGUNG_N] == ["6,79", "9,93", "11,41", "13,00"]
    assert [Z(zz[("Gleichverteilt", n)]["leicht_mittel"], 2) for n in C.ZERLEGUNG_N] == ["2,83", "4,57", "5,34", "6,53"]
    assert [schranke_ebenen(n) for n in C.ZERLEGUNG_N] == [7, 10, 12, 14] and [schranke_leicht(n) for n in (100, 1000, 3000, 10000)] == [6, 9, 11, 13]
    for text in ("6,79 (n = 100), 9,93 (n = 1.000), 11,41 (n = 3.000), 13,00 (n = 10.000)", "Schranke ⌊log₂ n⌋ + 1 = 7, 10, 12, 14", "2,83, 4,57, 5,34, 6,53 gegen Schranke 6, 9, 11, 13"):
        assert text in README
    p = ev.gegenpole(100)
    assert (p["Pfad"]["ebenen"], p["Pfad"]["leicht"], p["Binärbaum"]["ebenen"], p["Binärbaum"]["leicht"], p["Stern"]["ebenen"], p["Stern"]["leicht"]) == (7, 0, 6, 5, 2, 1)
    assert "Pfad (Wurzel am Ende): 7 Ebenen, 0 leichte Kanten. Binärbaum: 6 Ebenen, 5 leichte Kanten. Stern: 2 Ebenen, 1 leichte Kante." in README


def test_readme_zwei_standorte():
    z = ev.p2_zaehlung(C.P2_ZAEHLUNG_N, C.P2_ZAEHLUNG_BAEUME, C.ZEIT_SEED + 2)
    assert z == {"n": 9, "baeume": 200, "ohne": 79} and 79 / 200 == 0.395
    inst = ev.Instanz("Pfad", 6, tuple((i, i + 1, 1) for i in range(5)), (1,) * 6, tuple(str(i) for i in range(6)), 5, 0)
    r = ev.p2_analyse(inst)
    assert (r["wert1"], r["wert2"], r["paare"], sorted(r["median1"])) == (9, 4, [(1, 4)], [2, 3])
    assert "Summe 9" in README and "Summe 4" in README and "in 79 (0,395)" in README


# --- (2) Neu-Rechnen: die Tabelle ist reproduzierbar ------------------------------------------------------------------------------------------


def test_erste_fuenfzig_baeume_jeder_zelle_neu_gerechnet():
    for z in T["anteile"]:
        neu = AU.messung(z["modell"], z["n"], 50, z["seed"], lmax=z["lmax"], wmax=z["wmax"], pruefung=50)
        assert neu["ohne_gemeinsam"] == z["pruefung"]["ohne_gemeinsam"], (z["modell"], z["n"], z["lmax"], z["wmax"])


def test_kleine_zellen_ganz_neu_gerechnet():
    kleine = [z for z in T["anteile"] if z["n"] == 10] + [z for z in T["anteile"] if z["n"] == 100 and z["modell"] == "Gleichverteilt" and (z["lmax"] > 1 or z["wmax"] > 1)]
    assert len(kleine) == 6
    for z in kleine:
        neu = AU.messung(z["modell"], z["n"], z["baeume"], z["seed"], lmax=z["lmax"], wmax=z["wmax"])
        for key in ("ohne_gemeinsam", "mz_ungleich", "mzw_ungleich", "abstand_max", "abstand_median", "abstand_q90"):
            assert neu[key] == z[key], (z["modell"], z["n"], z["lmax"], z["wmax"], key)
        assert neu["anteil"] == pytest.approx(z["anteil"], abs=0) and neu["durchmesser_mittel"] == pytest.approx(z["durchmesser_mittel"], abs=1e-12)


def test_se_ist_der_binomialfehler():
    for z in T["anteile"]:
        p, n = z["anteil"], z["baeume"]
        assert z["anteil_se"] == pytest.approx((p * (1 - p) / n) ** 0.5, rel=1e-12)
        assert z["ohne_gemeinsam"] == round(p * n)


def test_aufzaehlung_neu_gerechnet():
    for n in range(3, 8):
        assert AU.aufzaehlung(n) == T["aufzaehlung"][str(n)]


def test_zerlegungszellen_n100_neu_gerechnet():
    werkzeug = tabellen_werkzeug()
    for z in T["zerlegung"]:
        if z["n"] == 100:
            assert werkzeug.zerlegung_zelle(z["modell"], 100) == z


def test_zelle_ohne_nullspalte():
    """Eine Spalte mit lauter Nullen wäre ein Bug-Signal (Variante läuft nie): hier muss jede Zählung irgendwo von null verschieden sein."""
    assert any(z["ohne_gemeinsam"] for z in T["anteile"]) and any(z["mz_ungleich"] for z in T["anteile"])
    assert all(any(z[k] for z in T["zerlegung"]) for k in ("ebenen_max", "leicht_max"))


# --- (3) Sätze an Familien ------------------------------------------------------------------------------------------------------------------


def test_stern_und_pfad_haben_bei_laenge_und_bedarf_1_fuer_jedes_n_dieselbe_mitte():
    for n in range(2, 201):
        for kanten in (B.stern(n), B.pfad(n)):
            m = AU.analysiere(n, kanten, [1] * n)
            assert m.zentrum.menge == m.median.menge == m.zentroid.menge, n


def test_pfad_mit_langen_enden_hat_ein_abweichendes_zentrum():
    m = AU.analysiere(4, [(0, 1, 1), (1, 2, 1), (2, 3, 9)], [1] * 4)
    assert m.zentrum.menge == {2} and m.median.menge == {1, 2}
    assert "als Zentrum den 3. Knoten, als Median den 2. und 3." in README


def test_median_ungleich_zentroid_nach_knotenzahl_nur_bei_ungleichen_bedarfen():
    """Gegenprobe zum Satz: mit ungleichen Bedarfen gibt es Bäume mit Median ungleich Zentroid nach Knotenzahl (die Tabelle zählt sie), nie aber mit dem gewichteten Zentroid."""
    assert zelle("Gleichverteilt", 100, wmax=10)["mz_ungleich"] > 0
    assert all(z["mzw_ungleich"] == 0 for z in T["anteile"])


def test_readme_nennt_die_modelle_und_zaehlweisen():
    for text in ("gleichverteilt", "rekursiv", "pfadnah", "sternnah", "beschrifteten", "Wahrscheinlichkeit 0,9", "Standardfehler"):
        assert text in README
