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
DT_MS = 100

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_normal_v3.csv"), version='v3')
)

# Tao 50 mau: 20 Normal, 15 Overload, 15 Normal
rng = np.random.default_rng(20261028)

labels = np.r_[
    np.zeros(20, dtype=int),
    np.ones(15, dtype=int),
    np.zeros(15, dtype=int)
]

n = len(labels)

current = np.where(labels == 1, 650, 475)
rpm = np.where(labels == 1, 65, 80)

# Nhieu nho, tai lap duoc
current = current + rng.normal(0, 3, n)
rpm = rpm + rng.normal(0, 1.5, n)

sequence = pd.DataFrame({
    "ms": np.arange(n) * DT_MS,
    "mA": current,
    "rpm": rpm,
    "label": labels
})

scaler = StandardScaler()
X_train = scaler.fit_transform(train[FEATURES])
X_seq = scaler.transform(sequence[FEATURES])

model = IsolationForest(
    n_estimators=200,
    max_samples="auto",
    contamination=0.01,
    random_state=42,
    n_jobs=-1
)
model.fit(X_train)

sequence["score"] = model.decision_function(X_seq)
sequence["raw_alarm"] = (
    sequence["score"] < 0
).astype(int)

# Bo loc 3/5 causal
raw = sequence["raw_alarm"].to_numpy()
filtered = np.zeros(n, dtype=int)

for i in range(n):
    history = raw[max(0, i - 4):i + 1]
    filtered[i] = int(history.sum() >= 3)

sequence["alarm_3of5"] = filtered

print("\n=== END TO END V3 ===")
print(sequence.round(3).to_string(index=False))

event_indices = np.flatnonzero(labels == 1)
raw_indices = np.flatnonzero(
    (labels == 1) & (raw == 1)
)
filtered_indices = np.flatnonzero(
    (labels == 1) & (filtered == 1)
)

print("\n=== DETECTION SUMMARY ===")

print("Event duration:", len(event_indices) * DT_MS, "ms")
print("Raw detected samples:", len(raw_indices))
print("3/5 detected samples inside event:", len(filtered_indices))

if len(raw_indices):
    raw_delay = (
        raw_indices[0] - event_indices[0]
    ) * DT_MS
else:
    raw_delay = None

if len(filtered_indices):
    filtered_delay = (
        filtered_indices[0] - event_indices[0]
    ) * DT_MS
else:
    filtered_delay = None

print("Raw detection delay:", raw_delay, "ms")
print("3/5 detection delay:", filtered_delay, "ms")

normal_mask = labels == 0

print(
    "Raw FP normal samples:",
    int(raw[normal_mask].sum())
)
print(
    "3/5 FP normal samples:",
    int(filtered[normal_mask].sum())
)

print("\n=== KIEM TRA ===")

passed = (
    n == 50
    and len(event_indices) == 15
    and len(sequence) == 50
    and np.isfinite(sequence["score"]).all()
    and sequence["raw_alarm"].isin([0, 1]).all()
    and sequence["alarm_3of5"].isin([0, 1]).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
