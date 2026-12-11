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
import joblib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

FEATURES = ["mV", "mA", "mW", "rpm"]

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

# Normal tai nhe trong Train
light = train[
    train["scenario"] == "normal_light_load"
].copy()

# Normal trong scenario ket truc cua Validation
stall_normal = val[
    (val["scenario"] == "anomaly_stall") &
    (val["label"] == 0)
].copy()

print("\n=== SO SANH PHAN BO ===")

rows = []

for feature in FEATURES:
    mean_train = light[feature].mean()
    std_train = light[feature].std()

    mean_stall = stall_normal[feature].mean()
    std_stall = stall_normal[feature].std()

    # Do lech trung binh theo STD cua tai nhe
    z_shift = (
        (mean_stall - mean_train) / std_train
        if std_train > 0 else np.nan
    )

    rows.append({
        "feature": feature,
        "train_mean": round(mean_train, 3),
        "train_std": round(std_train, 3),
        "stall_mean": round(mean_stall, 3),
        "stall_std": round(std_stall, 3),
        "mean_shift_z": round(z_shift, 3)
    })

result = pd.DataFrame(rows)

print(result.to_string(index=False))

print("\n=== DO LECH TUYET DOI ===")

result["abs_shift"] = result["mean_shift_z"].abs()

print(
    result.sort_values(
        "abs_shift", ascending=False
    )[["feature", "abs_shift"]].to_string(index=False)
)

print("\n=== KIEM TRA ===")

passed = (
    len(light) == 6000
    and len(stall_normal) == 370
    and np.isfinite(result["abs_shift"]).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")

