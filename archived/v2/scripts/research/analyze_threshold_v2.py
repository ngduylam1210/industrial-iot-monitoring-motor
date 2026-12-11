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
import joblib
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

FEATURES = ["mV", "mA", "mW", "rpm"]

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v2.pkl"), version='v2')
)

X = scaler.transform(val[FEATURES])

# Diem thap hon = bat thuong hon
val["score"] = model.decision_function(X)

thresholds = [
    -0.10, -0.08, -0.06,
    -0.04, -0.02, 0.00,
    0.02, 0.04
]

rows = []

for threshold in thresholds:
    pred = (val["score"] < threshold).astype(int)

    result = val.copy()
    result["pred"] = pred

    def rate(scenario, label):
        subset = result[
            (result["scenario"] == scenario) &
            (result["label"] == label)
        ]
        if len(subset) == 0:
            return np.nan
        return subset["pred"].mean() * 100

    stall_normal = rate("anomaly_stall", 0)
    stall_recall = rate("anomaly_stall", 1)
    overload_recall = rate("anomaly_overload", 1)

    stable = result[
        result["scenario"].isin([
            "normal_light_load",
            "normal_medium_load",
            "normal_heavy_load"
        ])
    ]

    stable_fpr = stable["pred"].mean() * 100

    rows.append({
        "threshold": threshold,
        "stable_FPR": stable_fpr,
        "stall_normal_FPR": stall_normal,
        "stall_recall": stall_recall,
        "overload_recall": overload_recall
    })

summary = pd.DataFrame(rows)

print("\n=== THRESHOLD ANALYSIS V2 ===")
print(summary.round(2).to_string(index=False))

print("\n=== SCORE DISTRIBUTION ===")

for name, group in val.groupby(
    ["scenario", "label"]
):
    print(
        name,
        "min:", round(group["score"].min(), 5),
        "median:", round(group["score"].median(), 5),
        "max:", round(group["score"].max(), 5)
    )

print("\n=== KIEM TRA ===")

passed = (
    len(summary) == len(thresholds)
    and summary.notna().all().all()
    and np.isfinite(val["score"]).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
