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

from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, classification_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

FEATURES = ["mV", "mA", "mW", "rpm"]

# 1. Doc du lieu V2
train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

assert train["label"].eq(0).all()

# 2. Tai scaler V2
scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

X_train = scaler.transform(train[FEATURES])
X_val = scaler.transform(val[FEATURES])

# 3. Huan luyen
model = IsolationForest(
    n_estimators=200,
    max_samples="auto",
    contamination=0.01,
    random_state=42,
    n_jobs=-1
)

print("\n=== HUAN LUYEN ISOLATION FOREST V2 ===")

model.fit(X_train)

print("Huan luyen hoan thanh!")

# 4. Du doan
train_pred = (model.predict(X_train) == -1).astype(int)
val_pred = (model.predict(X_val) == -1).astype(int)

print("\n=== TRAIN ===")
print("Tong mau:", len(train_pred))
print("Canh bao:", int(train_pred.sum()))
print("Ty le:", f"{train_pred.mean()*100:.2f}%")

print("\n=== VALIDATION CONFUSION MATRIX ===")

cm = confusion_matrix(
    val["label"],
    val_pred,
    labels=[0, 1]
)

print(cm)

print("\n=== CLASSIFICATION REPORT ===")

print(classification_report(
    val["label"],
    val_pred,
    labels=[0, 1],
    target_names=["Normal", "Anomaly"],
    zero_division=0
))

# 5. Phan tich theo scenario
result = val[["scenario", "label"]].copy()
result["pred"] = val_pred

print("\n=== KET QUA THEO SCENARIO ===")

for name, group in result.groupby("scenario"):
    tn, fp, fn, tp = confusion_matrix(
        group["label"],
        group["pred"],
        labels=[0, 1]
    ).ravel()

    print(f"\n{name}")
    print(f"TN={tn}, FP={fp}, FN={fn}, TP={tp}")

    if tn + fp > 0:
        print(f"FPR: {fp/(tn+fp)*100:.2f}%")

    if tp + fn > 0:
        print(f"Recall: {tp/(tp+fn)*100:.2f}%")

# 6. Luu model
MODEL_FILE = os.path.join(
    MODEL_DIR, "isolation_forest_v2.pkl"
)

joblib.dump(model, MODEL_FILE)

print("\n=== KIEM TRA ===")

passed = (
    len(model.estimators_) == 200
    and len(train_pred) == 18000
    and len(val_pred) == 7900
    and np.isfinite(
        model.decision_function(X_val)
    ).all()
    and os.path.isfile(MODEL_FILE)
)

print("Model saved:", MODEL_FILE)
print("KET QUA:", "PASS" if passed else "FAIL")
