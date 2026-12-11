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
val["raw_alarm"] = (
    model.decision_function(X_val) < 0
).astype(int)

def alarm_runs(values):
    values = np.asarray(values, dtype=int)
    padded = np.r_[0, values, 0]
    changes = np.diff(padded)

    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0]

    return ends - starts

def causal_filter(values, k, window=5):
    # Lich su chi gom cac mau da nhan
    values = np.asarray(values, dtype=int)
    result = np.zeros(len(values), dtype=int)

    for i in range(len(values)):
        start = max(0, i - window + 1)
        history = values[start:i + 1]
        result[i] = int(history.sum() >= k)

    return result

print("\n=== RAW ALARM RUNS ===")

total_raw = 0

for scenario in SCENARIOS:
    group = val[
        val["scenario"] == scenario
    ].sort_values("ms")

    raw = group["raw_alarm"].to_numpy()
    runs = alarm_runs(raw)

    total_raw += int(raw.sum())

    print(
        scenario,
        "FP_samples=", int(raw.sum()),
        "runs=", len(runs),
        "longest_ms=",
        int(runs.max() * 100) if len(runs) else 0
    )

print("\n=== CAUSAL TEMPORAL FILTERS ===")
print("mode | FP_samples | alarm_runs | longest_ms")

for k in [3, 4, 5]:
    fp_total = 0
    run_total = 0
    longest = 0

    for scenario in SCENARIOS:
        group = val[
            val["scenario"] == scenario
        ].sort_values("ms")

        raw = group["raw_alarm"].to_numpy()
        filtered = causal_filter(raw, k, 5)

        runs = alarm_runs(filtered)

        fp_total += int(filtered.sum())
        run_total += len(runs)

        if len(runs):
            longest = max(
                longest,
                int(runs.max() * 100)
            )

    print(
        f"{k}/5 | {fp_total} | "
        f"{run_total} | {longest}"
    )

print("\n=== KIEM TRA ===")

passed = (
    len(val) == 9000
    and total_raw == 187
    and val["label"].eq(0).all()
    and all(
        val[val["scenario"] == s]["ms"]
        .sort_values()
        .diff()
        .dropna()
        .eq(100)
        .all()
        for s in SCENARIOS
    )
)

print("KET QUA:", "PASS" if passed else "FAIL")
