"""Rebuild the artifacts and dashboard from the attributed snapshot."""
import json
from hashlib import sha256

import numpy as np
import pandas as pd

from data import DIGEST, ROOT, acquire, clean
from model import features, fit, predict, scores

OUT = ROOT / "results"
VARIANTS = ["Hourly median", "Calendar", "Weather + calendar"]


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def run():
    OUT.mkdir(exist_ok=True)
    df, rejected, audit = clean(acquire())
    df.to_csv(OUT / "clean_hours.csv.gz", index=False)
    rejected.to_csv(OUT / "rejected.csv", index=False)
    save("quality.json", audit)
    train = df[df.timestamp < "2012-07-01"]
    val = df[(df.timestamp >= "2012-07-01") & (df.timestamp < "2012-10-01")]
    test = df[df.timestamp >= "2012-10-01"]
    history = []
    code_hash = sha256(b"".join((ROOT / "src" / f).read_bytes() for f in ["data.py", "model.py", "run.py"])).hexdigest()[:12]
    for variant in VARIANTS:
        m = fit(train, variant)
        history.append(dict(variant=variant, stage="validation", train_hours=len(train), eval_hours=len(val),
                            alpha=m.get("alpha"), **scores(val.cnt, predict(val, m))))
    winner = min(history, key=lambda row: row["mae"])["variant"]
    train_val = df[df.timestamp < "2012-10-01"]
    model = fit(train_val, winner)
    baseline = fit(train_val, VARIANTS[0])
    pred = predict(test, model)
    base_pred = predict(test, baseline)
    for m, p in [(baseline, base_pred), (model, pred)]:
        history.append(dict(variant=m["variant"], stage="test", train_hours=len(train_val), eval_hours=len(test),
                            alpha=m.get("alpha"), **scores(test.cnt, p)))
    records = pd.DataFrame(history).assign(data_sha256=DIGEST, code_version=code_hash,
                    train_end="2012-06-30", validation_end="2012-09-30", test_end="2012-12-31")
    records["fitted_through"] = np.where(records.stage.eq("validation"), "2012-06-30", "2012-09-30")
    records.to_csv(OUT / "experiments.csv", index=False)
    logdir = OUT / "runs"
    logdir.mkdir(exist_ok=True)
    records.to_csv(logdir / f"{code_hash}-{DIGEST[:8]}.csv", index=False)
    save("model.json", model)
    x = features(df, winner)
    # Keep this export suitable for validation as well as testing.
    development_model = fit(train, winner)
    if "columns" in development_model:
        x = (x[development_model["columns"]] - development_model["offset"]) / development_model["scale"]
    x.insert(0, "split", np.select([df.timestamp < "2012-07-01", df.timestamp < "2012-10-01"],
                                   ["train", "validation"], default="test"))
    x.insert(0, "timestamp", df.timestamp)
    x["target_rentals"] = df.cnt
    x.to_csv(OUT / "ml_ready.csv.gz", index=False, float_format="%.7g")
    predictions = test[["timestamp", "cnt"]].assign(prediction=pred, hourly_baseline=base_pred,
                                                     residual=test.cnt - pred)
    predictions.to_csv(OUT / "test_predictions.csv", index=False, float_format="%.6f")
    print(records[["stage", "variant", "eval_hours", "mae", "rmse", "r2"]].to_string(index=False))
    return df, audit, history, predictions


if __name__ == "__main__":
    result = run()
    from dashboard import build
    build(*result)
    from analyze import analyze
    analyze()
