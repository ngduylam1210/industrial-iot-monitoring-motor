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

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_normal_v3.csv"), version='v3')
)

# Tinh huong gia dinh, khong phai du lieu do thuc
cases = [
    ("normal_light", 12000, 100, 140, 0),
    ("normal_medium", 11850, 300, 100, 0),
    ("normal_heavy", 11712, 475, 80, 0),
    ("overload_typical", 11595, 650, 65, 1),
    ("stall_typical", 11300, 1050, 10, 1),
    ("overload_low_rpm", 11580, 650, 55, 1),
    ("overload_high_current", 11550, 750, 58, 1),
    ("stall_below_900mA", 11400, 850, 20, 1),
    ("stall_rpm_above_30", 11380, 950, 35, 1),
    ("high_current_low_rpm", 11500, 800, 40, 1)
]

cases = pd.DataFrame(
    cases,
    columns=["case", "mV", "mA", "rpm", "expected"]
)

cases["mW"] = np.rint(
    cases["mV"] * cases["mA"] / 1000
).astype(int)

FEATURE_SETS = {
    "no_voltage": ["mA", "mW", "rpm"],
    "current_rpm": ["mA", "rpm"]
}

print("\n=== V3 CANDIDATE COMPARISON ===")

rows = []

for name, features in FEATURE_SETS.items():

    scaler = StandardScaler()
    X_train = scaler.fit_transform(train[features])
    X_val = scaler.transform(val[features])
    X_cases = scaler.transform(cases[features])

    model = IsolationForest(
        n_estimators=200,
        max_samples="auto",
        contamination=0.01,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train)

    val_pred = (model.predict(X_val) == -1).astype(int)
    case_pred = (model.predict(X_cases) == -1).astype(int)

    normal_fpr = val_pred.mean() * 100

    anomaly_mask = cases["expected"].to_numpy() == 1
    normal_mask = ~anomaly_mask

    recall = case_pred[anomaly_mask].mean() * 100
    false_positive = int(case_pred[normal_mask].sum())

    rows.append({
        "model": name,
        "normal_fpr": normal_fpr,
        "boundary_recall": recall,
        "boundary_fp": false_positive
    })

    print(f"\n=== {name} ===")
    for case, expected, pred in zip(
        cases["case"],
        cases["expected"],
        case_pred
    ):
        print(
            f"{case}: expected={expected}, "
            f"predicted={pred}"
        )

print("\n=== SUMMARY ===")
result = pd.DataFrame(rows)
print(result.round(2).to_string(index=False))

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 2
    and result.notna().all().all()
    and len(train) == 9000
    and len(val) == 9000
)

print("KET QUA:", "PASS" if passed else "FAIL")
