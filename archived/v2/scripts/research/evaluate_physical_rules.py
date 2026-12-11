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

from sklearn.metrics import (
    confusion_matrix,
    classification_report
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

# Quy tac thu nghiem tu thong so motor
stall_rule = (
    (val["mA"] > 900) &
    (val["rpm"] < 30)
)

overload_rule = (
    val["mA"].between(600, 700) &
    val["rpm"].between(60, 70)
)

pred = (stall_rule | overload_rule).astype(int)

print("\n=== CONFUSION MATRIX ===")
cm = confusion_matrix(
    val["label"], pred, labels=[0, 1]
)
print(cm)

print("\n=== CLASSIFICATION REPORT ===")
print(classification_report(
    val["label"],
    pred,
    labels=[0, 1],
    target_names=["Normal", "Anomaly"],
    zero_division=0
))

print("\n=== THEO SCENARIO ===")

result = val[["scenario", "label", "ms"]].copy()
result["pred"] = pred.to_numpy()

for name, group in result.groupby("scenario"):
    tn, fp, fn, tp = confusion_matrix(
        group["label"],
        group["pred"],
        labels=[0, 1]
    ).ravel()

    print(f"{name}: TN={tn}, FP={fp}, FN={fn}, TP={tp}")

print("\n=== DO TRE PHAT HIEN KET ===")

stall = result[
    result["scenario"] == "anomaly_stall"
].sort_values("ms")

for start in [10000, 30000]:
    event = stall[
        (stall["ms"] >= start) &
        (stall["ms"] < start + 1500)
    ]

    detected = event[event["pred"] == 1]

    if len(detected):
        delay = int(detected["ms"].iloc[0] - start)
        print(f"Stall {start/1000:.0f}s: {delay}ms")
    else:
        print(f"Stall {start/1000:.0f}s: NOT DETECTED")

print("\n=== KIEM TRA ===")

tn, fp, fn, tp = cm.ravel()

passed = (
    len(val) == 7900
    and tn + fp + fn + tp == 7900
    and pred.isin([0, 1]).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")

