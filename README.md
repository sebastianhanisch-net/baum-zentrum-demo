# Wo liegt die Mitte eines Baumnetzes? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-baum-zentrum-demo.streamlit.app/)**

Stück der Baum-Linie „Struktur“ (`baeume-struktur`) in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Vehikel ist ein erfundenes
Fernwärme-Stichnetz (ein Pfad mit Abzweigen, ohne Ring): Wo gehört die Zentrale hin? Die Antwort hängt davon ab, was „Mitte“ heißen soll: das **Zentrum** (kürzeste längste
Leitung), der **Median** (kleinste Summe aus Bedarf mal Leitungsweg) oder das **Zentroid** (nach dem Entfernen ist jede Restgruppe höchstens halb so groß). Alle Daten sind erfunden.

## Warum dieses Problem

Auf einem Baum gibt es zu jedem Knotenpaar genau einen Weg, und alle drei Mitten lassen sich in zwei bis drei Durchläufen durch den Baum bestimmen. Man erwartet oft, dass sie
verschiedene Knoten sind. Die Kernfrage der Demo: **Wann sind Zentrum, Median und Zentroid derselbe Knoten, und wie oft ist das bei Zufallsbäumen nicht so?**

**Kernbotschaft (gemessen, siehe Befunde):** Bei gleichen Bedarfen sind Median und Zentroid immer dieselbe Stelle, also derselbe Knoten oder bei Gleichstand dieselben zwei benachbarten Knoten (kein Gegenbeispiel in 89.447
gezählten Bäumen, dazu der Beweis über die Schrittformel). Nur das Zentrum kann woanders liegen, und wie oft das geschieht, hängt vom Baummodell ab: bei sternnahen Bäumen selten, bei pfadnahen und gleichverteilten Bäumen mit
100 Knoten in der Mehrzahl der Fälle.

## Modell

Baum mit n Knoten, ganzzahligen Kantenlängen l > 0 und Knotenbedarfen w ≥ 0 (Gesamtbedarf W > 0). Abstand d(u, v) = Summe der Längen auf dem eindeutigen Weg.

* **Zentrum:** (hier immer das Jordan-Zentrum eines Baums; dasselbe Wort steht anderswo für anderes) Knoten mit kleinster Exzentrizität (größter Abstand zu einem Knoten). Mit den Enden a, b eines längsten Wegs gilt ecc(v) = max(d(v, a), d(v, b)); drei Durchläufe.
  Das **absolute Zentrum** (ein Punkt darf auf einer Leitung liegen) hat den Radius D/2.
* **Median:** Knoten mit kleinster Abstandssumme S(v) = Σ w_u · d(v, u). Umwurzeln mit **S(c) = S(a) + l · (W − 2 · W_c)** für jede Kante (a, c).
* **Zentroid:** Knoten, nach dessen Entfernen jede Restkomponente **höchstens** n/2 Knoten hat („höchstens“, damit bei n = 2 beide Knoten Zentroid sind). Zählt man statt
  der Knoten den Bedarf (höchstens W/2), heißt das **gewichtetes Zentroid**.
* **Satz:** Das Vorzeichen von W − 2 · W_c entscheidet, ob ein Schritt zum Kind lohnt, und die Länge l kürzt sich aus dieser Entscheidung heraus. Der Median ist deshalb das
  gewichtete Zentroid. Welcher Knoten der Median ist, hängt nicht an den Kantenlängen (die Abstandssumme schon). Bei Bedarfen 1 ist er das Zentroid nach Knotenzahl.
* Formeln und Lesehilfe: Expander „📐 Mathematische Formulierung“ der App.

Die vier Zufallsmodelle (Zählweise in jeder Aussage genannt): **gleichverteilt** (alle beschrifteten Bäume gleich wahrscheinlich, über Prüfer-Folgen), **rekursiv** (jeder Knoten hängt
gleichverteilt an einem früheren), **pfadnah** und **sternnah** (mit Wahrscheinlichkeit 0,9 am vorigen Knoten bzw. am Knoten 0, sonst gleichverteilt unter den früheren Knoten).
Dazu das Stichnetz, Pfad, Stern und Binärbaum als feste Formen.

