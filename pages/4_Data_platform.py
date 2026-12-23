import streamlit as st

from insights import charts
from insights.ui import setup, sources, table

setup("Data platform", "🗄️")
st.title("Data platform")
st.markdown(
    "The student success pipeline rebuilt on Snowflake, with governance in the warehouse. "
    "Each claim below comes from a check the platform runs against itself."
)

gov = table("platform_governance")
rec = table("platform_reconciliation")
load = table("platform_load")
score = table("platform_scoring")
auto = table("platform_automation")
cost = table("platform_cost_summary").set_index("measure")["value"]
steps = table("platform_cost_by_step")

passed = (gov["pass"].astype(str) == "True").sum()
m1, m2, m3, m4 = st.columns(4)
m1.metric("Rows loaded and checked", f"{int(load.rows_loaded.sum()):,}")
m2.metric("Governance checks", f"{passed} of {len(gov)} passed")
m3.metric("Cells reconciled with DuckDB", f"{int(rec.cells_compared.sum()):,}")
m4.metric("Cost of a full run", f"USD {float(cost['cost at USD 3.00 per credit']):.2f}")

st.subheader("Who can see what")
st.markdown("Each check runs with only one role active, so a user's other roles cannot leak "
            "access. Personal data is masked by tag, and support staff see only their "
            "assigned modules through a row access policy.")
st.dataframe(gov, hide_index=True, width="stretch")

st.subheader("Same answers on two engines")
st.markdown("The same SQL ran on Snowflake and on DuckDB, and every cell was compared.")
st.dataframe(rec[["table", "rows_snowflake", "rows_duckdb", "cells_compared",
                  "cells_different", "identical"]], hide_index=True, width="stretch")

c1, c2 = st.columns(2)
with c1:
    st.subheader("The model, scored in the warehouse")
    st.markdown("The fitted scikit-learn model was compiled to SQL and to a Python UDF. Both "
                "match scikit-learn to floating-point rounding.")
    st.dataframe(score, hide_index=True, width="stretch")
with c2:
    st.subheader("Incremental refresh")
    st.markdown("A stream and a task graph load new activity and rebuild the marts and "
                "scores. Holding back recent weeks and then running the tasks gives the same "
                "totals as the full load.")
    st.dataframe(auto, hide_index=True, width="stretch")

st.subheader("What it cost")
st.altair_chart(charts.cost_by_step(steps), width="stretch")
st.caption(f"{float(cost['warehouse credits, last 14 days']):.2f} credits in all on an "
           "X-Small warehouse, from the account's metering history. Credits by step are "
           "estimated from each step's share of execution time.")

sources(repos=("platform",))
