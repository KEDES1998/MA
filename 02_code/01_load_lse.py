"""01 – LSE-Rohdaten laden und harmonisieren → ein Parquet-File pro Welle.

Übernimmt die Logik aus 03_notebooks/EDA.ipynb, Abschnitt 2 («Laden & harmonisieren»):
  - einheitliche Spaltennamen über alle Wellen (z. B. firma = burnr_n bzw. entid_n)
  - BFS-Fehlcode -9 → NaN
  - Codes → lesbare Kategorien (Labels aus dem Codebook)
  - 2008/2010: Grössenklassen aus der exakten Firmengrösse, wie ab 2012
  - jahreslohn ≈ AHV-pflichtiger Jahreslohn (massgebend für die ALV-Schwellen)

Zusätzlich zum Notebook:
  - `id` wird mitgeführt (Zeilen-ID, Merge-Schlüssel für die ISCO-Dateien)
  - Checks: Erhebungsjahr stimmt, `id` eindeutig, keine Codes, die beim Labeln verloren gehen

Input:  01_data/rawData/LSE{Jahr}_Base.csv
Output: 01_data/intermediateData/lse_harmonisiert_{Jahr}.parquet

Aufruf (aus dem Repo-Root):
    python 02_code/01_load_lse.py              # alle Wellen
    python 02_code/01_load_lse.py 2016 2018    # nur einzelne Wellen
"""
from __future__ import annotations

import sys
import time

import numpy as np
import pandas as pd

from utils.paths import INTERMEDIATE_DATA_DIR, LSE_YEARS, lse_base_file, lse_harmonised_file

# einheitlicher Name -> mögliche Rohnamen (der erste vorhandene gewinnt)
SPALTEN = {
    "id": ["id"], "firma": ["entid_n", "burnr_n"], "erhebja": ["erhebja"],
    "gewicht": ["gewicht"], "gewibgrs": ["gewibgrs"],
    "mbls": ["mbls"], "blimok": ["blimok"], "zulagen": ["zulagen"], "verduz": ["verduz"],
    "xiiimloh": ["xiiimloh"], "sonderza": ["sonderza"], "sozabg": ["sozabg"], "mnliu": ["mnliu"],
    "ibgr": ["ibgr"], "alter": ["alter"], "dienstja": ["dienstja"],
    "geschle": ["geschle"], "ausbild": ["ausbild"], "berufst": ["berufst"], "natkat": ["natkat"],
    "privoef": ["privoef"], "gr": ["gr"], "branche": ["nog_2_08", "nog_2_08_pub"],
    "groesse_kl": ["k_untgroe"], "groesse_exakt": ["untgroe"],  # exakt nur 2008/2010
}
IDS = ["id", "firma"]  # werden nicht als Fehlcode maskiert und bleiben Ganzzahlen

BRANCHE = {
    1: "Landwirtschaft", 2: "Forstwirtschaft", 3: "Fischerei", 5: "Bergbau", 10: "Nahrungsmittel/Getränke",
    12: "Tabak", 13: "Textil/Bekleidung", 16: "Holz/Papier/Druck", 19: "Chemie/Mineralöl", 21: "Pharma",
    22: "Gummi/Kunststoff", 24: "Metall", 26: "Elektronik/Optik/Uhren", 27: "Elektr. Ausrüstungen",
    28: "Maschinenbau", 29: "Fahrzeugbau", 31: "Möbel/sonst. Waren/Reparatur", 35: "Energie",
    36: "Wasser/Entsorgung", 41: "Bau", 45: "Grosshandel/Autogewerbe", 47: "Detailhandel",
    49: "Verkehr/Lagerei", 53: "Post/Kurier", 55: "Gastgewerbe", 58: "Verlag/Medien", 61: "Telekom",
    62: "IT-Dienstleistungen", 64: "Finanzdienstleistungen", 65: "Versicherungen", 68: "Immobilien",
    69: "Recht/Beratung/Ingenieurbüros", 72: "Forschung & Entwicklung", 73: "Werbung/sonst. freiberufl.",
    77: "Sonst. wirtschaftl. Dienstl.", 78: "Personalvermittlung/-verleih", 84: "Öffentliche Verwaltung",
    85: "Unterricht", 86: "Gesundheit/Soziales", 90: "Kunst/Unterhaltung", 94: "Verbände/Reparatur",
    96: "Sonst. persönl. Dienstl.",
}
LABELS = {
    "geschle": {1: "Mann", 2: "Frau"},
    "ausbild": {1: "Uni/ETH", 2: "Fachhochschule/PH", 3: "Höhere Berufsbildung", 4: "Lehrerpatent",
                5: "Matura", 6: "Berufslehre (EFZ/EBA)", 7: "Unternehmensintern",
                8: "Obligatorische Schule", 9: "Andere (nur 2008/10)"},
    "berufst": {1: "Oberes Kader", 2: "Mittleres Kader", 3: "Unteres Kader",
                4: "Unterstes Kader", 5: "Ohne Kaderfunktion"},
    "natkat": {1: "Schweizer/in", 2: "Kurzaufenthalt (L)", 3: "Aufenthalt (B)",
               4: "Niedergelassen (C)", 5: "Grenzgänger/in (G)", 6: "Andere"},
    "privoef": {1: "privat", 2: "öffentlich"},
    "gr": {1: "Genferseeregion", 2: "Espace Mittelland", 3: "Nordwestschweiz", 4: "Zürich",
           5: "Ostschweiz", 6: "Zentralschweiz", 7: "Tessin"},
    "groesse_kl": {1: "1–19", 2: "20–49", 3: "50–249", 4: "250–999", 5: "1000+"},
    "branche": BRANCHE,
}


