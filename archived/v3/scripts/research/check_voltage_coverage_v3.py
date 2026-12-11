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
DATA_DIR = str(_LayoutPath(_data_directory('v3')) / "generated-normal")

SCENARIOS = [
    "normal_light_load",
    "normal_medium_load",
    "normal_heavy_load"
]

rows = []

for scenario in SCENARIOS:
    for session in [1, 2]:
        filename = f"{scenario}_session_{session}.csv"
        df = pd.read_csv(_resolve_data(os.path.join(DATA_DIR, filename), version='v3'))

        rows.append({
            "scenario": scenario,
            "session": session,
            "samples": len(df),
            "mV_min": df["mV"].min(),
            "mV_mean": round(df["mV"].mean(), 2),
            "mV_max": df["mV"].max(),
            "mA_mean": round(df["mA"].mean(), 2),
            "rpm_mean": round(df["rpm"].mean(), 2)
        })

result = pd.DataFrame(rows)

print("\n=== VOLTAGE COVERAGE V3 ===")
print(result.to_string(index=False))

print("\n=== OVERLAP BETWEEN SESSIONS ===")

for scenario in SCENARIOS:
    group = result[result["scenario"] == scenario]

    a = group[group["session"] == 1].iloc[0]
    b = group[group["session"] == 2].iloc[0]

    overlap = max(
        0,
        min(a["mV_max"], b["mV_max"])
        - max(a["mV_min"], b["mV_min"])
    )

    print(f"\n{scenario}")
    print("Voltage range overlap:", overlap, "mV")
    print(
        "Mean difference:",
        round(b["mV_mean"] - a["mV_mean"], 2),
        "mV"
    )

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 6
    and result["samples"].eq(3000).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
