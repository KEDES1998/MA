# Protokoll

Laufendes Arbeitsprotokoll: was gemacht wurde, mit Entscheiden und Zahlen. Unter «Nächste Schritte» stehen nur die unmittelbar nächsten Schritte, der Gesamtplan steht in NOTES.md §9.

> Zahlen aus den LSE-Mikrodaten stehen hier nur, wenn sie ≥ 60 Beobachtungen und ≥ 5 Firmen umfassen (BFS-Regel; diese Datei ist versioniert). Kleinere Zellen sind als «< 60» angegeben.

---

## 20.12.2026: Pipeline, Plausibilität, Placebo-Check aufgesetzt

### Schritt 1 · Laden & Harmonisieren → `02_code/01_load_lse.py`

- Logik aus EDA §2 unverändert übernommen:
  - einheitliche Namen, `-9` → NaN, Codes → Labels
  - Grössenklassen 2008/10 aus `untgroe`
  - `jahreslohn` = 12 · (blimok + zulagen + verduz) + xiiimloh + sonderza
- Zusätzlich:
  - `id` wird mitgeführt (Merge-Schlüssel für die ISCO-Dateien).
  - Checks beim Laden: `erhebja` entspricht dem Dateijahr, `id` ist eindeutig, kein Code geht beim Labeln verloren (würde sonst stillschweigend zu NaN).
- Output: `01_data/intermediateData/lse_harmonisiert_{Jahr}.parquet`, ein File pro Welle (40–86 MB). Die Kategorien bleiben beim Einlesen erhalten.
- Ergebnis: 18'038'300 Zeilen (identisch mit dem EDA), alle Checks bestanden. Laufzeit ≈ 35 s.
- Neue Helfer: `utils/paths.py` (`lse_harmonised_file`, `lse_plausi_file`) und `utils/lse.py` (`read_waves`, `wquantile`).

### Schritt 2 · Plausibilitätsregeln → `02_code/02_plausi.py`

**Vorgehen:** Die auffälligen Werte aus EDA §4b genauer angeschaut. Neu dazu kam ein Konsistenzcheck von MBLS gegen effektiven Lohn und Pensum:

r = mbls · ibgr / (blimok + zulagen + (xiiimloh + sonderza) / 12)

Normal ist r ≈ 0.95 (Standardisierung auf 40 h), und zwar in allen Wellen eng um diesen Wert.

