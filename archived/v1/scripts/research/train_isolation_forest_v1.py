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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v1')
MODEL_DIR = _model_directory('v1')

os.makedirs(MODEL_DIR, exist_ok=True)

FEATURES = ["mV", "mA", "mW", "rpm"]

# 1. Doc du lieu
train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train.csv"), version='v1')
)
val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation.csv"), version='v1')
)

# 2. Tai scaler da huan luyen
scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler.pkl"), version='v1')
)

X_train = scaler.transform(train[FEATURES])
X_val = scaler.transform(val[FEATURES])

# 3. Chi train tren Normal
assert train["label"].eq(0).all()

model = IsolationForest(
    n_estimators=200,
    max_samples="auto",
    contamination=0.01,
    random_state=42,
    n_jobs=-1
)

print("\n=== BAT DAU HUAN LUYEN ===")

model.fit(X_train)

print("Huan luyen hoan thanh!")

# 4. Kiem tra diem bat thuong
# Diem thap hon = bat thuong hon
train_scores = model.decision_function(X_train)
val_scores = model.decision_function(X_val)

# 5. Du doan tren Train va Validation
train_pred = np.where(
    model.predict(X_train) == -1, 1, 0
)

val_pred = np.where(
    model.predict(X_val) == -1, 1, 0
)

print("\n=== KET QUA TRAIN ===")
print("Tong mau:", len(train_pred))
print("So mau bi canh bao:", int(train_pred.sum()))
print(
    "Ty le canh bao:",
    f"{train_pred.mean()*100:.2f}%"
)

print("\n=== KET QUA VALIDATION ===")

result = val[["scenario", "label"]].copy()
result["pred"] = val_pred
result["score"] = val_scores

for scenario, group in result.groupby("scenario"):
    correct = (group["label"] == group["pred"]).sum()

    print(f"\n{scenario}")
    print("So mau:", len(group))
    print("Du doan bat thuong:", int(group["pred"].sum()))
    print("Du doan dung:", int(correct))
    print(
        "Ty le dung:",
        f"{correct/len(group)*100:.2f}%"
    )

print("\n=== THONG KE SCORE ===")

print(
    result.groupby("scenario")["score"]
    .agg(["mean", "min", "max"])
)

# 6. Luu mo hinh
MODEL_FILE = os.path.join(
    MODEL_DIR, "isolation_forest_v1.pkl"
)

joblib.dump(model, MODEL_FILE)

print("\n=== KIEM TRA ===")
print("So cay:", len(model.estimators_))
print("Model saved:", os.path.isfile(MODEL_FILE))

passed = (
    len(model.estimators_) == 200
    and len(train_pred) == 6000
    and len(val_pred) == 4900
    and np.isfinite(train_scores).all()
    and np.isfinite(val_scores).all()
    and os.path.isfile(MODEL_FILE)
)

print("KET QUA:", "PASS" if passed else "FAIL")
