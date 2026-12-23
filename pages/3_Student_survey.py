import streamlit as st

from insights import charts
from insights.labels import OUTCOME_LABEL
from insights.ui import pct, setup, sources, table

setup("Student survey", "📝")
st.title("Student survey")
st.info("This survey is **simulated** from a documented model of \"The University\", so "
        "the true population values are known. That is what lets this page test whether "
        "the weighting works, which no real survey can do.", icon="ℹ️")

est = table("survey_estimates_vs_truth")
mc = table("survey_montecarlo")
wd = table("survey_weight_diagnostics").set_index("weights")

raked = wd.loc["raked"]
m1, m2, m3 = st.columns(3)
m1.metric("Respondents", f"{int(raked.n):,}")
m2.metric("Design effect from weighting", f"{raked.kish_deff:.2f}")
m3.metric("Effective sample size", f"{raked.n_effective:,.0f}")

tab1, tab2, tab3 = st.tabs(["One survey", "Do the weights work?", "Comments"])

with tab1:
    outcome = st.selectbox("Outcome", list(OUTCOME_LABEL), format_func=OUTCOME_LABEL.get)
    st.altair_chart(charts.estimates_vs_truth(est, outcome), width="stretch")
    st.caption("Each weighting step with its 95% interval. Orange line: the true population "
               "value. Weights: design weights for the stratified sample, a non-response "
               "adjustment in propensity classes, then raking to population totals.")
    st.markdown("One survey cannot say whether the remaining gap is chance or bias. The next "
                "tab repeats the survey 300 times to find out.")

with tab2:
    scenario = st.radio(
        "How students decide whether to respond",
        ["MAR", "MNAR"], horizontal=True,
        format_func=lambda s: {"MAR": "Only through recorded characteristics (MAR)",
                               "MNAR": "Also through their sense of belonging (MNAR)"}[s])
    st.altair_chart(charts.mc_bias(mc, scenario), width="stretch")
    st.altair_chart(charts.mc_coverage(mc, scenario), width="stretch")
    r = mc[(mc.scenario == scenario) & (mc.estimator == "raked")]
    if scenario == "MAR":
        st.success(f"With full weighting, bias is within Monte Carlo error and 95% intervals "
                   f"cover the truth {pct(r.coverage.min(), 0)} to {pct(r.coverage.max(), 0)} "
                   "of the time.")
    else:
        b = r.set_index("outcome").loc["belonging"]
        st.warning(f"Weighting removes part of the bias, but belonging stays {b.bias:+.3f} "
                   f"too high and its interval covers the truth only {pct(b.coverage, 0)} of "
                   "the time. No recorded characteristic carries the missing information. "
                   "The remedy is evidence from outside the survey: follow-up of "
                   "non-respondents, or linked administrative outcomes.")
    st.caption("300 repeated surveys per scenario. Bars on the bias chart show two Monte "
               "Carlo standard errors.")

with tab3:
    topics = table("survey_text_topics")
    names = dict(zip(topics.topic, topics.name, strict=True))
    prev = table("survey_topic_prevalence")
    group = st.radio("Compare by", ["all", "residency", "load"], horizontal=True,
                     format_func=lambda g: {"all": "All commenters", "residency": "Residency",
                                            "load": "Study load"}[g])
    st.altair_chart(charts.topics(prev, names, group), width="stretch")
    st.caption("Topics from non-negative matrix factorisation of stemmed comments, number of "
               "topics chosen by stability under resampling. Shares are weighted, with 95% "
               "intervals.")
    sm = table("survey_text_sentiment_methods").set_index("method")
    st.markdown(
        f"**Sentiment.** A model trained on the survey's own satisfaction ratings scores the "
        f"tone of comments with an AUC of {sm.loc['survey', 'auc_true_tone']:.2f}, against "
        f"{sm.loc['lexicon', 'auc_true_tone']:.2f} for the VADER lexicon. Students often "
        "complain without negative words (\"all the deadlines fall in the same week\"), "
        "which a general lexicon misses."
    )

sources("survey", repos=("survey",))
