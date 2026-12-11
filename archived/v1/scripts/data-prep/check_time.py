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
FILE = _resolve_data(os.path.join(BASE_DIR, "..", "data", "dataset_clean.csv"), version='v1')

df = pd.read_csv(_resolve_data(FILE, version='v1'))

stall = df[df["scenario"] == "anomaly_stall"].copy()

stall["delta_ms"] = stall["ms"].diff()

errors = stall[
    stall["delta_ms"].notna()
    & (stall["delta_ms"] != 100)
]

print("\n=== CAC VI TRI THOI GIAN BAT THUONG ===")
print(
    errors[
        ["ms", "delta_ms", "mA", "rpm", "label"]
    ].to_string(index=True)
)

print("\n=== TONG KET ===")
print("So khoang bat thuong:", len(errors))
print("Thoi gian dau:", stall["ms"].iloc[0])
print("Thoi gian cuoi:", stall["ms"].iloc[-1])
print("So timestamp trung:", stall["ms"].duplicated().sum())
print("So timestamp khac nhau:", stall["ms"].nunique())
