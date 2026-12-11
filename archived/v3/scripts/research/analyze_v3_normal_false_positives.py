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

from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v3')

FEATURES = ["mA", "rpm"]

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_normal_v3.csv"), version='v3')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_normal_v3.csv"), version='v3')
)

assert train["label"].eq(0).all()
assert val["label"].eq(0).all()

scaler = StandardScaler()

X_train = scaler.fit_transform(train[FEATURES])
X_val = scaler.transform(val[FEATURES])

model = IsolationForest(
    n_estimators=200,
    max_samples="auto",
    contamination=0.01,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train)

val = val.copy()
val["score"] = model.decision_function(X_val)
val["pred"] = (val["score"] < 0).astype(int)

print("\n=== NORMAL V3 FALSE POSITIVES ===")

fp = val[val["pred"] == 1]

print("Total Normal:", len(val))
print("False Positives:", len(fp))
print("FPR:", round(len(fp) / len(val) * 100, 3), "%")

print("\n=== FALSE POSITIVES BY SCENARIO ===")

for scenario, group in val.groupby("scenario"):
    n = len(group)
    count = int(group["pred"].sum())

    print(
        scenario,
        "samples=", n,
        "FP=", count,
        "FPR=", round(count / n * 100, 3), "%"
    )

print("\n=== FALSE POSITIVE SIGNAL RANGES ===")

if len(fp):
    print(
        fp[FEATURES + ["score"]]
        .agg(["min", "mean", "max"])
        .round(4)
    )

print("\n=== FALSE POSITIVES BY CURRENT REGION ===")

bins = [0, 200, 400, 450, 475, 500, 550, np.inf]
labels = [
    "<200", "200-399", "400-449",
    "450-474", "475-499", "500-549", ">=550"
]

val["current_region"] = pd.cut(
    val["mA"],
    bins=bins,
    labels=labels,
    right=False
)

region = val.groupby(
    "current_region", observed=True
).agg(
    samples=("pred", "size"),
    false_positives=("pred", "sum")
)

region["fpr_pct"] = (
    region["false_positives"] /
    region["samples"] * 100
)

print(region.round(3).to_string())

print("\n=== KIEM TRA ===")

passed = (
    len(train) == 9000
    and len(val) == 9000
    and val["pred"].isin([0, 1]).all()
    and np.isfinite(val["score"]).all()
    and int(region["false_positives"].sum()) == len(fp)
)

print("KET QUA:", "PASS" if passed else "FAIL")
