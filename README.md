# EV Charging Demand Forecasting

This project compares baseline, GRU, and LSTM approaches for monthly EV charging-demand forecasting.

## Structure

- `dataset/`: input CSV and prepared NumPy datasets
- `baseline/`: persistence and linear-regression baselines
- `GRU/`: reproducible GRU training and forecasting script
- `LSTM/`: exploratory notebook retained as an experiment record
- `outputs/`: generated metrics, predictions, and charts (created at runtime)

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

Run these commands from any directory; paths are resolved relative to the project:

```powershell
python baseline/baseline_evaluation.py
python GRU/gru.py
```

Use `--help` to see configurable dataset, output, split, and training options. Generated files are written below `outputs/`.

## Modeling note

Both workflows use the final 22 months as a chronological validation set. The GRU scaler is fitted on training rows only to avoid validation leakage. During recursive future forecasting, unknown `EV_count` and `residential_load` values are held at their latest observed values; scenario forecasts for those covariates would be preferable for production use.
