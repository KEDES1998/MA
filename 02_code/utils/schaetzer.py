"""Analyse-Stichprobe und Schätzer für die Überwälzung θ des Solidaritätsprozents.

Wird vom Placebo-Check (03_placebo.py) und später von den echten Reformen benutzt:
gleiche Stichprobe, gleiche Gewichte, gleiche Inferenz (NOTES §8, Punkt 3).

Design: Quantil-Knick zwischen zwei Querschnitten (kein Panel, NOTES §5)
-----------------------------------------------------------------------
Der Solidaritätsbeitrag ist an der Schwelle stetig (s(T) = 0). Eine Überwälzung
w → w · (1 − θ s(w)) erhält deshalb die Rangfolge, und für jedes Quantil q gilt

    Δ ln w(q) = Trend(q) − θ · Δs(w_q)

Geschätzt wird per OLS über ein Quantilraster q ∈ [P50, P99.5] (Schritt 0.25 Pp.):

    y_q = a + b · z_q (+ c · z_q²) + β · x_q,     θ̂ = −β̂

    y_q  = ln Q_post(q) − ln Q_pre(q)                         Lohnwachstum im Quantil q
    z_q  = Log-Lohn im Quantil (zentriert)                    glatter Trend entlang der Verteilung
    x_q  = Δs(w̃_q), Exposition (AG-Belastung in Anteilen des Lohns)

w̃_q ist der Mittelwert beider Wellen, um das halbe Medianwachstum auf Post-Niveau
hochgerechnet. So korreliert Stichprobenrauschen in Q_pre oder Q_post nicht mechanisch
mit dem Outcome y_q, und die Schwelle wirkt ungefähr auf dem nominalen Post-Niveau.
Identifiziert wird θ über den Knick der Exposition an der Schwelle relativ zum glatten Trend.

Inferenz: Firmen-Cluster-Bootstrap, Firmen werden pro Welle mit Zurücklegen gezogen.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

# --- Analyse-Stichprobe ---------------------------------------------------------------
ALTER_MIN, ALTER_MAX = 18, 63  # sicher ALV-beitragspflichtig (ab 1.1. nach dem 17. Geburtstag
                               # bis zum Referenzalter 64 F / 65 M); alter = Erhebungsjahr − Geburtsjahr
SPALTEN = ["firma", "gewicht", "jahreslohn", "alter", "plausibel"]


def analyse_stichprobe(df: pd.DataFrame) -> pd.DataFrame:
    """Plausible, ALV-beitragspflichtige Beobachtungen mit positivem Jahreslohn."""
    ok = df["plausibel"] & df["alter"].between(ALTER_MIN, ALTER_MAX) & (df["jahreslohn"] > 0)
    return df.loc[ok]


# --- Schätzer -------------------------------------------------------------------------
Q_GRID = np.round(np.arange(0.50, 0.995 + 1e-9, 0.0025), 4)  # P50 … P99.5, 199 Punkte
Exposition = Callable[[np.ndarray], np.ndarray]  # Jahreslohn -> Δs(w)


@dataclass
class Welle:
    """Eine Welle, nach Lohn sortiert: alles, was der Schätzer braucht."""
    lnw: np.ndarray    # log Jahreslohn, aufsteigend
    gew: np.ndarray    # Gewichte (gewicht), gleiche Reihenfolge
    firma: np.ndarray  # Firmencode 0..F−1, gleiche Reihenfolge
    n_firmen: int

    @classmethod
    def aus_df(cls, df: pd.DataFrame, lohn: str = "jahreslohn", gewicht: str = "gewicht",
               firma: str = "firma") -> Welle:
        w = df[lohn].to_numpy(float)
        order = np.argsort(w, kind="stable")
        codes, uniq = pd.factorize(df[firma].to_numpy()[order])
        return cls(np.log(w[order]), df[gewicht].to_numpy(float)[order],
                   codes.astype(np.int32), len(uniq))

    @property
    def n(self) -> int:
        return len(self.lnw)

    def lnq(self, q, gew: np.ndarray | None = None) -> np.ndarray:
        """Gewichtete Log-Quantile (gleiche Definition wie utils.lse.wquantile)."""
        cum = np.cumsum(self.gew if gew is None else gew)
        idx = np.searchsorted(cum / cum[-1], q)
        return self.lnw[np.minimum(idx, self.n - 1)]

    def bootstrap_lnq(self, q, B: int, rng: np.random.Generator) -> np.ndarray:
        """(B, len(q)) Log-Quantile aus Firmen-Cluster-Bootstrap-Stichproben."""
        p = np.full(self.n_firmen, 1 / self.n_firmen)
        out = np.empty((B, len(q)))
        for b in range(B):
            k = rng.multinomial(self.n_firmen, p)  # wie oft jede Firma gezogen wird
            out[b] = self.lnq(q, self.gew * k[self.firma])
        return out

    def injiziert(self, theta: float, s: Exposition) -> Welle:
        """Einbautest: Löhne um θ · s(w) senken (simulierte Überwälzung)."""
        w = np.exp(self.lnw)
        lnw = np.log(w * (1 - theta * s(w)))
        assert np.all(np.diff(lnw) >= 0), "Injektion zerstört die Rangfolge"
        return Welle(lnw, self.gew, self.firma, self.n_firmen)

    def halbieren(self, rng: np.random.Generator, nach: str = "firma") -> tuple[Welle, Welle]:
        """Teilt die Welle zufällig in zwei Hälften (für den Split-Test).

        nach="firma":  ganze Firmen → Hälften unterscheiden sich in der Firmenzusammensetzung
                       (eher zu pessimistisch: grosse Firmen sind in jeder Welle dabei)
        nach="person": Personen innerhalb jeder Firma → gleiche Firmen in beiden Hälften
                       (eher zu optimistisch: ignoriert, dass kleine Firmen neu gezogen werden)
        """
        if nach == "firma":
            in_a = (rng.random(self.n_firmen) < 0.5)[self.firma]
        elif nach == "person":
            in_a = rng.random(self.n) < 0.5
        else:
            raise ValueError(f"nach muss 'firma' oder 'person' sein, nicht {nach!r}")
        teile = []
        for m in (in_a, ~in_a):
            codes, uniq = pd.factorize(self.firma[m])
            teile.append(Welle(self.lnw[m], self.gew[m], codes.astype(np.int32), len(uniq)))
        return teile[0], teile[1]


def theta_hat(lnq_pre: np.ndarray, lnq_post: np.ndarray, s: Exposition,
              trend_grad: int = 1) -> np.ndarray:
    """θ̂ aus Log-Quantilen. Spalte 0 = Median, Spalten 1: = Quantilraster.

    Akzeptiert (G+1,) oder (B, G+1) und gibt dann einen Skalar bzw. (B,) zurück.
    """
    pre, post = np.atleast_2d(lnq_pre), np.atleast_2d(lnq_post)
    y = post[:, 1:] - pre[:, 1:]
    mitte = (pre[:, 1:] + post[:, 1:]) / 2 + (post[:, :1] - pre[:, :1]) / 2
    x = s(np.exp(mitte))
    if (x > 0).sum(axis=1).min() < 3:
        raise ValueError("Schwelle liegt (fast) über dem Quantilraster – θ nicht identifiziert")
    z = mitte - mitte.mean(axis=1, keepdims=True)
    X = np.stack([np.ones_like(z), *(z**k for k in range(1, trend_grad + 1)), x], axis=-1)
    XtX = np.einsum("bgk,bgl->bkl", X, X)
    Xty = np.einsum("bgk,bg->bk", X, y)[..., None]  # NumPy ≥ 2: b als Stapel von Spaltenvektoren
    coef = np.linalg.solve(XtX, Xty)[..., 0]
    theta = -coef[:, -1]
    return theta[0] if np.ndim(lnq_pre) == 1 else theta


def schaetze(pre: Welle, post: Welle, expositionen: dict[str, Exposition], *,
             q: np.ndarray = Q_GRID, B: int = 500, seed: int = 0, trend_grad: int = 1,
             theta_inj: float = 1.0) -> pd.DataFrame:
    """θ̂ mit Bootstrap-SE für jede Exposition, plus Einbautest (θ = theta_inj simuliert).

    Die Bootstrap-Ziehungen werden für alle Expositionen gemeinsam verwendet.
    """
    rng = np.random.default_rng(seed)
    qa = np.r_[0.5, q]
    p0, p1 = pre.lnq(qa), post.lnq(qa)
    b0, b1 = pre.bootstrap_lnq(qa, B, rng), post.bootstrap_lnq(qa, B, rng)
    zeilen = []
    for name, s in expositionen.items():
        th_b = theta_hat(b0, b1, s, trend_grad)
        zeilen.append({
            "exposition": name,
            "theta": theta_hat(p0, p1, s, trend_grad),
            "se_boot": th_b.std(ddof=1),
            "ci_lo": np.quantile(th_b, 0.025), "ci_hi": np.quantile(th_b, 0.975),
            "theta_inj": theta_hat(p0, post.injiziert(theta_inj, s).lnq(qa), s, trend_grad),
            "q_ueber_schwelle": int((s(np.exp(p1[1:])) > 0).sum()),
            "n_pre": pre.n, "n_post": post.n, "firmen_pre": pre.n_firmen, "firmen_post": post.n_firmen,
        })
    return pd.DataFrame(zeilen)
