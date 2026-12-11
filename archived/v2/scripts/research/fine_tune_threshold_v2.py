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
scores = model.decision_function(X)

normal = val["label"].to_numpy() == 0
overload = (
    val["scenario"].to_numpy() == "anomaly_overload"
)
stall = (
    (val["scenario"].to_numpy() == "anomaly_stall")
    & (val["label"].to_numpy() == 1)
)

stall_normal = (
    (val["scenario"].to_numpy() == "anomaly_stall")
    & normal
)

stable_normal = (
    (val["scenario"].to_numpy() != "anomaly_stall")
    & normal
)

thresholds = np.linspace(-0.085, -0.060, 251)

rows = []

for threshold in thresholds:
    pred = scores < threshold

    rows.append({
        "threshold": threshold,
        "stable_fp": int(pred[stable_normal].sum()),
        "stall_normal_fp": int(pred[stall_normal].sum()),
        "stall_detected": int(pred[stall].sum()),
        "overload_detected": int(pred[overload].sum())
    })

result = pd.DataFrame(rows)

# Uu tien khong bo sot mau ket trong Validation
# va FPR tren normal on dinh bang 0
candidates = result[
    (result["stall_detected"] == 30) &
    (result["stable_fp"] == 0)
].copy()

print("\n=== KHOANG DIEM SCORE ===")
print("Min:", round(float(scores.min()), 8))
print("Max:", round(float(scores.max()), 8))
print("So score khac nhau:", len(np.unique(scores)))

print("\n=== TOP 10 NGUONG UNG VIEN ===")

if not candidates.empty:
    candidates = candidates.sort_values(
        by=[
            "overload_detected",
            "stall_normal_fp",
            "threshold"
        ],
        ascending=[False, True, True]
    )

    print(candidates.head(10).to_string(index=False))
else:
    print("Khong co nguong thoa dieu kien.")

print("\n=== KIEM TRA ===")
passed = (
    len(result) == 251
    and np.isfinite(scores).all()
    and not candidates.empty
)

print("KET QUA:", "PASS" if passed else "FAIL")

