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
import joblib
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = _model_directory('v2')

FEATURES = ["mV", "mA", "mW", "rpm"]
THRESHOLD = -0.0613

# Tinh huong thu nghiem gia dinh
# Dien ap la gia dinh, khong phai so do that.
cases = [
    ("normal_light", 12000, 100, 140, 0),
    ("normal_medium", 11850, 300, 100, 0),
    ("normal_heavy", 11712, 475, 80, 0),

    ("overload_typical", 11595, 650, 65, 1),
    ("stall_typical", 11300, 1050, 10, 1),

    ("overload_low_rpm", 11580, 650, 55, 1),
    ("overload_high_current", 11550, 750, 58, 1),
    ("stall_below_900mA", 11400, 850, 20, 1),
    ("stall_rpm_above_30", 11380, 950, 35, 1),
    ("high_current_low_rpm", 11500, 800, 40, 1)
]

df = pd.DataFrame(
    cases,
    columns=["case", "mV", "mA", "rpm", "expected"]
)

# Cong suat tinh tu dien ap va dong dien
df["mW"] = np.rint(
    df["mV"] * df["mA"] / 1000
).astype(int)

# Rule hien tai
stall_rule = (
    (df["mA"] > 900) &
    (df["rpm"] < 30)
)

overload_rule = (
    df["mA"].between(600, 700) &
    df["rpm"].between(60, 70)
)

df["rule"] = (
    stall_rule | overload_rule
).astype(int)

# Isolation Forest V2
scaler = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "scaler_v2.pkl"), version='v2')
)

model = joblib.load(
    _resolve_model(os.path.join(MODEL_DIR, "isolation_forest_v2.pkl"), version='v2')
)

X = scaler.transform(df[FEATURES])

df["score"] = model.decision_function(X)

df["ai"] = (
    df["score"] < THRESHOLD
).astype(int)

# Ket hop OR
df["hybrid"] = (
    (df["rule"] == 1) |
    (df["ai"] == 1)
).astype(int)

print("\n=== HYBRID BOUNDARY TEST ===")

print(df[
    ["case", "expected", "rule", "ai", "hybrid", "score"]
].round(5).to_string(index=False))

print("\n=== SO SANH ===")

for method in ["rule", "ai", "hybrid"]:
    correct = int(
        (df[method] == df["expected"]).sum()
    )

    fn = int((
        (df["expected"] == 1) &
        (df[method] == 0)
    ).sum())

    fp = int((
        (df["expected"] == 0) &
        (df[method] == 1)
    ).sum())

    print(f"\n{method.upper()}")
    print("Correct:", correct, "/", len(df))
    print("False Negative:", fn)
    print("False Positive:", fp)

print("\n=== KIEM TRA ===")

passed = (
    len(df) == 10
    and np.isfinite(df["score"]).all()
    and df[["rule", "ai", "hybrid"]]
        .isin([0, 1]).all().all()
    and (df["hybrid"] >= df["rule"]).all()
    and (df["hybrid"] >= df["ai"]).all()
)

print("KET QUA:", "PASS" if passed else "FAIL")
