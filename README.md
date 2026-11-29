# VeloScope - Reviewed capstone

An offline demand explorer and reproducible Python project for the AML001 Data Handling, Visualization & Feature Engineering capstone. It asks how rental demand changes across the day in Washington, DC, and how closely calendar and weather inputs can estimate demand in a later period.

**Project repository:** https://github.com/vivan-rajput/veloscope-data-visualization-capstone

This project includes a complete reproducible workflow, an offline dashboard, and a capstone report.

**Start here:** open `Dashboard.html` directly in a browser. Switch the year or weather category, compare workdays with days off, and expand the hourly data table. Read `Capstone-Report.pdf` for the design, results and testing.

## Run from the project folder

Python 3.10+ with NumPy and pandas. The full original hourly CSV is included, so a normal run needs no data download.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/run.py
python -m unittest discover -s tests -v
python src/predict.py data/example_hours.csv
```

On Windows use `.venv\Scripts\activate` to activate the environment. If the source CSV is missing, the pipeline downloads and verifies the official UCI archive. For an interactive walkthrough, open `Explore.ipynb` in this directory with a Jupyter kernel using the same environment.

## How the project works

1. `src/data.py` verifies the SHA-256 checksum, parses numeric and date fields, removes exact duplicates, and quarantines invalid, inconsistent or conflicting hours. It audits gaps without filling unrecorded hours with zeros.
2. `src/model.py` builds hour-of-day indicators, workday interactions, time trend and annual cycle. The weather model adds normalized weather data and time-of-day interactions. An explicit allowlist keeps rental totals, rider subtotals, and row IDs out of the inputs.
3. `src/run.py` compares an hourly median with two ridge regressions on a later validation period. It chooses the lowest validation MAE, refits the winner on the first two periods, then evaluates it on the last quarter. Negative rental estimates are clipped to zero. It writes the output tables and regenerates the dashboard.
4. `src/dashboard.py` aggregates trips and observed hours by calendar month, clock hour, day type and weather. The dashboard divides summed trips by summed observation counts after filtering. Empty groups display a dash. Severe weather has only three recorded hours across the entire dataset.
5. `src/predict.py` loads the portable JSON model and applies the same feature transform to a CSV. Supply dteday (YYYY-MM-DD), hr (0–23), workingday (0/1), weathersit (UCI categories 1–4), temp, hum and windspeed (UCI normalized units). Use forecast weather for prospective scenarios. The included example contains only predictor columns.

## Project outputs

| File or folder | Contents |
| --- | --- |
| data/hour.csv and data/UCI-Readme.txt | Original snapshot and publisher’s dictionary |
| data/example_hours.csv | 24 unlabeled input examples for inference |
| results/quality.json and rejected.csv | Coverage, validation counts and quarantined rows |
| results/clean_hours.csv.gz | Validated observations, sorted by time |
| results/ml_ready.csv.gz | Timestamp, split, numeric feature matrix and target_rentals. Scaling is fitted on the training period alone. Exclude timestamp, split and target_rentals from predictor columns. |
| results/experiments.csv and results/runs/ | Model, ridge penalty, metrics, split boundaries, sample sizes and source/code hashes. An identical code/data run reuses its snapshot. |
| results/model.json | Selected model with feature order, scaling parameters and coefficients fitted through September 2012 |
| results/test_predictions.csv | Timestamp, observed demand, both estimates and signed residual (observed minus predicted) |
| Explore.ipynb and Dashboard.html | Notebook walkthrough and standalone interactive dashboard |
| tests/test_workflow.py | Regression checks for data quality, time boundaries, leakage and model export |

## Results and interpretation

The dataset has 17,379 observed hours between 1 January 2011 and 31 December 2012. The final-quarter test contains 2,168 hours. Weather + calendar achieved MAE 61.27, RMSE 101.25 and R² 0.748. The hourly-median benchmark had MAE 97.71. Historical workdays peaked at 17:00 and days off peaked at 13:00.

Inputs use observed weather. Results measure retrospective hourly estimation. Network-wide counts cannot locate shortages at individual stations. December 24 at 08:00 shows how a holiday-adjacent workday can defeat a regular commute pattern.

## Source

Hadi Fanaee-T (2013), *Bike Sharing*, UCI Machine Learning Repository. [Dataset and DOI](https://doi.org/10.24432/C5W894) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See data/SOURCE.md for attribution of derived tables and charts.

## Improvements in this review

- Added strict prediction-input checks (required fields, dates, integer hours/categories, finite normalized values and weekend flags).
- Added a visible small-sample warning, monthly data table, CSV export, reset button and data-quality summary to the dashboard.
- Exported descriptive statistics, correlations, weather/hour profiles, monthly holdout errors and the largest individual errors.
- Expanded regression coverage to 13 tests, with output saved in `results/test_results.txt`.
- Included the PDF-building script and its optional dependencies. All report values are based on verified data and recorded runs.
- Saved executed notebook text outputs using the included sequential Python cell runner; this is not a claim of a Jupyter-kernel test.

```sh
python src/execute_notebook.py
python -m pip install -r requirements-report.txt
python src/build_report.py
```

`requirements-tested.txt` records the exact installed versions used for review. `requirements.txt` provides compatible ranges for the core workflow. Jupyter is optional and is needed only for its interactive notebook interface.

## Review checklist

1. Confirm that the bike-sharing theme is acceptable if the instructor assigned a specific theme.
2. Check the name, student ID, course and section on the report cover.
3. Open the dashboard, use the filters and read the model limitations.
4. Be able to explain why `casual` and `registered` are excluded, why splitting is chronological, and why missing hours are not zero demand.
5. The project repository is linked above. Its commits record the actual publication; no earlier development history is fabricated.
6. Zosima requires BOTH a PDF (maximum 25 MB) and the accessible project repository link.

## Review evidence

Desktop browser checks covered overall totals, the 2011 filter, severe-weather warning, monthly table, CSV export and reset. A dedicated mobile-device check was not performed during this revision. See `docs/browser-review.md` and the actual screenshot in `docs/dashboard-review.png`.
