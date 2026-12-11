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
from sklearn.metrics import confusion_matrix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

FEATURE_SETS = {
    "baseline": ["mV", "mA", "mW", "rpm"],
    "no_voltage": ["mA", "mW", "rpm"],
    "no_power": ["mV", "mA", "rpm"],
    "current_rpm": ["mA", "rpm"],
    "current_only": ["mA"]
}

print("\n=== FEATURE ABLATION V2 ===")

results = []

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

    pred = (model.predict(X_val) == -1).astype(int)

    evaluation = val.copy()
    evaluation["pred"] = pred

    # Normal truoc ket 0-10s
    pre = evaluation[
        (evaluation["scenario"] == "anomaly_stall") &
        (evaluation["ms"] < 10000) &
        (evaluation["label"] == 0)
    ]

    # Normal trong toan bo scenario ket
    stall_normal = evaluation[
        (evaluation["scenario"] == "anomaly_stall") &
        (evaluation["label"] == 0)
    ]

    # Anomaly ket thuc su
    stall_anomaly = evaluation[
        (evaluation["scenario"] == "anomaly_stall") &
        (evaluation["label"] == 1)
    ]

    overload = evaluation[
        evaluation["scenario"] == "anomaly_overload"
    ]

    normal_stable = evaluation[
        evaluation["scenario"].isin([
            "normal_light_load",
            "normal_medium_load",
            "normal_heavy_load"
        ])
    ]

    row = {
        "model": name,
        "pre_stall_fpr": pre["pred"].mean() * 100,
        "stall_normal_fpr": stall_normal["pred"].mean() * 100,
        "stable_normal_fpr": normal_stable["pred"].mean() * 100,
        "stall_recall": stall_anomaly["pred"].mean() * 100,
        "overload_recall": overload["pred"].mean() * 100
    }

    results.append(row)

result = pd.DataFrame(results)

print(result.round(2).to_string(index=False))

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 5
    and result.notna().all().all()
    and np.isfinite(
        result.select_dtypes(include="number")
    ).all().all()
)

print("KET QUA:", "PASS" if passed else "FAIL")

