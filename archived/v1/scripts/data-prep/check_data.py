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

print("\n=== KIEM TRA DATASET ===")
print("Tong so mau:", len(df))
print("Danh sach cot:", df.columns.tolist())

print("\n=== PHAN BO NHAN ===")
print(df["label"].value_counts().sort_index())

print("\n=== GIA TRI THIEU ===")
print(df.isnull().sum())

print("\n=== THONG KE TIN HIEU ===")
print(df[["mV", "mA", "mW", "rpm"]].describe())

print("\n=== THONG KE THEO SCENARIO ===")
if "scenario" in df.columns:
    print(pd.crosstab(df["scenario"], df["label"]))

print("\n=== KIEM TRA GIA TRI KHONG HOP LE ===")
print("Dien ap <= 0:", (df["mV"] <= 0).sum())
print("Dong dien < 0:", (df["mA"] < 0).sum())
print("Cong suat < 0:", (df["mW"] < 0).sum())
print("RPM < 0:", (df["rpm"] < 0).sum())
