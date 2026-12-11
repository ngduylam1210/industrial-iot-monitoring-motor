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

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v3')

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_normal_v3.csv"), version='v3')
)

# Khao sat 475-500mA, buoc 1mA
current = np.arange(475, 501)

# Noi suy RPM theo duong gia dinh
rpm = 80 - (current - 475) * (5 / 25)

voltage = 11712 - (current - 475) * (22 / 25)

cases = pd.DataFrame({
    "mA": current,
    "rpm": rpm,
    "mV": voltage
})

cases["mW"] = (
    cases["mV"] * cases["mA"] / 1000
)

FEATURE_SETS = {
    "no_voltage": ["mA", "mW", "rpm"],
    "current_rpm": ["mA", "rpm"]
}

print("\n=== TRANSITION BOUNDARY V3 ===")

result = cases[["mA", "rpm"]].copy()

for name, features in FEATURE_SETS.items():
    scaler = StandardScaler()

    X_train = scaler.fit_transform(
        train[features]
    )

    X_cases = scaler.transform(
        cases[features]
    )

    model = IsolationForest(
        n_estimators=200,
        max_samples="auto",
        contamination=0.01,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train)

    scores = model.decision_function(X_cases)
    predictions = (scores < 0).astype(int)

    result[f"{name}_score"] = scores
    result[f"{name}_pred"] = predictions

print(result.round(5).to_string(index=False))

print("\n=== FIRST DETECTED ANOMALY ===")

for name in FEATURE_SETS:
    detected = result[
        result[f"{name}_pred"] == 1
    ]

    if len(detected):
        first = detected.iloc[0]
        print(
            f"{name}: "
            f"mA={first['mA']:.0f}, "
            f"rpm={first['rpm']:.2f}"
        )
    else:
        print(f"{name}: NOT DETECTED")

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 26
    and result.notna().all().all()
    and np.isfinite(
        result.select_dtypes(include="number")
    ).all().all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
