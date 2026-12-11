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
DATA_DIR = _data_directory('v2')

train = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "train_v2.csv"), version='v2')
)

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

pre = val[
    (val["scenario"] == "anomaly_stall") &
    (val["ms"] < 10000) &
    (val["label"] == 0)
].copy()

FEATURES = ["mV", "mA", "mW", "rpm"]

groups = {
    "normal_light": train[
        train["scenario"] == "normal_light_load"
    ],
    "normal_medium": train[
        train["scenario"] == "normal_medium_load"
    ],
    "normal_heavy": train[
        train["scenario"] == "normal_heavy_load"
    ],
    "pre_stall": pre
}

print("\n=== QUAN HE CAC TIN HIEU ===")

for name, df in groups.items():
    print(f"\n=== {name} ===")
    print("So mau:", len(df))

    print("\nMean:")
    print(df[FEATURES].mean().round(2))

    print("\nCorrelation:")
    print(df[FEATURES].corr().round(3))

    # He so tuong quan quan trong
    corr_current_rpm = df["mA"].corr(df["rpm"])
    corr_current_voltage = df["mA"].corr(df["mV"])

    print(
        "\nCorr(mA, rpm):",
        round(corr_current_rpm, 4)
    )

    print(
        "Corr(mA, mV):",
        round(corr_current_voltage, 4)
    )

print("\n=== KIEM TRA ===")

passed = (
    len(groups["normal_light"]) == 6000
    and len(groups["normal_medium"]) == 6000
    and len(groups["normal_heavy"]) == 6000
    and len(pre) == 100
    and all(
        np.isfinite(df[FEATURES].to_numpy()).all()
        for df in groups.values()
    )
)

print("KET QUA:", "PASS" if passed else "FAIL")
