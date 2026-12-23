import streamlit as st

from insights import charts
from insights.labels import MEASURE_LABEL, MODEL_LABEL, SERIES_LABEL
from insights.ui import setup, sources, table

setup("Enrolment forecasts", "📈")
st.title("Enrolment forecasts")
st.markdown(
    "Five-year forecasts of formal tertiary enrolment in New Zealand, by residency and "
    "provider type. Forecasts add up across the hierarchy: domestic plus international "
    "equals the total, and so does public plus private."
)

history = table("enrolment_history")
fc = table("enrolment_forecasts")
acc = table("enrolment_accuracy")

c1, c2 = st.columns([1, 2])
measure = c1.radio("Measure", list(MEASURE_LABEL), format_func=MEASURE_LABEL.get,
                   horizontal=True)
series = c2.selectbox("Series", list(SERIES_LABEL), format_func=SERIES_LABEL.get)

f = fc[(fc.measure == measure) & (fc.series == series)].sort_values("year")
last = history[(history.measure == measure) & (history.series == series)].sort_values("year")
end = f.iloc[-1]
m1, m2, m3 = st.columns(3)
m1.metric(f"{int(last.year.iloc[-1])} actual", f"{last.value.iloc[-1]:,.0f}")
m2.metric(f"{int(end.year)} median forecast", f"{end.point:,.0f}")
m3.metric("80% interval", f"{end.lo80:,.0f} to {end.hi80:,.0f}")

st.altair_chart(charts.forecast_fan(history, fc, measure, series), width="stretch")
st.caption("Black: history. Blue: median forecast with 80% and 95% intervals. "
           "Shaded: 2020 to 2022, the border closure years.")

with st.expander("Forecast table"):
    show = f[["year", "point", "lo80", "hi80", "lo95", "hi95"]].rename(
        columns={"point": "median"})
    st.dataframe(show.style.format({c: "{:,.0f}" for c in show.columns if c != "year"}),
                 hide_index=True, width="stretch")

st.subheader("Why the central forecast is flat")
st.markdown(
    "Every model was tested by rolling origin: fitted to data up to each year from 2008 to "
    "2024, and asked to forecast up to five years ahead. The naive forecast, next year "
    "equals this year, had the lowest error. Annual enrolment moves in breaks (funding "
    "rules, the labour market, the border), and trend models extrapolate the old direction "
    "just as it reverses. So the forecasts use the naive model, and the intervals carry the "
    "information."
)
st.altair_chart(charts.accuracy_by_h(acc, measure), width="stretch")
best = acc[acc.measure == measure].groupby("model").mase.mean().sort_values()
st.caption("Mean absolute scaled error by horizon, averaged over the nine series. Lowest "
           "overall: " + ", ".join(f"{MODEL_LABEL[m]} {v:.2f}" for m, v in best.head(3).items())
           + ".")

st.subheader("Why domestic enrolment fell")
st.altair_chart(charts.participation(table("enrolment_participation")),
                width="stretch")
st.caption("Domestic participation at tertiary providers by age. The steepest relative falls "
           "are among adults, so adult and school-leaver enrolment need separate thinking.")

sources("moe", repos=("forecasting",))
