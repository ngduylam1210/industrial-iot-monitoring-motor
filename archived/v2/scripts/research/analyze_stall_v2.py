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

stall = val[
    val["scenario"] == "anomaly_stall"
].copy().sort_values("ms")

X = scaler.transform(stall[FEATURES])

stall["score"] = model.decision_function(X)
stall["pred"] = (model.predict(X) == -1).astype(int)

print("\n=== PHAN TICH THEO KHOANG THOI GIAN ===")

# Phan tich tung khoang 5 giay
stall["window"] = (stall["ms"] // 5000).astype(int)

for window, group in stall.groupby("window"):
    normal = group[group["label"] == 0]
    anomaly = group[group["label"] == 1]

    fp = int(normal["pred"].sum())
    tp = int(anomaly["pred"].sum())

    print(f"\n{window*5:02d}-{(window+1)*5:02d}s")
    print("Normal:", len(normal))
    print("FP:", fp)
    print("Anomaly:", len(anomaly))
    print("TP:", tp)
    print("Mean mA:", round(group["mA"].mean(), 2))
    print("Mean rpm:", round(group["rpm"].mean(), 2))

print("\n=== PHAN TICH VUNG DONG DIEN ===")

normal = stall[stall["label"] == 0].copy()

bins = [-np.inf, 200, 400, 550, np.inf]
names = ["light", "medium", "heavy", "high"]

normal["region"] = pd.cut(
    normal["mA"],
    bins=bins,
    labels=names,
    right=False
)

for name, group in normal.groupby(
    "region", observed=True
):
    print(f"\n{name}")
    print("So mau:", len(group))
    print("FP:", int(group["pred"].sum()))
    print("Mean mA:", round(group["mA"].mean(), 2))
    print("Mean rpm:", round(group["rpm"].mean(), 2))
    print("Mean score:", round(group["score"].mean(), 6))

print("\n=== KIEM TRA ===")

fp_total = int(
    ((stall["label"] == 0) &
     (stall["pred"] == 1)).sum()
)

tp_total = int(
    ((stall["label"] == 1) &
     (stall["pred"] == 1)).sum()
)

print("Tong FP:", fp_total)
print("Tong TP:", tp_total)

passed = (
    len(stall) == 400
    and fp_total == 293
    and tp_total == 30
)

print("KET QUA:", "PASS" if passed else "FAIL")
