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
DATA_DIR = _data_directory('v3')

FILES = [
    "normal_light_load.csv",
    "normal_medium_load.csv"
]

EXPECTED_COLUMNS = [
    "ms", "mV", "mA", "mW",
    "rpm", "label", "scenario"
]

all_pass = True

for filename in FILES:
    df = pd.read_csv(
        _resolve_data(os.path.join(DATA_DIR, filename), version='v3')
    )

    print(f"\n=== {filename} ===")

    print("So mau:", len(df))
    print("Cot:", df.columns.tolist())
    print("Gia tri thieu:", int(df.isna().sum().sum()))
    print("Nhan:", df["label"].unique())

    print("\n=== THONG KE ===")
    print(
        df[["mV", "mA", "mW", "rpm"]]
        .agg(["mean", "std", "min", "max"])
        .round(2)
    )

    # Cong suat: mW = mV * mA / 1000
    calculated = df["mV"] * df["mA"] / 1000
    error = np.abs(df["mW"] - calculated)

    print("\n=== KIEM TRA CONG SUAT ===")
    print("Sai so TB:", round(error.mean(), 4), "mW")
    print("Sai so MAX:", round(error.max(), 4), "mW")
    print("Mau sai so > 5mW:", int((error > 5).sum()))

    # Kiem tra thoi gian
    delta = df["ms"].diff().dropna()

    print("\n=== KIEM TRA THOI GIAN ===")
    print("Timestamp trung:", df["ms"].duplicated().sum())
    print("Buoc khac 100ms:", int((delta != 100).sum()))

    expected_scenario = filename.replace(".csv", "")

    passed = (
        len(df) == 9000
        and df.columns.tolist() == EXPECTED_COLUMNS
        and df.isna().sum().sum() == 0
        and df["label"].eq(0).all()
        and df["scenario"].eq(expected_scenario).all()
        and (delta == 100).all()
        and not df["ms"].duplicated().any()
        and (error <= 5).all()
        and (df[["mV", "mA", "mW", "rpm"]] >= 0).all().all()
    )

    all_pass = all_pass and passed

    print(
        "\nKET QUA FILE:",
        "PASS" if passed else "FAIL"
    )

print("\n=== TONG KET ===")
print("KET QUA:", "PASS" if all_pass else "FAIL")
