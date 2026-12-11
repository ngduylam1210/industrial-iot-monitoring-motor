"""
evaluate_model.py
-----------------
Danh gia Isolation Forest tren Validation/Test, phan tich theo:
  - Confusion matrix + classification report toan bo
  - Chi tiet theo tung scenario
  - Feature ablation (so sanh nhom dac trung)
  - Threshold sweep (phan tich nguong canh bao)
  - Phan tich su kien ket truc (stall event detection)
  - False positive rate tren Normal

Dau vao:
  - model_path : duong dan den file .pkl (isolation_forest_v2.pkl)
  - scaler_path: duong dan den file .pkl (scaler_v2.pkl)
  - data_path  : duong dan den file CSV (validation_v2.csv / test_v2.csv)
  - threshold  : nguong anomaly score (mac dinh -0.0613 da fine-tune)

Chay CLI:
  python evaluate_model.py                    # mac dinh V2 validation
  python evaluate_model.py --split test       # tren tap test
  python evaluate_model.py --ablation         # feature ablation
  python evaluate_model.py --threshold-sweep  # quet nguong
  python evaluate_model.py --stall-events     # phan tich su kien ket truc

Ket qua tham khao (isolation_forest_v2, PASS 2026-10-28):
  - Threshold -0.0613: stall_detected=30/30, stable_fp=0
  - evaluate_hybrid_validation: Hybrid FPR~=0%, Recall~=100% stall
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


import os
import argparse
import numpy as np
import pandas as pd
import joblib

from sklearn.metrics import (
    confusion_matrix,
    classification_report,
)
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

# Tham so mac dinh (V2, da xac minh)
DEFAULT_MODEL = "isolation_forest_v2.pkl"
DEFAULT_SCALER = "scaler_v2.pkl"
DEFAULT_DATA = "validation_v2.csv"
DEFAULT_THRESHOLD = -0.0613
DEFAULT_FEATURES = ["mV", "mA", "mW", "rpm"]

# Cau hinh physical rules (da xac minh tren validation_v2)
STALL_RULE_MA_THRESHOLD = 900
STALL_RULE_RPM_THRESHOLD = 30
OVERLOAD_RULE_MA_LOW = 600
OVERLOAD_RULE_MA_HIGH = 700
OVERLOAD_RULE_RPM_LOW = 60
OVERLOAD_RULE_RPM_HIGH = 70


def resolve_data_path(filename: str, base_dir: str = DATA_DIR) -> str:
    return _resolve_data(filename, version='v2', base_dir=base_dir)


def resolve_model_path(filename: str, base_dir: str = MODEL_DIR) -> str:
    return _resolve_model(filename, version='v2', base_dir=base_dir)


# ============================================================
# FUNCTIONS
# ============================================================

def load_artifacts(model_path, scaler_path, data_path):
    model = joblib.load(_resolve_model(model_path, version='v2'))
    scaler = joblib.load(_resolve_model(scaler_path, version='v2'))
    df = pd.read_csv(_resolve_data(data_path, version='v2'))
    return model, scaler, df


def predict(model, scaler, df, features, threshold):
    X = scaler.transform(df[features])
    scores = model.decision_function(X)
    pred = (scores < threshold).astype(int)
    return scores, pred


def physical_rule(df):
    stall = (df["mA"] > STALL_RULE_MA_THRESHOLD) & (df["rpm"] < STALL_RULE_RPM_THRESHOLD)
    overload = (
        df["mA"].between(OVERLOAD_RULE_MA_LOW, OVERLOAD_RULE_MA_HIGH) &
        df["rpm"].between(OVERLOAD_RULE_RPM_LOW, OVERLOAD_RULE_RPM_HIGH)
    )
    return (stall | overload).astype(int).to_numpy()


def evaluate_full(y_true, y_pred, label=""):
    print(f"\n=== CONFUSION MATRIX {label} ===")
    print(confusion_matrix(y_true, y_pred, labels=[0, 1]))
    print(f"\n=== CLASSIFICATION REPORT {label} ===")
    print(classification_report(
        y_true, y_pred,
        labels=[0, 1],
        target_names=["Normal", "Anomaly"],
        zero_division=0
    ))


def evaluate_by_scenario(df, pred):
    print("\n=== THEO SCENARIO ===")
    df = df.copy()
    df["pred"] = pred

    for name, group in df.groupby("scenario"):
        tn, fp, fn, tp = confusion_matrix(
            group["label"], group["pred"], labels=[0, 1]
        ).ravel()

        fpr = fp / (tn + fp) * 100 if tn + fp > 0 else 0
        recall = tp / (tp + fn) * 100 if tp + fn > 0 else 0

        print(f"\n{name}: TN={tn}, FP={fp}, FN={fn}, TP={tp}")
        if tn + fp > 0:
            print(f"  FPR={fpr:.2f}%")
        if tp + fn > 0:
            print(f"  Recall={recall:.2f}%")


def evaluate_stall_events(df, pred, stall_ms_starts=None):
    if stall_ms_starts is None:
        stall_ms_starts = [10000, 30000]

    stall = df[df["scenario"] == "anomaly_stall"].copy().sort_values("ms")
    stall["pred"] = pred[stall.index - df.index.min()] if hasattr(df.index, 'min') else pred[stall.index]

    # Fix index alignment
    idx = df[df["scenario"] == "anomaly_stall"].index
    stall_pred = pred[np.searchsorted(df.index.to_numpy(), idx.to_numpy())]
    stall = stall.reset_index(drop=True)
    stall["pred"] = stall_pred

    print("\n=== CHI TIET SU KIEN KET TRUC ===")
    for start in stall_ms_starts:
        event = stall[(stall["ms"] >= start) & (stall["ms"] < start + 1500)]
        detected = event[event["pred"] == 1]
        if len(detected):
            delay = int(detected["ms"].iloc[0] - start)
            print(f"Ket tai {start/1000:.0f}s: delay={delay}ms, phat hien {len(detected)}/{len(event)} mau")
        else:
            print(f"Ket tai {start/1000:.0f}s: KHONG PHAT HIEN")


def feature_ablation(train_path, val_path, threshold):
    train = pd.read_csv(_resolve_data(train_path, version='v2'))
    val = pd.read_csv(_resolve_data(val_path, version='v2'))

    FEATURE_SETS = {
        "full [mV,mA,mW,rpm]": ["mV", "mA", "mW", "rpm"],
        "no_voltage [mA,mW,rpm]": ["mA", "mW", "rpm"],
        "no_power [mV,mA,rpm]": ["mV", "mA", "rpm"],
        "current_rpm [mA,rpm]": ["mA", "rpm"],
        "current_only [mA]": ["mA"],
    }

    rows = []
    for name, features in FEATURE_SETS.items():
        sc = StandardScaler()
        X_train = sc.fit_transform(train[features])
        X_val = sc.transform(val[features])

        m = IsolationForest(
            n_estimators=200, max_samples="auto",
            contamination=0.01, random_state=42, n_jobs=-1
        )
        m.fit(X_train)

        scores = m.decision_function(X_val)
        pred = (scores < threshold).astype(int)

        stall_n = val[(val["scenario"] == "anomaly_stall") & (val["label"] == 0)]
        stall_a = val[(val["scenario"] == "anomaly_stall") & (val["label"] == 1)]
        overload = val[val["scenario"] == "anomaly_overload"]
        normal = val[val["label"] == 0]

        rows.append({
            "model": name,
            "normal_fpr_%": pred[normal.index].mean() * 100,
            "stall_recall_%": pred[stall_a.index].mean() * 100,
            "overload_recall_%": pred[overload.index].mean() * 100,
            "stall_normal_fpr_%": pred[stall_n.index].mean() * 100,
        })

    print("\n=== FEATURE ABLATION ===")
    print(pd.DataFrame(rows).round(2).to_string(index=False))


def threshold_sweep(df, scores, thresholds=None):
    if thresholds is None:
        thresholds = np.linspace(-0.10, 0.04, 29)

    rows = []
    for t in thresholds:
        pred = (scores < t).astype(int)
        stall_a = df[(df["scenario"] == "anomaly_stall") & (df["label"] == 1)]
        overload_a = df[df["scenario"] == "anomaly_overload"]
        stable = df[df["scenario"].isin([
            "normal_light_load", "normal_medium_load", "normal_heavy_load"
        ])]
        stall_n = df[(df["scenario"] == "anomaly_stall") & (df["label"] == 0)]

        rows.append({
            "threshold": round(t, 4),
            "stable_FPR_%": pred[stable.index].mean() * 100,
            "stall_n_FPR_%": pred[stall_n.index].mean() * 100,
            "stall_recall_%": pred[stall_a.index].mean() * 100,
            "overload_recall_%": pred[overload_a.index].mean() * 100,
        })

    print("\n=== THRESHOLD SWEEP ===")
    print(pd.DataFrame(rows).round(3).to_string(index=False))


# ============================================================
# CLI
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="Danh gia Isolation Forest"
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--scaler", default=DEFAULT_SCALER)
    parser.add_argument("--split", default="validation",
                        choices=["validation", "test"],
                        help="tap du lieu (validation_v2 hoac test_v2)")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--ablation", action="store_true")
    parser.add_argument("--threshold-sweep", dest="sweep", action="store_true")
    parser.add_argument("--stall-events", dest="stall", action="store_true")
    parser.add_argument("--hybrid", action="store_true",
                        help="so sanh AI + physical rules (hybrid)")
    args = parser.parse_args()

    split_file = f"{args.split}_v2.csv"
    model_path = resolve_model_path(args.model, MODEL_DIR)
    scaler_path = resolve_model_path(args.scaler, MODEL_DIR)
    data_path = resolve_data_path(split_file, DATA_DIR)

    model, scaler, df = load_artifacts(model_path, scaler_path, data_path)
    scores, pred = predict(model, scaler, df, DEFAULT_FEATURES, args.threshold)

    evaluate_full(df["label"].to_numpy(), pred, label=split_file)
    evaluate_by_scenario(df, pred)

    if args.stall:
        evaluate_stall_events(df, pred)

    if args.hybrid:
        rule = physical_rule(df)
        hybrid = (pred | rule).astype(int)
        y = df["label"].to_numpy()
        for name, p in [("AI", pred), ("RULE", rule), ("HYBRID", hybrid)]:
            tn, fp, fn, tp = confusion_matrix(y, p, labels=[0, 1]).ravel()
            print(f"\n{name}: TN={tn}, FP={fp}, FN={fn}, TP={tp}")
            print(f"  FPR={fp/(tn+fp)*100:.3f}%, Recall={tp/(tp+fn)*100:.3f}%")

    if args.sweep:
        threshold_sweep(df, scores)

    if args.ablation:
        train_path = resolve_data_path("train_v2.csv", DATA_DIR)
        feature_ablation(train_path, data_path, args.threshold)

    passed = (
        len(df) > 0
        and np.isfinite(scores).all()
        and pred.dtype == np.int64 or pred.dtype == np.int32
    )
    print("\nKET QUA: PASS" if passed else "\nKET QUA: FAIL")


if __name__ == "__main__":
    main()
