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

val = pd.read_csv(
    _resolve_data(os.path.join(DATA_DIR, "validation_v2.csv"), version='v2')
)

groups = {
    "normal_light": (
        (val["scenario"] == "normal_light_load") &
        (val["label"] == 0)
    ),
    "normal_medium": (
        (val["scenario"] == "normal_medium_load") &
        (val["label"] == 0)
    ),
    "normal_heavy": (
        (val["scenario"] == "normal_heavy_load") &
        (val["label"] == 0)
    ),
    "pre_stall_normal": (
        (val["scenario"] == "anomaly_stall") &
        (val["ms"] < 10000) &
        (val["label"] == 0)
    ),
    "stall_anomaly": (
        (val["scenario"] == "anomaly_stall") &
        (val["label"] == 1)
    ),
    "overload_anomaly": (
        (val["scenario"] == "anomaly_overload") &
        (val["label"] == 1)
    )
}

rows = []

for name, mask in groups.items():
    group = val[mask]

    rows.append({
        "scenario": name,
        "samples": len(group),
        "mA_min": group["mA"].min(),
        "mA_mean": group["mA"].mean(),
        "mA_max": group["mA"].max(),
        "rpm_min": group["rpm"].min(),
        "rpm_mean": group["rpm"].mean(),
        "rpm_max": group["rpm"].max()
    })

result = pd.DataFrame(rows)

print("\n=== FEATURE SEPARATION ===")
print(result.round(2).to_string(index=False))

# Kiem tra cac quy tac phan biet tham khao
# Chi danh gia, khong thay doi nhan
rules = {
    "stall_candidate": (
        (val["mA"] > 900) &
        (val["rpm"] < 30)
    ),
    "overload_candidate": (
        (val["mA"] >= 600) &
        (val["mA"] <= 700) &
        (val["rpm"] >= 60) &
        (val["rpm"] <= 70)
    )
}

print("\n=== RULE COVERAGE ===")

for rule_name, mask in rules.items():
    print(f"\n{rule_name}")
    print(pd.crosstab(
        val["scenario"],
        mask,
        rownames=["scenario"],
        colnames=["rule_match"]
    ))

print("\n=== KIEM TRA ===")

passed = (
    len(result) == 6
    and result["samples"].gt(0).all()
    and result["samples"].sum() <= len(val)
    and np.isfinite(
        result.select_dtypes(include="number")
    ).all().all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