## Methodik

Die App zeigt auf einer Seite: die drei Mitten des eingestellten Netzes mit Kernfrage und Verdikt, dann sechs Experimente. Die Zahlen der Experimente stammen aus eingefrorenen Tabellen
(`bzt_tables.json`, erzeugt von `tools/bzt_make_tables.py` mit festen Zufalls-Seeds je Zelle); jede Zelle nennt Modell, n, Zahl der Bäume und den Standardfehler (SE).

1. **Wie oft fallen Zentrum und Zentroid auseinander?** Anteil der beschrifteten Zufallsbäume ohne gemeinsamen Knoten, vier Modelle, n = 10, 100, 1.000, 3.000. Button „Nachmessen“
   rechnet mit einem anderen Zufalls-Seed neu.
2. **Was hängt woran?** Feste Tabelle (Ort und Wert der drei Mitten gegen Längen und Bedarfe) und die Variation am eingestellten Netz („wie eingestellt“, „alle Bedarfe 1“, „alle Längen 1“).
3. **Zeit:** das lineare Verfahren gegen Alle-Paare (Python, scipy), LP-Relaxation (Simplex, Innere Punkte) und Standard-MIP (`scipy.optimize.milp`, HiGHS).
4. **Zwei Standorte:** der beste 2-Median enthält nicht notwendig den 1-Median (Aufzählung aller Paare).
5. **Zerlegen:** Zentroid-Zerlegung und Heavy-Light gegen ihre Schranken, mit Pfad, Binärbaum und Stern als Gegenpolen.

## Befunde (gemessen, keine Behauptungen)

Die Zahlen der Tabelle stehen in `tests/test_claims.py` und werden dort aus `bzt_tables.json` oder durch Neu-Rechnen belegt. Nicht durch Tests belegt sind die vorläufigen Planungswerte und die Nachrechnungen
mit anderen Zufalls-Seeds im Abschnitt „Befunde und Korrekturen“ sowie die Nachrechnung 0,45 bis 0,46 in der Zeile „Zwei Standorte“. Zählweise: Anteile zählen beschriftete Zufallsbäume des genannten Modells;
Bedarfe und Längen 1, wenn nicht anders genannt; SE ist der Standardfehler √(p(1 − p)/N).

