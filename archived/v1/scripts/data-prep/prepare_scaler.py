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
DATA_DIR = _data_directory('v1')
MODEL_DIR = _model_directory('v1')

os.makedirs(MODEL_DIR, exist_ok=True)

FEATURES = ["mV", "mA", "mW", "rpm"]

train = pd.read_csv(_resolve_data(os.path.join(DATA_DIR, "train.csv"), version='v1'))
val = pd.read_csv(_resolve_data(os.path.join(DATA_DIR, "validation.csv"), version='v1'))
test = pd.read_csv(_resolve_data(os.path.join(DATA_DIR, "test.csv"), version='v1'))

# Lay dung 4 truong tin hieu
X_train = train[FEATURES]
X_val = val[FEATURES]
X_test = test[FEATURES]

# Chi hoc thong so tu TRAIN
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)

# Validation va Test chi transform
X_val_scaled = scaler.transform(X_val)
X_test_scaled = scaler.transform(X_test)

# Luu scaler cho qua trinh suy luan
joblib.dump(
    scaler,
    os.path.join(MODEL_DIR, "scaler.pkl")
)

print("\n=== THONG SO SCALER ===")
for name, mean, std in zip(
    FEATURES, scaler.mean_, scaler.scale_
):
    print(f"{name}: mean={mean:.6f}, scale={std:.6f}")

print("\n=== KIEM TRA TRAIN SAU CHUAN HOA ===")
print("Mean:", np.round(X_train_scaled.mean(axis=0), 6))
print("Std :", np.round(X_train_scaled.std(axis=0), 6))

print("\n=== SO MAU ===")
print("Train:", X_train_scaled.shape)
print("Validation:", X_val_scaled.shape)
print("Test:", X_test_scaled.shape)

print("\n=== KIEM TRA ===")

passed = (
    X_train_scaled.shape == (6000, 4)
    and X_val_scaled.shape == (4900, 4)
    and X_test_scaled.shape == (4700, 4)
    and np.allclose(X_train_scaled.mean(axis=0), 0, atol=1e-10)
    and np.allclose(X_train_scaled.std(axis=0), 1, atol=1e-10)
    and np.isfinite(X_train_scaled).all()
    and np.isfinite(X_val_scaled).all()
    and np.isfinite(X_test_scaled).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
