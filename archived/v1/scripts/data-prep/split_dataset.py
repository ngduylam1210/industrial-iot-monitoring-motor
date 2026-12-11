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
INPUT = os.path.join(DATA_DIR, "dataset_time_fixed.csv")

df = pd.read_csv(_resolve_data(INPUT, version='v1'))

heavy = df[df["scenario"] == "normal_heavy_load"]
overload = df[df["scenario"] == "anomaly_overload"]
stall = df[df["scenario"] == "anomaly_stall"]

# Train: chi Normal
train = heavy[heavy["ms"] < 600000]

# Validation
val = pd.concat([
    heavy[(heavy["ms"] >= 600000) & (heavy["ms"] < 750000)],
    overload[overload["ms"] < 300000],
    stall[stall["ms"] < 40000]
], ignore_index=True)

# Test
test = pd.concat([
    heavy[heavy["ms"] >= 750000],
    overload[overload["ms"] >= 300000],
    stall[stall["ms"] >= 40000]
], ignore_index=True)

# Luu dung 7 cot goc, khong them cot moi
for name, data in [
    ("train.csv", train),
    ("validation.csv", val),
    ("test.csv", test)
]:
    data.to_csv(os.path.join(DATA_DIR, name), index=False)

    print(f"\n=== {name} ===")
    print("Tong mau:", len(data))
    print("Nhan:")
    print(data["label"].value_counts().sort_index())
    print("Scenario:")
    print(pd.crosstab(data["scenario"], data["label"]))

assert len(train) + len(val) + len(test) == len(df)
assert train["label"].eq(0).all()

print("\nKET QUA: PASS")
