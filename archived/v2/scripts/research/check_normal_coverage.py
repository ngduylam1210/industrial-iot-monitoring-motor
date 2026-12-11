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

df = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "dataset_time_fixed.csv"), version='v2')
)

normal = df[df["label"] == 0].copy()

print("\n=== TONG NORMAL ===")
print("So mau:", len(normal))

print("\n=== NORMAL THEO SCENARIO ===")
print(normal["scenario"].value_counts())

print("\n=== VUNG VAN HANH ===")

regions = {
    "light": (0, 200),
    "medium": (200, 400),
    "heavy": (400, 550),
    "high": (550, float("inf"))
}

for name, (low, high) in regions.items():
    subset = normal[
        (normal["mA"] >= low) &
        (normal["mA"] < high)
    ]

    print(f"\n{name}")
    print("So mau:", len(subset))

    if len(subset) > 0:
        print("Mean mA:", round(subset["mA"].mean(), 2))
        print("Mean rpm:", round(subset["rpm"].mean(), 2))
        print("Scenario:")
        print(subset["scenario"].value_counts())

print("\n=== HOAN THANH KIEM TRA ===")
