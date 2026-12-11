"""
prepare_dataset.py
------------------
Gop tat ca file .xlsx trong thu muc /data thanh mot file CSV duy nhat.

Schema thong nhat (tat ca file deu co):
    ms       - Timestamp STM32 (HAL_GetTick, don vi ms)
    mV       - Dien ap bus (milli-volt)
    mA       - Dong dien (milli-ampere)
    mW       - Cong suat (milli-watt)
    rpm      - Toc do truc ra (vong/phut)
    label    - Nhan: 0 = binh thuong, 1 = bat thuong
    scenario - Ten kich ban (normal_no_load, anomaly_stall, ...)

Output: dataset_combined.csv -- luu cung thu muc /data
"""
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


import pandas as pd
import glob
import os
import sys

# ============ DUONG DAN ============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v1')
OUTPUT_FILE = os.path.join(DATA_DIR, "dataset_combined.csv")

# Schema bat buoc -- tat ca file phai co du cac cot nay
REQUIRED_COLUMNS = {"ms", "mV", "mA", "mW", "rpm", "label", "scenario"}

# ============ TIM FILE ============
excel_files = [str(p) for p in sorted(_raw_directory().rglob("*.xlsx"))]

if not excel_files:
    print(f"[LOI] Khong tim thay file .xlsx nao trong: {DATA_DIR}")
    sys.exit(1)

print(f"Tim thay {len(excel_files)} file Excel trong '{DATA_DIR}':")
for f in excel_files:
    print(f"  - {os.path.basename(f)}")

# ============ DOC & KIEM TRA TUNG FILE ============
print("\nDang doc va kiem tra schema...")
all_dfs = []

for file in excel_files:
    filename = os.path.basename(file)
    df = pd.read_excel(_resolve_data(file, version='v1'))

    # Kiem tra cot thieu
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        print(f"  [WARN] {filename}: thieu cot {missing} -- bo qua file nay")
        continue

    # Chi giu dung 7 cot theo thu tu chuan
    df = df[["ms", "mV", "mA", "mW", "rpm", "label", "scenario"]]

    row_before = len(df)
    df = df.drop_duplicates()
    df = df.dropna()
    row_after = len(df)

    note = f" (loai {row_before - row_after} dong loi)" if row_before != row_after else ""
    print(f"  [OK ] {filename}: {row_after:,} mau{note}")

    all_dfs.append(df)

# ============ KIEM TRA KET QUA ============
if not all_dfs:
    print("\n[LOI] Khong co file nao hop le de gop.")
    sys.exit(1)

# ============ GOP & LUU ============
combined_df = pd.concat(all_dfs, ignore_index=True)

label_counts = combined_df["label"].value_counts().sort_index()
scenario_counts = combined_df["scenario"].value_counts()

combined_df.to_csv(OUTPUT_FILE, index=False)

# ============ BAO CAO ============
print(f"\n{'='*55}")
print(f"  HOAN TAT -- dataset_combined.csv")
print(f"{'='*55}")
print(f"  Tong mau      : {len(combined_df):,}")
print(f"  Cot           : {list(combined_df.columns)}")
print(f"\n  Phan phoi nhan (label):")
print(f"    0 (binh thuong) : {label_counts.get(0, 0):,}")
print(f"    1 (bat thuong)  : {label_counts.get(1, 0):,}")
print(f"\n  Theo kich ban (scenario):")
for scenario, count in scenario_counts.items():
    print(f"    {scenario:<32} : {count:,}")
print(f"\n  File luu: {OUTPUT_FILE}")
