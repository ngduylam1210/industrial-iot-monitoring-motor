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
import joblib

from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

os.makedirs(MODEL_DIR, exist_ok=True)

FEATURES = ["mV", "mA", "mW", "rpm"]

# 1. Doc du lieu V2
train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

test = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "test_v2.csv"), version='v2')
)

# 2. Kiem tra Train chi co Normal
assert train["label"].eq(0).all()

# 3. Chi fit scaler tren Train
scaler = StandardScaler()

X_train = scaler.fit_transform(
    train[FEATURES]
)

# Validation va Test chi transform
X_val = scaler.transform(
    val[FEATURES]
)

X_test = scaler.transform(
    test[FEATURES]
)

# 4. Luu scaler V2, khong ghi de V1
SCALER_FILE = os.path.join(
    MODEL_DIR, "scaler_v2.pkl"
)

joblib.dump(scaler, SCALER_FILE)

# 5. In thong so
print("\n=== THONG SO SCALER V2 ===")

for name, mean, scale in zip(
    FEATURES, scaler.mean_, scaler.scale_
):
    print(
        f"{name}: mean={mean:.6f}, "
        f"scale={scale:.6f}"
    )

print("\n=== TRAIN SAU CHUAN HOA ===")

print(
    "Mean:",
    np.round(X_train.mean(axis=0), 6)
)

print(
    "Std:",
    np.round(X_train.std(axis=0), 6)
)

print("\n=== KICH THUOC DU LIEU ===")

print("Train:", X_train.shape)
print("Validation:", X_val.shape)
print("Test:", X_test.shape)

print("\n=== KIEM TRA ===")

passed = (
    X_train.shape == (18000, 4)
    and X_val.shape == (7900, 4)
    and X_test.shape == (7700, 4)
    and np.allclose(
        X_train.mean(axis=0), 0, atol=1e-10
    )
    and np.allclose(
        X_train.std(axis=0), 1, atol=1e-10
    )
    and np.isfinite(X_train).all()
    and np.isfinite(X_val).all()
    and np.isfinite(X_test).all()
    and os.path.isfile(SCALER_FILE)
)

print("Scaler saved:", SCALER_FILE)
print(
    "KET QUA:",
    "PASS" if passed else "FAIL"
)
