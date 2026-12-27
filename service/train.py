"""Refit the arrival delay regression: python -m service.train [--months 12]

Trains on the months before the newest one and tests on the newest one.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from .data import FEATURES, TARGET, latest_month, load_month, month_before

ARTIFACT = Path(__file__).parent / "artifacts" / "model.json"


def fit(train, test):
    model = LinearRegression().fit(train[FEATURES], train[TARGET])
    predicted = model.predict(test[FEATURES])
    dep_only = LinearRegression().fit(train[["DepDelay"]], train[TARGET])
    return {
        "intercept": float(model.intercept_),
        "coefficients": dict(zip(FEATURES, map(float, model.coef_))),
        "metrics": {
            "r2": round(r2_score(test[TARGET], predicted), 4),
            "mae_minutes": round(mean_absolute_error(test[TARGET], predicted), 2),
            # What is achievable before landing, when the causes are not yet known.
            "r2_dep_delay_only": round(
                r2_score(test[TARGET], dep_only.predict(test[["DepDelay"]])), 4),
            "mae_minutes_dep_delay_only": round(
                mean_absolute_error(test[TARGET], dep_only.predict(test[["DepDelay"]])), 2),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", type=int, default=12, help="training months")
    args = parser.parse_args()
    if args.months < 1:
        parser.error("--months must be at least 1")

    newest = latest_month()
    test = load_month(*newest)
    months, frames = [], []
    month = newest
    for _ in range(args.months):
        month = month_before(*month)
        months.append(month)
        frames.append(load_month(*month))
    train = pd.concat(frames, ignore_index=True)

    artifact = fit(train, test) | {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "BTS Reporting Carrier On-Time Performance",
        "train_period": ["%d-%02d" % months[-1], "%d-%02d" % months[0]],
        "test_period": "%d-%02d" % newest,
        "train_rows": len(train),
        "test_rows": len(test),
    }
    ARTIFACT.write_text(json.dumps(artifact, indent=2) + "\n")
    print(json.dumps(artifact, indent=2))


if __name__ == "__main__":
    main()
