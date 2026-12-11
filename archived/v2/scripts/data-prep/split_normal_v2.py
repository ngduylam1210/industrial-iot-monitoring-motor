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

FILES = [
    "normal_light_load.csv",
    "normal_medium_load.csv",
    "normal_heavy_load"
]

parts = {
    "train": [],
    "validation": [],
    "test": []
}

for filename in FILES:
    if filename.endswith(".csv"):
        df = pd.read_csv(_resolve_data(os.path.join(DATA_DIR, filename), version='v2'))
    else:
        # Tai nang lay tu dataset da sua thoi gian
        original = pd.read_csv(
            _resolve_data(os.path.join(DATA_DIR, "dataset_time_fixed.csv"), version='v2')
        )
        df = original[
            original["scenario"] == filename
        ].copy()

    df = df.sort_values("ms").reset_index(drop=True)

    assert len(df) == 9000
    assert df["label"].eq(0).all()
    assert not df["ms"].duplicated().any()
    assert (df["ms"].diff().dropna() == 100).all()

    parts["train"].append(df[df["ms"] < 600000])
    parts["validation"].append(
        df[(df["ms"] >= 600000) & (df["ms"] < 750000)]
    )
    parts["test"].append(df[df["ms"] >= 750000])

for split_name, frames in parts.items():
    combined = pd.concat(frames, ignore_index=True)

    output = os.path.join(
        DATA_DIR, f"{split_name}_normal_v2.csv"
    )

    combined.to_csv(output, index=False)

    print(f"\n=== {split_name.upper()} NORMAL V2 ===")
    print("Tong mau:", len(combined))
    print(combined["scenario"].value_counts().sort_index())
    print("Nhan:", combined["label"].unique())

print("\n=== KIEM TRA ===")

expected = {
    "train": 18000,
    "validation": 4500,
    "test": 4500
}

passed = all(
    sum(len(x) for x in parts[name]) == count
    for name, count in expected.items()
)

print("KET QUA:", "PASS" if passed else "FAIL")
