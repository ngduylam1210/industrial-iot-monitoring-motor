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
OUT_DIR = str(_LayoutPath(_data_directory("v3")) / "generated-normal")

os.makedirs(OUT_DIR, exist_ok=True)

CONFIGS = {
    "normal_light_load": {
        "mA": 100,
        "rpm": 140,
        "mV": 12000
    },
    "normal_medium_load": {
        "mA": 300,
        "rpm": 100,
        "mV": 11850
    },
    "normal_heavy_load": {
        "mA": 475,
        "rpm": 81,
        "mV": 11712
    }
}

N = 3000
DT_MS = 100

def generate_session(scenario, session_id, config):
    # Seed rieng cho moi phien
    rng = np.random.default_rng(
        20261028 + session_id
        + list(CONFIGS).index(scenario) * 100
    )

    # Bien thien tham so giua cac phien
    base_current = config["mA"] + rng.uniform(-8, 8)
    base_rpm = config["rpm"] + rng.uniform(-4, 4)
    base_voltage = config["mV"] + rng.uniform(-75, 75)

    # Nhiễu tải có tương quan theo thời gian
    load = np.zeros(N)
    noise = rng.normal(0, 1, N)

    for i in range(1, N):
        load[i] = 0.98 * load[i-1] + 0.05 * noise[i]

    current = (
        base_current
        + 16 * load
        + rng.normal(0, 5, N)
    )

    rpm = (
        base_rpm
        - 0.15 * (current - base_current)
        + rng.normal(0, 2.5, N)
    )

    voltage = (
        base_voltage
        - 0.35 * (current - base_current)
        + rng.normal(0, 15, N)
    )

    current = np.maximum(current, 1)
    rpm = np.maximum(rpm, 0)
    voltage = np.maximum(voltage, 1)

    mA = np.rint(current).astype(int)
    mV = np.rint(voltage).astype(int)
    rpm = np.rint(rpm).astype(int)

    mW = np.rint(mV * mA / 1000).astype(int)

    df = pd.DataFrame({
        "ms": np.arange(N) * DT_MS,
        "mV": mV,
        "mA": mA,
        "mW": mW,
        "rpm": rpm,
        "label": 0,
        "scenario": scenario
    })

    return df

total = 0
all_pass = True

print("\n=== GENERATE NORMAL V3 ===")

for scenario, config in CONFIGS.items():
    for session in range(1, 4):
        df = generate_session(
            scenario, session, config
        )

        filename = f"{scenario}_session_{session}.csv"
        path = os.path.join(OUT_DIR, filename)

        df.to_csv(path, index=False)

        passed = (
            len(df) == 3000
            and df["label"].eq(0).all()
            and df["ms"].diff().dropna().eq(100).all()
            and df.isna().sum().sum() == 0
        )

        all_pass = all_pass and passed
        total += len(df)

        print(f"\n{filename}")
        print("Samples:", len(df))
        print("Mean mA:", round(df["mA"].mean(), 2))
        print("Mean rpm:", round(df["rpm"].mean(), 2))
        print("Mean mV:", round(df["mV"].mean(), 2))
        print("PASS:", passed)

print("\n=== TONG KET ===")
print("Tong mau:", total)
print(
    "KET QUA:",
    "PASS" if all_pass and total == 27000 else "FAIL"
)
