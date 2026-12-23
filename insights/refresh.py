"""Copy the published results of the five portfolio repositories into data/.

The dashboard never recomputes an analysis. It reads small result tables that each
repository already writes, so every number on screen can be traced to the analysis that
produced it. For each extract, data/manifest.json records the source repository, file,
SHA-256 and the repository's git commit.

Usage (with the five repositories cloned side by side):

    uv run python -m insights.refresh --repos ~/github
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from .labels import SERIES_LABEL

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

REPOS = {
    "pipeline": "learning-analytics-pipeline",
    "retention": "student-retention-model",
    "platform": "snowflake-analytics-platform",
    "forecasting": "enrolment-forecasting",
    "survey": "student-experience-survey",
}

# Rows of the summing matrix: each aggregate as a sum of the four bottom series.
HIERARCHY = {
    "total": ["domestic_public", "domestic_pte", "international_public", "international_pte"],
    "domestic": ["domestic_public", "domestic_pte"],
    "international": ["international_public", "international_pte"],
    "public": ["domestic_public", "international_public"],
    "pte": ["domestic_pte", "international_pte"],
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def git_commit(repo: Path) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def markdown_tables(path: Path) -> list[pd.DataFrame]:
    """Every pipe table in a markdown file, as data frames of strings."""
    tables, block = [], []
    for line in path.read_text().splitlines() + [""]:
        if line.strip().startswith("|"):
            block.append(line.strip())
        elif block:
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in block]
            header, body = rows[0], [r for r in rows[2:] if len(r) == len(rows[0])]
            tables.append(pd.DataFrame(body, columns=header))
            block = []
    return tables


def _numeric(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        conv = pd.to_numeric(out[c], errors="coerce")
        if conv.notna().all():
            out[c] = conv
    return out


def enrolment_history(bottom: pd.DataFrame) -> pd.DataFrame:
    """All nine series per measure, long format, from the bottom-level table."""
    rows = []
    for measure, g in bottom.groupby("measure"):
        wide = g.pivot(index="year", columns="series", values="value")
        for agg, parts in HIERARCHY.items():
            wide[agg] = wide[parts].sum(axis=1)
        long = wide.reset_index().melt(id_vars="year", var_name="series", value_name="value")
        long.insert(0, "measure", measure)
        rows.append(long)
    out = pd.concat(rows, ignore_index=True)
    assert set(out["series"]) == set(SERIES_LABEL)
    return out.sort_values(["measure", "series", "year"]).reset_index(drop=True)


def enrolment_accuracy(bt: pd.DataFrame) -> pd.DataFrame:
    """Backtest accuracy and interval coverage by measure, model and horizon."""
    return (
        bt.groupby(["measure", "model", "h"])
        .agg(mase=("ase", "mean"), mape=("ape", "mean"), cov80=("cov80", "mean"),
             cov95=("cov95", "mean"), n=("ase", "size"))
        .reset_index()
    )


def build(repos_dir: Path, out_dir: Path = DATA) -> dict:
    repos_dir = Path(repos_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {k: repos_dir / v for k, v in REPOS.items()}
    missing = [v for k, v in REPOS.items() if not paths[k].exists()]
    if missing:
        raise FileNotFoundError(f"Repositories not found in {repos_dir}: {', '.join(missing)}")

    manifest = {"refreshed": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
                "repositories": {}, "files": {}}
    for key, p in paths.items():
        manifest["repositories"][REPOS[key]] = {"commit": git_commit(p)}

    def record(name: str, frame: pd.DataFrame, repo: str, sources: list[Path]):
        frame.to_csv(out_dir / f"{name}.csv", index=False)
        manifest["files"][f"{name}.csv"] = {
            "repository": REPOS[repo],
            "sources": [str(s.relative_to(paths[repo])) for s in sources],
            "sha256": [sha256(s) for s in sources],
            "rows": int(len(frame)),
        }

    # Student success: equity analysis (pipeline) ------------------------------------
    p = paths["pipeline"] / "reports" / "tables"
    for name in ("rates_imd", "adjusted", "early_engagement", "tests"):
        record(f"equity_{name}", pd.read_csv(p / f"{name}.csv"), "pipeline", [p / f"{name}.csv"])

    # Student success: early-warning model (retention) -------------------------------
    p = paths["retention"] / "reports" / "tables"
    for name in ("test_metrics", "capacity_curve", "calibration_bins", "calibration_test",
                 "fairness_intervals", "model_comparison", "permutation_importance"):
        f = p / f"{name}.csv"
        if f.exists():
            record(f"retention_{name}", pd.read_csv(f), "retention", [f])

    # Enrolment forecasts ------------------------------------------------------------
    fdir = paths["forecasting"]
    bottom_f = fdir / "data" / "processed" / "bottom.csv"
    record("enrolment_history", enrolment_history(pd.read_csv(bottom_f)), "forecasting", [bottom_f])
    fc = fdir / "reports" / "forecasts.csv"
    record("enrolment_forecasts", pd.read_csv(fc), "forecasting", [fc])
    bt = fdir / "data" / "processed" / "backtest_forecasts.csv.gz"
    record("enrolment_accuracy", enrolment_accuracy(pd.read_csv(bt)), "forecasting", [bt])
    part = fdir / "data" / "processed" / "participation.csv"
    record("enrolment_participation", pd.read_csv(part), "forecasting", [part])

    # Survey -------------------------------------------------------------------------
    p = paths["survey"] / "reports" / "tables"
    for name in ("estimates_vs_truth", "montecarlo", "domain_estimates", "topic_prevalence",
                 "text_topics", "item_agreement", "weight_diagnostics",
                 "text_sentiment_methods", "reliability"):
        record(f"survey_{name}", pd.read_csv(p / f"{name}.csv"), "survey", [p / f"{name}.csv"])

    # Data platform: tables from the markdown run reports ----------------------------
    p = paths["platform"] / "reports"
    gov = markdown_tables(p / "governance.md")[0]
    record("platform_governance", gov, "platform", [p / "governance.md"])
    rec = _numeric(markdown_tables(p / "reconciliation.md")[0])
    record("platform_reconciliation", rec, "platform", [p / "reconciliation.md"])
    load = _numeric(markdown_tables(p / "load.md")[0].drop(columns="sha256"))
    record("platform_load", load, "platform", [p / "load.md"])
    cost = markdown_tables(p / "cost.md")
    record("platform_cost_summary", cost[0], "platform", [p / "cost.md"])
    record("platform_cost_by_step", _numeric(cost[1]), "platform", [p / "cost.md"])
    score = _numeric(markdown_tables(p / "scoring.md")[0])
    record("platform_scoring", score, "platform", [p / "scoring.md"])
    auto = markdown_tables(p / "automation.md")
    record("platform_automation", _numeric(auto[0]), "platform", [p / "automation.md"])

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description="Refresh the dashboard's data extracts")
    ap.add_argument("--repos", default="~/github", help="folder holding the five repositories")
    args = ap.parse_args(argv)
    m = build(Path(args.repos))
    print(f"Wrote {len(m['files'])} extracts to {DATA}")
    for repo, info in m["repositories"].items():
        print(f"  {repo}: {info['commit'] or 'no git commit found'}")


if __name__ == "__main__":
    main()
