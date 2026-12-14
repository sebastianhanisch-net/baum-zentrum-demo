"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Verzweigung der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text); sie bekommt Zeilen oder Instanzen, nicht Zufalls-Seeds. Die Presets prüfen zusätzlich die Handwerte aus conftest.py."""

import bzt_constants as C
import bzt_evaluation as ev

NAMEN6 = tuple(f"{i + 1}." for i in range(6))


def analyse_preset(name):
    return ev.analyse(ev.Settings(**C.PRESETS[name]))


def test_verdict_mitten_stichnetz():
    kind, text = ev.verdict_mitten(analyse_preset("Stichnetz (Handbeispiel)"))
    assert kind == "info"
    assert text == ("Zentrum P3 (größter Abstand 3); Median und Zentroid P1 (Abstandssumme 21, größte Restkomponente 5 von 12 Knoten). "
                    "Zentrum und Zentroid nach Knotenzahl liegen 2 Kanten auseinander.")


def test_verdict_mitten_grossabnehmer_nennt_das_gewichtete_zentroid():
    text = ev.verdict_mitten(analyse_preset("Großabnehmer"))[1]
    assert "Median P4 (Abstandssumme 47)" in text and "Zentroid nach Knotenzahl P1 (größte Restkomponente 5 von 12 Knoten)" in text
    assert "Gewichtetes Zentroid P4 (größte Restkomponente 9 von Gesamtbedarf 19), gleich dem Median." in text


def test_verdict_mitten_lange_leitung():
    text = ev.verdict_mitten(analyse_preset("Lange Leitung"))[1]
    assert text.startswith("Zentrum P3 (größter Abstand 12); Median und Zentroid P1 (Abstandssumme 57")


def test_verdict_mitten_stern_alle_gemeinsam():
    text = ev.verdict_mitten(analyse_preset("Stern (kein Unterschied)"))[1]
    assert "Median und Zentroid 0" in text and "einen gemeinsamen Knoten" in text and "auseinander" not in text


def test_tabelle_mitten_stichnetz_fuenf_zeilen():
    zeilen = ev.tabelle_mitten(analyse_preset("Lange Leitung"))
    assert [z["Kriterium"] for z in zeilen] == ["Zentrum (Jordan)", "Median (Goldman)", "Zentroid nach Knotenzahl", "Gewichtetes Zentroid (= Median)", "Absolutes Zentrum"]
    assert zeilen[0]["Wert"] == "größter Abstand 12" and zeilen[1]["Wert"] == "kleinste Abstandssumme 57"
    assert zeilen[4]["Wert"].startswith("Radius D/2 = 7,5, auf der Leitung P")


def test_verdict_haengt_an_gross_und_lang():
    a = analyse_preset("Großabnehmer")
    text = ev.verdict_haengt_an(a.inst, ev.variation(a.inst))[1]
    assert text == ("Der Median wandert von P1 (alle Bedarfe 1) nach P4 (Abstandssumme 47 dort gegen 56 am alten Median); "
                    "Zentrum P3 und Zentroid nach Knotenzahl P1 bleiben.")
    b = analyse_preset("Lange Leitung")
    text = ev.verdict_haengt_an(b.inst, ev.variation(b.inst))[1]
    assert text == ("Das Zentrum bleibt hier P3 (im Allgemeinen hängt es an den Längen: Radius 12 statt 3); der Median bleibt P1 (Abstandssumme 57 statt 21).")


def test_verdict_haengt_an_ohne_variation():
    a = analyse_preset("Stichnetz (Handbeispiel)")
    kind, text = ev.verdict_haengt_an(a.inst, ev.variation(a.inst))
    assert kind == "info" and text.startswith("Alle Längen und alle Bedarfe sind 1: hier gibt es nichts zu variieren.")


