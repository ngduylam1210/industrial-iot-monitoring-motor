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
WINDOW = 5
REQUIRED = 5
SAMPLE_MS = 100

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

stall = val[
    val["scenario"] == "anomaly_stall"
].copy().sort_values("ms").reset_index(drop=True)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v2.pkl"), version='v2')
)

X = scaler.transform(stall[FEATURES])

scores = model.decision_function(X)
raw = (scores < THRESHOLD).astype(int)

filtered = np.zeros(len(raw), dtype=int)

for i in range(WINDOW - 1, len(raw)):
    filtered[i] = int(
        raw[i-WINDOW+1:i+1].sum() >= REQUIRED
    )

stall["pred"] = filtered

# Chuoi canh bao gia tren cac mau Normal
fp = (
    (stall["label"].to_numpy() == 0) &
    (filtered == 1)
)

starts = fp & ~np.r_[False, fp[:-1]]
group_ids = np.cumsum(starts)

print("\n=== CHI TIET FALSE POSITIVE 5/5 ===")

rows = []

for group_id in np.unique(group_ids[fp]):
    idx = np.where(fp & (group_ids == group_id))[0]

    group = stall.iloc[idx]

    rows.append({
        "start_s": group["ms"].iloc[0] / 1000,
        "end_s": (
            group["ms"].iloc[-1] + SAMPLE_MS
        ) / 1000,
        "samples": len(group),
        "duration_ms": len(group) * SAMPLE_MS,
        "mean_mA": round(group["mA"].mean(), 2),
        "mean_rpm": round(group["rpm"].mean(), 2)
    })

result = pd.DataFrame(rows)

print(result.to_string(index=False))

print("\n=== TONG KET ===")
print("So chuoi FP:", len(result))
print("Tong mau FP:", int(fp.sum()))

if len(result):
    print(
        "FP dai nhat:",
        int(result["duration_ms"].max()),
        "ms"
    )

print("\n=== KIEM TRA ===")

passed = (
    len(stall) == 400
    and len(result) == 5
    and int(fp.sum()) == 15
)

print("KET QUA:", "PASS" if passed else "FAIL")
