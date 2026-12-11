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
os.makedirs(DATA_DIR, exist_ok=True)

rng = np.random.default_rng(42)

def generate_data(scenario, base_current, base_rpm, base_voltage):
    n = 9000
    ms = np.arange(n) * 100

    # Dao dong tai cham, co tuong quan theo thoi gian
    noise = rng.normal(0, 1, n)
    load = np.zeros(n)

    for i in range(1, n):
        load[i] = 0.97 * load[i - 1] + 0.03 * noise[i]

    # Dong dien tang thi toc do co xu huong giam
    current = (
        base_current
        + 10 * load
        + rng.normal(0, 4, n)
    )

    rpm = (
        base_rpm
        - 0.10 * (current - base_current)
        + rng.normal(0, 2, n)
    )

    voltage = (
        base_voltage
        - 0.15 * (current - base_current)
        + rng.normal(0, 12, n)
    )

    current = np.maximum(current, 1)
    rpm = np.maximum(rpm, 0)

    mV = np.rint(voltage).astype(int)
    mA = np.rint(current).astype(int)
    rpm = np.rint(rpm).astype(int)

    # Cong suat tuong thich voi dien ap va dong dien
    mW = np.rint(mV * mA / 1000).astype(int)

    return pd.DataFrame({
        "ms": ms,
        "mV": mV,
        "mA": mA,
        "mW": mW,
        "rpm": rpm,
        "label": np.zeros(n, dtype=int),
        "scenario": scenario
    })


light = generate_data(
    "normal_light_load",
    base_current=100,
    base_rpm=140,
    base_voltage=12000
)

medium = generate_data(
    "normal_medium_load",
    base_current=300,
    base_rpm=100,
    base_voltage=11850
)

light.to_csv(
    os.path.join(DATA_DIR, "normal_light_load.csv"),
    index=False
)

medium.to_csv(
    os.path.join(DATA_DIR, "normal_medium_load.csv"),
    index=False
)

print("\n=== KET QUA TAO DU LIEU ===")

for name, df in [("LIGHT", light), ("MEDIUM", medium)]:
    print(f"\n{name}")
    print("So mau:", len(df))
    print("Mean mA:", round(df["mA"].mean(), 2))
    print("Mean rpm:", round(df["rpm"].mean(), 2))
    print("Mean mV:", round(df["mV"].mean(), 2))
    print("Label:", df["label"].unique())
    print("Buoc thoi gian sai:",
          (df["ms"].diff().dropna() != 100).sum())

passed = (
    len(light) == 9000
    and len(medium) == 9000
    and light["label"].eq(0).all()
    and medium["label"].eq(0).all()
    and (light["ms"].diff().dropna() == 100).all()
    and (medium["ms"].diff().dropna() == 100).all()
    and light["mA"].between(70, 140).all()
    and medium["mA"].between(250, 350).all()
)

print("\nKET QUA:", "PASS" if passed else "FAIL")
