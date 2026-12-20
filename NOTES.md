# ALV-Solidaritätsprozent – Machbarkeit, Power & Go/No-Go-Check
*Stand: 18.12.2026*

## 1. Kurzfazit
- Als reine Frage «Wer trug das Solidaritätsprozent?» eher ein Nischenthema: kleine Abgabe (gesetzlich auf max. ca. CHF 400 Mio./Jahr ausgelegt), seit 2023 abgeschafft, Effekt vermutlich unter der Messgrenze.
- Als Masterarbeit tragfähig nur mit **Reframing** und einem **frühen Go/No-Go-Check**.
- Das Hauptproblem ist nicht nur die Power, sondern der **Bias** (Lohntrends im Topsegment).

## 2. Reformgeschichte (4 Schocks)
| Jahr | Änderung | LSE-Wellen |
|---|---|---|
| 2011 | Einführung: 1 % (je 0.5 % AG/AN) auf Lohnteile 126'000–315'000 | 2010 → 2012 |
| 2014 | Deplafonierung: 1 % auf alle Lohnteile über 126'000 (neu betroffen: Lohnteile > 315'000) | 2012 → 2014 |
| 2016 | Höchstbetrag 126'000 → 148'200. Band 126k–148.2k: statt 1 % ohne Leistung neu 2.2 % regulär **mit** Leistungsanspruch | 2014 → 2016 |
| 2023 | Automatische Abschaffung (Eigenkapitalgrenze des ALV-Fonds erreicht) | 2022 → 2024 |

- Lohnanteile über dem versicherten Verdienst begründen **keinen Leistungsanspruch** → reine Steuer ohne Tax-Benefit-Linkage.
- Achtung: Die Schwelle lag 2011–2015 bei 126'000, nicht bei 148'200.

## 3. Effektgrösse
Der LSE-Bruttolohn wird vor den AN-Abzügen gemessen → messbar ist nur die Überwälzung des **AG-Anteils** (θ):

$$\Delta \ln w \approx -\theta\, s(w), \qquad s(w) = \frac{\tau}{2}\left(1 - \frac{T}{w}\right), \quad \tau = 1\%$$

- θ = 0: AG trägt seinen Anteil selbst · θ = 1: AG-Anteil voll auf die Löhne überwälzt

