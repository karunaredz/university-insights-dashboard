"""Display names and links shared by every page."""

GITHUB = "https://github.com/karunaredz"

REPO_URL = {
    "pipeline": f"{GITHUB}/learning-analytics-pipeline",
    "retention": f"{GITHUB}/student-retention-model",
    "platform": f"{GITHUB}/snowflake-analytics-platform",
    "forecasting": f"{GITHUB}/enrolment-forecasting",
    "survey": f"{GITHUB}/student-experience-survey",
    "dashboard": f"{GITHUB}/university-insights-dashboard",
}

SERIES_LABEL = {
    "total": "Total",
    "domestic": "Domestic",
    "international": "International",
    "public": "Public providers",
    "pte": "Private training establishments",
    "domestic_public": "Domestic, public",
    "domestic_pte": "Domestic, PTE",
    "international_public": "International, public",
    "international_pte": "International, PTE",
}

MEASURE_LABEL = {"headcount": "Students (headcount)", "efts": "EFTS"}

MODEL_LABEL = {
    "naive": "Naive",
    "drift": "Drift",
    "ets": "ETS",
    "arima": "ARIMA",
    "arima_covid": "ARIMA, 2020-22 missing",
    "combo": "Combination",
}

ESTIMATOR_LABEL = {
    "unweighted": "Unweighted",
    "design": "Design weights",
    "nonresponse": "+ non-response",
    "raked": "+ raking",
}

OUTCOME_LABEL = {
    "overall_agree": "Satisfied overall",
    "teaching": "Teaching",
    "support": "Support",
    "belonging": "Belonging",
    "workload": "Workload",
}

SOURCES = {
    "oulad": (
        "Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics "
        "dataset. Scientific Data, 4, 170171. https://doi.org/10.1038/sdata.2017.171 "
        "(CC BY 4.0)"
    ),
    "moe": (
        "Ministry of Education. (2026). Tertiary participation tables. Education Counts. "
        "https://www.educationcounts.govt.nz/statistics/tertiary-participation (CC BY 4.0)"
    ),
    "survey": "Simulated survey of \"The University\". No real institution or student.",
}
