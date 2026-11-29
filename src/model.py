"""Reusable feature transform and portable hourly count estimators."""
import numpy as np
import pandas as pd

WEATHER = ["temp", "hum", "windspeed"]
VARIANTS = ("Hourly median", "Calendar", "Weather + calendar")


def validate_predictors(frame, variant):
    """Return a typed copy; reject invalid inference inputs before encoding."""
    if variant not in VARIANTS:
        raise ValueError(f"Unknown model variant: {variant}")
    required = ["hr"] if variant == "Hourly median" else ["dteday", "hr", "workingday"]
    if variant == "Weather + calendar":
        required += ["weathersit", *WEATHER]
    missing = set(required) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing predictor columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Input contains no rows")
    result = frame.copy()
    if "dteday" in required:
        result["dteday"] = pd.to_datetime(result.dteday.astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
        if result.dteday.isna().any():
            raise ValueError("dteday must contain valid YYYY-MM-DD dates")
    bounds = {"hr": (0, 23), "workingday": (0, 1), "weathersit": (1, 4),
              "temp": (0, 1), "hum": (0, 1), "windspeed": (0, 1)}
    for name in set(required) - {"dteday"}:
        value = pd.to_numeric(result[name], errors="coerce")
        valid = np.isfinite(value) & value.between(*bounds[name])
        if name in ("hr", "workingday", "weathersit"):
            valid &= value.mod(1).eq(0)
        if not valid.all():
            raise ValueError(f"Invalid {name}: expected finite values in {bounds[name]}" +
                             (" and whole numbers" if name in ("hr", "workingday", "weathersit") else ""))
        result[name] = value
    if "dteday" in required and "workingday" in required:
        if ((result.dteday.dt.dayofweek >= 5) & result.workingday.eq(1)).any():
            raise ValueError("A Saturday or Sunday cannot have workingday=1")
    return result


def features(frame, variant):
    frame = validate_predictors(frame, variant)
    hour = frame.hr.to_numpy()
    working = frame.workingday.to_numpy()
    date = pd.to_datetime(frame.dteday)
    t = (date - pd.Timestamp("2011-01-01")).dt.days.to_numpy() / 365.25
    phase = 2 * np.pi * (date.dt.dayofyear.to_numpy() - 1) / 365.25
    cols = {"intercept": np.ones(len(frame))}
    for h in range(24):
        cols[f"hour_{h:02}"] = (hour == h).astype(float)
        cols[f"work_hour_{h:02}"] = (hour == h) * working
    cols.update(trend_years=t, season_sin=np.sin(phase), season_cos=np.cos(phase))
    if variant == "Weather + calendar":
        for field in WEATHER:
            cols[field] = frame[field].to_numpy()
        for k in (2, 3, 4):
            cols[f"weather_{k}"] = frame.weathersit.eq(k).astype(float)
        for h in range(24):
            slot = cols[f"hour_{h:02}"]
            cols[f"temp_hour_{h:02}"] = frame.temp.to_numpy() * slot
            cols[f"growth_hour_{h:02}"] = t * slot
        for label, mask in {"commute": np.isin(hour, [7, 8, 9, 16, 17, 18, 19]) & (working == 1),
                            "offday_midday": (hour >= 10) & (hour <= 17) & (working == 0)}.items():
            cols[f"{label}_wet"] = mask * frame.weathersit.ge(3)
            cols[f"{label}_growth"] = mask * t
    return pd.DataFrame(cols, index=frame.index, dtype=float)


def fit(frame, variant, alpha=4.0):
    frame = validate_predictors(frame, variant)
    if "cnt" not in frame or not np.isfinite(frame.cnt).all() or (frame.cnt < 0).any():
        raise ValueError("Training targets must be finite, nonnegative rental counts")
    if not np.isfinite(alpha) or alpha <= 0:
        raise ValueError("Ridge alpha must be positive and finite")
    if variant == "Hourly median":
        hourly = frame.groupby("hr").cnt.median()
        return {"variant": variant, "hourly": hourly.reindex(range(24)).fillna(frame.cnt.median()).tolist()}
    x = features(frame, variant)
    # Scale on training data only; the intercept stays unpenalized.
    offset, scale = x.mean(), x.std(ddof=0).replace(0, 1.0)
    offset["intercept"] = 0
    matrix = ((x - offset) / scale).to_numpy()
    penalty = np.eye(matrix.shape[1]) * alpha
    penalty[0, 0] = 0
    beta = np.linalg.solve(matrix.T @ matrix + penalty, matrix.T @ frame.cnt.to_numpy())
    return {"variant": variant, "alpha": alpha, "columns": list(x), "offset": offset.tolist(),
            "scale": scale.tolist(), "coefficients": beta.tolist()}


def predict(frame, model):
    frame = validate_predictors(frame, model["variant"])
    if model["variant"] == "Hourly median":
        return np.take(model["hourly"], frame.hr.astype(int))
    x = features(frame, model["variant"])[model["columns"]].to_numpy()
    return np.maximum(0, ((x - model["offset"]) / model["scale"]) @ model["coefficients"])


def scores(actual, prediction):
    y = np.array(actual)
    error = y - prediction
    return dict(mae=float(np.abs(error).mean()), rmse=float(np.sqrt(np.mean(error**2))),
                r2=float(1 - (error @ error) / ((y-y.mean()) @ (y-y.mean()))))
