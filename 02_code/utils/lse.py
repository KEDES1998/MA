"""Gemeinsame Helfer für die LSE-Daten: Parquet-Wellen lesen, gewichtete Quantile.

Usage:
    from utils.lse import read_waves, wquantile
    lse = read_waves([2016, 2018], stage="plausi", columns=["firma", "gewicht", "jahreslohn"])
"""
from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd

from utils.paths import LSE_YEARS, lse_harmonised_file, lse_plausi_file

_STAGES = {"harmonisiert": lse_harmonised_file, "plausi": lse_plausi_file}


def read_waves(years: Iterable[int] = LSE_YEARS, stage: str = "plausi",
               columns: list[str] | None = None) -> pd.DataFrame:
    """Liest eine oder mehrere Wellen aus intermediateData/ und hängt sie untereinander.

    stage: "harmonisiert" (Output 01_load_lse.py) oder "plausi" (Output 02_plausi.py).
    Kategorien (Labels) bleiben über die Wellen hinweg kategorisch, weil 01 pro Variable
    immer dieselbe Kategorienliste schreibt.
    """
    if stage not in _STAGES:
        raise ValueError(f"stage muss einer von {list(_STAGES)} sein, nicht {stage!r}")
    cols = None if columns is None else list(dict.fromkeys([*columns, "year"]))
    teile = []
    for y in years:
        path = _STAGES[stage](y)
        if not path.exists():
            skript = "01_load_lse.py" if stage == "harmonisiert" else "02_plausi.py"
            raise FileNotFoundError(f"{path.name} fehlt – zuerst 02_code/{skript} laufen lassen")
        teile.append(pd.read_parquet(path, columns=cols))
    return pd.concat(teile, ignore_index=True)


def wquantile(x, w, q):
    """Gewichtetes Quantil (wie im EDA-Notebook); q als Zahl oder Liste."""
    x, w = np.asarray(x, float), np.asarray(w, float)
    ok = np.isfinite(x) & np.isfinite(w)
    x, w = x[ok], w[ok]
    order = np.argsort(x)
    cum = np.cumsum(w[order]) / w.sum()
    return x[order][np.minimum(np.searchsorted(cum, q), len(x) - 1)]
