import streamlit as st

from insights import charts, data
from insights.ui import pct, setup, sources, table

setup("Student success", "🧭")
st.title("Student success")
st.markdown(
    "Open University Learning Analytics data: 32,593 course registrations across seven "
    "modules and four presentations. Two questions: who falls behind, and can we tell early "
    "enough to help?"
)

tab1, tab2 = st.tabs(["Who falls behind", "Early-warning model"])

with tab1:
    rates = table("equity_rates_imd")
    r = rates.set_index("imd_band")
    gap = r.loc["0-10%", "rate"] - r.loc["90-100%", "rate"]
    early = table("equity_early_engagement").set_index("population")
    m1, m2, m3 = st.columns(3)
    m1.metric("Most deprived areas, did not pass", pct(r.loc["0-10%", "rate"]))
    m2.metric("Least deprived areas, did not pass", pct(r.loc["90-100%", "rate"]))
    m3.metric("Gap", f"{100 * gap:.1f} points")
    st.altair_chart(charts.imd_rates(rates), width="stretch")
    st.caption("Share of registrations that ended in failure or withdrawal, by the "
               "deprivation of the student's home area (0-10% is the most deprived tenth), "
               "with 95% Wilson intervals. The trend across bands is far beyond chance "
               "(Cochran-Armitage test).")

    st.subheader("Does the gap survive adjustment?")
    st.altair_chart(charts.adjusted_gaps(table("equity_adjusted")), width="stretch")
    st.caption(
        "Average marginal effects from logistic regressions with student-clustered standard "
        "errors. Most of the gap remains after allowing for course, gender and age, and much "
        "of it remains after prior education and study load too. These are associations, not "
        "causes: Model 2 adjusts for variables that may lie on the path from deprivation to "
        "outcome."
    )

    st.subheader("Early inactivity")
    st.markdown(
        f"Students with no online activity in the first four weeks withdrew far more often: "
        f"{pct(early.loc['All registrations', 'inactive_withdrew'])} against "
        f"{pct(early.loc['All registrations', 'active_withdrew'])}. But much of that is "
        "students who had already left. Among those **still enrolled at day 28**, the "
        f"difference is {early.loc['Still enrolled at day 28', 'difference_pp']:.1f} points "
        f"(95% CI {early.loc['Still enrolled at day 28', 'diff_ci_low']:.1f} to "
        f"{early.loc['Still enrolled at day 28', 'diff_ci_high']:.1f}). Real, but far smaller "
        "than the raw figure suggests."
    )

with tab2:
    tm = table("retention_test_metrics")
    auc, pr, brier = (data.metric(tm, s) for s in ("auc", "pr_auc", "brier"))
    m1, m2, m3 = st.columns(3)
    m1.metric("AUC", f"{auc.estimate:.3f}", help=f"95% CI {auc.ci_low:.3f} to {auc.ci_high:.3f}")
    m2.metric("PR AUC", f"{pr.estimate:.3f}", help=f"95% CI {pr.ci_low:.3f} to {pr.ci_high:.3f}")
    m3.metric("Brier score", f"{brier.estimate:.3f}",
              help=f"95% CI {brier.ci_low:.3f} to {brier.ci_high:.3f}")
    st.caption("Logistic regression on features from the first four weeks, evaluated on the "
               "latest presentation, which the model never saw during training.")

    st.subheader("How many students can advisers contact?")
    curve = table("retention_capacity_curve")
    share = st.slider("Share of students contacted", float(curve.capacity.min()),
                      float(curve.capacity.max()), 0.20, 0.05, format="%.2f")
    at = data.capacity_at(curve, share)
    c1, c2 = st.columns(2)
    c1.metric("Of those contacted, share who did not pass", pct(at.precision, 0),
              help=f"95% CI {pct(at.precision_low, 0)} to {pct(at.precision_high, 0)}")
    c2.metric("Of all who did not pass, share contacted", pct(at.recall, 0),
              help=f"95% CI {pct(at.recall_low, 0)} to {pct(at.recall_high, 0)}")
    st.altair_chart(charts.capacity(curve, share), width="stretch")
    st.caption("Results on the test presentation; values between the evaluated points are "
               "interpolated. The trade-off is the decision: contacting more students reaches "
               "more of those who need help, but a larger share of those contacted would have "
               "passed without it.")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Are the risks honest?")
        st.altair_chart(charts.calibration(table("retention_calibration_bins")),
                        width="stretch")
        cal = table("retention_calibration_test").iloc[0]
        st.caption(
            f"Calibration slope {cal.slope:.2f} on the test presentation: predicted risks are "
            "too spread out. The source repository traces this to a change in how one module "
            "weighted its coursework, so scores should be used to rank students, not read as "
            "exact probabilities."
        )
    with c2:
        st.subheader("Is it fair?")
        fi = table("retention_fairness_intervals")
        rate = st.selectbox("Rate", ["recall", "precision", "false_pos_rate", "flag_rate"],
                            format_func=lambda r: r.replace("_", " "))
        st.altair_chart(charts.fairness(fi, rate), width="stretch")
        st.caption("Differences from the reference group with bootstrap 95% intervals. Orange "
                   "intervals exclude zero. Women are flagged at a similar rate to men, but a "
                   "smaller share of flagged women go on to fail, so the model is less precise "
                   "for them.")

sources("oulad", repos=("pipeline", "retention"))
