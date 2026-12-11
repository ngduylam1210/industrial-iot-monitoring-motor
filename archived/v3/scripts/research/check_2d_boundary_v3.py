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

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_normal_v3.csv"), version='v3')
)

FEATURES = ["mA", "rpm"]

# Tao luoi 16 x 16
currents = np.arange(450, 526, 5)
speeds = np.arange(65, 96, 2)

grid = pd.DataFrame(
    [(mA, rpm) for mA in currents for rpm in speeds],
    columns=FEATURES
)

# Train theo dung cau hinh V3
scaler = StandardScaler()
X_train = scaler.fit_transform(train[FEATURES])
X_grid = scaler.transform(grid[FEATURES])

model = IsolationForest(
    n_estimators=200,
    max_samples="auto",
    contamination=0.01,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train)

grid["score"] = model.decision_function(X_grid)
grid["pred"] = (grid["score"] < 0).astype(int)

print("\n=== V3 2D BOUNDARY ===")
print("Tong diem:", len(grid))
print("AI Normal:", int((grid["pred"] == 0).sum()))
print("AI Anomaly:", int((grid["pred"] == 1).sum()))

print("\n=== BANG PHAN LOAI ===")
print("0=Normal, 1=Anomaly")

matrix = grid.pivot(
    index="rpm",
    columns="mA",
    values="pred"
)

print(matrix.sort_index(ascending=False).to_string())

print("\n=== KIEM TRA VUNG TAI NANG ===")

heavy = grid[
    grid["mA"].between(450, 500) &
    grid["rpm"].between(70, 90)
]

print("So diem tham khao:", len(heavy))
print("AI bao Anomaly:", int(heavy["pred"].sum()))
print(
    "Ty le:",
    f"{heavy['pred'].mean()*100:.2f}%"
)

print("\n=== KIEM TRA ===")

passed = (
    len(grid) == 256
    and len(matrix) == 16
    and len(matrix.columns) == 16
    and np.isfinite(grid["score"]).all()
    and grid["pred"].isin([0, 1]).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
