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
THRESHOLD = -0.0613

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)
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
ai = model.decision_function(X) < THRESHOLD

rule = (
    ((val["mA"] > 900) & (val["rpm"] < 30))
    |
    (val["mA"].between(600, 700)
     & val["rpm"].between(60, 70))
)

only_ai = val[ai & ~rule].copy()

light_train = train[
    train["scenario"] == "normal_light_load"
]

light_ai = only_ai[only_ai["mA"] < 200].copy()
high_ai = only_ai[only_ai["mA"] >= 550].copy()

print("\n=== AI ONLY ===")
print("Total:", len(only_ai))
print("Light:", len(light_ai))
print("High:", len(high_ai))

print("\n=== LIGHT AI OUTSIDE TRAIN QUANTILES ===")

flags = []

for feature in FEATURES:
    low = light_train[feature].quantile(0.01)
    high = light_train[feature].quantile(0.99)

    outside = (
        (light_ai[feature] < low)
        | (light_ai[feature] > high)
    )

    flags.append(outside.to_numpy())

    print(
        f"{feature}: "
        f"range=[{low:.2f}, {high:.2f}], "
        f"outside={int(outside.sum())}"
    )

matrix = np.column_stack(flags)
outside_count = matrix.sum(axis=1)

print("\n=== TONG HOP ===")
print("Outside >= 1 feature:",
      int((outside_count >= 1).sum()))
print("Outside >= 2 features:",
      int((outside_count >= 2).sum()))
print("Inside all ranges:",
      int((outside_count == 0).sum()))

print("\n=== MAU DONG CAO ===")
print(
    high_ai[
        ["ms", "mV", "mA", "mW", "rpm", "label"]
    ].to_string(index=False)
)

print("\n=== KIEM TRA ===")

passed = (
    len(only_ai) == 84
    and len(light_ai) == 83
    and len(high_ai) == 1
    and only_ai["label"].eq(0).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
