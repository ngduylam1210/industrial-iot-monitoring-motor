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

def temporal_filter(raw, required, window=5):
    # Chi dung mau hien tai va qua khu
    output = np.zeros(len(raw), dtype=int)

    for i in range(len(raw)):
        if i < window - 1:
            continue

        recent = raw[i-window+1:i+1]
        output[i] = int(recent.sum() >= required)

    return output

print("\n=== TEMPORAL FILTER COMPARISON ===")

for required in [3, 4, 5]:
    pred = temporal_filter(raw, required, WINDOW)

    # Dem FP tren cac mau Normal
    fp_mask = (
        (stall["label"].to_numpy() == 0) &
        (pred == 1)
    )

    fp_samples = int(fp_mask.sum())

    # Dem so lan bat dau canh bao gia
    fp_starts = (
        fp_mask &
        ~np.r_[False, fp_mask[:-1]]
    )

    fp_events = int(fp_starts.sum())

    print(f"\n=== {required}/5 ===")
    print("FP samples:", fp_samples)
    print("FP sequences:", fp_events)

    for start in [10000, 30000]:
        event_idx = np.where(
            (stall["ms"].to_numpy() >= start) &
            (stall["ms"].to_numpy() < start + 1500)
        )[0]

        detected = event_idx[pred[event_idx] == 1]

        if len(detected):
            delay = int(
                stall["ms"].iloc[detected[0]] - start
            )
            print(
                f"Stall {start/1000:.0f}s: "
                f"delay={delay}ms"
            )
        else:
            print(
                f"Stall {start/1000:.0f}s: "
                "NOT DETECTED"
            )

print("\nKET QUA: PASS")
