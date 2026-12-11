# ORG-001: locate the shared layout helper from any working directory.
from pathlib import Path as _LayoutPath
import sys as _layout_sys
_layout_root = next(p for p in _LayoutPath(__file__).resolve().parents
                    if (p / "project_state.yaml").is_file())
_layout_sys.path.insert(0, str(_layout_root / "current" / "tools"))
from project_layout import (data_directory as _data_directory,
                            model_directory as _model_directory,
                            raw_directory as _raw_directory,
                            resolve_data_path as _resolve_data,
                            resolve_model_path as _resolve_model)


import os
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v3')

FEATURES = ["mV", "mA", "mW", "rpm"]

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_normal_v3.csv"), version='v3')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_normal_v3.csv"), version='v3')
)

# Khong doc Test V3 tai buoc nay

SCENARIOS = [
    "normal_light_load",
    "normal_medium_load",
    "normal_heavy_load"
]

rows = []

print("\n=== SESSION SHIFT V3 ===")

for scenario in SCENARIOS:

    a = train[train["scenario"] == scenario]
    b = val[val["scenario"] == scenario]

    for feature in FEATURES:
        train_mean = a[feature].mean()
        train_std = a[feature].std()
        val_mean = b[feature].mean()

        shift = (
            (val_mean - train_mean) / train_std
            if train_std > 0 else np.nan
        )

        low = a[feature].quantile(0.01)
        high = a[feature].quantile(0.99)

        outside = (
            (b[feature] < low) |
            (b[feature] > high)
        ).mean() * 100

        rows.append({
            "scenario": scenario,
            "feature": feature,
            "train_mean": train_mean,
            "val_mean": val_mean,
            "shift_sigma": shift,
            "outside_pct": outside
        })

result = pd.DataFrame(rows)

print(result.round(3).to_string(index=False))

print("\n=== TONG HOP THEO SCENARIO ===")

summary = result.groupby("scenario").agg(
    max_abs_shift=(
        "shift_sigma",
        lambda x: x.abs().max()
    ),
    max_outside_pct=("outside_pct", "max")
)

print(summary.round(2))

print("\n=== KIEM TRA ===")

passed = (
    len(train) == 9000
    and len(val) == 9000
    and len(result) == 12
    and np.isfinite(
        result.select_dtypes(include="number")
    ).all().all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
