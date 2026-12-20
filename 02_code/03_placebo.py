"""03 – Placebo-Check für den Go/No-Go-Entscheid (NOTES §8).

Idee: Den Schätzer auf Wellenpaare ohne Reform anwenden, mit erfundenen Schwellen.
Die richtige Antwort ist überall θ = 0; die Streuung der Placebo-θ zeigt, wie stark die
«leere Waage» ausschlägt. Schätzer und Stichprobe: utils/schaetzer.py.

Modi
  synthetisch  Selbsttest ohne LSE-Daten:
               (a) Exaktheit: dieselben Personen, bekannte Überwälzung θ → θ̂ muss ≈ θ sein
               (b) Kalibrierung: unabhängige Stichproben mit θ = 0 → passt die Bootstrap-SE
                   zur tatsächlichen Streuung, hält das 95%-KI?
  split        Mechaniktest auf echten Daten, der das Placebo-Resultat noch nicht zeigt:
               Eine Welle wird wiederholt zufällig halbiert, nach Firmen bzw. nach Personen
               (wahres θ = 0, kein Trend). Klammert das reine Stichprobenrauschen ein und
               macht den Einbautest (θ = 1 simuliert). Untergrenze für die Placebo-Streuung.
  scharf       Der eigentliche Placebo-Check: Wellenpaare ohne Reform × Fake-Schwellen,
               plus Entscheidungsregel. Erst laufen lassen, wenn Spezifikation und Regel
               mit Prof. Scheuer vereinbart sind (NOTES §9: «bevor das Resultat bekannt ist»).

Output: 04_output/tables/placebo_{modus}.csv und placebo_{modus}_spez.json (Spezifikation + Git-Stand)

Aufruf (aus dem Repo-Root):
    python 02_code/03_placebo.py                    # synthetisch + split
    python 02_code/03_placebo.py --modus synthetisch
    python 02_code/03_placebo.py --modus scharf
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime

import numpy as np
import pandas as pd

from utils.alv import SOLI_REGEL, T_NEU, fake_reform
from utils.lse import read_waves
from utils.paths import ROOT_DIR, TABLES_DIR
from utils.schaetzer import (ALTER_MAX, ALTER_MIN, Q_GRID, SPALTEN, Welle, analyse_stichprobe,
                             schaetze, theta_hat)

# --- Spezifikation: vor dem scharfen Lauf fixieren und committen -------------------------
SPEZ = {
    "paare": [(2016, 2018), (2018, 2020)],          # ohne Reform (NOTES §8, Schritt 1)
    "schwellen": [120_000, T_NEU, 180_000, 220_000],  # echte + Fake-Schwellen (Schritt 2)
    "split_wellen": [2016, 2018, 2020],
    "split_R": 20,                                   # Zufallshalbierungen je Welle und Variante
    "lohn": "jahreslohn", "gewicht": "gewicht", "cluster": "firma",
    "stichprobe": f"plausibel & {ALTER_MIN} <= alter <= {ALTER_MAX} & jahreslohn > 0",
    "q_raster": [float(Q_GRID[0]), float(Q_GRID[-1]), len(Q_GRID)],
    "trend_grad": 1,
    "B": 500,
    "seed": 20261220,
    "theta_inj": 1.0,
}
# Entscheidungsregel NOTES §8: Streuung der Placebo-θ um 0 (RMS) -> Entscheid
ENTSCHEID = [(0.25, "Go"), (0.5, "mit Scheuer besprechen"), (np.inf, "Wechsel zum Alternativthema")]


def expositionen() -> dict:
    return {f"{T / 1000:g}k": fake_reform(T) for T in SPEZ["schwellen"]}


def welle(year: int) -> Welle:
    df = analyse_stichprobe(read_waves([year], stage="plausi", columns=SPALTEN))
    return Welle.aus_df(df, lohn=SPEZ["lohn"], gewicht=SPEZ["gewicht"], firma=SPEZ["cluster"])


def rms(x) -> float:
    return float(np.sqrt(np.mean(np.square(x))))


def speichern(tab: pd.DataFrame, modus: str, extra: dict | None = None) -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    out = TABLES_DIR / f"placebo_{modus}.csv"
    tab.to_csv(out, index=False, float_format="%.6g")

    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT_DIR, capture_output=True, text=True).stdout.strip()

    meta = {"modus": modus, "zeit": datetime.now().isoformat(timespec="seconds"),
            "git_commit": git("rev-parse", "--short", "HEAD"),
            "code_uncommitted": bool(git("status", "--porcelain", "02_code")),
            "spez": SPEZ, **(extra or {})}
    out.with_name(f"placebo_{modus}_spez.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False, default=str))
    print(f"→ {out.relative_to(ROOT_DIR)}")


# --- Modus synthetisch ---------------------------------------------------------------------
def synthetische_welle(rng: np.random.Generator, n_firmen: int = 3_000, pro_firma: int = 150) -> Welle:
    """Lognormale Löhne mit Firmeneffekten; P90 ≈ 160k wie in der LSE."""
    groesse = 1 + rng.poisson(pro_firma - 1, n_firmen)
    firma = np.repeat(np.arange(n_firmen), groesse)
    lnw = np.log(80_000) + rng.normal(0, 0.3, n_firmen)[firma] + rng.normal(0, 0.45, firma.size)
    df = pd.DataFrame({"firma": firma, "gewicht": rng.uniform(0.5, 3.0, firma.size),
                       "jahreslohn": np.exp(lnw)})
    return Welle.aus_df(df)


def modus_synthetisch() -> pd.DataFrame:
    rng = np.random.default_rng(SPEZ["seed"])
    s = fake_reform(T_NEU)
    qa = np.r_[0.5, Q_GRID]
    zeilen = []

    # (a) Exaktheit: Post = dieselben Personen mit Lohnwachstum und Überwälzung θ
    pre = synthetische_welle(rng)
    trends = {"uniform +3 %": lambda lnw: 0.03 + 0 * lnw,
              "linear im Log-Lohn": lambda lnw: 0.03 + 0.02 * (lnw - np.log(80_000))}
    for trend_name, g in trends.items():
        gewachsen = Welle(pre.lnw + g(pre.lnw), pre.gew, pre.firma, pre.n_firmen)
        for theta in (0.0, 0.5, 1.0, 2.0):
            post = gewachsen.injiziert(theta, s)
            est = theta_hat(pre.lnq(qa), post.lnq(qa), s, SPEZ["trend_grad"])
            zeilen.append({"test": "a_exakt", "trend": trend_name, "theta_wahr": theta, "theta": est})

    # (b) Kalibrierung: unabhängige Stichproben, θ = 0
    R, B = 40, 200
    for r in range(R):
        res = schaetze(synthetische_welle(rng), synthetische_welle(rng), {"148.2k": s},
                       B=B, seed=SPEZ["seed"] + r, trend_grad=SPEZ["trend_grad"])
        zeilen.append({"test": "b_kalibrierung", "trend": "keiner", "theta_wahr": 0.0,
                       **res.iloc[0].drop("exposition").to_dict()})
    tab = pd.DataFrame(zeilen)

    a = tab[tab["test"] == "a_exakt"]
    print("(a) Exaktheit – θ̂ bei bekannter Überwälzung (gleiche Personen):")
    print(a.pivot(index="theta_wahr", columns="trend", values="theta").round(3).to_string())
    b = tab[tab["test"] == "b_kalibrierung"]
    deckung = ((b["ci_lo"] <= 0) & (b["ci_hi"] >= 0)).mean()
    print(f"\n(b) Kalibrierung über {R} unabhängige Stichprobenpaare (θ = 0, je ~{b['n_pre'].mean():,.0f} Beob.):")
    print(f"    Mittel θ̂ = {b['theta'].mean():+.3f} (SE des Mittels {b['theta'].std() / np.sqrt(R):.3f})")
    print(f"    SD θ̂ = {b['theta'].std():.3f}  vs. mittlere Bootstrap-SE = {b['se_boot'].mean():.3f}")
    print(f"    Deckung 95%-KI = {deckung:.0%}  ·  Einbautest: Mittel (θ̂_inj − θ̂) = "
          f"{(b['theta_inj'] - b['theta']).mean():.3f}")
    speichern(tab, "synthetisch")
    return tab


# --- Modus split -----------------------------------------------------------------------------
def modus_split() -> pd.DataFrame:
    """Reines Stichprobenrauschen eines Wellenpaars, eingeklammert durch zwei Split-Varianten.

    Jede Welle wird split_R-mal zufällig halbiert (wahres θ = 0, kein Trend):
      nach Firmen  → pessimistisch (grosse Firmen landen nur in einer Hälfte)
      nach Personen → optimistisch (gleiche Firmen in beiden Hälften)
    Die SD der θ̂ über die Splits gilt für halbe Wellen; für ein Paar voller Wellen ≈ ÷ √2.
    Pro Split läuft zusätzlich der Einbautest (θ = theta_inj simuliert).
    Keine Bootstrap-SE: Sie behandelt die Hälften als unabhängig und ist hier falsch kalibriert.
    """
    rng = np.random.default_rng(SPEZ["seed"])
    qa = np.r_[0.5, Q_GRID]
    zeilen = []
    for year in SPEZ["split_wellen"]:
        ganz = welle(year)
        for nach in ("firma", "person"):
            for r in range(SPEZ["split_R"]):
                a, b = ganz.halbieren(rng, nach=nach)
                la, lb = a.lnq(qa), b.lnq(qa)
                for name, s in expositionen().items():
                    th = theta_hat(la, lb, s, SPEZ["trend_grad"])
                    th_inj = theta_hat(la, b.injiziert(SPEZ["theta_inj"], s).lnq(qa), s,
                                       SPEZ["trend_grad"])
                    zeilen.append({"split": nach, "welle": year, "r": r, "exposition": name,
                                   "theta": th, "inj_minus_theta": th_inj - th})
    tab = pd.DataFrame(zeilen)

    zus = tab.groupby(["split", "exposition"], sort=False)["theta"].agg(["mean", "std"])
    zus["sd_volle_wellen"] = zus["std"] / np.sqrt(2)
    print(f"Split-Test: {SPEZ['split_R']} Zufallshalbierungen je Welle {SPEZ['split_wellen']}, wahres θ = 0")
    print("\nReine Stichproben-SE von θ̂ für ein Paar voller Wellen (SD über Splits ÷ √2):")
    print(zus["sd_volle_wellen"].unstack().round(2).to_string())
    print("\nMittel θ̂ (Soll ≈ 0):")
    print(zus["mean"].unstack().round(2).to_string())
    print(f"\nEinbautest: θ̂_inj − θ̂ zwischen {tab['inj_minus_theta'].min():.3f} und "
          f"{tab['inj_minus_theta'].max():.3f} (Soll ≈ {SPEZ['theta_inj']})")
    speichern(tab, "split", {"sd_volle_wellen": zus["sd_volle_wellen"].unstack().round(4).to_dict()})
    return tab


# --- Modus scharf ----------------------------------------------------------------------------
def modus_scharf() -> pd.DataFrame:
    teile = []
    for vor, nach in SPEZ["paare"]:
        assert SOLI_REGEL[vor] == SOLI_REGEL[nach], f"{vor}→{nach} enthält eine echte Reform"
        res = schaetze(welle(vor), welle(nach), expositionen(), B=SPEZ["B"],
                       seed=SPEZ["seed"] + vor, trend_grad=SPEZ["trend_grad"],
                       theta_inj=SPEZ["theta_inj"])
        teile.append(res.assign(paar=f"{vor}→{nach}"))
    tab = pd.concat(teile, ignore_index=True)
    tab["inj_minus_theta"] = tab["theta_inj"] - tab["theta"]

    streuung = rms(tab["theta"])
    entscheid = next(e for grenze, e in ENTSCHEID if streuung <= grenze)
    zusammenfassung = {
        "streuung_rms": streuung, "sd": float(tab["theta"].std()), "mittel": float(tab["theta"].mean()),
        "max_abs": float(tab["theta"].abs().max()), "median_se_boot": float(tab["se_boot"].median()),
        "einbautest_min": float(tab["inj_minus_theta"].min()),
        "einbautest_max": float(tab["inj_minus_theta"].max()), "entscheid": entscheid,
    }
    print("Placebo-Check: Wellenpaare ohne Reform × Fake-Schwellen (wahres θ = 0)")
    print(tab[["paar", "exposition", "theta", "se_boot", "ci_lo", "ci_hi", "inj_minus_theta",
               "q_ueber_schwelle"]].round(3).to_string(index=False))
    print(f"\nStreuung um 0 (RMS) = {streuung:.3f} · SD = {zusammenfassung['sd']:.3f} · "
          f"Mittel = {zusammenfassung['mittel']:+.3f} · Median Bootstrap-SE = "
          f"{zusammenfassung['median_se_boot']:.3f}")
    print("Hinweis: Die Schwellen innerhalb eines Paars nutzen dieselben Daten → stark korreliert.")
    print(f"Entscheidungsregel NOTES §8 → {entscheid}")
    speichern(tab, "scharf", {"zusammenfassung": zusammenfassung})
    return tab


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--modus", choices=["synthetisch", "split", "scharf"], action="append",
                        help="Standard: synthetisch und split. «scharf» nur ausdrücklich.")
    modi = parser.parse_args().modus or ["synthetisch", "split"]
    for modus in modi:
        print(f"\n=== Modus {modus} " + "=" * 60)
        {"synthetisch": modus_synthetisch, "split": modus_split, "scharf": modus_scharf}[modus]()
