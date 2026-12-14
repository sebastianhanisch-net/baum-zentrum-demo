"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def test_every_option_of_every_selectbox_and_radio_does_not_raise():
    start = _fresh_app()
    boxes = [(i, [str(o) for o in s.options]) for i, s in enumerate(start.selectbox)]
    assert boxes, "keine Auswahlfelder gefunden"
    for index, options in boxes:
        for option in options:
            at = _fresh_app()
            at.selectbox[index].set_value(option).run(timeout=TIMEOUT)
            assert not at.exception, (start.selectbox[index].label, option, [str(e) for e in at.exception])
    for option in start.radio[0].options:
        at = _fresh_app()
        at.radio[0].set_value(option).run(timeout=TIMEOUT)
        assert not at.exception, (option, [str(e) for e in at.exception])
    for option in start.select_slider[0].options:
        at = _fresh_app()
        at.select_slider[0].set_value(option).run(timeout=TIMEOUT)
        assert not at.exception, (option, [str(e) for e in at.exception])


def test_eckfall_matrix_form_mal_n_mit_grossabnehmer_und_langer_leitung():
    import bzt_constants as C

    for form in C.FORMEN:
        for n in (2, 3, 7, 150, 151, 3000):
            at = _fresh_app()
            at.sidebar.selectbox(key="form_select").set_value(form)
            at.sidebar.slider(key="n_slider").set_value(n)
            at.sidebar.slider(key="gross_slider").set_value(C.GROSS_MAX)
            at.sidebar.slider(key="leitung_slider").set_value(C.LEITUNG_MAX)
            at.sidebar.selectbox(key="gewichte_select").set_value(C.GEWICHTE[1])
            at.sidebar.selectbox(key="laengen_select").set_value(C.LAENGEN[1])
            at.run(timeout=TIMEOUT)
            assert not at.exception, (form, n, [str(e) for e in at.exception])


def test_nachmessen_und_zeitmessung_zeigen_ihr_ergebnis():
    at = _fresh_app()
    at.button(key="e2_nachmessen").click().run(timeout=TIMEOUT)
    assert not at.exception
    assert any("Nachmessung mit anderem Zufalls-Seed" in i.value for i in at.info)
    at.button(key="zeit_messen").click().run(timeout=TIMEOUT)
    assert not at.exception
    assert any("Median über 3 Läufe" in i.value for i in at.info)


def test_presets_nennen_ihre_verdikte():
    at = _fresh_app()
    at.sidebar.button(key="preset_Großabnehmer").click().run(timeout=TIMEOUT)
    assert any("Gewichtetes Zentroid P4" in i.value for i in at.info)
