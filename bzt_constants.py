"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Rechenaufwand am Reglermaximum (Budget: Standardansicht in wenigen Sekunden, nichts Live über etwa 2 s lokal):
  N_MAX = 3000: drei Durchläufe für das Zentrum und je einer für Median und Zentroid, O(n); gemessen etwa 7 ms je Netz bei n = 3000.
  Zeichnen: bis ZEICHNEN_MAX Knoten der ganze Baum, darüber nur der Weg zwischen Zentrum und Zentroid.
  Nachmessung (Anteile): NACHMESS_BAEUME Bäume, bei n > NACHMESS_GROSS weniger (O(n) je Baum), erst auf Klick.
  Zeit-Vergleich (Löser): O(n^2) Variablen im Standard-Modell, darum nur bis ZEIT_N_MAX Knoten, erst auf Klick, Zeitlimit MIP_ZEITLIMIT.
  p = 2 durch Aufzählung: C(n, 2) Paare mal n Abstände, nur bis P2_N_MAX Knoten."""

N_MIN, N_MAX = 2, 3000
GROSS_MAX = 40  # Gewicht des Großabnehmers (Knoten GROSS_KNOTEN); 0 heißt: Gewicht wie gezogen
LEITUNG_MAX = 30  # Länge der Leitung Nr. LEITUNG_KANTE (0 heißt: Länge wie gezogen)
SEED_MAX, DEFAULT_SEED = 999999, 35
GROSS_KNOTEN = 6  # der Großabnehmer sitzt am Knoten Nr. 6 (bei n <= 6 am letzten Knoten); im Stichnetz ist das P6
LEITUNG_KANTE = 2  # die „lange Leitung“ ist Kante Nr. 2 der Kantenliste (bei n = 2 Nr. 0); im Stichnetz die Leitung P2-P3

FORMEN = ("Stichnetz", "Gleichverteilt", "Rekursiv", "Pfadnah", "Sternnah", "Pfad", "Stern", "Binärbaum")
GEWICHTE = ("alle 1", "zufällig 1 bis 10")
LAENGEN = ("alle 1", "zufällig 1 bis 10")
DEFAULT_FORM, DEFAULT_N = "Stichnetz", 12

ZEICHNEN_MAX = 150
NACHMESS_BAEUME, NACHMESS_GROSS, NACHMESS_BAEUME_GROSS = 300, 1000, 100
NACHMESS_SEED = 7_000_000  # Zufalls-Seed der Nachmessung: getrennt von den Zufalls-Seeds der Instanz und der eingefrorenen Tabellen
ZEIT_N_MIN, ZEIT_N_MAX, ZEIT_N_DEFAULT = 10, 60, 40
ZEIT_WIEDERHOLUNGEN = 3
MIP_ZEITLIMIT = 10.0  # Sekunden im Live-Vergleich (Tabelle: 30 s)
P2_N_MAX = 14
P2_ZAEHLUNG_N, P2_ZAEHLUNG_BAEUME = 9, 200
ZEIT_SEED = 8_000_000

# Eingefrorene Tabellen (tools/bzt_make_tables.py): feste Zufalls-Seeds je Zelle, Anzahlen je n
TABELLE_SEED = 20_261_213
ANTEIL_N = (10, 100, 1000, 3000)
ANTEIL_BAEUME = {10: 10000, 100: 5000, 1000: 1000, 3000: 300}
ZERLEGUNG_N = (100, 1000, 3000, 10000)
ZERLEGUNG_BAEUME = {100: 2000, 1000: 300, 3000: 100, 10000: 40}
ZEIT_TABELLE_N = (50, 100, 150, 300)
ZEIT_TABELLE_LAEUFE = {50: 5, 100: 5, 150: 3, 300: 2}
TABELLE_MIP_ZEITLIMIT = 30.0
ZEIT_LINEAR_N = (50, 100, 200, 500, 1000, 2000)
ZEIT_LINEAR_LAEUFE = 5

COLOR_ZENTRUM = "#d95f02"  # Raute
COLOR_MEDIAN = "#1b6ca8"  # Quadrat
COLOR_ZENTROID = "#2F6B65"  # Kreis
COLOR_KANTE = "rgba(120,120,120,0.7)"
COLOR_KNOTEN = "rgba(150,150,150,0.9)"
COLOR_BALKEN = ("#4c78a8", "#e8a33d", "#2F6B65", "#b04a6e")

PRESETS = {
    "Stichnetz (Handbeispiel)": {"form": "Stichnetz", "n": 12, "gewichte": "alle 1", "gross": 0, "laengen": "alle 1", "leitung": 0, "seed": DEFAULT_SEED},
    "Großabnehmer": {"form": "Stichnetz", "n": 12, "gewichte": "alle 1", "gross": 8, "laengen": "alle 1", "leitung": 0, "seed": DEFAULT_SEED},
    "Lange Leitung": {"form": "Stichnetz", "n": 12, "gewichte": "alle 1", "gross": 0, "laengen": "alle 1", "leitung": 10, "seed": DEFAULT_SEED},
    "Gleichverteilt, n = 100": {"form": "Gleichverteilt", "n": 100, "gewichte": "alle 1", "gross": 0, "laengen": "alle 1", "leitung": 0, "seed": 1},
    "Pfadnah, n = 100": {"form": "Pfadnah", "n": 100, "gewichte": "alle 1", "gross": 0, "laengen": "alle 1", "leitung": 0, "seed": 6},
    "Sternnah, n = 100": {"form": "Sternnah", "n": 100, "gewichte": "alle 1", "gross": 0, "laengen": "alle 1", "leitung": 0, "seed": 2},
    "Stern (kein Unterschied)": {"form": "Stern", "n": 12, "gewichte": "alle 1", "gross": 0, "laengen": "alle 1", "leitung": 0, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Stichnetz (Handbeispiel)": "Das Fernwärme-Stichnetz des Handbeispiels: ein Pfad P0 bis P6 mit fünf Blättern am Knoten P1, alle Längen und Bedarfe 1. Die drei Mitten liegen nicht am selben Knoten.",
    "Großabnehmer": "Dasselbe Netz, aber der Knoten P6 hat Bedarf 8 (Gesamtbedarf 19): Der Median wandert nach P4, Zentrum und Zentroid nach Knotenzahl bleiben.",
    "Lange Leitung": "Dasselbe Netz, aber die Leitung P2-P3 ist 10 lang: Der Radius des Zentrums wächst, der Median bleibt, wo er war.",
    "Gleichverteilt, n = 100": "Ein unter allen beschrifteten Bäumen gleichverteilt gezogener Baum mit 100 Knoten (alle Längen und Bedarfe 1).",
    "Pfadnah, n = 100": "Ein Baum mit 100 Knoten, in dem jeder Knoten mit Wahrscheinlichkeit 0,9 am vorigen hängt: lang und dünn.",
    "Sternnah, n = 100": "Ein Baum mit 100 Knoten, in dem jeder Knoten mit Wahrscheinlichkeit 0,9 am Knoten 0 hängt: flach und breit.",
    "Stern (kein Unterschied)": "Ein Stern mit 12 Knoten: alle drei Mitten sind derselbe Knoten, an keinem Regler ändert sich daran etwas, solange Längen und Bedarfe gleich sind.",
}
