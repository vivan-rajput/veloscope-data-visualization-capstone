"""Acquire, clean and validate the public Capital Bikeshare hourly snapshot."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/hour.csv"
URL = "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip"
DIGEST = "e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f"
COLUMNS = "instant dteday season yr mnth hr holiday weekday workingday weathersit temp atemp hum windspeed casual registered cnt".split()
NORMALIZED = ["temp", "atemp", "hum", "windspeed"]


def acquire():
    if not RAW.exists():
        with urlopen(URL, timeout=45) as response, ZipFile(BytesIO(response.read())) as archive:
            content = archive.read("hour.csv")
        if sha256(content).hexdigest() != DIGEST:
            raise ValueError("Downloaded snapshot differs from the documented release")
        RAW.parent.mkdir(parents=True, exist_ok=True)
        RAW.write_bytes(content)
    if sha256(RAW.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Bundled dataset checksum mismatch")
    return pd.read_csv(RAW)


def clean(raw):
    missing = set(COLUMNS) - set(raw)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df = raw[COLUMNS].copy()
    df["dteday"] = pd.to_datetime(df["dteday"].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
    for name in set(COLUMNS) - {"dteday"}:
        df[name] = pd.to_numeric(df[name], errors="coerce")
    duplicate = df.duplicated()
    df = df.loc[~duplicate].copy()
    valid = df.notna().all(axis=1)
    bounds = {"season": (1, 4), "yr": (0, 1), "mnth": (1, 12), "hr": (0, 23),
              "holiday": (0, 1), "weekday": (0, 6), "workingday": (0, 1), "weathersit": (1, 4)}
    for col, (lo, hi) in bounds.items():
        valid &= df[col].between(lo, hi)
    for col in NORMALIZED:
        valid &= df[col].between(0, 1)
    for col in set(COLUMNS) - set(NORMALIZED) - {"dteday"}:
        valid &= df[col].mod(1).eq(0)
    valid &= df[["casual", "registered", "cnt"]].ge(0).all(axis=1)
    valid &= df["cnt"].eq(df["casual"] + df["registered"])
    date = df["dteday"].dt
    valid &= df["mnth"].eq(date.month) & df["yr"].eq(date.year - 2011)
    valid &= df["weekday"].eq((date.dayofweek + 1) % 7)
    valid &= df["workingday"].eq((date.dayofweek < 5) & df["holiday"].eq(0))
    valid &= ~df.duplicated(["dteday", "hr"], keep=False)
    rejected = df.loc[~valid].copy()
    df = df.loc[valid].sort_values(["dteday", "hr"]).reset_index(drop=True)
    if df.empty:
        raise ValueError("No valid hours remain")
    df["timestamp"] = df["dteday"] + pd.to_timedelta(df["hr"], unit="h")
    slots = int((df.timestamp.max() - df.timestamp.min()) / pd.Timedelta(hours=1)) + 1
    audit = dict(input_rows=len(raw), duplicate_rows=int(duplicate.sum()), rejected_rows=len(rejected),
                 clean_rows=len(df), missing_hour_slots=slots-len(df), expected_slots=slots,
                 missing_source_cells=int(raw[COLUMNS].isna().sum().sum()))
    return df, rejected, audit


if __name__ == "__main__":
    print(clean(acquire())[2])
