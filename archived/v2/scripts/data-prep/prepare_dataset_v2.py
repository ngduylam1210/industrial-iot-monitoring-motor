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
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')

COLUMNS = [
    "ms", "mV", "mA", "mW",
    "rpm", "label", "scenario"
]

def load(filename):
    return pd.read_csv(_resolve_data(os.path.join(DATA_DIR, filename), version='v2'))

# Normal V2 da chia theo thoi gian
train_normal = load("train_normal_v2.csv")
val_normal = load("validation_normal_v2.csv")
test_normal = load("test_normal_v2.csv")

# Anomaly va phuc hoi tu V1
val_v1 = load("validation.csv")
test_v1 = load("test.csv")

val_extra = val_v1[
    val_v1["scenario"] != "normal_heavy_load"
].copy()

test_extra = test_v1[
    test_v1["scenario"] != "normal_heavy_load"
].copy()

# Ghép theo tung tap, khong thay doi nhan
train_v2 = train_normal.copy()

val_v2 = pd.concat(
    [val_normal, val_extra],
    ignore_index=True
)

test_v2 = pd.concat(
    [test_normal, test_extra],
    ignore_index=True
)

datasets = {
    "train_v2.csv": train_v2,
    "validation_v2.csv": val_v2,
    "test_v2.csv": test_v2
}

expected = {
    "train_v2.csv": (18000, 0),
    "validation_v2.csv": (7900, 3030),
    "test_v2.csv": (7700, 3015)
}

all_pass = True

for filename, data in datasets.items():
    data = data[COLUMNS]

    total = len(data)
    anomaly = int((data["label"] == 1).sum())

    expected_total, expected_anomaly = expected[filename]

    passed = (
        total == expected_total
        and anomaly == expected_anomaly
        and data.columns.tolist() == COLUMNS
        and data.isna().sum().sum() == 0
        and data["label"].isin([0, 1]).all()
    )

    all_pass = all_pass and passed

    if passed:
        data.to_csv(
            os.path.join(DATA_DIR, filename),
            index=False
        )

    print(f"\n=== {filename} ===")
    print("Tong mau:", total)
    print("Normal:", int((data["label"] == 0).sum()))
    print("Anomaly:", anomaly)
    print("\nTheo scenario:")
    print(pd.crosstab(data["scenario"], data["label"]))
    print("KET QUA FILE:", "PASS" if passed else "FAIL")

print("\n=== TONG KET ===")
print("KET QUA:", "PASS" if all_pass else "FAIL")