**Befunde**
- **r-Ausreisser** (r ausserhalb [0.5, 2]):
  - fast nur 2012 und 2014 (je ≈ 56–57k, 3–4 % der Welle) sowie 2024 (6'264)
  - Sie liegen ganz unten im Jahreslohn: Median ≈ P6, drei Viertel unter P20.
  - 2012/2014 sind es überwiegend Stundenlöhner (`fs03` = 3 oder 5).
- **`ibgr`:**
  - `ibgr = 0` (2012: ≈ 11.5k, 2014: ≈ 2k) betrifft fast nur Stundenlöhner. Dort ist der Beschäftigungsgrad nicht bestimmt, das BFS standardisiert über die Stunden.
  - `ibgr = 9` (2012: ≈ 2.2k aus gut 400 Firmen) ist ein verdeckter Fehlcode.
- **Folgerung:** Das 2012-Problem aus dem EDA ist vor allem ein Definitionsproblem von `ibgr`/`mbls` bei Stundenlöhnern, **kein falscher Jahreslohn**. Fürs Topsegment ist es praktisch irrelevant.
- **MBLS < 2'000:** kommt trotz konsistenter Angaben in allen Wellen vor (2016–2020: 3–7k), 2012 deutlich gehäuft (35k).
- **`blimok = 0`:** nur 2014 (302 Fälle). Ein Oktoberlohn fehlt, teils gibt es nur Sonderzahlungen.

**Regeln** (Flags, gelöscht wird nichts)

| Flag | Regel | Wirkung |
|---|---|---|
| `f_blimok` | blimok ≤ 0 oder fehlt | hart → `plausibel = False` |
| `f_negativ` | zulagen, verduz, xiiimloh oder sonderza < 0 | hart |
| `f_gewicht` | gewicht oder gewibgrs ≤ 0 oder fehlt | hart (Schutzregel, bisher 0 Fälle) |
| `f_ibgr` | ibgr ≤ 0 oder > 1.5 | nur MBLS → `plausibel_mbls = False` |
| `f_mbls` | r ausserhalb [0.5, 2] | nur MBLS |
| `f_alter` | alter fehlt oder < 15 | weich (nur markiert) |
| `f_dienstja` | dienstja > alter − 14 (Eintritt vor 14) | weich; `dienstja` als Kontrolle maskieren |
| `f_extrem` | sonderza ≥ 1 Mio. oder blimok ≥ 100'000 pro Monat | weich; für Mittelwerte trimmen |
| `f_topcode` | blimok = 99'999 (nur 2008) | weich |
| `f_mbls_tief` | mbls < 2'000 | weich |

**Entscheide**
- **Zwei Stufen statt eines Filters:** Ob eine Beobachtung unbrauchbar ist, hängt vom Lohnmass ab. Für die ALV-Analysen zählt der Jahreslohn (aus `blimok` & Co.), und der ist bei den `ibgr`/`mbls`-Fällen in Ordnung.
- **Hart wird nur ausgeschlossen, was den Jahreslohn unbrauchbar macht.** Ausschlüsse, die nur einzelne Wellen treffen (2012/2014), verschieben dort alle Quantile und erzeugen künstliches «Lohnwachstum» zwischen den Wellen.
- **Die ALV-Altersgrenze gehört zur Stichprobe, nicht zur Plausibilität** (→ Schritt 3).

**Ergebnis** (alle Fallzahlen: `04_output/tables/plausi_flags.csv`; Zellen < 60 Beob. oder < 5 Firmen sind unterdrückt)

| | 2008 | 2010 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 |
|---|---|---|---|---|---|---|---|---|---|
| Ausschluss hart | 0 | 0 | < 60 | 302 | 0 | 0 | 0 | 0 | 0 |
| Ausschluss MBLS | 477 | 402 | 67'667 (3.9 %) | 59'429 (3.8 %) | 0 | 81 | < 60 | < 60 | 6'264 (0.2 %) |

Output: `01_data/intermediateData/lse_plausi_{Jahr}.parquet` (harmonisierte Daten + Flags + `plausibel`, `plausibel_mbls`). Laufzeit ≈ 12 s.

### Schritt 3 · Placebo-Check aufgesetzt → `utils/alv.py`, `utils/schaetzer.py`, `02_code/03_placebo.py`

**Aufbau:** Stichprobe und Schätzer liegen in `utils/`. So nutzen Placebo und echte Reformen exakt denselben Code (NOTES §8, Punkt 3).
- `utils/alv.py`: Solidaritätsprozent je Erhebungsjahr (NOTES §2) und die AG-Belastung s(w) = τ/2 · (min(w, T_oben) − T)⁺ / w, dazu Fake-Reformen.
- `utils/schaetzer.py`: Analyse-Stichprobe und Schätzer.
- `03_placebo.py`: Spezifikation (`SPEZ`), drei Modi, Entscheidungsregel.

**Analyse-Stichprobe:** `plausibel` & 18 ≤ alter ≤ 63 & jahreslohn > 0, gewichtet mit `gewicht`.
- Die Altersgrenze stellt sicher, dass alle ALV-beitragspflichtig sind: ab dem 1.1. nach dem 17. Geburtstag bis zum Referenzalter.
- Sie ist konservativ gewählt, weil `alter` = Jahr − Geburtsjahr nur ungenau ist.

**Schätzer (Quantil-Knick):** Da s(T) = 0, erhält eine Überwälzung die Rangfolge der Löhne. Für jedes Quantil q gilt dann Δ ln w(q) = Trend(q) − θ · Δs(w_q). Geschätzt wird per OLS über das Quantilraster P50–P99.5 (Schritt 0.25 Pp., 199 Punkte):

  y_q = a + b · z_q + β · x_q,  θ̂ = −β̂

- y_q: Log-Wachstum des Jahreslohn-Quantils zwischen den beiden Wellen
- z_q: Log-Lohnniveau, steuert einen linearen Trend entlang der Verteilung
- x_q: Exposition Δs, ausgewertet am Mittelwert beider Wellen (auf Post-Niveau hochgerechnet). So korreliert Stichprobenrauschen nicht mechanisch mit y.
- Identifikation: θ kommt aus dem Knick der Exposition an der Schwelle.
- Inferenz: Firmen-Cluster-Bootstrap (B = 500).
- Begründung: Es gibt kein Panel (NOTES §5). Der Schätzer formalisiert genau den «systematischen Knick ab dem Höchstbetrag» aus EDA 7c.

**Placebo-Spezifikation** (`SPEZ` in `03_placebo.py`)
- Paare 2016 → 2018 und 2018 → 2020
- Fake-Reform: +0.5 % AG-Belastung auf Lohnteile über T, mit T = 120k, 148.2k, 180k, 220k
- Einbautest mit θ = 1
- Entscheidungsregel aus NOTES §8, angewandt auf die Streuung um 0, gemessen als RMS = √Mittel(θ̂²)
- Jeder Lauf schreibt Spezifikation und Git-Commit in `04_output/tables/placebo_{modus}_spez.json`.

**Modi und Validierung**

| Modus | Was | Ergebnis |
|---|---|---|
| `synthetisch` | (a) dieselben Personen, bekanntes θ · (b) 40 unabhängige Stichprobenpaare mit θ = 0 | (a) θ = 0 / 0.5 / 1 / 2 wird bis auf ≤ 0.01 getroffen, auch mit Lohntrend · (b) unverzerrt (−0.23 ± 0.33), Bootstrap-SE leicht konservativ (2.43 vs. SD 2.09), KI-Deckung 95 % |
| `split` | echte Wellen 2016/2018/2020, je 20× zufällig halbiert (wahres θ = 0) | Einbautest θ̂_inj − θ̂ = 0.92–1.09 ✓ · Mittel θ̂ ≈ 0 ✓ |
| `scharf` | echte Placebo-Paare + Entscheid | **noch nicht gelaufen**; nur ein Trockenlauf mit identischen Wellen (θ̂ = 0, Einbautest 1.003) |

`scharf` läuft bewusst noch nicht: Laut NOTES §9 werden Spezifikation und Regel mit Prof. Scheuer festgelegt, *bevor* das Resultat bekannt ist.

**Wichtigster Befund: Schon das reine Stichprobenrauschen ist zu gross.** Die Split-Tests messen das Rauschen eines Wellenpaars **ohne** Trend-Bias. Das ist eine Untergrenze für die Placebo-Streuung.

| SE(θ̂), Paar voller Wellen | 120k | 148.2k | 180k | 220k |
|---|---|---|---|---|
| Split nach Personen (optimistisch: gleiche Firmen in beiden Hälften) | 2.0 | 2.5 | 3.3 | 4.8 |
| Split nach Firmen (pessimistisch: grosse Firmen nur in einer Hälfte) | 10.3 | 10.5 | 11.3 | 13.6 |

Grenzen der Entscheidungsregel zum Vergleich: Go ≤ 0.25, Wechsel zum Alternativthema > 0.5.
- Selbst die optimistische Untergrenze liegt 8–20× über der Go-Grenze. Das passt zum Überschlag in NOTES §4 (Querschnitt: SE(θ̂) ≈ 1.5).
- Der scharfe Lauf kann die Streuung nur erhöhen, weil der Trend-Bias dazukommt. **Mit diesem Schätzer ist «Go» praktisch ausgeschlossen.**
- Eine andere Obergrenze des Rasters (P98/P99 statt P99.5) ändert daran kaum etwas (geprüft).

**Bekannte Einschränkungen**
- Die Bootstrap-SE zieht Firmen, als wären alle zufällig ausgewählt. Grosse Firmen sind in der LSE aber in jeder Welle dabei, die SE ist also eher konservativ. Für den Entscheid zählt deshalb die Streuung der Placebo-θ̂, nicht die SE.
- Die 4 Schwellen eines Paars nutzen dieselben Daten. Die 8 Placebo-θ̂ sind deshalb stark korreliert und keine 8 unabhängigen Ziehungen.
- Bei 220k liegen nur noch 5–7 Rasterpunkte über der Schwelle.

### Nächste Schritte
1. Den Code-Stand committen, damit der scharfe Lauf auf einem fixierten Commit läuft (das JSON hält ihn fest).
2. Termin mit Prof. Scheuer (Januar 2027): Split-Befund und `SPEZ` vorlegen, Spezifikation und Entscheidungsregel festlegen. Dabei klären: Lohnt sich vor dem Entscheid noch ein effizienterer Schätzer (z. B. Regression mit Kontrollen, NOTES §4), oder reicht der Split-Befund?
