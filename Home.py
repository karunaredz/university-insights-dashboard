"""University insights: one place for the results of five data science projects."""

import streamlit as st

from insights import data
from insights.labels import REPO_URL
from insights.ui import pct, setup, sources, table

setup("Home", "🎓")

st.title("University insights")
st.markdown(
    "Five projects on the questions a university planning office asks: who is falling "
    "behind and why, which students to contact early, how many students to plan for, what "
    "students say about their experience, and whether the data platform behind it all can "
    "be trusted. Each card links to the full analysis, with its code, tests and methods."
)

rates = table("equity_rates_imd").set_index("imd_band")
tm = table("retention_test_metrics")
cap = data.capacity_at(table("retention_capacity_curve"), 0.20)
fc = table("enrolment_forecasts")
tot = fc[(fc.measure == "headcount") & (fc.series == "total")].sort_values("year").iloc[-1]
mc = table("survey_montecarlo")
mar = mc[(mc.scenario == "MAR") & (mc.estimator == "raked")]
mnar = mc[(mc.scenario == "MNAR") & (mc.estimator == "raked") & (mc.outcome == "belonging")].iloc[0]
gov = table("platform_governance")
rec = table("platform_reconciliation")
cost = table("platform_cost_summary").set_index("measure")["value"]

c1, c2, c3 = st.columns(3)
with c1:
    with st.container(border=True):
        st.subheader("Who falls behind")
        gap = rates.loc["0-10%", "rate"] - rates.loc["90-100%", "rate"]
        st.metric("Gap in not passing, most vs least deprived areas", f"{100 * gap:.1f} points")
        st.caption(
            f"{pct(rates.loc['0-10%', 'rate'])} of students from the most deprived areas did "
            f"not pass, against {pct(rates.loc['90-100%', 'rate'])} from the least deprived. "
            "Open University data, 32,593 registrations."
        )
        st.page_link("pages/2_Student_success.py", label="Student success", icon="➡️")
with c2:
    with st.container(border=True):
        st.subheader("Whom to contact early")
        auc = data.metric(tm, "auc")
        st.metric("Early-warning model, AUC four weeks in",
                  f"{auc.estimate:.3f}", help=f"95% CI {auc.ci_low:.3f} to {auc.ci_high:.3f}")
        st.caption(
            f"In the test presentation, the 20% of students with the highest risk "
            f"included {pct(cap.recall, 0)} of all who went on not to pass, and "
            f"{pct(cap.precision, 0)} of those flagged did not pass."
        )
        st.page_link("pages/2_Student_success.py", label="Student success", icon="➡️")
with c3:
    with st.container(border=True):
        st.subheader("How many to plan for")
        st.metric(f"NZ tertiary students in {int(tot.year)}, median forecast",
                  f"{tot.point:,.0f}")
        st.caption(
            f"80% interval {tot.lo80:,.0f} to {tot.hi80:,.0f}. No model beat 'next year "
            "equals this year' in 17 years of backtests, so the range is the message."
        )
        st.page_link("pages/1_Enrolment_forecasts.py", label="Enrolment forecasts", icon="➡️")

c4, c5, c6 = st.columns(3)
with c4:
    with st.container(border=True):
        st.subheader("What students say")
        st.metric("95% interval coverage after weighting",
                  f"{pct(mar.coverage.min(), 0)} to {pct(mar.coverage.max(), 0)}")
        st.caption(
            "When response depends only on recorded characteristics, the weights remove the "
            f"bias. When it also depends on belonging, coverage falls to "
            f"{pct(mnar.coverage, 0)}: weighting cannot fix what the frame does not see. "
            "Simulated survey with known truth."
        )
        st.page_link("pages/3_Student_survey.py", label="Student survey", icon="➡️")
with c5:
    with st.container(border=True):
        st.subheader("Can the platform be trusted")
        passed = (gov["pass"].astype(str) == "True").sum()
        st.metric("Governance checks passed", f"{passed} of {len(gov)}")
        st.caption(
            f"Snowflake and DuckDB agree on all {int(rec.cells_compared.sum()):,} cells "
            f"across {len(rec)} tables. A full run cost about "
            f"USD {float(cost['cost at USD 3.00 per credit']):.2f}."
        )
        st.page_link("pages/4_Data_platform.py", label="Data platform", icon="➡️")
with c6:
    with st.container(border=True):
        st.subheader("How it was built")
        st.markdown(
            "Every number here is copied from a result table in its source repository, with "
            "the file's hash and the repository's commit recorded. Nothing is recomputed in "
            "the app."
        )
        st.page_link("pages/5_About_the_data.py", label="About the data", icon="➡️")

st.markdown("#### The projects")
st.markdown(
    f"- [learning-analytics-pipeline]({REPO_URL['pipeline']}): data engineering, quality "
    "rules and the equity analysis\n"
    f"- [student-retention-model]({REPO_URL['retention']}): the early-warning model, "
    "calibration and fairness\n"
    f"- [snowflake-analytics-platform]({REPO_URL['platform']}): governance, in-warehouse "
    "scoring and reconciliation\n"
    f"- [enrolment-forecasting]({REPO_URL['forecasting']}): backtested, coherent forecasts\n"
    f"- [student-experience-survey]({REPO_URL['survey']}): weighting, measurement and "
    "comments, tested against known truth"
)

sources("oulad", "moe", "survey")
