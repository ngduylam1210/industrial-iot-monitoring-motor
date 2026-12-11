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

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

light_train = train[
    train["scenario"] == "normal_light_load"
].copy()

stall_normal = val[
    (val["scenario"] == "anomaly_stall") &
    (val["label"] == 0)
].copy()

def coverage(df, name):
    print(f"\n=== {name} ===")

    regions = {
        "current_110_125": (
            df["mA"].between(110, 125)
        ),
        "rpm_142_149": (
            df["rpm"].between(142, 149)
        ),
        "combined": (
            df["mA"].between(110, 125) &
            df["rpm"].between(142, 149)
        ),
        "voltage_11900_11970": (
            df["mV"].between(11900, 11970)
        )
    }

    for region, mask in regions.items():
        count = int(mask.sum())
        percent = count / len(df) * 100

        print(
            f"{region}: "
            f"{count}/{len(df)} "
            f"({percent:.2f}%)"
        )

    print("\nMin/Max:")
    print(
        df[["mV", "mA", "mW", "rpm"]]
        .agg(["min", "max"])
    )

coverage(light_train, "TRAIN LIGHT")
coverage(stall_normal, "STALL NORMAL")

print("\n=== KIEM TRA ===")

passed = (
    len(light_train) == 6000
    and len(stall_normal) == 370
    and light_train["label"].eq(0).all()
    and stall_normal["label"].eq(0).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")

