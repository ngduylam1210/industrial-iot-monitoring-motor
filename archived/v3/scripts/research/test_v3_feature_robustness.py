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

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_normal_v3.csv"), version='v3')
)

FEATURE_SETS = {
    "full": ["mV", "mA", "mW", "rpm"],
    "no_voltage": ["mA", "mW", "rpm"],
    "current_rpm": ["mA", "rpm"],
    "current_only": ["mA"]
}

SCENARIOS = [
    "normal_light_load",
    "normal_medium_load",
    "normal_heavy_load"
]

assert train["label"].eq(0).all()
assert val["label"].eq(0).all()

rows = []

print("\n=== V3 FEATURE ROBUSTNESS ===")

for name, features in FEATURE_SETS.items():

    scaler = StandardScaler()

    X_train = scaler.fit_transform(
        train[features]
    )

    X_val = scaler.transform(
        val[features]
    )

    model = IsolationForest(
        n_estimators=200,
        max_samples="auto",
        contamination=0.01,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train)

    # Nguong mac dinh contamination=0.01
    prediction = (
        model.predict(X_val) == -1
    ).astype(int)

    row = {"model": name}

    for scenario in SCENARIOS:
        mask = val["scenario"] == scenario

        row[scenario] = (
            prediction[mask.to_numpy()].mean() * 100
        )

    row["overall_fpr"] = prediction.mean() * 100

    rows.append(row)

result = pd.DataFrame(rows)

print(result.round(2).to_string(index=False))

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 4
    and np.isfinite(
        result.select_dtypes(include="number")
    ).all().all()
    and len(train) == 9000
    and len(val) == 9000
)

print("KET QUA:", "PASS" if passed else "FAIL")
