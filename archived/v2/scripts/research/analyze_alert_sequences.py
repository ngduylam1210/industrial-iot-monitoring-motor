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
SAMPLE_MS = 100

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)
model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v2.pkl"), version='v2')
)

stall = val[
    val["scenario"] == "anomaly_stall"
].copy().sort_values("ms").reset_index(drop=True)

X = scaler.transform(stall[FEATURES])
stall["score"] = model.decision_function(X)
stall["pred"] = (stall["score"] < THRESHOLD).astype(int)

# False positive: label 0 nhung model bao 1
stall["fp"] = (
    (stall["label"] == 0) &
    (stall["pred"] == 1)
)

# Nhom cac chuoi FP lien tiep
fp_start = (
    stall["fp"] &
    ~stall["fp"].shift(fill_value=False)
)

stall["fp_group"] = fp_start.cumsum()

sequences = []

for _, group in stall[stall["fp"]].groupby("fp_group"):
    sequences.append({
        "start_s": group["ms"].iloc[0] / 1000,
        "end_s": (group["ms"].iloc[-1] + SAMPLE_MS) / 1000,
        "samples": len(group),
        "duration_ms": len(group) * SAMPLE_MS
    })

print("\n=== CAC CHUOI FALSE POSITIVE ===")

if sequences:
    seq_df = pd.DataFrame(sequences)
    print(seq_df.to_string(index=False))
else:
    print("Khong co chuoi FP.")

print("\n=== TONG KET FP ===")
print("Tong mau FP:", int(stall["fp"].sum()))
print("So chuoi FP:", len(sequences))

if sequences:
    print(
        "Chuoi FP dai nhat:",
        max(x["duration_ms"] for x in sequences),
        "ms"
    )

print("\n=== DO TRE PHAT HIEN KET ===")

for start in [10000, 30000]:
    event = stall[
        (stall["ms"] >= start) &
        (stall["ms"] < start + 1500)
    ]

    detected = event[event["pred"] == 1]

    if len(detected):
        delay = int(detected["ms"].iloc[0] - start)
        print(f"Ket tai {start/1000:.0f}s: delay={delay}ms")
    else:
        print(f"Ket tai {start/1000:.0f}s: KHONG PHAT HIEN")

print("\n=== KIEM TRA ===")

fp_total = int(stall["fp"].sum())
tp_total = int(
    ((stall["label"] == 1) &
     (stall["pred"] == 1)).sum()
)

passed = (
    len(stall) == 400
    and fp_total == 84
    and tp_total == 30
)

print("KET QUA:", "PASS" if passed else "FAIL")
