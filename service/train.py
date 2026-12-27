"""Refit both arrival delay regressions: python -m service.train [--months 12] [--force]

Trains on the months before the newest one and tests on the newest one. Stops without
saving if there is no newer month, if a month looks incomplete, or if the new model is
clearly worse than the current one or than a simple rule. --force saves anyway.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from .data import (FEATURES, ORIGINS, TAKEOFF_FEATURES, TARGET, arrived_late, latest_month,
                   load_month, month_before)

ARTIFACT = Path(__file__).parent / "artifacts" / "model.json"
# Busy or stormy months vary, so only a jump this large points to a problem.
MAX_ERROR_GROWTH = 1.5
# On the same flights, models trained a month apart differ by less than 1%.
MAX_ERROR_RATIO = 1.1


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
    # The simple rule to beat: both delays so far, less the time a flight typically makes up.
    made_up = (train["DepDelay"] + train["TaxiOut"] - train[TARGET]).median()
    simple = test["DepDelay"] + test["TaxiOut"] - made_up
    return {
        "intercept": float(model.intercept_),
        "coefficients": dict(zip(TAKEOFF_FEATURES, map(float, model.coef_))),
        "metrics": {
            "r2": round(r2_score(actual, predicted), 4),
            "mae_minutes": round(mean_absolute_error(actual, predicted), 2),
            "mae_minutes_simple_rule": round(mean_absolute_error(actual, simple), 2),
            "accuracy_15_minutes_late": round(
                float(((predicted >= 15) == (actual >= 15)).mean()), 4),
        },
        "train_rows": len(train),
        "test_rows": len(test),
    }


def check_months(months):
    """Refuse a month with far fewer flights than the others, or with an airport missing."""
    typical = pd.Series([len(flights) for flights in months.values()]).median()
    for (year, month), flights in months.items():
        missing = set(ORIGINS) - set(flights["Origin"])
        if missing or len(flights) < typical / 2:
            raise SystemExit(f"Not saved: {year}-{month:02d} looks incomplete, with {len(flights)} "
                             f"flights against a typical {typical:.0f}")


def mean_error(model, flights):
    predicted = model["intercept"] + sum(
        weight * flights[name] for name, weight in model["coefficients"].items())
    return mean_absolute_error(flights[TARGET], predicted)


def check_same_flights(old, new, test):
    """Refuse a model that is clearly worse than the current one, or than the simple rule."""
    pairs = {"landed": (old, new, arrived_late(test)),
             "takeoff": (old["takeoff"], new["takeoff"], test)}
    for name, (before, after, flights) in pairs.items():
        was, now = mean_error(before, flights), mean_error(after, flights)
        if now > was * MAX_ERROR_RATIO:
            raise SystemExit(f"Not saved: on the same flights, the new {name} model is off by "
                             f"{now:.2f} minutes and the current one by {was:.2f}")
    metrics = new["takeoff"]["metrics"]
    # In a stormy month, such as December 2022, a sound model can lose to the rule by 2%.
    if metrics["mae_minutes"] > metrics["mae_minutes_simple_rule"] * MAX_ERROR_RATIO:
        raise SystemExit("Not saved: the takeoff model is clearly worse than the simple rule")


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
    # BTS can withdraw a month, so the newest one may be older than the model.
    if not args.force and current["test_period"] >= "%d-%02d" % newest:
        print("Already tested on %s. The newest month is %d-%02d" % (current["test_period"], *newest))
        return
    test = load_month(*newest)
    months, frames = [], []
    month = newest
    for _ in range(args.months):
        month = month_before(*month)
        months.append(month)
        frames.append(load_month(*month))
    if not args.force:
        check_months({newest: test} | dict(zip(months, frames)))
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
        check_same_flights(current, artifact, test)
    ARTIFACT.write_text(json.dumps(artifact, indent=2) + "\n")
    print(json.dumps(artifact, indent=2))


if __name__ == "__main__":
    main()
