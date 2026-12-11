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
DATA_DIR = _data_directory('v1')

INPUT_FILE = _resolve_data(os.path.join(DATA_DIR, "dataset_clean.csv"), version='v1')
OUTPUT_FILE = os.path.join(DATA_DIR, "dataset_time_fixed.csv")

df = pd.read_csv(_resolve_data(INPUT_FILE, version='v1'))

# Khong thay doi cac gia tri cam bien hay nhan
columns = df.columns.tolist()

# Sap xep thoi gian rieng cho tung scenario
parts = []

for name, group in df.groupby("scenario", sort=False):
    group = group.sort_values(
        by="ms",
        kind="stable"
    ).reset_index(drop=True)

    delta = group["ms"].diff().dropna()

    print(f"\n=== {name} ===")
    print("So mau:", len(group))
    print("Timestamp trung:", group["ms"].duplicated().sum())
    print("Khoang thoi gian khac 100ms:", (delta != 100).sum())

    parts.append(group)

fixed = pd.concat(parts, ignore_index=True)
fixed = fixed[columns]

# Xac nhan khong mat mau va khong thay doi noi dung
assert len(fixed) == len(df)

original_counts = df.groupby(
    ["scenario", "label"]
).size().sort_index()

fixed_counts = fixed.groupby(
    ["scenario", "label"]
).size().sort_index()

assert original_counts.equals(fixed_counts)

fixed.to_csv(OUTPUT_FILE, index=False)

print("\n=== HOAN THANH ===")
print("Tong mau:", len(fixed))
print("Phan bo nhan:")
print(fixed["label"].value_counts().sort_index())
print("File:", OUTPUT_FILE)