| Frage | Befund |
|---|---|
| Median ungleich Zentroid (Knotenzahl) bei Bedarfen 1? | In 0 von 89.447 gezählten Bäumen (davon 18.247 beschriftete Bäume mit 3 bis 7 Knoten vollständig aufgezählt: 3 + 16 + 125 + 1.296 + 16.807). Das ist der Satz, kein Zufall. |
| Zentrum und Zentroid ohne gemeinsamen Knoten, vollständig aufgezählt | Bis n = 6 nie (in 3, 16, 125 und 1.296 Bäumen). Bei n = 7 in genau 840 von 16.807 beschrifteten Bäumen (0,050): 7!/3! = 840 Beschriftungen einer von 11 unbeschrifteten Formen. |
| Dasselbe bei Zufallsbäumen, gleichverteilt | n = 10: 0,057 (SE 0,002, 10.000 Bäume); n = 100: 0,697 (SE 0,006, 5.000); n = 1.000: 0,909 (SE 0,009, 1.000); n = 3.000: 0,967 (SE 0,010, 300). |
| rekursiv | n = 10: 0,052 (SE 0,002, 10.000 Bäume); n = 100: 0,342 (SE 0,007, 5.000); n = 1.000: 0,456 (SE 0,016, 1.000); n = 3.000: 0,423 (SE 0,029, 300). |
| pfadnah | n = 10: 0,004 (SE 0,001, 10.000 Bäume); n = 100: 0,848 (SE 0,005, 5.000); n = 1.000: 0,941 (SE 0,007, 1.000); n = 3.000: 0,940 (SE 0,014, 300). |
| sternnah | n = 10: 0,022 (SE 0,001, 10.000 Bäume); n = 100: 0,030 (SE 0,002, 5.000); n = 1.000: 0,028 (SE 0,005, 1.000); n = 3.000: 0,030 (SE 0,010, 300). |
| Längen 1 bis 10 statt 1 (gleichverteilt) | n = 100: 0,784 (SE 0,006, 5.000 Bäume); n = 1.000: 0,945 (SE 0,007, 1.000 Bäume). |
| Bedarfe 1 bis 10 (gleichverteilt) | Median ungleich Zentroid nach Knotenzahl: n = 100 in 1.438 von 5.000 Bäumen (0,288); n = 1.000 in 161 von 1.000 (0,161). Median ungleich gewichtetes Zentroid: in 0 dieser Bäume. |
| Stichnetz, n = 12 (Handbeispiel) | Zentrum P3 (größter Abstand 3), Median und Zentroid P1 (Abstandssumme 21, größte Restkomponente 5 von 12), zwei Kanten auseinander. Mit Bedarf 8 an P6: Median P4 (Summe 47), Zentrum und Zentroid nach Knotenzahl bleiben. Mit Länge 10 an P2–P3: Zentrum bleibt P3 (Radius 12 statt 3), Median bleibt P1 (Summe 57 statt 21). |
| Zeit, Median über 5 Läufe, n = 100 (gleichverteilte Bäume, Kantenlängen und Bedarfe zufällig 1 bis 10, Wanduhrzeit von der Kantenliste bis zum Zielwert) | linear 146 µs, Alle-Paare in Python 2,1 ms (das 15-Fache; Verhältnis der ungerundeten Mediane 14,5), Alle-Paare mit scipy 540 µs, LP (Simplex) 121 ms, LP (Innere Punkte) 225 ms, Standard-MIP 623 ms. Jeder zu Ende gerechnete Lauf hat den Zielwert des linearen Verfahrens. |
| Zeit, größeres n | Alle-Paare in Python ÷ linear: n = 50 das 7-Fache, n = 500 das 72-Fache, n = 2.000 das 373-Fache (1,1 s gegen 2,9 ms). Standard-MIP: 59 ms (n = 50), 3,5 s (n = 150, 3 Läufe), 7,8 s (n = 300, 2 Läufe), in keinem Lauf das Zeitlimit von 30 s. |
| Zwei Standorte | Pfad mit 6 Knoten: 1-Median ist der 3. oder 4. Knoten (Summe 9), das beste Paar ist der 2. und 5. Knoten (Summe 4). Unter 200 gleichverteilten Bäumen mit 9 Knoten enthält in 79 (0,395) kein bestes Paar einen 1-Median (Standardfehler rund 0,035; eine Nachrechnung mit 3.000 bis 20.000 Bäumen gab etwa 0,45 bis 0,46). |
| Zerlegung, gleichverteilt | Ebenen der Zentroid-Zerlegung im Mittel 6,79 (n = 100), 9,93 (n = 1.000), 11,41 (n = 3.000), 13,00 (n = 10.000), Schranke ⌊log₂ n⌋ + 1 = 7, 10, 12, 14 nie überschritten; leichte Kanten (Heavy-Light, Wurzel Knoten 0) im Mittel 2,83, 4,57, 5,34, 6,53 gegen Schranke 6, 9, 11, 13. |
| Zerlegung, Gegenpole (n = 100) | Pfad (Wurzel am Ende): 7 Ebenen, 0 leichte Kanten. Binärbaum: 6 Ebenen, 5 leichte Kanten. Stern: 2 Ebenen, 1 leichte Kante. |

### Befunde und Korrekturen

Die Vormessungen der Planung (andere Seeds, weniger Bäume, anderer Löser-Aufbau) und die gebaute Demo stimmen nicht in allem überein; die Demo zeigt die Zahlen der gebauten Fassung.

