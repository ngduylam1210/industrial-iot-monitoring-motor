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

from sklearn.metrics import confusion_matrix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

FEATURES = ["mV", "mA", "mW", "rpm"]
THRESHOLD = -0.0613

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v2.pkl"), version='v2')
)

# 1. Isolation Forest
X = scaler.transform(val[FEATURES])
score = model.decision_function(X)
ai = (score < THRESHOLD).astype(int)

# 2. Physical rules
stall_rule = (
    (val["mA"] > 900) &
    (val["rpm"] < 30)
)

overload_rule = (
    val["mA"].between(600, 700) &
    val["rpm"].between(60, 70)
)

rule = (stall_rule | overload_rule).astype(int).to_numpy()

# 3. Hybrid OR
hybrid = (ai | rule).astype(int)
y = val["label"].to_numpy()

print("\n=== VALIDATION HYBRID ===")

for name, pred in [
    ("RULE", rule),
    ("AI", ai),
    ("HYBRID", hybrid)
]:
    tn, fp, fn, tp = confusion_matrix(
        y, pred, labels=[0, 1]
    ).ravel()

    print(f"\n{name}")
    print(f"TN={tn}, FP={fp}, FN={fn}, TP={tp}")
    print(f"FPR={fp/(tn+fp)*100:.3f}%")
    print(f"Recall={tp/(tp+fn)*100:.3f}%")

print("\n=== DONG GOP RIENG ===")

only_ai = (ai == 1) & (rule == 0)
only_rule = (rule == 1) & (ai == 0)
both = (rule == 1) & (ai == 1)

for name, mask in [
    ("ONLY_AI", only_ai),
    ("ONLY_RULE", only_rule),
    ("BOTH", both)
]:
    print(f"\n{name}")
    print("Tong:", int(mask.sum()))
    print("Normal:", int(((y == 0) & mask).sum()))
    print("Anomaly:", int(((y == 1) & mask).sum()))

print("\n=== KIEM TRA ===")

passed = (
    len(val) == 7900
    and len(hybrid) == 7900
    and np.isfinite(score).all()
    and (hybrid >= ai).all()
    and (hybrid >= rule).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
