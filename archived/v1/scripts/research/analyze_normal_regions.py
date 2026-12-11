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
DATA_DIR = _data_directory('v1')
MODEL_DIR = _model_directory('v1')

FEATURES = ["mV", "mA", "mW", "rpm"]

df = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation.csv"), version='v1')
)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler.pkl"), version='v1')
)

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v1.pkl"), version='v1')
)

stall = df[
    (df["scenario"] == "anomaly_stall") &
    (df["label"] == 0)
].copy()

X = scaler.transform(stall[FEATURES])

stall["pred"] = np.where(
    model.predict(X) == -1, 1, 0
)

# Phan vung tham khao theo dong dien
# Khong thay doi label hoac du lieu goc
conditions = [
    stall["mA"] < 200,
    (stall["mA"] >= 200) & (stall["mA"] < 400),
    (stall["mA"] >= 400) & (stall["mA"] <= 550),
    stall["mA"] > 550
]

names = [
    "low_current",
    "medium_current",
    "heavy_current",
    "high_current"
]

stall["region"] = np.select(
    conditions, names, default="unknown"
)

print("\n=== PHAN BO NORMAL TRONG STALL ===")
print(stall["region"].value_counts())

print("\n=== THONG KE TUNG VUNG ===")

print(
    stall.groupby("region")[
        ["mA", "rpm", "mV", "mW"]
    ].agg(["mean", "min", "max"]).round(2)
)

print("\n=== CANH BAO SAI THEO VUNG ===")

for name, group in stall.groupby("region"):
    fp = int(group["pred"].sum())

    print(f"\n{name}")
    print("So mau:", len(group))
    print("False Positive:", fp)
    print(
        "FPR:",
        f"{fp/len(group)*100:.2f}%"
    )

print("\n=== KIEM TRA ===")
print("Tong Normal stall:", len(stall))
print("Tong FP:", int(stall["pred"].sum()))

passed = (
    len(stall) == 370
    and int(stall["pred"].sum()) == 368
)

print("KET QUA:", "PASS" if passed else "FAIL")