def test_verdict_haengt_an_zentrum_wandert_mit_den_laengen():
    # Pfad A-B-C mit Längen 1 und 5: das Zentrum liegt bei B; mit allen Längen 1 ebenfalls, daher der Zweig „wandert“ an einem anderen Netz:
    # Pfad 0-1-2-3 mit Längen 1, 1, 9: Zentrum bei Längen 1 {1, 2}, mit Längen 1, 1, 9 der Knoten 2
    inst = ev.Instanz("Pfad", 4, ((0, 1, 1), (1, 2, 1), (2, 3, 9)), (1, 1, 1, 1), ("0", "1", "2", "3"), 3, 0)
    text = ev.verdict_haengt_an(inst, ev.variation(inst))[1]
    assert text.startswith("Das Zentrum wandert von 1 und 2 (alle Längen 1) nach 2 (Radius 9 statt 2)")


def test_knoten_namensliste():
    nm = ("a", "b", "c", "d", "e")
    assert ev.knoten(nm, {2}) == "c"
    assert ev.knoten(nm, {0, 3}) == "a und d"
    assert ev.knoten(nm, {0, 1, 4}) == "a, b und e"
    assert ev.knoten(nm, {0, 1, 2, 3}) == "a, b, c … (4 Knoten)"


def test_zahl_und_sek_formate():
    assert ev.zahl(1234567) == "1.234.567" and ev.zahl(0.0695, 3) == "0,070" and ev.zahl(2.5, 1) == "2,5"
    assert ev.sek(0.0000745) == "74 µs" and ev.sek(0.0021) == "2,1 ms" and ev.sek(0.1213) == "121 ms" and ev.sek(2.646) == "2,6 s"


ZELLE = {"modell": "Gleichverteilt", "n": 100, "baeume": 5000, "lmax": 1, "wmax": 1, "anteil": 0.6974, "anteil_se": 0.0065, "abstand_mittel": 1.4844,
         "abstand_se": 0.0204, "abstand_max": 9, "durchmesser_mittel": 28.4056}


def test_verdict_anteile_nennt_modell_n_zahl_se_und_gegenfall():
    kind, text = ev.verdict_anteile(ZELLE)
    assert kind == "info"
    assert text.startswith("Gleichverteilt unter den beschrifteten Bäumen, n = 100, Bedarfe 1, Längen 1: in 0,697 (SE 0,006, 5.000 Bäume) der Bäume haben Zentrum und Zentroid keinen gemeinsamen Knoten")
    assert "mittlerer Abstand 1,48 Kanten (SE 0,02, Maximum 9) bei mittlerem Durchmesser 28,4." in text
    assert "bis n = 6 haben Zentrum und Zentroid in allen 1.296 beschrifteten Bäumen mit 6 Knoten (und in allen kleineren) einen gemeinsamen Knoten" in text
    assert "bei n = 7 fehlt er in genau 840 von 16.807 beschrifteten Bäumen." in text
    assert "Nachmessung" not in text


def test_verdict_anteile_mit_nachmessung():
    text = ev.verdict_anteile(ZELLE, {"anteil": 0.7, "anteil_se": 0.0273, "baeume": 300})[1]
    assert "Nachmessung mit anderem Zufalls-Seed: 0,700 (SE 0,027, 300 Bäume)." in text


def test_beschreibung_zelle_nennt_die_zaehlweise_je_modell():
    for modell, wort in (("Gleichverteilt", "gleichverteilt unter den beschrifteten Bäumen"), ("Rekursiv", "rekursiv"), ("Pfadnah", "pfadnah"), ("Sternnah", "sternnah")):
        assert ev.beschreibung_zelle({**ZELLE, "modell": modell}).startswith(wort + ", n = 100")
    assert ev.beschreibung_zelle({**ZELLE, "wmax": 10, "lmax": 10}).endswith("Bedarfe 1 bis 10, Längen 1 bis 10")


ZEIT = {"n": 100, "laeufe": 5, "linear_s": 0.000146, "python_s": 0.0021, "scipy_s": 0.00054, "lp_ds_s": 0.121, "lp_ipm_s": 0.225, "mip_s": 0.623,
        "mip_limit": 0, "zeitlimit": 30.0, "ziel_gleich": True}


