"""Altair charts for the dashboard. Each function takes tidy data and returns a chart.

Kept separate from the pages so they can be tested without running Streamlit.
"""

from __future__ import annotations

import altair as alt
import pandas as pd

from .labels import ESTIMATOR_LABEL, MODEL_LABEL, OUTCOME_LABEL

BLUE, ORANGE, GREY = "#2b6cb0", "#c05621", "#718096"
BOTTOM = alt.Legend(orient="bottom", labelLimit=0)
WIDTH = "container"


def forecast_fan(history: pd.DataFrame, forecasts: pd.DataFrame, measure: str,
                 series: str) -> alt.LayerChart:
    """History, median forecast and 80% and 95% intervals for one series."""
    h = history[(history.measure == measure) & (history.series == series)]
    f = forecasts[(forecasts.measure == measure) & (forecasts.series == series)].copy()
    last = h[h.year == h.year.max()].iloc[0]
    # Start the fan at the last observed value so it joins the history line.
    start = pd.DataFrame([{"year": last.year, "point": last.value, "lo80": last.value,
                           "hi80": last.value, "lo95": last.value, "hi95": last.value}])
    f = pd.concat([start, f[["year", "point", "lo80", "hi80", "lo95", "hi95"]]])
    years = alt.Scale(domain=[int(h.year.min()), int(f.year.max())], nice=False)
    x = alt.X("year:Q", title=None, axis=alt.Axis(format="d"), scale=years)
    covid = alt.Chart(pd.DataFrame({"start": [2019.5], "end": [2022.5]})).mark_rect(
        color=GREY, opacity=0.12).encode(x=alt.X("start:Q", scale=years, title=None), x2="end:Q")
    band95 = alt.Chart(f).mark_area(color=BLUE, opacity=0.15).encode(
        x=x, y=alt.Y("lo95:Q", title="Count", axis=alt.Axis(format=",.0f"),
                     scale=alt.Scale(zero=False)), y2="hi95:Q",
        tooltip=[alt.Tooltip("year:Q", format="d"), alt.Tooltip("lo95:Q", format=",.0f"),
                 alt.Tooltip("hi95:Q", format=",.0f")])
    band80 = alt.Chart(f).mark_area(color=BLUE, opacity=0.3).encode(
        x=x, y=alt.Y("lo80:Q", title="Count"), y2="hi80:Q")
    med = alt.Chart(f).mark_line(color=BLUE, strokeDash=[5, 3], strokeWidth=2).encode(
        x=x, y=alt.Y("point:Q", title="Count"),
        tooltip=[alt.Tooltip("year:Q", format="d"),
                 alt.Tooltip("point:Q", title="median", format=",.0f")])
    hist = alt.Chart(h).mark_line(color="black", strokeWidth=2).encode(
        x=x, y=alt.Y("value:Q", title="Count"),
        tooltip=[alt.Tooltip("year:Q", format="d"), alt.Tooltip("value:Q", format=",.0f")])
    return (covid + band95 + band80 + hist + med).properties(width=WIDTH, height=320)


