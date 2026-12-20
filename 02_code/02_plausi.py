"""02 – Plausibilitätsregeln: markiert auffällige Beobachtungen, löscht nichts.

Regeln (Herleitung und Fallzahlen: PROTOCOL.md, Schritt 2). Zwei Stufen, weil es davon
abhängt, welches Lohnmass eine Analyse braucht:

  Hart → plausibel = False (Jahreslohn als Outcome unbrauchbar)
    f_blimok    blimok ≤ 0 oder fehlt
    f_negativ   zulagen, verduz, xiiimloh oder sonderza < 0
    f_gewicht   gewicht oder gewibgrs ≤ 0 oder fehlt (Schutzregel)

  Zusätzlich für MBLS-Auswertungen → plausibel_mbls = False
    f_ibgr      ibgr ≤ 0 oder > 1.5 (2012: ibgr = 9 ist ein verdeckter Fehlcode,
                ibgr = 0 bei Stundenlöhnern 2012/2014)
    f_mbls      MBLS passt nicht zum effektiven Lohn:
                r = mbls · ibgr / (blimok + zulagen + (xiiimloh + sonderza) / 12) ausserhalb [0.5, 2]
                (normal: r ≈ 0.95, Standardisierung auf 40 h)

  Weich (nur markiert, kein Ausschluss)
    f_alter     alter fehlt oder < 15
    f_dienstja  dienstja > alter − 14 (Eintritt vor 14) → dienstja als Kontrolle maskieren
    f_extrem    sonderza ≥ 1 Mio. oder blimok ≥ 100'000 pro Monat (möglich, für Mittelwerte trimmen)
    f_topcode   blimok = 99'999 in 2008 (Top-Code)
    f_mbls_tief mbls < 2'000 trotz konsistenter Angaben (in allen Wellen, 2012 deutlich gehäuft)

Die ALV-Altersgrenzen sind keine Plausibilitäts-, sondern eine Stichprobenfrage
(siehe utils/schaetzer.py: analyse_stichprobe).

Input:  01_data/intermediateData/lse_harmonisiert_{Jahr}.parquet
Output: 01_data/intermediateData/lse_plausi_{Jahr}.parquet (Original + Flags)
        04_output/tables/plausi_flags.csv (Fallzahlen je Regel und Welle; Zellen unter
        60 Beobachtungen oder 5 Firmen sind unterdrückt, weil die Datei versioniert wird)

Aufruf (aus dem Repo-Root):
    python 02_code/02_plausi.py              # alle Wellen
    python 02_code/02_plausi.py 2016 2018    # nur einzelne Wellen
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from utils.lse import read_waves
from utils.paths import LSE_YEARS, TABLES_DIR, lse_plausi_file

R_GRENZEN = (0.5, 2.0)  # erlaubter Bereich für r (MBLS-Konsistenz)
IBGR_MAX = 1.5
MIN_BEOB, MIN_FIRMEN = 60, 5  # BFS-Regel für publizierte Zellen

# Regel -> Wirkung (Reihenfolge = Reihenfolge im Report)
WIRKUNG = {
    "f_blimok": "hart", "f_negativ": "hart", "f_gewicht": "hart",
    "f_ibgr": "mbls", "f_mbls": "mbls",
    "f_alter": "weich", "f_dienstja": "weich", "f_extrem": "weich", "f_topcode": "weich",
    "f_mbls_tief": "weich",
}


def flags(df: pd.DataFrame) -> pd.DataFrame:
    """Gibt die Flag-Spalten zurück (bool, gleicher Index wie df)."""
    eff = (df["blimok"] + df["zulagen"].fillna(0)
           + (df["xiiimloh"].fillna(0) + df["sonderza"].fillna(0)) / 12)
    r = df["mbls"] * df["ibgr"] / eff
    r_ok = r.between(*R_GRENZEN) | ~(df["ibgr"] > 0) | ~(eff > 0)  # r nur prüfen, wo definiert

    f = pd.DataFrame({
        "f_blimok": ~(df["blimok"] > 0),
        "f_negativ": (df[["zulagen", "verduz", "xiiimloh", "sonderza"]] < 0).any(axis=1),
        "f_gewicht": ~(df["gewicht"] > 0) | ~(df["gewibgrs"] > 0),
        "f_ibgr": ~df["ibgr"].between(0, IBGR_MAX, inclusive="right"),
        "f_mbls": ~r_ok,
        "f_alter": ~(df["alter"] >= 15),
        "f_dienstja": df["dienstja"] > df["alter"] - 14,
        "f_extrem": (df["sonderza"] >= 1e6) | (df["blimok"] >= 1e5),
        "f_topcode": (df["year"] == 2008) & (df["blimok"] == 99_999),
        "f_mbls_tief": df["mbls"] < 2_000,
    }, index=df.index)
    assert list(f) == list(WIRKUNG)
    return f


def bericht(df: pd.DataFrame, f: pd.DataFrame, year: int) -> pd.DataFrame:
    """Fallzahlen je Regel (lang), inkl. der beiden Ausschluss-Summen."""
    spalten = {**{k: f[k] for k in WIRKUNG},
               "ausschluss_hart": ~df["plausibel"], "ausschluss_mbls": ~df["plausibel_mbls"]}
    zeilen = []
    for regel, maske in spalten.items():
        zeilen.append({
            "year": year, "regel": regel, "wirkung": WIRKUNG.get(regel, "summe"),
            "n": int(maske.sum()), "firmen": int(df.loc[maske, "firma"].nunique()),
            "anteil_pct": maske.mean() * 100,
        })
    return pd.DataFrame(zeilen)


def main(years: list[int]) -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    berichte = []
    for year in years:
        df = read_waves([year], stage="harmonisiert")
        f = flags(df)
        df = pd.concat([df, f], axis=1)
        hart = [k for k, v in WIRKUNG.items() if v == "hart"]
        mbls = [k for k, v in WIRKUNG.items() if v == "mbls"]
        df["plausibel"] = ~f[hart].any(axis=1)
        df["plausibel_mbls"] = df["plausibel"] & ~f[mbls].any(axis=1)
        df.to_parquet(lse_plausi_file(year), index=False)
        berichte.append(bericht(df, f, year))
        print(f"{year}: plausibel {df['plausibel'].mean():.2%} · plausibel_mbls "
              f"{df['plausibel_mbls'].mean():.2%} → {lse_plausi_file(year).name}")

    rep = pd.concat(berichte, ignore_index=True)
    print("\nBeobachtungen je Regel (ungewichtet, nur lokal – nicht publizieren):")
    print(rep.pivot(index="regel", columns="year", values="n")
          .reindex([*WIRKUNG, "ausschluss_hart", "ausschluss_mbls"]).to_string())

    # Versionierte Fassung: kleine Zellen unterdrücken (0 bleibt 0, ist nicht identifizierend)
    klein = (rep["n"] > 0) & ((rep["n"] < MIN_BEOB) | (rep["firmen"] < MIN_FIRMEN))
    rep["unterdrueckt"] = klein
    rep.loc[klein, ["n", "firmen", "anteil_pct"]] = np.nan
    rep[["n", "firmen"]] = rep[["n", "firmen"]].astype("Int64")
    rep["anteil_pct"] = rep["anteil_pct"].round(3)
    out = TABLES_DIR / "plausi_flags.csv"
    if set(years) != set(LSE_YEARS) and out.exists():  # Teil-Lauf: übrige Wellen behalten
        alt = pd.read_csv(out)
        rep = pd.concat([alt[~alt["year"].isin(years)], rep], ignore_index=True).sort_values(
            ["year"], kind="stable")
    rep.to_csv(out, index=False)
    print(f"\n→ {out.relative_to(TABLES_DIR.parents[1])} ({int(klein.sum())} Zellen unterdrückt)")


if __name__ == "__main__":
    years = [int(a) for a in sys.argv[1:]] or list(LSE_YEARS)
    main(years)