def test_verdict_zeit_fertige_loeser():
    kind, text = ev.verdict_zeit(ZEIT)
    assert kind == "info"
    assert "n = 100 (gleichverteilte Bäume, Längen und Bedarfe 1 bis 10, Median über 5 Läufe" in text
    assert "linear 146 µs, Alle-Paare in Python 2,1 ms, Alle-Paare mit scipy 540 µs, LP-Relaxation (Simplex) 121 ms, LP-Relaxation (Innere Punkte) 225 ms, Standard-MIP 623 ms." in text
    assert "Jeder zu Ende gerechnete Löserlauf hat den Zielwert des linearen Verfahrens." in text
    assert "das 5,1-Fache der LP-Zeit" in text and "das 14-Fache des linearen Verfahrens" in text


def test_verdict_zeit_zeitlimit_und_abweichender_zielwert():
    text = ev.verdict_zeit({**ZEIT, "mip_s": 30.0, "mip_limit": 2, "ziel_gleich": False})[1]
    assert "Standard-MIP erreichte in 2 von 5 Läufen das Zeitlimit von 30 s (nichts bewiesen)" in text
    assert "ACHTUNG: ein Zielwert weicht ab." in text and "Wo das Zeitlimit erreicht wurde, ist nichts bewiesen" in text
    assert "das 5,1-Fache" not in text


def test_verdict_p2_pfad_mit_6_knoten():
    inst = ev.Instanz("Pfad", 6, tuple((i, i + 1, 1) for i in range(5)), (1,) * 6, NAMEN6, 5, 0)
    r = ev.p2_analyse(inst)
    kind, text = ev.verdict_p2(r, NAMEN6)
    assert kind == "warning"
    assert text.startswith("1-Median {3., 4.} (Summe 9); bestes Paar {2., 5.} (Summe 4): kein bestes Paar enthält einen 1-Median.")


def test_verdict_p2_geschachtelt_ist_nur_info():
    inst = ev.Instanz("Stern", 4, ((0, 1, 1), (0, 2, 1), (0, 3, 1)), (1,) * 4, ("0", "1", "2", "3"), 3, 0)
    kind, text = ev.verdict_p2(ev.p2_analyse(inst), inst.namen)
    assert kind == "info" and "ein bestes Paar enthält einen 1-Median" in text and "eine Häufigkeit folgt daraus nicht" in text


def test_satz_p2_zaehlung():
    assert ev.satz_p2_zaehlung({"n": 9, "baeume": 200, "ohne": 37}) == (
        "Zählung: unter 200 gleichverteilt gezogenen beschrifteten Bäumen mit 9 Knoten (alle Längen und Bedarfe 1) enthält in 37 kein bestes Paar einen 1-Median.")


def test_verdict_zerlegung_nennt_schranken_und_gegenpole():
    live = {"n": 100, "ebenen": 7, "schranke_ebenen": 7, "leicht": 4, "schranke_leicht": 6}
    pole = {"Pfad": {"ebenen": 7, "leicht": 0}, "Binärbaum": {"ebenen": 7, "leicht": 5}, "Stern": {"ebenen": 2, "leicht": 1}}
    z = {"modell": "Gleichverteilt", "n": 100, "baeume": 2000, "ebenen_mittel": 6.793, "ebenen_se": 0.009, "leicht_mittel": 2.83, "leicht_se": 0.010}
    kind, text = ev.verdict_zerlegung(z, live, pole)
    assert kind == "info"
    assert "7 Ebenen der Zentroid-Zerlegung (Schranke 7), 4 leichte Kanten auf dem ungünstigsten Weg von der Wurzel (Schranke 6)" in text
    assert "mittlere Ebenenzahl 6,79 (SE 0,01), mittlere größte Zahl leichter Kanten 2,83 (SE 0,01)" in text
    assert "Pfad (Wurzel am Ende) 7 Ebenen und 0 leichte Kanten, Binärbaum 7 und 5, Stern 2 und 1." in text
    assert "Tabelle" not in ev.verdict_zerlegung(None, live, pole)[1]


def test_gegenpole_bei_n_100():
    p = ev.gegenpole(100)
    assert p["Pfad"]["leicht"] == 0 and p["Pfad"]["ebenen"] == 7
    assert p["Stern"]["ebenen"] == 2 and p["Stern"]["leicht"] == 1