* **Gleichverteilt, n = 10:** 0,057 statt der vorläufigen 0,067 (SE hier 0,002 bei 10.000 Bäumen).
* **Sternnah, n = 1.000:** 0,028 (SE 0,005) statt der vorläufigen 0,065. Der Anteil bei sternnahen Bäumen liegt in den vier gemessenen Zellen (n = 10 bis 3.000) zwischen 0,022 und 0,030, mit Standardfehlern von 0,001 bis 0,010; eine Nachrechnung mit anderen Zufalls-Seeds gab bei n = 1.000 0,036 (SE 0,004) und bei n = 3.000 0,037 (SE 0,008), also etwas höher. Die Aussage „höchstens 0,065“ entfällt.
* **Zeit:** Das Standard-MIP erreicht bei n = 300 nicht das Zeitlimit (7,8 s, 2 Läufe), und bei n = 100 braucht es 0,6 s statt der vorläufigen 2,3 s. Warum es länger braucht als die LP-Relaxation
  desselben Modells, ist nicht untersucht (die LP-Relaxation ist bei p = 1 ganzzahlig); die frühere Erklärung über den „Modellaufbau“ steht nicht mehr da. Alle-Paare ÷ linear fällt mit 7 bis 373 kleiner aus als die vorläufigen 31 bis 1.203.
* **Zentroid-Zerlegung:** Die Ebenenzahl hängt bei zwei Zentroiden von der Wahl ab; die Schranke ⌊log₂ n⌋ + 1 gilt für jede Wahl, die Tabelle nennt die Zahl des in der App gewählten (beim Gehen vom Startknoten nach unten ersten) Zentroids.
* **Ohne Effekt:** Bei Längen 1 und Bedarfen 1 sind die drei Mitten im Stern und im Pfad für jedes n (geprüft für n = 2 bis 200) derselbe Knoten bzw. dieselben Knoten; das Preset „Stern (kein Unterschied)“ zeigt das. Mit anderen Längen kann das Zentrum im Pfad abweichen: Pfad mit 4 Knoten und Längen 1, 1, 9 hat als Zentrum den 3. Knoten, als Median den 2. und 3.

## Ehrliche Grenzen

* **Nur Bäume, nur ganzzahlige Längen und Bedarfe.** Ein echtes Netz hat Ringe, Kapazitäten und Verluste; die Mitte eines echten Netzes hängt an mehr als Länge und Bedarf.
* **Die Zahlen gelten je Baummodell.** Die vier Modelle sind willkürlich gewählte Verteilungen; kein echtes Netz ist eines davon. Dass der Anteil im einen Modell klein, im anderen groß ist, zeigt nur, dass die Antwort an der Verteilung hängt.
* **Ein Netz ist keine Regel.** Das Verdikt zur Kernfrage beschreibt das eingestellte Netz; die Häufigkeiten stehen in den Tabellen.
* **Zeiten sind Wanduhrzeiten auf einem Rechner**, ohne feste Thread-Zahl der Löser, bei n = 150 aus 3 und bei n = 300 aus 2 Läufen; sie schwanken mit der Last der Maschine. Das Standard-MIP ist bei p = 1 ein schwacher Gegner und kein Maß dafür, wie schwer das Problem ist. Die Besuchszahlen (n Durchläufe gegen zwei bis drei) folgen aus dem Bau und sind kein Befund.
* **Zwei Standorte** nur durch Aufzählung (n ≤ 14); die Zählung über Zufallsbäume gilt für n = 9 und das gleichverteilte Modell.
* **Literatur:** Jordan (1869, Zentrum und Zentroid), Goldman (1971, Median) und die Laufzeit des p-Medians auf Bäumen (Kariv und Hakimi 1979) sind nur aus Suchtreffern und Zusammenfassungen gelesen, nicht an den Originalen geprüft.
  Die Demo behauptet keine Neuheit; die Verfahren sind Lehrstoff, neu ist nur das Ausprobieren und Messen.

## Verifikation

163 Tests. Orakel und Handwerte sind unabhängig vom Code der App (`tests/referenz.py`: Floyd-Warshall, Union-Find, Aufzählung aller beschrifteten Bäume über zwei Wege).

