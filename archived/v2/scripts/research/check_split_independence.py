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
DATA_DIR = _data_directory('v2')

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)
val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

FEATURES = ["mV", "mA", "mW", "rpm"]

SCENARIOS = [
    "normal_light_load",
    "normal_medium_load",
    "normal_heavy_load"
]

print("\n=== TRAIN VS VALIDATION ===")

all_pass = True

for scenario in SCENARIOS:
    a = train[train["scenario"] == scenario]
    b = val[val["scenario"] == scenario]

    # So sanh theo gia tri tin hieu, bo qua timestamp
    a_values = a[FEATURES].drop_duplicates()
    b_values = b[FEATURES].drop_duplicates()

    overlap = a_values.merge(
        b_values, on=FEATURES, how="inner"
    )

    print(f"\n=== {scenario} ===")
    print("Train:", len(a))
    print("Validation:", len(b))
    print("Unique Train:", len(a_values))
    print("Unique Validation:", len(b_values))
    print("Exact overlapping feature vectors:", len(overlap))

    print("\nMean shift theo do lech chuan Train:")

    for f in FEATURES:
        sigma = a[f].std()
        shift = (
            (b[f].mean() - a[f].mean()) / sigma
            if sigma > 0 else np.nan
        )
        print(f"{f}: {shift:.4f}")

    valid = (
        len(a) == 6000
        and len(b) == 1500
        and np.isfinite(a[FEATURES].to_numpy()).all()
        and np.isfinite(b[FEATURES].to_numpy()).all()
    )
    all_pass = all_pass and valid

print("\n=== KIEM TRA ===")
print("KET QUA:", "PASS" if all_pass else "FAIL")