def accuracy_by_h(acc: pd.DataFrame, measure: str) -> alt.Chart:
    d = acc[acc.measure == measure].assign(model=lambda x: x.model.map(MODEL_LABEL))
    return alt.Chart(d).mark_line(point=True).encode(
        x=alt.X("h:O", title="Years ahead", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("mase:Q", title="MASE (lower is better)"),
        color=alt.Color("model:N", title=None),
        strokeWidth=alt.condition(alt.datum.model == "Naive", alt.value(3.5), alt.value(1.5)),
        tooltip=["model", "h", alt.Tooltip("mase:Q", format=".2f"),
                 alt.Tooltip("mape:Q", format=".1%")],
    ).properties(width=WIDTH, height=280)


def participation(part: pd.DataFrame) -> alt.Chart:
    d = part[part.age_group != "Total"].assign(rate=lambda x: 100 * x.rate)
    order = ["Under 18 years", "18-19 years", "20-24 years", "25-39 years", "40 years & over"]
    return alt.Chart(d).mark_line(point=False, strokeWidth=2).encode(
        x=alt.X("year:Q", title=None, axis=alt.Axis(format="d")),
        y=alt.Y("rate:Q", title="% of age group enrolled"),
        color=alt.Color("age_group:N", title=None, sort=order),
        tooltip=["age_group", "year", alt.Tooltip("rate:Q", format=".1f")],
    ).properties(width=WIDTH, height=280)


def imd_rates(rates: pd.DataFrame) -> alt.LayerChart:
    d = rates.assign(rate=100 * rates.rate, lo=100 * rates.ci_low, hi=100 * rates.ci_high)
    order = list(d.imd_band)
    y = alt.Y("imd_band:N", sort=order, title="Deprivation band")
    bars = alt.Chart(d).mark_bar(color=BLUE, opacity=0.8).encode(
        x=alt.X("rate:Q", title="Did not pass (%)"), y=y,
        tooltip=["imd_band", "n", alt.Tooltip("rate:Q", format=".1f"),
                 alt.Tooltip("lo:Q", format=".1f"), alt.Tooltip("hi:Q", format=".1f")])
    err = alt.Chart(d).mark_errorbar(color="black").encode(
        x=alt.X("lo:Q", title="Did not pass (%)"), x2="hi:Q", y=y)
    return (bars + err).properties(width=WIDTH, height=320)


def adjusted_gaps(adj: pd.DataFrame, prefix: str = "IMD") -> alt.LayerChart:
    xtitle = "Difference in chance of not passing vs least deprived (points)"
    d = adj[adj.term.str.startswith(prefix)].copy()
    d["band"] = d.term.str.replace(f"{prefix}: ", "", regex=False)
    d["model"] = d.model.map({"Model 1": "Model 1: course, gender, age",
                              "Model 2": "Model 2: + prior education and study load"})
    y = alt.Y("band:N", title=None, sort=list(dict.fromkeys(d.band)))
    off = alt.YOffset("model:N")
    pts = alt.Chart(d).mark_point(filled=True, size=60).encode(
        x=alt.X("ame_pp:Q", title=xtitle),
        y=y, yOffset=off, color=alt.Color("model:N", title=None, legend=BOTTOM),
        tooltip=["model", "band", alt.Tooltip("ame_pp:Q", format=".1f"),
                 alt.Tooltip("ame_ci_low:Q", format=".1f"),
                 alt.Tooltip("ame_ci_high:Q", format=".1f")])
    err = alt.Chart(d).mark_errorbar().encode(
        x=alt.X("ame_ci_low:Q", title=xtitle), x2="ame_ci_high:Q", y=y, yOffset=off,
        color="model:N")
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=GREY).encode(
        x=alt.X("x:Q", title=xtitle))
    return (zero + err + pts).properties(width=WIDTH, height=360)


def capacity(curve: pd.DataFrame, chosen: float) -> alt.LayerChart:
    long = pd.concat([
        curve.assign(metric="Precision: share of flagged students who did not pass",
                     value=curve.precision, lo=curve.precision_low, hi=curve.precision_high),
        curve.assign(metric="Recall: share of students who did not pass that were flagged",
                     value=curve.recall, lo=curve.recall_low, hi=curve.recall_high),
    ])
    x = alt.X("capacity:Q", title="Share of students advisers can contact",
              axis=alt.Axis(format="%"))
    band = alt.Chart(long).mark_area(opacity=0.2).encode(
        x=x, y=alt.Y("lo:Q", title=None), y2="hi:Q", color="metric:N")
    line = alt.Chart(long).mark_line(point=True).encode(
        x=x, y=alt.Y("value:Q", title=None, axis=alt.Axis(format="%"), scale=alt.Scale(
            domain=[0, 1])),
        color=alt.Color("metric:N", title=None,
                        legend=alt.Legend(orient="bottom", columns=1, labelLimit=0)),
        tooltip=[alt.Tooltip("capacity:Q", format=".0%"), "metric",
                 alt.Tooltip("value:Q", format=".1%")])
    rule = alt.Chart(pd.DataFrame({"capacity": [chosen]})).mark_rule(
        color="black", strokeDash=[4, 3]).encode(x=x)
    return (band + line + rule).properties(width=WIDTH, height=320)


