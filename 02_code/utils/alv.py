"""ALV-Solidaritätsprozent: Parameter je Erhebungsjahr und Belastung des Arbeitgebers.

Quelle: NOTES.md §2/§3. Massgebend ist der Jahreslohn w (≈ AHV-pflichtig).

AG-Belastung durch das Solidaritätsprozent in Anteilen des Jahreslohns:

    s(w) = τ/2 · (min(w, T_oben) − T)⁺ / w,   τ = 1 %

(für T_oben = ∞ ist das NOTES §3: s(w) = τ/2 · (1 − T/w) über der Schwelle).
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np

T_ALT, T_NEU, T_OBEN = 126_000, 148_200, 315_000  # Höchstbetrag bis 2015 / ab 2016, Obergrenze 2011–13
SOLI_SATZ = 0.01  # Solidaritätsprozent total (je die Hälfte AG und AN)

# Regel im Erhebungsjahr (Referenzmonat Oktober): (T, T_oben) oder None = kein Solidaritätsprozent
SOLI_REGEL: dict[int, tuple[float, float] | None] = {
    2008: None, 2010: None,                    # Einführung erst 2011
    2012: (T_ALT, T_OBEN),                     # 2011–2013: 126k–315k
    2014: (T_ALT, np.inf),                     # 2014–2015: deplafoniert über 126k
    2016: (T_NEU, np.inf), 2018: (T_NEU, np.inf), 2020: (T_NEU, np.inf), 2022: (T_NEU, np.inf),
    2024: None,                                # 2023 abgeschafft
}


def hoechstbetrag(jahr: int) -> int:
    """Höchstbetrag des versicherten Verdienstes (ALV) im Erhebungsjahr."""
    return T_ALT if jahr < 2016 else T_NEU


def soli_ag(w, T: float, T_oben: float = np.inf, satz: float = SOLI_SATZ) -> np.ndarray:
    """AG-Anteil des Solidaritätsprozents in Anteilen des Jahreslohns w."""
    w = np.asarray(w, dtype=float)
    return satz / 2 * np.clip(np.minimum(w, T_oben) - T, 0, None) / w


def soli_ag_jahr(w, jahr: int) -> np.ndarray:
    """s(w) nach der im Erhebungsjahr gültigen Regel."""
    regel = SOLI_REGEL[jahr]
    return np.zeros_like(np.asarray(w, dtype=float)) if regel is None else soli_ag(w, *regel)


def fake_reform(T: float, T_oben: float = np.inf) -> Callable[[np.ndarray], np.ndarray]:
    """Exposition Δs(w) einer erfundenen Einführung des Solidaritätsprozents ab Schwelle T."""
    return lambda w: soli_ag(w, T, T_oben)
