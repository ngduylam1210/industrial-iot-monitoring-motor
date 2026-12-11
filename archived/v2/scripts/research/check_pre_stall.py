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
import pandas as pd
import numpy as np
import joblib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

FEATURES = ["mV", "mA", "mW", "rpm"]

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

light = train[
    train["scenario"] == "normal_light_load"
].copy()

# Chi lay 0-10 giay truoc lan ket dau
pre_stall = val[
    (val["scenario"] == "anomaly_stall") &
    (val["ms"] >= 0) &
    (val["ms"] < 10000) &
    (val["label"] == 0)
].copy().sort_values("ms")

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v2.pkl"), version='v2')
)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

X = scaler.transform(pre_stall[FEATURES])
pre_stall["pred"] = (model.predict(X) == -1).astype(int)

print("\n=== TRUOC LAN KET DAU ===")
print("So mau:", len(pre_stall))
print("So canh bao sai:", int(pre_stall["pred"].sum()))
print("FPR:", round(pre_stall["pred"].mean()*100, 2), "%")

print("\n=== SO SANH DAC TRUNG ===")

for feature in FEATURES:
    mu = light[feature].mean()
    sigma = light[feature].std()
    observed = pre_stall[feature].mean()

    shift = (observed - mu) / sigma

    print(
        f"{feature}: "
        f"Train={mu:.2f}, "
        f"PreStall={observed:.2f}, "
        f"Shift={shift:.2f} sigma"
    )

print("\n=== PHAN TICH TUNG 5 GIAY ===")

for start in [0, 5000]:
    group = pre_stall[
        (pre_stall["ms"] >= start) &
        (pre_stall["ms"] < start + 5000)
    ]

    print(f"\n{start/1000:.0f}-{(start+5000)/1000:.0f}s")
    print("FP:", int(group["pred"].sum()))
    print("Mean mA:", round(group["mA"].mean(), 2))
    print("Mean rpm:", round(group["rpm"].mean(), 2))
    print("Mean mV:", round(group["mV"].mean(), 2))

print("\n=== KIEM TRA ===")

passed = (
    len(pre_stall) == 100
    and pre_stall["label"].eq(0).all()
    and pre_stall["ms"].is_monotonic_increasing
    and pre_stall["ms"].diff().dropna().eq(100).all()
    and np.isfinite(X).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