def calibration(bins: pd.DataFrame) -> alt.LayerChart:
    line = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(
        color=GREY, strokeDash=[4, 3]).encode(
        x=alt.X("x:Q", title="Predicted risk"), y=alt.Y("y:Q", title="Observed share not passing"))
    pts = alt.Chart(bins).mark_line(point=True, color=BLUE).encode(
        x=alt.X("mean_predicted:Q", title="Predicted risk", axis=alt.Axis(format="%"),
                scale=alt.Scale(domain=[0, 1])),
        y=alt.Y("observed:Q", title="Observed share not passing", axis=alt.Axis(format="%"),
                scale=alt.Scale(domain=[0, 1])),
        tooltip=["n", alt.Tooltip("mean_predicted:Q", format=".1%"),
                 alt.Tooltip("observed:Q", format=".1%")])
    return (line + pts).properties(width=WIDTH, height=300)


def fairness(fi: pd.DataFrame, rate: str) -> alt.LayerChart:
    d = fi[fi.rate == rate].copy()
    d["comparison"] = d.attribute.str.replace("_", " ") + ": " + d.group.astype(str) + \
        " vs " + d.reference.astype(str)
    y = alt.Y("comparison:N", title=None, sort=list(d.comparison))
    pts = alt.Chart(d).mark_point(filled=True, size=60).encode(
        x=alt.X("estimate:Q", title="Difference from the reference group"),
        y=y, color=alt.Color("excludes_zero:N", title="Interval excludes zero",
                             scale=alt.Scale(domain=[True, False], range=[ORANGE, BLUE])),
        tooltip=["comparison", alt.Tooltip("estimate:Q", format="+.3f"),
                 alt.Tooltip("ci_low:Q", format="+.3f"), alt.Tooltip("ci_high:Q", format="+.3f")])
    err = alt.Chart(d).mark_errorbar(color=GREY).encode(
        x=alt.X("ci_low:Q", title="Difference from the reference group"), x2="ci_high:Q", y=y)
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="black").encode(
        x=alt.X("x:Q", title="Difference from the reference group"))
    return (zero + err + pts).properties(width=WIDTH, height=max(200, 22 * len(d)))


def estimates_vs_truth(est: pd.DataFrame, outcome: str) -> alt.LayerChart:
    d = est[est.outcome == outcome].assign(estimator=lambda x: x.estimator.map(ESTIMATOR_LABEL))
    order = list(ESTIMATOR_LABEL.values())
    y = alt.Y("estimator:N", sort=order, title=None)
    pts = alt.Chart(d).mark_point(filled=True, size=80, color=BLUE).encode(
        x=alt.X("estimate:Q", title=OUTCOME_LABEL[outcome], scale=alt.Scale(zero=False)), y=y,
        tooltip=["estimator", alt.Tooltip("estimate:Q", format=".3f"),
                 alt.Tooltip("lower:Q", format=".3f"), alt.Tooltip("upper:Q", format=".3f")])
    err = alt.Chart(d).mark_errorbar(color=BLUE).encode(
        x=alt.X("lower:Q", title=OUTCOME_LABEL[outcome], scale=alt.Scale(zero=False)),
        x2="upper:Q", y=y)
    truth = alt.Chart(d.head(1)).mark_rule(color=ORANGE, strokeWidth=2).encode(
        x="truth:Q", tooltip=[alt.Tooltip("truth:Q", title="true value", format=".3f")])
    return (err + pts + truth).properties(width=WIDTH, height=200)


