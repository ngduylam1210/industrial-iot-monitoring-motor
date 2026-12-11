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
DATA_DIR = _data_directory('v3')
V3_DIR = str(_LayoutPath(_data_directory("v3")) / "generated-normal")

COLUMNS = ["ms", "mV", "mA", "mW", "rpm", "label", "scenario"]

SCENARIOS = [
    "normal_light_load",
    "normal_medium_load",
    "normal_heavy_load"
]

SPLITS = {
    "train": 1,
    "validation": 2,
    "test": 3
}

all_pass = True
used_files = []

for split_name, session in SPLITS.items():
    frames = []

    for scenario in SCENARIOS:
        filename = f"{scenario}_session_{session}.csv"
        path = os.path.join(V3_DIR, filename)

        df = pd.read_csv(_resolve_data(path, version='v3'))
        used_files.append(path)

        assert df.columns.tolist() == COLUMNS
        assert len(df) == 3000
        assert df["label"].eq(0).all()
        assert df["scenario"].eq(scenario).all()
        assert df["ms"].is_monotonic_increasing
        assert df["ms"].diff().dropna().eq(100).all()
        assert df.isna().sum().sum() == 0

        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)

    output = os.path.join(
        DATA_DIR, f"{split_name}_normal_v3.csv"
    )

    combined.to_csv(output, index=False)

    print(f"\n=== {split_name.upper()} NORMAL V3 ===")
    print("Tong mau:", len(combined))
    print(combined["scenario"].value_counts().sort_index())
    print("Nhan:", combined["label"].unique())

    passed = (
        len(combined) == 9000
        and combined["label"].eq(0).all()
        and len(frames) == 3
    )

    all_pass = all_pass and passed
    print("PASS:", passed)

# Kiem tra khong su dung mot file cho hai tap
assert len(used_files) == len(set(used_files))

print("\n=== TONG KET ===")
print("So file nguon:", len(used_files))
print("KET QUA:", "PASS" if all_pass else "FAIL")
