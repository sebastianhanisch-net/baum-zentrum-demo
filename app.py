"""Wo liegt die Mitte eines Baumnetzes? - interaktive Konzept-Demo (Zentrum, Median, Zentroid)
Sebastian Hanisch - Operations Research und Machine Learning

Alle Daten sind erfunden. Aufbau nach DEMO-PLAYBOOK §2: fester Kopf, Schnellstart in der Seitenleiste, Experimente mit Verdikt, Grenzen, Formeln.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)  # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import bzt_auswertung as AU
import bzt_baeume as B
import bzt_constants as C
import bzt_evaluation as EV
import bzt_visualization as V
from bzt_layout import dunkles_design, kopf_css
from bzt_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)  # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wo liegt die Mitte eines Baumnetzes? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return EV.analyse(settings)


@st.cache_data(show_spinner=False)
def _variation(inst):
    return EV.variation(inst)


@st.cache_data(show_spinner=False)
def _p2(inst):
    return EV.p2_analyse(inst)


@st.cache_data(show_spinner=False)
def _p2_zaehlung():
    return EV.p2_zaehlung(C.P2_ZAEHLUNG_N, C.P2_ZAEHLUNG_BAEUME, C.ZEIT_SEED + 2)


@st.cache_data(show_spinner=False)
def _zerlegung(n, kanten):
    return EV.zerlegung_von(n, list(kanten)), EV.gegenpole(n)


@st.cache_data(show_spinner=False)
def _nachmessung(modell, n):
    return EV.nachmessung(modell, n)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in bzt_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🌳 Wo liegt die Mitte eines Baumnetzes?")
st.markdown(
    """
Ein **Baumnetz** (hier ein erfundenes Fernwärme-Stichnetz ohne Ring) hat nicht eine Mitte, sondern drei Arten von Mitte: das **Zentrum** (kürzeste längste Leitung),
den **Median** (kleinste Summe aus Bedarf mal Leitungsweg) und das **Zentroid** (nach dem Entfernen ist jede Restgruppe höchstens halb so groß). Alle drei findet man in
zwei bis drei Durchläufen durch den Baum. Bei **gleichen Bedarfen sind Median und Zentroid immer dieselbe Stelle** (ein Knoten, bei Gleichstand zwei benachbarte); nur das Zentrum kann woanders liegen. Die Demo zählt,
wie oft das geschieht, und zeigt, wo die Erwartung „drei verschiedene Knoten“ falsch ist. Welche Mitte gemeint ist, bestimmt das Kriterium.

