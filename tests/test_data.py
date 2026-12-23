"""The extracts and the refresh logic."""

import json

import altair as alt
import pandas as pd
import pytest

from insights import charts, data
from insights.labels import SERIES_LABEL
from insights.refresh import enrolment_history, markdown_tables


def test_every_extract_in_the_manifest_exists():
    m = data.manifest()
    for name, info in m["files"].items():
        df = pd.read_csv(data.DATA / name)
        assert len(df) == info["rows"], name
        assert len(info["sources"]) == len(info["sha256"])


def test_enrolment_hierarchy_adds_up():
    h = data.read("enrolment_history").pivot_table(index=["measure", "year"],
                                                   columns="series", values="value")
    assert (h.total - (h.domestic + h.international)).abs().max() < 1e-6
    assert (h.total - (h.public + h.pte)).abs().max() < 1e-6


def test_forecasts_are_coherent_and_ordered():
    f = data.read("enrolment_forecasts")
    assert ((f.lo95 <= f.lo80) & (f.lo80 <= f.point) & (f.point <= f.hi80)
            & (f.hi80 <= f.hi95)).all()
    w = f.pivot_table(index=["measure", "year"], columns="series", values="point")
    assert (w.total - (w.domestic + w.international)).abs().max() < 1


def test_enrolment_history_builds_all_nine_series():
    bottom = pd.DataFrame({
        "measure": "headcount", "year": [2000] * 4,
        "series": ["domestic_public", "domestic_pte", "international_public",
                   "international_pte"],
        "value": [10.0, 2.0, 3.0, 1.0]})
    out = enrolment_history(bottom).set_index("series")["value"]
    assert set(out.index) == set(SERIES_LABEL)
    assert out["total"] == 16 and out["public"] == 13 and out["pte"] == 3


def test_markdown_tables(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("# Title\n\ntext\n\n| a | b |\n| --- | --- |\n| 1 | x |\n| 2 | y |\n\n"
                 "**done**\n\n| c |\n| --- |\n| 3 |\n")
    t = markdown_tables(p)
    assert len(t) == 2
    assert t[0].to_dict("list") == {"a": ["1", "2"], "b": ["x", "y"]}


@pytest.mark.parametrize("build", [
    lambda: charts.forecast_fan(data.read("enrolment_history"), data.read("enrolment_forecasts"),
                                "headcount", "total"),
    lambda: charts.accuracy_by_h(data.read("enrolment_accuracy"), "efts"),
    lambda: charts.imd_rates(data.read("equity_rates_imd")),
    lambda: charts.adjusted_gaps(data.read("equity_adjusted")),
    lambda: charts.capacity(data.read("retention_capacity_curve"), 0.2),
    lambda: charts.fairness(data.read("retention_fairness_intervals"), "recall"),
    lambda: charts.mc_bias(data.read("survey_montecarlo"), "MNAR"),
    lambda: charts.mc_coverage(data.read("survey_montecarlo"), "MAR"),
])
def test_charts_compile_to_vega_lite(build):
    chart = build()
    assert isinstance(chart, alt.TopLevelMixin)
    spec = json.loads(chart.to_json())
    assert "$schema" in spec