def load_wave(year: int) -> pd.DataFrame:
    path = lse_base_file(year)
    roh = pd.read_csv(path, sep=";", nrows=0).columns
    wahl = {neu: next(c for c in kand if c in roh)
            for neu, kand in SPALTEN.items() if any(c in roh for c in kand)}
    df = pd.read_csv(path, sep=";", engine="pyarrow", usecols=list(wahl.values()))
    df = df.rename(columns={roh_name: neu for neu, roh_name in wahl.items()})

    # --- Checks auf den Rohdaten ------------------------------------------------
    assert (df["erhebja"] == year).all(), f"{year}: erhebja weicht vom Dateinamen ab"
    assert df["id"].is_unique, f"{year}: id nicht eindeutig"
    assert df[IDS].notna().all().all(), f"{year}: fehlende id/firma"
    df = df.drop(columns="erhebja")

    werte = df.columns.drop(IDS)
    df[werte] = df[werte].mask(df[werte] == -9)  # -9 = fehlender Wert

    if "groesse_exakt" in df:  # 2008/2010: exakte Grösse -> Klassen wie ab 2012
        df["groesse_kl"] = pd.cut(df["groesse_exakt"], [0, 20, 50, 250, 1000, np.inf],
                                  right=False, labels=[1, 2, 3, 4, 5]).astype(float)

    df["jahreslohn"] = (12 * (df["blimok"] + df["zulagen"].fillna(0) + df["verduz"].fillna(0))
                        + df["xiiimloh"].fillna(0) + df["sonderza"].fillna(0))

    for col, lab in LABELS.items():  # Codes -> lesbare Kategorien
        unbekannt = df[col].notna() & ~df[col].isin(list(lab))
        if unbekannt.any():  # würden beim Labeln stillschweigend zu NaN
            codes = sorted(df.loc[unbekannt, col].unique().tolist())
            print(f"  WARNUNG {year}: {col} hat {unbekannt.sum():,} Werte mit unbekannten Codes {codes} → NaN")
        df[col] = pd.Categorical(df[col].map(lab), categories=list(lab.values()))

    df[IDS] = df[IDS].astype("int64")
    zahlen = df.columns.difference([*LABELS, *IDS])
    df[zahlen] = df[zahlen].astype("float32")
    return df.assign(year=np.int16(year))


def main(years: list[int]) -> None:
    INTERMEDIATE_DATA_DIR.mkdir(parents=True, exist_ok=True)
    for year in years:
        t0 = time.perf_counter()
        df = load_wave(year)
        out = lse_harmonised_file(year)
        df.to_parquet(out, index=False)
        zahlen = f"{len(df):>9,} Zeilen · {df['firma'].nunique():>6,} Firmen".replace(",", "'")
        print(f"{year}: {zahlen} · {df.shape[1]} Spalten → {out.name} "
              f"({out.stat().st_size / 1e6:.0f} MB, {time.perf_counter() - t0:.0f} s)")


if __name__ == "__main__":
    years = [int(a) for a in sys.argv[1:]] or list(LSE_YEARS)
    main(years)
