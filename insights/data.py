"""Read the data extracts. Pages wrap these in st.cache_data."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"


def read(name: str, data_dir: Path = DATA) -> pd.DataFrame:
    path = Path(data_dir) / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path.name} is missing. Run: python -m insights.refresh")
    return pd.read_csv(path)


@cache
def manifest(data_dir: Path = DATA) -> dict:
    return json.loads((Path(data_dir) / "manifest.json").read_text())


def metric(table: pd.DataFrame, statistic: str) -> pd.Series:
    """One row of a statistic, estimate, ci_low, ci_high table."""
    return table.set_index("statistic").loc[statistic]


def capacity_at(curve: pd.DataFrame, share: float) -> pd.Series:
    """Precision and recall at a contact capacity, interpolated between evaluated points."""
    c = curve.sort_values("capacity")
    if share <= c.capacity.min():
        return c.iloc[0]
    if share >= c.capacity.max():
        return c.iloc[-1]
    out = {"capacity": share}
    for col in c.columns.drop("capacity"):
        out[col] = float(pd.Series(c[col].values, index=c.capacity.values)
                         .reindex(sorted(set(c.capacity) | {share})).interpolate("index")[share])
    return pd.Series(out)
