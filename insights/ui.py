"""Small helpers shared by the pages."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from . import data
from .labels import REPO_URL, SOURCES


@st.cache_data
def table(name: str) -> pd.DataFrame:
    return data.read(name)


def setup(title: str, icon: str = "📊"):
    st.set_page_config(page_title=f"{title} | University insights", page_icon=icon, layout="wide")


def sources(*keys: str, repos: tuple[str, ...] = ()):
    """Data sources and code links, at the foot of a page."""
    st.divider()
    lines = [f"- {SOURCES[k]}" for k in keys]
    if repos:
        lines.append("- Analysis code: " + ", ".join(
            f"[{REPO_URL[r].rsplit('/', 1)[-1]}]({REPO_URL[r]})" for r in repos))
    refreshed = data.manifest().get("refreshed", "unknown")
    lines.append(f"- Results copied from the source repositories on {refreshed}; "
                 "see *About the data*.")
    st.caption("**Sources**\n\n" + "\n".join(lines))


def pct(x: float, digits: int = 1) -> str:
    return f"{100 * x:.{digits}f}%"
