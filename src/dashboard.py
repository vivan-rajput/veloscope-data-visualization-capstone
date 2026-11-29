"""Build a portable dashboard with aggregated, exposure-weighted hourly data."""
import json
from data import ROOT


def build(frame, audit, history, predictions):
    view = frame.assign(month=frame.dteday.dt.strftime("%Y-%m"))
    grouped = (view.groupby(["month", "hr", "workingday", "weathersit"])
               .agg(n=("cnt", "size"), cnt=("cnt", "sum"), casual=("casual", "sum"))
               .reset_index())
    payload = dict(rows=grouped.values.tolist(), runs=history, quality=audit)
    template = (ROOT / "src/dashboard_template.html").read_text()
    (ROOT / "Dashboard.html").write_text(template.replace("__DATA__", json.dumps(payload, separators=(",", ":"))))


if __name__ == "__main__":
    from run import run
    build(*run())
