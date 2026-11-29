"""Export descriptive analysis and error diagnostics from the rebuilt artifacts."""
import json
import numpy as np
import pandas as pd
from data import ROOT


def analyze():
    out = ROOT / "results"
    df = pd.read_csv(out / "clean_hours.csv.gz", parse_dates=["dteday", "timestamp"])
    pred = pd.read_csv(out / "test_predictions.csv", parse_dates=["timestamp"])
    df.select_dtypes("number").describe().T.to_csv(out / "descriptive_statistics.csv")
    df[["cnt", "temp", "atemp", "hum", "windspeed", "workingday", "hr"]].corr().to_csv(out / "correlations.csv")
    weather = df.groupby("weathersit").agg(hours=("cnt", "size"), rentals=("cnt", "sum"),
                                          mean_rentals=("cnt", "mean"), median_rentals=("cnt", "median"))
    weather.to_csv(out / "weather_summary.csv")
    profile = df.groupby(["workingday", "hr"]).cnt.agg(["count", "mean", "median"])
    profile.to_csv(out / "hourly_profile.csv")
    pred["month"] = pred.timestamp.dt.strftime("%Y-%m")
    pred["absolute_error"] = pred.residual.abs()
    pred["squared_error"] = pred.residual ** 2
    monthly = pred.groupby("month").agg(hours=("cnt", "size"), actual_mean=("cnt", "mean"),
                predicted_mean=("prediction", "mean"), mae=("absolute_error", "mean"), mse=("squared_error", "mean"))
    monthly["rmse"] = np.sqrt(monthly.pop("mse"))
    monthly.to_csv(out / "monthly_test_errors.csv")
    pred.nlargest(10, "absolute_error").to_csv(out / "largest_errors.csv", index=False)
    summary = {"rows": len(df), "rentals": int(df.cnt.sum()), "rentals_by_year": {str(k): int(v) for k, v in df.groupby(df.dteday.dt.year).cnt.sum().items()},
               "source_period": [str(df.timestamp.min()), str(df.timestamp.max())],
               "outlier_policy": "Preserve high but valid demand counts. Do not delete genuine peaks merely for being unusual.",
               "missing_policy": "Quarantine invalid rows; do not invent rentals for absent hours.",
               "inference": "Observed-weather retrospective estimation, not causal inference or operational forecast validation."}
    (out / "analysis_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("Wrote descriptive statistics, correlations, profiles, and error diagnostics.")


if __name__ == "__main__":
    analyze()
