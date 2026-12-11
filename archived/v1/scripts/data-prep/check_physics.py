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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = _resolve_data(os.path.join(BASE_DIR, "..", "data", "dataset_clean.csv"), version='v1')

df = pd.read_csv(_resolve_data(FILE, version='v1'))

# Tinh cong suat theo dien ap va dong dien
p_calculated = df["mV"] * df["mA"] / 1000.0

# Sai so tuyet doi
error = np.abs(df["mW"] - p_calculated)

# Sai so tuong doi
relative_error = error / np.maximum(p_calculated, 1) * 100

print("\n=== KIEM TRA CONG SUAT ===")
print(f"Sai so trung binh: {error.mean():.3f} mW")
print(f"Sai so lon nhat: {error.max():.3f} mW")
print(f"Sai so tuong doi TB: {relative_error.mean():.3f}%")

print("\n=== KIEM TRA SAI SO > 5% ===")
invalid = relative_error > 5
print("So mau vuot nguong:", invalid.sum())

print("\n=== THEO TUNG SCENARIO ===")
result = df.assign(relative_error=relative_error)
print(result.groupby("scenario")["relative_error"].agg(
    ["mean", "max", "count"]
))

print("\n=== KIEM TRA THOI GIAN ===")
for name, group in df.groupby("scenario", sort=False):
    delta = group["ms"].diff().dropna()
    print(f"\n{name}")
    print("So mau:", len(group))
    print("Buoc thoi gian pho bien:", delta.mode().tolist())
    print("So khoang khac 100ms:", (delta != 100).sum())
    print("So lan thoi gian khong tang:", (delta <= 0).sum())
