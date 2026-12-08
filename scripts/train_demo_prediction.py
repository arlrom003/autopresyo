"""Train a small, reproducible asking-price candidate on real listing observations."""

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "facebook"
SOURCE = DATA / "listings-demo.json"
OUT = ROOT / "dashboard" / "model.json"
WEB_OUT = ROOT / "web" / "public" / "prediction-model.json"
ALPHA = 1.0
REFERENCE_YEAR = 2018


def family(row):
    make = row["make"]
    model = (row["model"] or "").lower()
    for name in ("Vios", "Fortuner", "Innova", "Montero", "Xpander", "Swift", "Trailblazer"):
        if name.lower() in model:
            return f"{make} {name}"
    return None


def fit(rows, families):
    matrix = []
    targets = []
    for row in rows:
        columns = [1.0, (row["year"] - REFERENCE_YEAR) / 5.0]
        columns += [1.0 if family(row) == name else 0.0 for name in families]
        matrix.append(columns)
        targets.append(np.log(row["asking_price_centavos"] / 100))
    x = np.asarray(matrix, dtype=float)
    y = np.asarray(targets, dtype=float)
    penalty = np.diag([0.0, ALPHA] + [ALPHA] * len(families))
    return np.linalg.solve(x.T @ x + penalty, x.T @ y)


def predict(coef, row, families):
    columns = [1.0, (row["year"] - REFERENCE_YEAR) / 5.0]
    columns += [1.0 if family(row) == name else 0.0 for name in families]
    return float(np.exp(np.asarray(columns) @ coef))


def main():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))
    counts = Counter(family(row) for row in rows if row["year"])
    families = sorted(name for name, count in counts.items() if name and count >= 2)
    eligible = [row for row in rows if family(row) in families and row["year"]]
    if len(eligible) < 10:
        raise ValueError("Fewer than ten training observations")

    errors = []
    errors_by_family = {name: [] for name in families}
    baseline_errors = []
    for index, held_out in enumerate(eligible):
        training = eligible[:index] + eligible[index + 1:]
        coefficients = fit(training, families)
        actual = held_out["asking_price_centavos"] / 100
        error = abs(predict(coefficients, held_out, families) - actual)
        errors.append(error)
        errors_by_family[family(held_out)].append(error)
        baseline_errors.append(abs(float(np.median([row["asking_price_centavos"] / 100 for row in training])) - actual))

    coefficients = fit(eligible, families)
    family_support = {}
    for name in families:
        years = [row["year"] for row in eligible if family(row) == name]
        family_support[name] = {"count": len(years), "min_year": min(years), "max_year": max(years)}
    artifact = {
        "schema_version": 1,
        "model_version": "demo-ridge-log-2026-12-08-v3",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "target": "PHP seller asking price",
        "source_dataset": "facebook-public-sample-2026-12-08-v6",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "algorithm": "ridge regression on log asking price with vehicle family and year",
        "alpha": ALPHA,
        "reference_year": REFERENCE_YEAR,
        "families": family_support,
        "family_order": families,
        "coefficients": [float(value) for value in coefficients],
        "training_rows": len(eligible),
        "total_accepted_rows": len(rows),
        "validation": {
            "method": "leave-one-observation-out; descriptive only, no separate final holdout",
            "mae_php": round(float(np.mean(errors))),
            "median_baseline_mae_php": round(float(np.mean(baseline_errors))),
            "median_absolute_error_php": round(float(np.median(errors))),
            "validation_rows": len(eligible),
            "family_mae_php": {name: round(float(np.mean(values))) for name, values in errors_by_family.items()}
        },
        "supported_inputs": "Only listed families and their observed year ranges. Trim, mileage, location, and seller claims are not used.",
        "limitations": "Small convenience sample; repeated seller vehicles may remain unidentified. No calibrated interval, sale-price target, or production approval."
    }
    encoded = json.dumps(artifact, indent=2) + "\n"
    OUT.write_text(encoded, encoding="utf-8")
    WEB_OUT.parent.mkdir(parents=True, exist_ok=True)
    WEB_OUT.write_text(encoded, encoding="utf-8")
    print(json.dumps({"families": family_support, "validation": artifact["validation"]}, indent=2))


if __name__ == "__main__":
    main()
