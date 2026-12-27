"""Refit both arrival delay regressions: python -m service.train [--months 12] [--force]

Trains on the months before the newest one and tests on the newest one. Stops without
saving if there is no newer month, or if the error grew sharply. --force saves anyway.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from .data import (FEATURES, TAKEOFF_FEATURES, TARGET, arrived_late, latest_month, load_month,
                   month_before)

ARTIFACT = Path(__file__).parent / "artifacts" / "model.json"
# Busy or stormy months vary, so only a jump this large points to a problem.
MAX_ERROR_GROWTH = 1.5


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


def fit_takeoff(train, test):
    """Trained on every flight, because nobody knows at takeoff which ones will be late."""
    model = LinearRegression().fit(train[TAKEOFF_FEATURES], train[TARGET])
    predicted, actual = model.predict(test[TAKEOFF_FEATURES]), test[TARGET]
    return {
        "intercept": float(model.intercept_),
        "coefficients": dict(zip(TAKEOFF_FEATURES, map(float, model.coef_))),
        "metrics": {
            "r2": round(r2_score(actual, predicted), 4),
            "mae_minutes": round(mean_absolute_error(actual, predicted), 2),
            "accuracy_15_minutes_late": round(
                float(((predicted >= 15) == (actual >= 15)).mean()), 4),
        },
        "train_rows": len(train),
        "test_rows": len(test),
    }


def check_error(old, new):
    """Refuse a model whose average error jumped, which suggests the feed changed."""
    pairs = {"landed": (old, new), "takeoff": (old["takeoff"], new["takeoff"])}
    for name, (before, after) in pairs.items():
        was, now = before["metrics"]["mae_minutes"], after["metrics"]["mae_minutes"]
        if now > was * MAX_ERROR_GROWTH:
            raise SystemExit(f"Not saved: the {name} model's error went from {was} to {now} minutes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", type=int, default=12, help="training months")
    parser.add_argument("--force", action="store_true", help="save whatever the checks say")
    args = parser.parse_args()
    if args.months < 1:
        parser.error("--months must be at least 1")

    current = json.loads(ARTIFACT.read_text())
    newest = latest_month()
    if not args.force and current["test_period"] == "%d-%02d" % newest:
        print("Already trained through the newest month, %d-%02d" % newest)
        return
    test = load_month(*newest)
    months, frames = [], []
    month = newest
    for _ in range(args.months):
        month = month_before(*month)
        months.append(month)
        frames.append(load_month(*month))
    train = pd.concat(frames, ignore_index=True)

    late_train, late_test = arrived_late(train), arrived_late(test)
    artifact = fit(late_train, late_test) | {
        "takeoff": fit_takeoff(train, test),
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "BTS Reporting Carrier On-Time Performance",
        "train_period": ["%d-%02d" % months[-1], "%d-%02d" % months[0]],
        "test_period": "%d-%02d" % newest,
        "train_rows": len(late_train),
        "test_rows": len(late_test),
    }
    if not args.force:
        check_error(current, artifact)
    ARTIFACT.write_text(json.dumps(artifact, indent=2) + "\n")
    print(json.dumps(artifact, indent=2))


if __name__ == "__main__":
    main()
