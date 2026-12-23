import pandas as pd
import streamlit as st

from insights import data
from insights.labels import REPO_URL, SOURCES
from insights.ui import setup

setup("About the data", "🔎")
st.title("About the data")

st.markdown(
    "This dashboard recomputes nothing. A refresh script copies small result tables from "
    "the five source repositories into this one, and records where each came from. To "
    "check any number, find its table below, open the source repository at the recorded "
    "commit, and rerun that analysis."
)

m = data.manifest()
st.markdown(f"**Last refreshed:** {m.get('refreshed', 'unknown')}")

repos = pd.DataFrame(
    [{"repository": r, "commit": info.get("commit") or "not recorded",
      "link": REPO_URL.get(k)} for r, info in m["repositories"].items()
     for k in REPO_URL if REPO_URL[k].endswith(r)]
)
st.dataframe(repos, hide_index=True, width="stretch",
             column_config={"link": st.column_config.LinkColumn("link")})

files = pd.DataFrame(
    [{"table": f, "repository": v["repository"], "source": ", ".join(v["sources"]),
      "sha256": ", ".join(s[:12] for s in v["sha256"]), "rows": v["rows"]}
     for f, v in m["files"].items()]
)
st.dataframe(files, hide_index=True, width="stretch")

st.subheader("Sources and licences")
st.markdown(
    f"- **Student success:** {SOURCES['oulad']}\n"
    f"- **Enrolment:** {SOURCES['moe']}\n"
    f"- **Survey:** {SOURCES['survey']} The data-generating model is documented in the "
    f"[survey repository]({REPO_URL['survey']}/blob/main/docs/simulation.md)."
)
st.caption("The code is MIT licensed. The derived tables keep their source licences, and "
           "this dashboard implies no endorsement by the data providers.")
