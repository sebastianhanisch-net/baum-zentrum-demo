"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, jedes Preset zeigt, was seine Hilfe sagt."""

import pytest

import bzt_constants as C
import bzt_evaluation as ev
import bzt_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds_and_options():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            wert = preset[key]
            if spec.options is not None:
                assert wert in spec.options, (name, key)
            else:
                assert spec.lo <= wert <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS["Stichnetz (Handbeispiel)"]) == ev.Settings()
    assert next(iter(C.PRESETS)) == "Stichnetz (Handbeispiel)"


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_begrenzen_bei_auswahl_und_zahl():
    n = P.SETTING_SPECS["n_slider"]
    assert P.begrenzen(n, 5000) == C.N_MAX and P.begrenzen(n, 0) == C.N_MIN and P.begrenzen(n, 40) == 40
    form = P.SETTING_SPECS["form_select"]
    assert P.begrenzen(form, "Pfad") == "Pfad" and P.begrenzen(form, "Baum") is None


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_runs_through_the_analysis(name):
    a = ev.analyse(ev.Settings(**C.PRESETS[name]))
    assert a.mitten.median.menge == a.mitten.zentroid_w.menge


def test_presets_zeigen_ihr_ergebnis():
    """Die Hilfetexte sagen, was das Preset zeigt: das muss auch stimmen (Presets sind Beispiele für das typische Ergebnis, kein Sonderfall)."""
    def mitten(name):
        return ev.analyse(ev.Settings(**C.PRESETS[name])).mitten
    s = mitten("Stichnetz (Handbeispiel)")
    assert not s.gemeinsam and s.abstand == 2
    g = mitten("Großabnehmer")
    assert g.median.menge == {4} and g.zentroid.menge == {1} and g.zentrum.menge == {3}
    lang = mitten("Lange Leitung")
    assert lang.zentrum.radius == 12 and lang.median.menge == {1}
    assert not mitten("Gleichverteilt, n = 100").gemeinsam  # der Anteil ist 0,70: das Preset zeigt den häufigeren Ausgang
    assert not mitten("Pfadnah, n = 100").gemeinsam  # Anteil 0,85
    assert mitten("Sternnah, n = 100").gemeinsam  # Anteil 0,04: der häufigere Ausgang ist der gemeinsame Knoten
    st = mitten("Stern (kein Unterschied)")
    assert st.zentrum.menge == st.median.menge == st.zentroid.menge


def test_regler_nr_6_und_nr_2_wirken_in_jeder_form_und_bei_jedem_n():
    """Kein toter Regler: der Großabnehmer ändert den Bedarf, die lange Leitung die Länge, auch bei kleinem n und in jeder Baumform."""
    for form in C.FORMEN:
        for n in (2, 3, 7, 12, 40):
            inst = ev.baue_instanz(ev.Settings(form=form, n=n, gross=C.GROSS_MAX, leitung=C.LEITUNG_MAX, seed=3))
            assert max(inst.w) == C.GROSS_MAX
            assert max(k[2] for k in inst.kanten) == C.LEITUNG_MAX
