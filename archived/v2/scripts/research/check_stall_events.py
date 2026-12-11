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
FILE = _resolve_data(os.path.join(BASE_DIR, "..", "data", "dataset_time_fixed.csv"), version='v2')

df = pd.read_csv(_resolve_data(FILE, version='v2'))

stall = df[df["scenario"] == "anomaly_stall"].copy()
stall = stall.sort_values("ms").reset_index(drop=True)

# Tach cac doan lien tuc co label = 1
is_stall = stall["label"].eq(1)
starts = is_stall & ~is_stall.shift(fill_value=False)
event_id = starts.cumsum()

events = []

for _, group in stall[is_stall].groupby(event_id[is_stall]):
    start = int(group["ms"].iloc[0])
    end = int(group["ms"].iloc[-1])
    duration = len(group) * 0.1

    events.append({
        "start_s": start / 1000,
        "end_s": (end + 100) / 1000,
        "duration_s": duration,
        "samples": len(group),
        "mean_mA": round(group["mA"].mean(), 2),
        "mean_rpm": round(group["rpm"].mean(), 2),
        "min_rpm": group["rpm"].min(),
        "max_mA": group["mA"].max()
    })

result = pd.DataFrame(events)

print("\n=== CAC SU KIEN KET TRUC ===")
print(result.to_string(index=False))

print("\n=== KIEM TRA ===")
print("So su kien:", len(result))
print("Tong mau ket:", int(is_stall.sum()))
print("Tong mau binh thuong:", int((~is_stall).sum()))

expected_starts = np.array([10.0, 30.0, 50.0])

passed = (
    len(result) == 3
    and np.allclose(result["start_s"], expected_starts)
    and np.allclose(result["duration_s"], 1.5)
    and is_stall.sum() == 45
)

print("KET QUA:", "PASS" if passed else "FAIL")
