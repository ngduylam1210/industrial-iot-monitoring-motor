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

FEATURES = ["mA", "rpm"]
SCENARIOS = [
    "normal_light_load",
    "normal_medium_load",
    "normal_heavy_load"
]

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_normal_v3.csv"), version='v3')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_normal_v3.csv"), version='v3')
)

scaler = StandardScaler()
X_train = scaler.fit_transform(train[FEATURES])
X_val = scaler.transform(val[FEATURES])

model = IsolationForest(
    n_estimators=200,
    max_samples="auto",
    contamination=0.01,
    random_state=42,
    n_jobs=-1
)
model.fit(X_train)

val = val.copy()
val["raw"] = (
    model.decision_function(X_val) < 0
).astype(int)


def sliding_filter(raw):
    raw = np.asarray(raw, dtype=int)
    output = np.zeros(len(raw), dtype=int)

    for i in range(len(raw)):
        start = max(0, i - 4)
        output[i] = int(raw[start:i+1].sum() >= 3)

    return output


def state_machine(raw):
    raw = np.asarray(raw, dtype=int)
    output = np.zeros(len(raw), dtype=int)

    alarm = False
    normal_count = 0

    for i, value in enumerate(raw):

        if not alarm:
            start = max(0, i - 4)

            if raw[start:i+1].sum() >= 3:
                alarm = True
                normal_count = 0

        else:
            if value == 0:
                normal_count += 1
            else:
                normal_count = 0

            if normal_count >= 3:
                alarm = False
                normal_count = 0

        output[i] = int(alarm)

    return output


def count_runs(values):
    values = np.asarray(values, dtype=int)
    padded = np.r_[0, values, 0]
    return int((np.diff(padded) == 1).sum())


rows = []

for scenario in SCENARIOS:
    group = val[
        val["scenario"] == scenario
    ].sort_values("ms")

    raw = group["raw"].to_numpy()
    sliding = sliding_filter(raw)
    state = state_machine(raw)

    for name, values in [
        ("raw", raw),
        ("sliding_3of5", sliding),
        ("state_machine", state)
    ]:
        rows.append({
            "scenario": scenario,
            "method": name,
            "active_samples": int(values.sum()),
            "alarm_runs": count_runs(values),
            "transitions": int(
                np.abs(np.diff(values)).sum()
            )
        })

result = pd.DataFrame(rows)

print("\n=== V3 ALARM STATE VALIDATION ===")
print(result.to_string(index=False))

print("\n=== TOTAL BY METHOD ===")

summary = result.groupby("method")[
    ["active_samples", "alarm_runs", "transitions"]
].sum()

print(summary.to_string())

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 9
    and len(train) == 9000
    and len(val) == 9000
    and int(summary.loc["raw", "active_samples"]) == 187
    and int(summary.loc["sliding_3of5", "active_samples"]) == 20
    and int(summary.loc["sliding_3of5", "alarm_runs"]) == 7
)

print("KET QUA:", "PASS" if passed else "FAIL")
