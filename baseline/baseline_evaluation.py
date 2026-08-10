"""Evaluate simple time-series baselines for charging demand."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_DIR = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PROJECT_DIR / "dataset" / "ev_charging_data_final_fixed.csv")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR / "outputs" / "baseline")
    parser.add_argument("--test-size", type=int, default=22)
    parser.add_argument("--future-steps", type=int, default=120)
    return parser.parse_args()


def metrics(actual: np.ndarray, prediction: np.ndarray) -> dict[str, float]:
    return {
        "RMSE": float(mean_squared_error(actual, prediction) ** 0.5),
        "MAE": float(mean_absolute_error(actual, prediction)),
    }


def main() -> None:
    args = parse_args()
    frame = pd.read_csv(args.data, parse_dates=["Date"]).sort_values("Date").reset_index(drop=True)
    if "charging_demand" not in frame:
        raise ValueError("Missing required column: charging_demand")
    if not 0 < args.test_size < len(frame):
        raise ValueError("--test-size must be between 1 and the number of rows minus 1.")

    frame["month_index"] = np.arange(len(frame))
    train, test = frame.iloc[:-args.test_size], frame.iloc[-args.test_size:]
    actual = test["charging_demand"].to_numpy()
    predictions: dict[str, np.ndarray] = {
        "Persistence": np.repeat(train["charging_demand"].iloc[-1], len(test))
    }
    linear = LinearRegression().fit(train[["month_index"]], train["charging_demand"])
    predictions["Linear regression"] = linear.predict(test[["month_index"]])

    results = pd.DataFrame([
        {"Model": name, **metrics(actual, prediction)}
        for name, prediction in predictions.items()
    ])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.output_dir / "metrics.csv", index=False)
    pd.DataFrame({"Date": test["Date"], "actual": actual, **predictions}).to_csv(
        args.output_dir / "validation_predictions.csv", index=False
    )

    full_model = LinearRegression().fit(frame[["month_index"]], frame["charging_demand"])
    future_index = np.arange(len(frame), len(frame) + args.future_steps)
    future = full_model.predict(pd.DataFrame({"month_index": future_index}))
    start_date = frame["Date"].iloc[-1] + pd.offsets.MonthEnd(1)
    pd.DataFrame({
        "Date": pd.date_range(start_date, periods=args.future_steps, freq="ME"),
        "prediction": future,
    }).to_csv(args.output_dir / "future_predictions.csv", index=False)

    plt.figure(figsize=(9, 5))
    plt.plot(test["Date"], actual, color="black", linewidth=2, label="Actual")
    for name, prediction in predictions.items():
        plt.plot(test["Date"], prediction, "--", label=name)
    plt.xlabel("Date")
    plt.ylabel("Charging demand")
    plt.title("Baseline validation performance")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(args.output_dir / "validation_plot.png", dpi=200)
    plt.close()

    print(results.to_string(index=False))
    print(f"Outputs: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
