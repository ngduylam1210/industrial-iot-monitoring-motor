"""
train_model.py
--------------
Module hop nhat huan luyen mo hinh Isolation Forest cho he thong giam sat dong co.
Ho tro cac phien ban du lieu V1, V2, V3.

Nguyen tac an toan nghiem ngat:
  - Khong tu y thay doi thong so huan luyen:
      n_estimators=200, contamination=0.01, random_state=42, n_jobs=-1.
  - Khong ghi de model da huan luyen neu khong co co --save va --overwrite.
  - Khong lam ro ri du lieu giua Train, Validation va Test.
  - Kiem tra dieu kien bat bien: tap Train chi chua du lieu Normal (label=0).

Cach dung:
  python train_model.py --version v2                  # Chay danh gia huan luyen (khong ghi de)
  python train_model.py --version v1
  python train_model.py --version v3
  python train_model.py --version v2 --save --overwrite  # Chi khi co yeu cau ro rang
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
import sys
import argparse
import numpy as np
import pandas as pd
import joblib

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix, classification_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

FEATURES = ["mV", "mA", "mW", "rpm"]
HYPERPARAMETERS = {
    "n_estimators": 200,
    "max_samples": "auto",
    "contamination": 0.01,
    "random_state": 42,
    "n_jobs": -1
}

CONFIGS = {
    "v1": {
        "train_csv": "train.csv",
        "val_csv": "validation.csv",
        "scaler_file": "scaler.pkl",
        "model_file": "isolation_forest_v1.pkl",
        "features": ["mV", "mA", "mW", "rpm"],
    },
    "v2": {
        "train_csv": "train_v2.csv",
        "val_csv": "validation_v2.csv",
        "scaler_file": "scaler_v2.pkl",
        "model_file": "isolation_forest_v2.pkl",
        "features": ["mV", "mA", "mW", "rpm"],
    },
    "v3": {
        "train_csv": "train_normal_v3.csv",
        "val_csv": "validation_normal_v3.csv",
        "scaler_file": "scaler_v3.pkl",
        "model_file": "isolation_forest_v3.pkl",
        "features": ["mA", "rpm"],
    }
}


def resolve_data_path(filename: str, base_dir: str = DATA_DIR) -> str:
    return _resolve_data(filename, version='v2', base_dir=base_dir)


def resolve_model_path(filename: str, base_dir: str = MODEL_DIR) -> str:
    return _resolve_model(filename, version='v2', base_dir=base_dir)


def train_isolation_forest(
    version: str = "v2",
    save_model: bool = False,
    overwrite: bool = False,
    data_dir: str = DATA_DIR,
    model_dir: str = MODEL_DIR
) -> dict:
    if version not in CONFIGS:
        raise ValueError(f"Phiên bản không hợp lệ: {version}. Chọn từ {list(CONFIGS.keys())}")

    # ORG-001: default outputs belong to the selected archived version.
    if data_dir == DATA_DIR:
        data_dir = _data_directory(version)
    if model_dir == MODEL_DIR:
        model_dir = _model_directory(version)

    cfg = CONFIGS[version]
    train_path = resolve_data_path(cfg["train_csv"], data_dir)
    val_path = resolve_data_path(cfg["val_csv"], data_dir)
    scaler_path = resolve_model_path(cfg["scaler_file"], model_dir)
    model_path = resolve_model_path(cfg["model_file"], model_dir)

    print(f"\n=======================================================")
    print(f"  HUAN LUYEN ISOLATION FOREST - PHIEN BAN {version.upper()}")
    print(f"=======================================================")
    print(f"Train data: {train_path}")
    print(f"Validation data: {val_path}")

    if not os.path.exists(train_path):
        raise FileNotFoundError(f"Khong tim thay tap train: {train_path}")

    train_df = pd.read_csv(_resolve_data(train_path, version='v2'))
    val_df = pd.read_csv(_resolve_data(val_path, version='v2')) if os.path.exists(val_path) else None

    # Kiem tra an toan du lieu
    if "label" in train_df.columns:
        assert train_df["label"].eq(0).all(), "Tap Train chi duoc chua du lieu binh thuong (label=0)!"

    features = cfg["features"]
    print(f"Dac trung ({len(features)}): {features}")
    print(f"So mau Train: {len(train_df)}")

    # Xu ly Scaler
    if os.path.exists(scaler_path) and not (save_model and overwrite):
        print(f"Tai scaler hien co tu: {scaler_path}")
        scaler = joblib.load(_resolve_model(scaler_path, version='v2'))
        X_train = scaler.transform(train_df[features])
    else:
        print("Fit StandardScaler moi tren tap Train...")
        scaler = StandardScaler()
        X_train = scaler.fit_transform(train_df[features])

    # Khoi tao va huan luyen mo hinh voi tham so co dinh
    print(f"Khoi tao IsolationForest voi params: {HYPERPARAMETERS}")
    model = IsolationForest(**HYPERPARAMETERS)
    model.fit(X_train)
    print("Huan luyen hoan thanh!")

    train_scores = model.decision_function(X_train)
    train_pred = (model.predict(X_train) == -1).astype(int)

    train_fpr = float(train_pred.mean() * 100)
    print(f"\n--- KET QUA TREN TAP TRAIN ---")
    print(f"Tong mau: {len(train_pred)}")
    print(f"So mau bi gan co bat thuong: {train_pred.sum()} ({train_fpr:.2f}%)")
    print(f"Score min: {train_scores.min():.4f}, mean: {train_scores.mean():.4f}, max: {train_scores.max():.4f}")

    results = {
        "version": version,
        "train_samples": len(train_df),
        "train_fpr": train_fpr,
        "model": model,
        "scaler": scaler
    }

    # Danh gia tren tap Validation neu co
    if val_df is not None:
        X_val = scaler.transform(val_df[features])
        val_scores = model.decision_function(X_val)
        val_pred = (model.predict(X_val) == -1).astype(int)

        print(f"\n--- KET QUA TREN TAP VALIDATION ---")
        print(f"Tong mau: {len(val_df)}")
        if "label" in val_df.columns:
            y_true = val_df["label"].to_numpy()
            cm = confusion_matrix(y_true, val_pred, labels=[0, 1])
            print("Confusion Matrix [TN, FP / FN, TP]:")
            print(cm)
            print("\nClassification Report:")
            print(classification_report(y_true, val_pred, labels=[0, 1], target_names=["Normal", "Anomaly"], zero_division=0))
            results["val_cm"] = cm.tolist()
        else:
            val_fpr = float(val_pred.mean() * 100)
            print(f"Ty le bao dong tren Validation: {val_fpr:.2f}%")
            results["val_fpr"] = val_fpr

    # Luu model an toan
    if save_model:
        if os.path.exists(model_path) and not overwrite:
            print(f"[CANH BAO AN TOAN] Model da ton tai tai {model_path}. Tu choi ghi de!")
            print("Su dung co --overwrite neu thuc su muon cap nhat model.")
        else:
            os.makedirs(model_dir, exist_ok=True)
            joblib.dump(model, model_path)
            print(f"[THANH CONG] Da luu model tai: {model_path}")
            if not os.path.exists(scaler_path) or overwrite:
                joblib.dump(scaler, scaler_path)
                print(f"[THANH CONG] Da luu scaler tai: {scaler_path}")
    else:
        print("\n[CHẾ ĐỘ AN TOÀN] Không lưu đè model (dùng cờ --save --overwrite nếu cần lưu).")

    return results


def main():
    parser = argparse.ArgumentParser(description="Huan luyen Isolation Forest giam sat dong co")
    parser.add_argument("--version", choices=["v1", "v2", "v3"], default="v2", help="Phien ban du lieu/mo hinh")
    parser.add_argument("--save", action="store_true", help="Luu file model .pkl sau khi train")
    parser.add_argument("--overwrite", action="store_true", help="Cho phep ghi de model cu neu co")
    args = parser.parse_args()

    train_isolation_forest(
        version=args.version,
        save_model=args.save,
        overwrite=args.overwrite
    )


if __name__ == "__main__":
    main()