- **Kern:** Handwerte der Mini-Instanzen (Stichnetz H1, mit Großabnehmer, mit langer Leitung, Pfad mit langer Kante, Pfade mit Gleichstand), Randfälle n = 1, 2, 3, Bedarf nur an einem Knoten (`tests/test_algorithm.py`).
- **Orakel:** lineare Verfahren gegen die Definition auf Zufallsbäumen mit Längen und Bedarfen; Schrittformel an jeder Kante in beide Richtungen; Satz „Median = gewichtetes Zentroid“;
  Ort des Medians unabhängig von den Längen; Radius-Schranken; Goldman-Lemma; absoluter Radius gegen Raster in halben Längen; vollständige Aufzählung aller beschrifteten Bäume mit 3 bis 7 Knoten über Prüfer-Folgen und über Kantenmengen;
  840 als eine Form (kanonische Form, 11 Formen); Löser (Standard-MIP, LP) gegen Aufzählung und linear; Zerlegungen gegen naive Rekursion (alle Zentroid-Wahlen). Fehlerfinder: falsche Varianten werden erkannt.
- **Prüfer und Zufall:** Handwert, 6⁴ = 1.296 verschiedene Bäume, Umkehrung; SplitMix64 gegen Referenzwerte und Hash der Vorlage (`tests/test_pruefer.py`).
- **Verdikte:** jede Zahl und jede Verzweigung an von Hand gesetzten Zeilen (`tests/test_verdicts.py`).
- **Behauptungen:** jede Zahl dieser README gegen `bzt_tables.json`, Neu-Rechnen kleiner Zellen und der ersten Bäume jeder Zelle (`tests/test_claims.py`).
- **Presets:** vollständig, Werte in den Grenzen, Standard-Preset gleich Standardeinstellung; jedes Preset zeigt, was seine Hilfe sagt.
- **Oberfläche:** AppTest (jeder Button, jeder Regler an beiden Grenzen, jede Auswahl, Form × n mit Großabnehmer und langer Leitung), Footer, Layout (Schnellstart oben, fester Kopf, aktives Preset hervorgehoben), Laufzeit-Importe, `modul_frisch`.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `bzt_auswertung.py` | die drei Mitten eines Baums, Aufzählung kleiner Bäume, Messreihen |
| `bzt_baeume.py` | Baumformen (acht), Längen, Bedarfe, Wurzeln |
| `bzt_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Presets |
| `bzt_evaluation.py` | Instanz, Kennzahlen, Verdikte, Tabellen |
| `bzt_gegner.py` | Alle-Paare, LP-Relaxation, Standard-MIP (scipy), Aufzählung für p-Median |
| `bzt_layout.py` | Fester Kopf (Stylesheet) |
| `bzt_median.py` | Median durch Umwurzeln |
| `bzt_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Button |
| `bzt_pruefer.py` | Prüfer-Folge zu Baum (eigene Kopie) |
| `bzt_rng.py` | SplitMix64 (Kopie der Vorlage, plattformfest) |
| `bzt_tables.json` | eingefrorene Tabellen (Anteile, Zerlegung, Zeit, Aufzählung) |
| `bzt_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `bzt_zentroid.py` | Zentroid nach Knotenzahl und gewichtet |
| `bzt_zentrum.py` | Zentrum und absolutes Zentrum |
| `bzt_zerlegung.py` | Zentroid-Zerlegung, Heavy-Light |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tools/bzt_make_tables.py` | erzeugt `bzt_tables.json` (`--write`, `--check`) |
| `tests/` | Handwerte, Orakel, Behauptungen, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Heavy-Light als Anfrageverfahren:** die Demo zählt nur leichte Kanten gegen die Schranke.
* **Netze mit Ring, Kapazitäten, mehrere Standorte für p > 2:** nur der Hinweis in den Grenzen.
* **PDF-Export** und eine Eingabe eigener Bäume.
* **Messung der Thread-Abhängigkeit der Löser:** `scipy.optimize.milp` hat keinen Schalter dafür.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
