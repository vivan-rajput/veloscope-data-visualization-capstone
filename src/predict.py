"""Score a CSV with the locally exported preprocessing and model parameters."""
import argparse
import json
import sys

import pandas as pd
from data import ROOT
from model import predict

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="Input CSV with the same feature units as data/hour.csv")
    parser.add_argument("--output", help="Optional path for the predictions CSV")
    args = parser.parse_args()
    try:
        hourly = pd.read_csv(args.csv)
        model = json.loads((ROOT / "results/model.json").read_text())
        predicted = predict(hourly, model)
        if "dteday" in hourly:
            dates = pd.to_datetime(hourly.dteday)
            if (dates < "2011-01-01").any() or (dates > "2012-12-31").any():
                print("Warning: dates are outside the 2011-2012 study; extrapolation is unvalidated.", file=sys.stderr)
        output = hourly[["dteday", "hr"]].copy()
        output["expected_rentals"] = predicted.round(1)
        if args.output:
            output.to_csv(args.output, index=False)
        else:
            print(output.to_csv(index=False), end="")
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))