Alle Daten sind erfunden; das Stichnetz ist ein Anwendungsbeispiel für die „beste Lage der Zentrale“, keine Aussage über echte Netze und keine Beratung. Eine Kurzfassung ohne Formeln öffnet „💬 In einfachen Worten“. Weiter unten:
die **🔬 Experimente** (Anteile, Was hängt woran, Zeit, zwei Standorte, Zerlegungen), **🚧 Wo die Annahmen enden**, **⚠️ Annahmen, Grenzen und bekannte Probleme** und
**📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/baum-zentrum-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Baumnetz, hier ein erfundenes Fernwärmenetz ohne Ring, hat nicht eine Mitte, sondern drei. Das Zentrum ist die Stelle, von der aus das am weitesten entfernte Haus am nächsten liegt. Der Median ist die Stelle mit der kleinsten Summe aus Bedarf mal Leitungsweg. Das Zentroid ist die Stelle, nach deren Herausnehmen kein Teilnetz mehr als halb so viele Häuser hat wie das ganze Netz. Brauchen alle Häuser gleich viel, sind Median und Zentroid dieselbe Stelle; nur das Zentrum kann woanders liegen. Wie oft das bei zufällig gebauten Netzen geschieht, hängt davon ab, nach welcher Regel sie zufällig gebaut werden. Alle Daten sind erfunden; es ist ein Anwendungsbeispiel, keine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/baum-zentrum-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Suche nach der Mitte", expanded=True):
    st.markdown(
        """
1. **Zentrum (Jordan-Zentrum, center).** Von einem beliebigen Knoten zum fernsten Knoten *a*, von *a* zum fernsten Knoten *b*: *a* und *b* sind die Enden eines längsten Wegs
   (Durchmesser). Die **Exzentrizität** eines Knotens (größter Abstand zu einem Knoten) ist das Größere seiner Abstände zu *a* und *b*; das Zentrum ist der Knoten (bei
   ungeradem Durchmesser in Kantenzahl zwei Nachbarn) mit der kleinsten Exzentrizität. Drei Durchläufe.
2. **Median (Goldman, 1-Median) durch Umwurzeln (rerooting).** Die Abstandssumme *S* wird einmal an der Wurzel ausgerechnet. Für jede Kante vom Elternknoten *a* zum Kind *c*
   mit Länge *l* gilt **S(c) = S(a) + l · (W − 2 · W_c)** (W Gesamtbedarf, W_c Bedarf im Teilbaum von c). Zwei Durchläufe; die Subtraktion geht, weil die Summe umkehrbar ist.
3. **Zentroid (centroid).** Aus den Teilbaumgrößen: der Knoten, nach dessen Entfernen jede Restkomponente **höchstens** n/2 Knoten hat („höchstens“, damit bei n = 2 beide
   Knoten Zentroid sind). Zählt man statt der Knoten den Bedarf (Restkomponente höchstens W/2), heißt das gewichtetes Zentroid.
4. **Warum Median und Zentroid zusammenfallen:** Die Schrittformel hat das Vorzeichen von W − 2·W_c. Der Schritt zum Kind lohnt sich genau dann, wenn dessen Teilbaum mehr als
   die Hälfte des Bedarfs enthält, und die Länge *l* kürzt sich aus dieser Entscheidung heraus. Der Median ist deshalb das gewichtete Zentroid und hängt (als Knoten) nicht an den
   Längen. Bei Bedarfen 1 ist das gewichtete Zentroid das Zentroid nach Knotenzahl.
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Netz**")
    form = st.selectbox("Baumform", C.FORMEN, key="form_select",
                        help="Stichnetz: Pfad P0 bis P6, die übrigen Knoten sind Blätter an P1 (n = 12 ist das Handbeispiel). Gleichverteilt: unter allen beschrifteten "
                             "Bäumen gleichverteilt. Rekursiv: jeder Knoten hängt an einem früheren. Pfadnah und sternnah: mit Wahrscheinlichkeit 0,9 am vorigen Knoten bzw. am Knoten 0.")
    n = st.slider("Knoten n", *bounds("n_slider"), key="n_slider", help="Zahl der Abnahmestellen (Knoten). Bis 3000 live; ab 150 wird nur der Durchmesserweg gezeichnet.")
    st.markdown("**Bedarfe der Abnahmestellen**")
    gewichte = st.selectbox("Bedarfe", C.GEWICHTE, key="gewichte_select", help="Gewicht jedes Knotens (Wärmebedarf).")
    gross = st.slider("Bedarf des Knotens Nr. 6 (0 = wie gezogen)", *bounds("gross_slider"), key="gross_slider",
                      help="Ein Großabnehmer: setzt den Bedarf des Knotens Nr. 6 (im Stichnetz P6; bei n ≤ 6 der letzte Knoten). 0 lässt den Bedarf, wie er gezogen ist.")
    st.markdown("**Längen der Leitungen**")
    laengen = st.selectbox("Längen", C.LAENGEN, key="laengen_select", help="Länge jeder Leitung (Kante), ganzzahlig.")
    leitung = st.slider("Länge der Leitung Nr. 2 (0 = wie gezogen)", *bounds("leitung_slider"), key="leitung_slider",
                        help="Setzt die Länge der Kante Nr. 2 der Kantenliste (im Stichnetz die Leitung P2–P3; bei n = 2 die einzige Kante). 0 lässt die Länge, wie sie gezogen ist.")
    seed = st.number_input("Zufalls-Seed des Netzes", *bounds("seed_input"), key="seed_input", step=1,
                           help="Bestimmt Baum, Längen und Bedarfe getrennt: eine Änderung der Längen oder Bedarfe lässt den Baum, wie er ist.")
    st.button("🎲 Neues Netz generieren", width="stretch", on_click=randomize_seed)

sync_query_params({
    "form_select": form, "n_slider": int(n), "gewichte_select": gewichte, "gross_slider": int(gross), "laengen_select": laengen,
    "leitung_slider": int(leitung), "seed_input": int(seed),
})

settings = EV.Settings(form, int(n), gewichte, int(gross), laengen, int(leitung), int(seed))
a = _analysis(settings)
m, inst = a.mitten, a.inst
nm = inst.namen

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Drei Mitten auf einem Netz")
c1, c2, c3 = st.columns(3)
c1.metric("Zentrum", EV.knoten(nm, m.zentrum.menge), delta=f"größter Abstand {EV.zahl(m.zentrum.radius)}", delta_color="off")
c2.metric("Median", EV.knoten(nm, m.median.menge), delta=f"Abstandssumme {EV.zahl(m.median.wert)}", delta_color="off")
c3.metric("Zentroid (nach Knotenzahl)", EV.knoten(nm, m.zentroid.menge), delta=f"größte Restkomponente {EV.zahl(EV.groesste_rest(m.zentroid, m.zentroid.menge))} von {EV.zahl(inst.n)}", delta_color="off")
marken = V.marken_mitten(m)
if inst.n <= C.ZEICHNEN_MAX:
    fig = V.build_baum(inst, m.adj, min(m.median.menge), marken)
    bildtext = ("Baum mit Wurzel am Median (Tiefe senkrecht, jede Kante eine Stufe; Leitungslängen an den Kanten, wenn sie verschieden sind; Knotengröße folgt dem Bedarf, wenn "
                "die Bedarfe verschieden sind). Raute: Zentrum, Quadrat: Median, Kreis: Zentroid nach Knotenzahl.")
else:
    fig = V.build_weg(inst, m, marken)
    bildtext = (f"Ab {C.ZEICHNEN_MAX} Knoten wird nur der Durchmesserweg gezeichnet (waagerecht, Abstand vom einen Ende); eine Markierung außerhalb des Wegs hängt im "
                "Abstand ihrer Kanten darunter. Raute: Zentrum, Quadrat: Median, Kreis: Zentroid nach Knotenzahl.")
st.plotly_chart(fig, width="stretch", key="main_chart")
st.caption(bildtext)
st.dataframe(EV.tabelle_mitten(a), hide_index=True, width="stretch")

st.markdown("## ❓ Kernfrage: Sind Zentrum, Median und Zentroid derselbe Knoten?")
kind, text = EV.verdict_mitten(a)
getattr(st, kind)(text)
st.caption("Das gilt für dieses eine Netz; wie oft es für Zufallsbäume gilt, zählt das erste Experiment. Eine Mitte ist ein Knoten oder zwei benachbarte Knoten (Gleichstand).")

st.markdown("---")

# --- Experiment: Anteile --------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie oft fallen Zentrum und Zentroid auseinander?")
st.caption(
    "Anteil der **beschrifteten Zufallsbäume**, in denen Zentrum und Zentroid (nach Knotenzahl) **keinen gemeinsamen Knoten** haben; alle Längen und Bedarfe 1. "
    "Eingefrorene Tabelle (Erzeuger `tools/bzt_make_tables.py`), Fehlerbalken: Standardfehler. Die vier Modelle sind verschiedene Verteilungen, „Zufallsbaum“ meint keine davon allein."
)
tab = EV.lade_tabellen()
st.plotly_chart(V.build_anteile(tab["anteile"]), width="stretch", key="anteile_chart")
e1, e2 = st.columns(2)
modell = e1.selectbox("Modell", AU.MODELLE, key="e2_modell")
n_tab = e2.select_slider("n", options=C.ANTEIL_N, value=100, key="e2_n")
zl = EV.zelle(modell, n_tab)
nach = st.session_state.get("nach", {}).get((modell, n_tab))
kind, text = EV.verdict_anteile(zl, nach)
getattr(st, kind)(text)
nm_anz = EV.nachmessung_anzahl(n_tab)
if st.button(f"Nachmessen: {nm_anz} neue Bäume ({modell}, n = {EV.zahl(n_tab)})", key="e2_nachmessen",
             help="Rechnet dieselbe Messung mit einem anderen Zufalls-Seed und weniger Bäumen neu; dauert etwa eine Sekunde, auf einem langsameren Rechner länger."):
    with st.spinner(f"Rechnet {nm_anz} Bäume mit n = {EV.zahl(n_tab)} (etwa eine Sekunde, auf einem langsameren Rechner länger) …"):
        st.session_state.setdefault("nach", {})[(modell, n_tab)] = _nachmessung(modell, n_tab)
    st.rerun()
st.dataframe(EV.tabelle_anteile(), hide_index=True, width="stretch")

st.markdown("---")

# --- Experiment: Was hängt woran ------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Was hängt woran? Die drei Mitten unter Änderung von Bedarfen und Längen")
st.caption("Oben der allgemeine Satz (fest, mit Herleitung in „So funktioniert …“), darunter, was sich in **diesem** Netz ändert, wenn Bedarfe oder Längen auf 1 gesetzt werden.")
st.dataframe(EV.FEST_TABELLE, hide_index=True, width="stretch")
var = _variation(inst)
st.dataframe(EV.tabelle_variation(inst, var), hide_index=True, width="stretch")
kind, text = EV.verdict_haengt_an(inst, var)
getattr(st, kind)(text)
st.info(EV.satz_gewichte_eins())
z_w = EV.zelle("Gleichverteilt", 100, wmax=10)
st.caption(
    f"Gegenprobe zu „Median = Zentroid“ bei ungleichen Bedarfen: gleichverteilt, n = 100, Bedarfe 1 bis 10 (je {EV.zahl(z_w['baeume'])} Bäume): Median ungleich Zentroid nach Knotenzahl "
    f"in {EV.zahl(z_w['mz_ungleich'])} Bäumen ({EV.zahl(z_w['mz_ungleich'] / z_w['baeume'], 3)}), Median ungleich gewichtetes Zentroid in {EV.zahl(z_w['mzw_ungleich'])}."
)

st.markdown("---")

# --- Experiment: Zeit -----------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Zeit: lineares Verfahren gegen Alle-Paare, LP und Standard-MIP")
st.caption(
    "Wanduhrzeit (Median über die genannten Läufe) für den 1-Median auf gleichverteilten Bäumen mit Längen und Bedarfen 1 bis 10, jeweils von der Kantenliste bis zum Zielwert "
    "(Abstandsmatrix und Modellaufbau gehören dazu). Löser: `scipy.optimize.milp` und `linprog` (HiGHS); sie haben keinen Schalter für die Thread-Zahl, "
    "die Zeiten schwanken mit der Last der Maschine. Standard-Modell: n + n² Variablen (y_ij ≤ x_j). Die Besuchszahlen (n Durchläufe gegen zwei bis drei) folgen aus dem Bau und sind kein Befund."
)
st.plotly_chart(V.build_zeit(tab["zeit_linear"], tab["zeit_loeser"]), width="stretch", key="zeit_chart")
st.markdown("**Eingefroren: lineares Verfahren gegen Alle-Paare (5 Läufe je n)**")
st.dataframe(EV.tabelle_zeit_linear(), hide_index=True, width="stretch")
st.markdown("**Eingefroren: Löser (Zeitlimit 30 s)**")
st.dataframe(EV.tabelle_zeit_eingefroren(), hide_index=True, width="stretch")
st.markdown("**Live nachmessen**")
zn = st.slider("n (live höchstens 60)", C.ZEIT_N_MIN, C.ZEIT_N_MAX, C.ZEIT_N_DEFAULT, key="zeit_n")
if st.button(f"Zeiten messen ({C.ZEIT_WIEDERHOLUNGEN} Läufe, n = {zn})", key="zeit_messen",
             help="Rechnet alle sechs Verfahren auf neuen Bäumen; dauert bis n = 60 etwa eine Sekunde, auf einem langsameren Rechner länger."):
    with st.spinner(f"Rechnet {C.ZEIT_WIEDERHOLUNGEN} Läufe mit n = {zn} (etwa eine Sekunde, auf einem langsameren Rechner länger) …"):
        st.session_state["zeit_live"] = EV.zeit_live(int(zn), C.ZEIT_WIEDERHOLUNGEN, C.ZEIT_SEED + int(zn), C.MIP_ZEITLIMIT)
    st.rerun()
live = st.session_state.get("zeit_live")
if live is not None:
    kind, text = EV.verdict_zeit(live)
    getattr(st, kind)(text)
else:
    kind, text = EV.verdict_zeit({**tab["zeit_linear"][1], **tab["zeit_loeser"][1]})
    getattr(st, kind)(text)
    st.caption("Das Verdikt zeigt die eingefrorene Zeile für n = 100, bis eine Live-Messung läuft.")

st.markdown("---")

# --- Experiment: p = 2 ----------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Gegenfall: zwei Standorte sind keine Fortsetzung des Medians")
st.caption("Der 1-Median ist in Linearzeit bestimmt; für zwei Standorte (p = 2) reicht das nicht: das beste Paar muss keinen 1-Median enthalten. Geprüft durch Aufzählung aller Paare, n ≤ 14; für p > 2 ist das hier nicht geprüft.")
wahl = st.radio("Netz", ["Pfad mit 6 Knoten (Handbeispiel)", "Das Netz der Seitenleiste (nur n ≤ 14)"], key="p2_netz", horizontal=True)
if wahl.startswith("Pfad"):
    pfad_inst = EV.Instanz("Pfad", 6, tuple((i, i + 1, 1) for i in range(5)), tuple([1] * 6), tuple(f"{i + 1}." for i in range(6)), 5, 0)
    p2_inst = pfad_inst
    p2 = _p2(pfad_inst)
elif inst.n <= C.P2_N_MAX:
    p2_inst = inst
    p2 = _p2(inst)
else:
    p2_inst = None
    st.info(f"Das Netz der Seitenleiste hat {inst.n} Knoten; die Aufzählung ist auf höchstens {C.P2_N_MAX} Knoten begrenzt.")
if p2_inst is not None:
    kind, text = EV.verdict_p2(p2, p2_inst.namen)
    getattr(st, kind)(text)
    st.plotly_chart(
        V.build_baum(p2_inst, B.adjazenz(p2_inst.n, p2_inst.kanten), 0,
                     [{"menge": p2["median1"], "name": "1-Median", "symbol": "square-open", "farbe": C.COLOR_MEDIAN, "groesse": 22},
                      {"menge": set(p2["paare"][0]), "name": "bestes Paar", "symbol": "star-open", "farbe": C.COLOR_ZENTRUM, "groesse": 16}]),
        width="stretch", key="p2_chart")
st.info(EV.satz_p2_zaehlung(_p2_zaehlung()))

st.markdown("---")

# --- Experiment: Zerlegungen ----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Zerlegen: Zentroid-Zerlegung und Heavy-Light")
st.caption(
    "Die **Zentroid-Zerlegung** entfernt das Zentroid und zerlegt jede Restkomponente wieder; ihre Ebenenzahl ist höchstens ⌊log₂ n⌋ + 1. **Heavy-Light** nennt zu jedem Knoten das Kind mit dem "
    "größten Teilbaum schwer; auf jedem Weg von der Wurzel (Knoten 0) gibt es höchstens ⌊log₂ n⌋ leichte Kanten. Ob die Schranke erreicht wird, hängt an der Baumform. "
    "Heavy-Light als Verfahren für schnelle Anfragen steht nicht in dieser Demo."
)
zl_live, pole = _zerlegung(inst.n, inst.kanten)
z_tab = EV.zerlegung_zelle(form, inst.n) if form in AU.MODELLE else None
kind, text = EV.verdict_zerlegung(z_tab, zl_live, pole)
getattr(st, kind)(text)
st.plotly_chart(V.build_zerlegung(tab["zerlegung"]), width="stretch", key="zerlegung_chart")
st.dataframe(EV.tabelle_zerlegung(), hide_index=True, width="stretch")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(EV.grenzen_markdown())

st.markdown("---")

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(EV.annahmen_markdown())

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/baum-zentrum-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Baum mit Kantenlängen und Knotenbedarfen, gesucht sind seine Mitten: Zentrum, Median und Zentroid.

| Symbol | Bedeutung |
|---|---|
| $V$, $n$ | Knotenmenge des Baums, $|V| = n$ |
| $\ell_e$ | Länge der Kante $e$ (ganzzahlig, größer als null) |
| $w_v$, $W$ | Bedarf des Knotens $v$ (nicht negativ) und Gesamtbedarf $W = \sum_v w_v$ (größer als null) |
| $d(u,v)$ | Abstand: Summe der Längen auf dem eindeutigen Weg von $u$ nach $v$ |
| $\operatorname{ecc}(v)$, $Z$ | Exzentrizität (größter Abstand von $v$ zu einem Knoten) und Zentrum (Knoten mit kleinster Exzentrizität) |
| $a$, $b$, $D$ | Enden eines längsten Wegs und Durchmesser $D = d(a,b)$ |
| $r_{\mathrm{abs}}$ | Radius des absoluten Zentrums (ein Punkt darf auf einer Kante liegen) |
| $S(v)$, $M$ | Abstandssumme von $v$ und Median (Knoten mit kleinster Abstandssumme) |
| $W_c$ | Gesamtbedarf der Seite von $c$, wenn die Kante $(a,c)$ entfernt wird |
| $x_j$, $y_{ij}$, $p$ | Standort $j$ gewählt (0 oder 1), Anteil von $i$ bei $j$, Zahl der Standorte |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/baum-zentrum-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** ein Baum mit Knotenmenge $V$ ($|V| = n$), Kantenlängen $\ell_e > 0$ (ganzzahlig), Knotengewichten (Bedarfen) $w_v \ge 0$ mit $W = \sum_v w_v > 0$.
**Gesucht:** die Mitten. Mit $d(u,v)$ als Summe der Längen auf dem eindeutigen Weg zwischen $u$ und $v$:

**Zentrum (Jordan-Zentrum):** Exzentrizität und Zentrum

$$\operatorname{ecc}(v) = \max_{u \in V} d(v,u), \qquad Z = \arg\min_{v} \operatorname{ecc}(v)$$

Mit $a$ fernster Knoten von einem beliebigen Knoten und $b$ fernster Knoten von $a$ gilt $\operatorname{ecc}(v) = \max\{d(v,a), d(v,b)\}$ und der Durchmesser ist $D = d(a,b)$.
Das **absolute Zentrum** (ein Punkt darf auf einer Kante liegen) hat den Radius

$$r_{\mathrm{abs}} = D / 2$$

und der Knotenradius liegt zwischen $D/2$ und $D/2 + \ell_{\max}/2$.

**Median (Goldman, 1-Median):**

$$S(v) = \sum_{u \in V} w_u \, d(v,u), \qquad M = \arg\min_{v} S(v)$$

**Schrittformel** für eine Kante $(a,c)$ der Länge $\ell$, $W_c$ = Gesamtbedarf der Seite von $c$ nach Entfernen der Kante:

$$S(c) = S(a) + \ell \,\bigl(W - 2\,W_c\bigr)$$

**Zentroid:** $T = \{v : \text{jede Restkomponente nach Entfernen von } v \text{ hat höchstens } n/2 \text{ Knoten}\}$. **Gewichtetes Zentroid:** dieselbe Bedingung mit dem Bedarf
(Komponentenbedarf $\le W/2$). Aus der Schrittformel folgt: $S(c) \le S(a)$ genau dann, wenn $W_c \ge W/2$; deshalb ist $M$ das gewichtete Zentroid, unabhängig von den $\ell$.
Bei $w \equiv 1$ ist das gewichtete Zentroid das Zentroid nach Knotenzahl.

**p-Median (Standard-Modell der Löser)** mit Variablen $x_j \in \{0,1\}$ (Standort) und $y_{ij} \in [0,1]$ (Anteil von $i$ bei $j$):

$$\min \sum_{i,j} w_i \, d(i,j)\, y_{ij}$$

$$\sum_j y_{ij} = 1 \;\; \forall i, \qquad y_{ij} \le x_j \;\; \forall i,j, \qquad \sum_j x_j = p$$

Für $p = 1$ ist die LP-Relaxation ($x_j \in [0,1]$) ganzzahlig; für $p = 2$ enthält das beste Paar nicht notwendig einen 1-Median (geprüft durch Aufzählung für $n \le 14$; für $p > 2$ hier nicht geprüft).

**Zerlegungen:** Ebenen der Zentroid-Zerlegung $\le \lfloor \log_2 n \rfloor + 1$; leichte Kanten auf einem Wurzelweg bei Heavy-Light $\le \lfloor \log_2 n \rfloor$.

**Literatur** (nur aus Suchtreffern und Zusammenfassungen gelesen, nicht an den Originalen geprüft): Jordan 1869, „Sur les assemblages de lignes“ (Zentrum und Zentroid eines Baums);
Goldman 1971, „Optimal Center Location in Simple Networks“, Transportation Science 5(2), 212–221 (Summenkriterium und Durchlauf auf Bäumen). Der Aufwand O(n² p²) für den p-Median auf
Bäumen (Kariv und Hakimi 1979) steht nur als Hinweis aus einem Suchtreffer, die Demo baut ihn nicht.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
