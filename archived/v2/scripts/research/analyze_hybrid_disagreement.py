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
val["score"] = model.decision_function(X)

val["ai"] = (val["score"] < THRESHOLD).astype(int)

stall_rule = (
    (val["mA"] > 900) &
    (val["rpm"] < 30)
)

overload_rule = (
    val["mA"].between(600, 700) &
    val["rpm"].between(60, 70)
)

val["rule"] = (
    stall_rule | overload_rule
).astype(int)

# Chi lay cac truong hop AI canh bao, Rule khong
disagreement = val[
    (val["ai"] == 1) &
    (val["rule"] == 0)
].copy()

print("\n=== AI ONLY DISAGREEMENT ===")
print("So mau:", len(disagreement))

print("\n=== THEO SCENARIO ===")
print(disagreement["scenario"].value_counts())

print("\n=== THONG KE TIN HIEU ===")
print(
    disagreement[FEATURES]
    .agg(["mean", "min", "max"])
    .round(2)
)

print("\n=== THEO VUNG DONG DIEN ===")

bins = [-np.inf, 200, 400, 550, np.inf]
labels = ["light", "medium", "heavy", "high"]

disagreement["region"] = pd.cut(
    disagreement["mA"],
    bins=bins,
    labels=labels,
    right=False
)

print(disagreement["region"].value_counts())

print("\n=== THEO NHAN THUC TE ===")
print(disagreement["label"].value_counts())

print("\n=== KIEM TRA ===")

passed = (
    len(disagreement) == 84
    and disagreement["label"].eq(0).all()
    and np.isfinite(
        disagreement[FEATURES].to_numpy()
    ).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
