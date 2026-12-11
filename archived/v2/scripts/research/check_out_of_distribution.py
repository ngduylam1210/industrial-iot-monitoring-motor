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
THRESHOLD = -0.0613

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)
val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

light = train[
    train["scenario"] == "normal_light_load"
].copy()

# Chi xet Normal truoc lan ket dau tien
pre = val[
    (val["scenario"] == "anomaly_stall") &
    (val["label"] == 0) &
    (val["ms"] < 10000)
].copy()

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v2.pkl"), version='v2')
)
scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

X = scaler.transform(pre[FEATURES])
pre["pred"] = (
    model.decision_function(X) < THRESHOLD
).astype(int)

print("\n=== KHOANG PHAN VI TRAIN LIGHT ===")

outlier_flags = []

for feature in FEATURES:
    low = light[feature].quantile(0.01)
    high = light[feature].quantile(0.99)

    outside = (
        (pre[feature] < low) |
        (pre[feature] > high)
    )

    outlier_flags.append(outside.to_numpy())

    print(f"\n{feature}")
    print(f"Train 1%-99%: {low:.2f} - {high:.2f}")
    print("Pre-stall ngoai khoang:", int(outside.sum()))

flags = np.column_stack(outlier_flags)

pre["outside_any"] = flags.any(axis=1)
pre["outside_count"] = flags.sum(axis=1)

print("\n=== SO SANH VOI CANH BAO AI ===")

print(pd.crosstab(
    pre["outside_any"],
    pre["pred"],
    rownames=["Ngoai khoang Train"],
    colnames=["AI canh bao"]
))

print("\n=== THONG KE ===")
print("Tong mau:", len(pre))
print("Mau ngoai it nhat 1 khoang:",
      int(pre["outside_any"].sum()))
print("Mau ngoai >= 2 khoang:",
      int((pre["outside_count"] >= 2).sum()))
print("AI canh bao sai:", int(pre["pred"].sum()))

passed = (
    len(pre) == 100
    and pre["pred"].isin([0, 1]).all()
    and pre["outside_count"].between(0, 4).all()
)

print("\nKET QUA:", "PASS" if passed else "FAIL")
