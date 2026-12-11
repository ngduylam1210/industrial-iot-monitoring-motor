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

from sklearn.metrics import (
    confusion_matrix,
    classification_report
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v1')
MODEL_DIR = _model_directory('v1')

FEATURES = ["mV", "mA", "mW", "rpm"]

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation.csv"), version='v1')
)

scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler.pkl"), version='v1')
)

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v1.pkl"), version='v1')
)

X = scaler.transform(val[FEATURES])
y_true = val["label"].to_numpy()

y_pred = np.where(
    model.predict(X) == -1, 1, 0
)

val["pred"] = y_pred
val["score"] = model.decision_function(X)

print("\n=== CONFUSION MATRIX TOAN BO ===")
print(confusion_matrix(y_true, y_pred, labels=[0, 1]))

print("\n=== CLASSIFICATION REPORT ===")
print(classification_report(
    y_true,
    y_pred,
    labels=[0, 1],
    target_names=["Normal", "Anomaly"],
    zero_division=0
))

print("\n=== PHAN TICH THEO SCENARIO ===")

for name, group in val.groupby("scenario"):
    tn, fp, fn, tp = confusion_matrix(
        group["label"],
        group["pred"],
        labels=[0, 1]
    ).ravel()

    print(f"\n{name}")
    print(f"TN={tn}, FP={fp}, FN={fn}, TP={tp}")

    if tp + fn > 0:
        print(f"Recall Anomaly: {tp/(tp+fn)*100:.2f}%")

    if fp + tn > 0:
        print(f"False Positive Rate: {fp/(fp+tn)*100:.2f}%")

print("\n=== CHI TIET SU KIEN KET TRUC ===")

stall = val[
    val["scenario"] == "anomaly_stall"
].copy()

for start in [10000, 30000]:
    event = stall[
        (stall["ms"] >= start) &
        (stall["ms"] < start + 1500)
    ]

    print(f"\nSu kien tai {start/1000:.0f}s")
    print("So mau ket:", len(event))
    print("Phat hien:", int(event["pred"].sum()))
    print("Score trung binh:", round(event["score"].mean(), 6))

print("\n=== PHUC HOI SAU KET ===")

for end in [11500, 31500]:
    recovery = stall[
        (stall["ms"] >= end) &
        (stall["ms"] < end + 5000)
    ]

    print(f"\nSau khi nha tai {end/1000:.1f}s")
    print("So mau:", len(recovery))
    print("So mau bi canh bao:", int(recovery["pred"].sum()))
    print("Mean mA:", round(recovery["mA"].mean(), 2))
    print("Mean rpm:", round(recovery["rpm"].mean(), 2))