def mc_bias(mc: pd.DataFrame, scenario: str) -> alt.LayerChart:
    d = mc[(mc.scenario == scenario) & (mc.outcome != "overall_agree")].copy()
    d["estimator"] = d.estimator.map(ESTIMATOR_LABEL)
    d["outcome"] = d.outcome.map(OUTCOME_LABEL)
    d["lo"] = d.bias - 2 * d.bias_mcse
    d["hi"] = d.bias + 2 * d.bias_mcse
    order = list(ESTIMATOR_LABEL.values())
    y = alt.Y("outcome:N", title=None)
    off = alt.YOffset("estimator:N", sort=order)
    color = alt.Color("estimator:N", sort=order, title=None,
                      legend=BOTTOM)
    pts = alt.Chart(d).mark_point(filled=True, size=50).encode(
        x=alt.X("bias:Q", title="Bias of the mean score (1 to 5 scale)"), y=y, yOffset=off,
        color=color, tooltip=["outcome", "estimator", alt.Tooltip("bias:Q", format="+.4f"),
                              alt.Tooltip("coverage:Q", format=".0%")])
    err = alt.Chart(d).mark_errorbar().encode(
        x=alt.X("lo:Q", title="Bias of the mean score (1 to 5 scale)"), x2="hi:Q", y=y,
        yOffset=off, color=color)
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="black").encode(
        x=alt.X("x:Q", title="Bias of the mean score (1 to 5 scale)"))
    return (zero + err + pts).properties(width=WIDTH, height=320)


def mc_coverage(mc: pd.DataFrame, scenario: str) -> alt.LayerChart:
    d = mc[mc.scenario == scenario].copy()
    d["estimator"] = d.estimator.map(ESTIMATOR_LABEL)
    d["outcome"] = d.outcome.map(OUTCOME_LABEL)
    order = list(ESTIMATOR_LABEL.values())
    bars = alt.Chart(d).mark_bar().encode(
        x=alt.X("outcome:N", title=None),
        xOffset=alt.XOffset("estimator:N", sort=order),
        y=alt.Y("coverage:Q", title="Coverage of 95% intervals", axis=alt.Axis(format="%"),
                scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("estimator:N", sort=order, title=None,
                        legend=BOTTOM),
        tooltip=["outcome", "estimator", alt.Tooltip("coverage:Q", format=".0%")])
    target = alt.Chart(pd.DataFrame({"y": [0.95]})).mark_rule(
        color="black", strokeDash=[4, 3]).encode(
        y=alt.Y("y:Q", title="Coverage of 95% intervals", axis=alt.Axis(format="%")))
    return (bars + target).properties(width=WIDTH, height=280)


def topics(prev: pd.DataFrame, names: dict, group: str) -> alt.LayerChart:
    d = prev[prev.group == group].copy()
    d["topic"] = d.outcome.map(names)
    order = list(prev[prev.group == "all"].sort_values("estimate", ascending=False)
                 .outcome.map(names))
    y = alt.Y("topic:N", sort=order, title=None)
    enc = {"yOffset": alt.YOffset("level:N"),
           "color": alt.Color("level:N", title=None, legend=BOTTOM)}
    if group == "all":
        enc = {"color": alt.value(BLUE)}
    pts = alt.Chart(d).mark_point(filled=True, size=60).encode(
        x=alt.X("estimate:Q", title="Share of comments (weighted)", axis=alt.Axis(format="%")),
        y=y, tooltip=["topic", "level", alt.Tooltip("estimate:Q", format=".1%"),
                      alt.Tooltip("lower:Q", format=".1%"), alt.Tooltip("upper:Q", format=".1%")],
        **enc)
    err = alt.Chart(d).mark_errorbar().encode(
        x=alt.X("lower:Q", title="Share of comments (weighted)", axis=alt.Axis(format="%")),
        x2="upper:Q", y=y, **enc)
    return (err + pts).properties(width=WIDTH, height=320)


def cost_by_step(steps: pd.DataFrame) -> alt.Chart:
    return alt.Chart(steps).mark_bar(color=BLUE).encode(
        x=alt.X("credits_estimate:Q", title="Estimated credits"),
        y=alt.Y("step:N", sort="-x", title=None),
        tooltip=["step", "queries", "execution_seconds",
                 alt.Tooltip("credits_estimate:Q", format=".3f")],
    ).properties(width=WIDTH, height=220)
