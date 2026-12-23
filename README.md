# university-insights-dashboard

One Streamlit app for the results of five university data science projects. It answers
the questions a planning office asks, in plain language, with every number traceable to
the analysis that produced it.

[![CI](https://github.com/karunaredz/university-insights-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/karunaredz/university-insights-dashboard/actions/workflows/ci.yml)
[![Open the app](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://karunaredz-insights.streamlit.app)

**Live app: [karunaredz-insights.streamlit.app](https://karunaredz-insights.streamlit.app)**

![Home page](docs/screenshots/home.png)

## Pages

| Page | Question | Source |
| :--- | :--- | :--- |
| Enrolment forecasts | How many students should New Zealand's tertiary providers plan for, and how sure can we be? | [enrolment-forecasting](https://github.com/karunaredz/enrolment-forecasting) |
| Student success | Who falls behind, and can we tell early enough to help? | [learning-analytics-pipeline](https://github.com/karunaredz/learning-analytics-pipeline), [student-retention-model](https://github.com/karunaredz/student-retention-model) |
| Student survey | What do students say, and do survey weights really remove bias? | [student-experience-survey](https://github.com/karunaredz/student-experience-survey) |
| Data platform | Can the warehouse behind it be trusted? | [snowflake-analytics-platform](https://github.com/karunaredz/snowflake-analytics-platform) |
| About the data | Where each number came from | This repository |

Each page lets you explore: choose a series and see its forecast fan; move a slider for
how many students advisers can contact and see who would be reached; switch the survey
between two response mechanisms and watch the weights succeed or fail.

<table>
<tr>
<td><img src="docs/screenshots/forecasts.png" alt="Enrolment forecasts"></td>
<td><img src="docs/screenshots/success.png" alt="Student success"></td>
</tr>
</table>

## Design

**Nothing is recomputed.** Each source repository already writes its results as small
tables. A refresh script copies them into `data/` and writes `data/manifest.json`,
recording for every extract the source repository, file, SHA-256 and git commit. The
*About the data* page shows the manifest, so any number on screen can be traced back to
the code and data version that produced it.

This keeps the analysis in one place (its own repository, with its own tests and methods)
and the app fast, small and free to host.

**Plain language first.** Each page leads with the answer and its uncertainty, then the
evidence. Methods are named in captions for readers who want them.

**Honest framing.** The survey page says it is simulated. Forecast intervals are shown
because the central forecast alone would mislead. The early-warning model's precision and
recall are described as what happened in the test data, not as what an intervention
would achieve.

## Run it

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12 or 3.13.

```bash
git clone https://github.com/karunaredz/university-insights-dashboard.git
cd university-insights-dashboard
uv sync
uv run streamlit run Home.py
```

The extracts are committed, so the app runs straight away.

## Refresh the data

With the five source repositories cloned side by side, each having run its own analysis:

```bash
uv run python -m insights.refresh --repos ~/github
```

This rewrites `data/` and the manifest. Commit the result.

## Deploy

The app is deployed on [Streamlit Community Cloud](https://streamlit.io/cloud) at
[karunaredz-insights.streamlit.app](https://karunaredz-insights.streamlit.app), from this
repository's `main` branch with `Home.py` as the main file. It redeploys on every push.
`requirements.txt` lists the runtime packages.

## Tests

```bash
uv run pytest
uv run ruff check .
```

The tests run every page with Streamlit's `AppTest`, check that the numbers shown match
the extracts, drive the widgets (series selector, capacity slider, survey scenario), check
that forecasts add up across the hierarchy, and compile every chart to Vega-Lite.

## Repository layout

```
Home.py               home page
pages/                one file per page
insights/
  refresh.py          copy results from the source repositories, write the manifest
  data.py             read extracts; interpolation for the capacity slider
  charts.py           Altair charts, kept apart from the pages so they can be tested
  labels.py           display names, links and citations
  ui.py               shared page helpers
data/                 result extracts and manifest.json
docs/screenshots/     images for this README
tests/                AppTest page tests and data checks
```

## Data sources

- Open University Learning Analytics dataset: Kuzilek, J., Hlosta, M., & Zdrahal, Z.
  (2017). *Scientific Data*, 4, 170171. https://doi.org/10.1038/sdata.2017.171 (CC BY 4.0)
- Ministry of Education. (2026). Tertiary participation tables. Education Counts.
  https://www.educationcounts.govt.nz/statistics/tertiary-participation (CC BY 4.0)
- Student survey: simulated, from the documented model in the
  [student-experience-survey](https://github.com/karunaredz/student-experience-survey)
  repository.

The derived tables keep their source licences. This dashboard implies no endorsement by the
data providers.

## Licence

Code: MIT (see [LICENSE](LICENSE)).
