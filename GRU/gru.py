"""Train and evaluate the GRU charging-demand forecaster."""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import MinMaxScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FEATURES = ["charging_demand", "EV_count", "residential_load"]
PROJECT_DIR = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PROJECT_DIR / "dataset" / "ev_charging_data_final_fixed.csv")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR / "outputs" / "gru")
    parser.add_argument("--window-size", type=int, default=12)
    parser.add_argument("--validation-size", type=int, default=22)
    parser.add_argument("--future-steps", type=int, default=120)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def make_windows(values: np.ndarray, window_size: int) -> tuple[np.ndarray, np.ndarray]:
    if len(values) <= window_size:
        raise ValueError(f"Need more than {window_size} rows; received {len(values)}.")
    x = np.array([values[i : i + window_size] for i in range(len(values) - window_size)])
    y = values[window_size:, 0]
    return x, y


def inverse_target(values: np.ndarray, scaler: MinMaxScaler) -> np.ndarray:
    values = np.asarray(values).reshape(-1)
    placeholders = np.zeros((len(values), len(FEATURES)))
    placeholders[:, 0] = values
    return scaler.inverse_transform(placeholders)[:, 0]


def main() -> None:
    args = parse_args()
    if args.validation_size < 1:
        raise ValueError("--validation-size must be positive.")

    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    import tensorflow as tf
    from tensorflow.keras.callbacks import EarlyStopping
    from tensorflow.keras.layers import GRU, Dense, Input
    from tensorflow.keras.models import Sequential

    np.random.seed(args.seed)
    tf.random.set_seed(args.seed)

    frame = pd.read_csv(args.data)
    missing = set(FEATURES) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    values = frame[FEATURES].astype(float).to_numpy()
    train_end = len(values) - args.validation_size
    if train_end <= args.window_size:
        raise ValueError("Dataset is too short for the requested window and validation sizes.")

    # Fit only on training rows to prevent validation leakage.
    scaler = MinMaxScaler().fit(values[:train_end])
    scaled = scaler.transform(values)
    x_all, y_all = make_windows(scaled, args.window_size)
    x_train, x_val = x_all[:-args.validation_size], x_all[-args.validation_size:]
    y_train, y_val = y_all[:-args.validation_size], y_all[-args.validation_size:]

    model = Sequential([Input(shape=(args.window_size, len(FEATURES))), GRU(50), Dense(1)])
    model.compile(optimizer="adam", loss="mse")
    started = time.perf_counter()
    model.fit(
        x_train,
        y_train,
        epochs=args.epochs,
        batch_size=args.batch_size,
        validation_data=(x_val, y_val),
        callbacks=[EarlyStopping(patience=5, restore_best_weights=True)],
        verbose=1,
    )

    validation_scaled = model.predict(x_val, verbose=0).reshape(-1)
    validation = inverse_target(validation_scaled, scaler)
    actual = inverse_target(y_val, scaler)

    current = scaled[-args.window_size :].copy()
    future_scaled: list[float] = []
    for _ in range(args.future_steps):
        prediction = float(model.predict(current[None, ...], verbose=0)[0, 0])
        future_scaled.append(prediction)
        next_row = current[-1].copy()  # Hold unknown future covariates constant.
        next_row[0] = prediction
        current = np.vstack((current[1:], next_row))
    future = inverse_target(np.array(future_scaled), scaler)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"actual": actual, "prediction": validation}).to_csv(
        args.output_dir / "validation_predictions.csv", index=False
    )
    start_date = pd.to_datetime(frame["Date"].iloc[-1]) + pd.offsets.MonthEnd(1)
    pd.DataFrame({
        "Date": pd.date_range(start=start_date, periods=args.future_steps, freq="ME"),
        "prediction": future,
    }).to_csv(args.output_dir / "future_predictions.csv", index=False)

    plt.figure(figsize=(9, 5))
    plt.plot(actual, label="Actual")
    plt.plot(validation, label="GRU")
    plt.xlabel("Validation month")
    plt.ylabel("Charging demand")
    plt.title("GRU validation performance")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(args.output_dir / "validation_plot.png", dpi=200)
    plt.close()

    rmse = mean_squared_error(actual, validation) ** 0.5
    mae = mean_absolute_error(actual, validation)
    print(f"Training time: {time.perf_counter() - started:.2f}s")
    print(f"Validation RMSE: {rmse:.2f}; MAE: {mae:.2f}")
    print(f"Outputs: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