| Jahreslohn | AG-Anteil/Jahr (T = 148'200) | s(w) |
|---|---|---|
| 160'000 | CHF 59 | 0.04 % |
| 200'000 | CHF 259 | 0.13 % |
| 300'000 | CHF 759 | 0.25 % |
| 500'000 | CHF 1'759 | 0.35 % |

→ Selbst bei θ = 1 bewegt sich der Bruttolohn nur um ca. 0.1–0.35 % (theoretische Obergrenze 0.5 %).

## 4. Power vs. Bias
**Power-Ziel:** θ = 0 von θ = 1 unterscheiden (typische Belastung s̄ ≈ 0.2 %):

$$SE(\hat\theta) = \frac{SE(\hat\beta)}{\bar s} \lesssim 0.25 \;\Rightarrow\; SE(\hat\beta) \lesssim 0.05 \text{ Pp.}$$

Überschlag (Annahmen: 150'000 Beobachtungen pro Gruppe, Faktor 2 auf dem SE durch Firmen-Clustering):

| Design | Annahme | SE(β̂) | Fazit |
|---|---|---|---|
| Querschnitt | Residual-SD log Lohn ≈ 0.3 | ≈ 0.3 Pp. | ca. 6× zu gross |
| Panel (Stayer, 2-Jahres-Lohnwachstum) | SD ≈ 0.12 | ≈ 0.09 Pp. | knapp – **nicht verfügbar** |

- Pooling der 4 Schocks verbessert den SE höchstens um ca. Faktor 2.
- Erwartung im Querschnitt: 95%-KI für θ eher ±2 als ±0.5 (Überschlag, der Placebo-Check entscheidet).

**Bias:** Parallel Trends müssten im Topsegment auf ca. 0.1 Pp. genau halten. Das Lohnwachstum ganz oben schwankt plausibel um ein Vielfaches davon (Finanz-Boni, Frankenschock 2015, Covid, Teuerung 2022–24). Dieses Problem bleibt auch bei unendlich grossem N.

## 5. Daten: LSE-Codebook & BFS-Antworten (Q&A BFS, Dez. 2026)
- **Kein Panel:** ID und ENTID_N werden pro Erhebungsjahr zufällig neu vergeben → reine Querschnitte. Die Firmen-ID ist nur innerhalb einer Welle nutzbar (Firmen-FE pro Welle möglich).
- **Panel-Verknüpfung** (AHV-Nr., 2012–2024): grundsätzlich möglich, aber kostenpflichtig; das BFS rät ab, eine Lieferung bis Frühling 2027 ist nicht realistisch → **verworfen**.
- **2010 → 2012:** Vergleich laut BFS vertretbar (Revision 2012), aber auf Variablenänderungen achten → Schock 2011 nutzbar.
- **LSE 2024 / VR-Entschädigungen:** nicht mehr in SONDERZA enthalten; die BFS-Kontrollanalysen zeigen keine nennenswerten Unterschiede → Einfluss geringfügig. Robustheit: Grundlohn bzw. Lohnmasse ohne SONDERZA.
- **SOZABG / MNLIU:** SOZABG = AN-Beiträge der 1. Säule (AHV/IV/EO/ALV/NBUV) und der 2. Säule, bei unplausiblen Angaben durch gesetzliche Mindestbeiträge ersetzt. MNLIU = Brutto minus AHV/IV/EO, ALV und NBUV, gerechnet mit gesetzlichen Mindestbeiträgen → **weder als First-Stage-Check noch für die Inzidenz brauchbar**. Hauptoutcome bleibt der Bruttolohn.
- Optionale Nachfrage (tiefe Priorität): Das BFS hat «Solidaritätsbeitrag» nicht verstanden. Wurde das 1 % über dem Höchstbetrag (2011–2022) im ALV-Abzug für MNLIU berücksichtigt?
- Nützliche Variablen: SONDERZA (Boni, kurzfristige Anpassung), DIENSTJA (Neueinstellungen), MBLS/BLIMOK (Bruttolohn), ENTID_N (Firmen-FE innerhalb der Welle).

## 6. Framing
- Weg von «Inzidenz des Solidaritätsprozents», hin zu **«Does tax-benefit linkage matter at the top?»**
- Bezug: Bozio, Breda & Grenet (2019, IZA DP 12502), Frankreich: volle Überwälzung bei starkem, sichtbarem Leistungsbezug, kaum Überwälzung ohne Leistungsbezug.
- Stärken: reine Steuer ohne Gegenleistung; vier Ein- und Ausschaltpunkte (ein Confounder müsste genau zu diesen Zeitpunkten und in diesen Lohnbändern das Vorzeichen wechseln); 2016 als Linkage-Test im selben Lohnband.

## 7. Notenperspektive
- Eine sehr gute Note ist möglich, aber kaum über «klarer Effekt gefunden».
- Bewertet wird dann: sauberes Design mit 4 Schocks, transparenter Power-/Placebo-Check, ehrliche Interpretation.
- Ein sauber eingegrenzter Null-Effekt (z. B. «Überwälzung > 40 % ausgeschlossen») ist ein vollwertiges Resultat. Ein KI von «AG trägt alles» bis «AN trägt alles» ist keines.
- Die Erwartungen von Prof. Scheuer früh klären.

## 8. Go/No-Go-Check (Placebo-Test)
**Idee:** Wie bei einer Waage zuerst prüfen, wie stark die Anzeige springt, wenn nichts draufliegt. Der gesuchte Effekt (der «Brief») ist 0.1–0.35 %; die leere Waage ist eine Periode ohne Reform.

**Schritte**
1. Zeitraum ohne Reform wählen: LSE 2016 → 2018 (Schwelle und Satz unverändert); als zweites Paar 2018 → 2020 (Covid-Vorbehalt).
2. Eine Fake-Reform ansetzen, an der echten Schwelle 148'200 und an Fake-Schwellen (z. B. 120k, 180k, 220k).
3. Exakt denselben Code wie für die echten Reformen laufen lassen (gleiche Kontrollen, Gewichte, Clustering nach Firma) und jeweils θ schätzen.
4. Die Streuung der Placebo-θ um 0 anschauen: Die richtige Antwort ist überall 0, alles andere ist Rauschen.
5. Optionaler Einbautest: Die Löhne über der Schwelle künstlich um s(w) senken (θ = 1 simulieren) und prüfen, ob der Code ≈ 1 findet. Deckt auch Programmierfehler auf.

**Entscheidungsregel** (95%-KI ≈ θ̂ ± 2 · Streuung)

| Streuung der Placebo-θ | Bedeutung | Entscheid |
|---|---|---|
| ≤ 0.25 | «AG trägt alles» vs. «voll überwälzt» unterscheidbar | Go |
| 0.25–0.5 | nur Extremfälle ausschliessbar | mit Scheuer besprechen |
| > 0.5 | Resultat nicht informativ | Wechsel zum Alternativthema |

## 9. Zeitplan & nächste Schritte
- [ ] Januar 2027: Placebo-Check und Entscheidungsregel als Meilenstein mit Prof. Scheuer vereinbaren (bevor das Resultat bekannt ist).
- [ ] Erste 2–3 Wochen nach der Datenlieferung: Placebo-Check durchführen.
- [ ] Resultat und Tabelle mit Scheuer besprechen → Go/No-Go.
- [ ] Alternativthema als Fallback erarbeiten.
- [ ] Optional: Nachfrage beim BFS zum ALV-Abzug in MNLIU.