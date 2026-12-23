"""Every page must run, and the numbers it shows must match the extracts."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from insights import data

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["Home.py"] + sorted(f"pages/{p.name}" for p in (ROOT / "pages").glob("*.py"))


def app(page: str) -> AppTest:
    return AppTest.from_file(str(ROOT / page), default_timeout=60)


@pytest.mark.parametrize("page", PAGES)
def test_page_runs_without_errors(page):
    at = app(page).run()
    assert not at.exception, [e.value for e in at.exception]


def test_home_numbers_come_from_the_extracts():
    at = app("Home.py").run()
    shown = {m.label: m.value for m in at.metric}
    rates = data.read("equity_rates_imd").set_index("imd_band")["rate"]
    gap = 100 * (rates["0-10%"] - rates["90-100%"])
    assert shown["Gap in not passing, most vs least deprived areas"] == f"{gap:.1f} points"
    auc = data.metric(data.read("retention_test_metrics"), "auc").estimate
    assert shown["Early-warning model, AUC four weeks in"] == f"{auc:.3f}"


def test_forecast_page_follows_the_selection():
    at = app("pages/1_Enrolment_forecasts.py").run()
    at.radio[0].set_value("efts").run()
    at.selectbox[0].set_value("international").run()
    assert not at.exception
    fc = data.read("enrolment_forecasts")
    last = fc[(fc.measure == "efts") & (fc.series == "international")].sort_values("year").iloc[-1]
    shown = {m.label: m.value for m in at.metric}
    assert shown[f"{int(last.year)} median forecast"] == f"{last.point:,.0f}"


def test_capacity_slider_updates_the_metrics():
    at = app("pages/2_Student_success.py").run()
    at.slider[0].set_value(0.30).run()
    curve = data.read("retention_capacity_curve").set_index("capacity")
    shown = {m.label: m.value for m in at.metric}
    assert shown["Of all who did not pass, share contacted"] == \
        f"{100 * curve.loc[0.3, 'recall']:.0f}%"


def test_survey_scenarios_switch():
    at = app("pages/3_Student_survey.py").run()
    at.radio[0].set_value("MNAR").run()
    assert not at.exception
    assert at.warning, "the MNAR scenario should show its warning"


def test_capacity_interpolation():
    curve = pd.DataFrame({"capacity": [0.1, 0.2], "precision": [0.8, 0.6],
                          "recall": [0.2, 0.4]})
    mid = data.capacity_at(curve, 0.15)
    assert mid.precision == pytest.approx(0.7)
    assert mid.recall == pytest.approx(0.3)
    assert data.capacity_at(curve, 0.05).capacity == 0.1
