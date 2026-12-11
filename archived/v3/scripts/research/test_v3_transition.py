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

# Cac diem thu nghiem tren duong chuyen tiep
cases = pd.DataFrame({
    "mA": [475, 500, 525, 550, 575,
           600, 650, 800, 900, 1050],
    "rpm": [80, 75, 73, 70, 68,
            65, 60, 40, 30, 10],
    "mV": [11712, 11690, 11675, 11660, 11640,
           11620, 11595, 11500, 11400, 11300]
})

cases["mW"] = np.rint(
    cases["mV"] * cases["mA"] / 1000
).astype(int)

FEATURE_SETS = {
    "no_voltage": ["mA", "mW", "rpm"],
    "current_rpm": ["mA", "rpm"]
}

print("\n=== V3 TRANSITION TEST ===")

result = cases[["mA", "rpm"]].copy()

for name, features in FEATURE_SETS.items():

    scaler = StandardScaler()
    X_train = scaler.fit_transform(train[features])
    X_cases = scaler.transform(cases[features])

    model = IsolationForest(
        n_estimators=200,
        max_samples="auto",
        contamination=0.01,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train)

    result[f"{name}_score"] = model.decision_function(X_cases)
    result[f"{name}_pred"] = (
        model.predict(X_cases) == -1
    ).astype(int)

print(result.round(5).to_string(index=False))

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 10
    and result.notna().all().all()
    and np.isfinite(
        result.select_dtypes(include="number")
    ).all().all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
