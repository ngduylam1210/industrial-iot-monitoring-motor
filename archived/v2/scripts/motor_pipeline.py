"""
motor_pipeline.py
-----------------
Pipeline xu ly tin hieu, suy luan AI (Isolation Forest), quy tac vat ly (Physical Rules)
va loc canh bao thoi gian (Temporal Filter + State Machine) cho he thong giam sat dong co.

Kien truc 3 tang:
  1. Signal & Feature Layer : Chuan hoa tin hieu [mV, mA, mW, rpm], tinh mW neu thieu.
  2. Detection Layer        :
     - AI Anomaly Detector : StandardScaler + IsolationForest (score < threshold).
     - Physical Rule Engine: Luat Stall (mA > 900, rpm < 30) va Overload (mA 600-700, rpm 60-70).
     - Hybrid Logic        : raw_anomaly = ai_anomaly | rule_anomaly.
  3. Alarm Management Layer :
     - Sliding Causal Filter (k/5, mac dinh 3/5).
     - Alarm State Machine (on_k=3, off_n=3) chong rung canh bao (anti-chatter).

Ho tro ca 2 che do:
  - Streaming: process_sample(mV, mA, rpm, mW=None) cho tung mau realtime.
  - Batch    : process_batch(df) cho toan bo tap du lieu CSV / DataFrame.

Dung chuan xac minh V2:
  - Model: isolation_forest_v2.pkl
  - Scaler: scaler_v2.pkl
  - Nguong AI: -0.0613
  - Filter: 3/5 sliding hoac State Machine on=3/5, off=3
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
from collections import deque
from typing import Dict, Any, Optional, Union, List, Tuple
import numpy as np
import pandas as pd
import joblib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

# Import module loc canh bao dung chung
sys.path.insert(0, BASE_DIR)
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
from alarm_filter import sliding_filter, state_machine, count_runs, alarm_stats

# Cac hang so va nguong mac dinh da xac minh
DEFAULT_MODEL_FILE = "isolation_forest_v2.pkl"
DEFAULT_SCALER_FILE = "scaler_v2.pkl"
DEFAULT_AI_THRESHOLD = -0.0613
FEATURES = ["mV", "mA", "mW", "rpm"]

# Nguong quy tac vat ly
STALL_MA_THRESHOLD = 900.0
STALL_RPM_THRESHOLD = 30.0
OVERLOAD_MA_LOW = 600.0
OVERLOAD_MA_HIGH = 700.0
OVERLOAD_RPM_LOW = 60.0
OVERLOAD_RPM_HIGH = 70.0


def resolve_data_path(filename: str, base_dir: str = DATA_DIR) -> str:
    return _resolve_data(filename, version='v2', base_dir=base_dir)


def resolve_model_path(filename: str, base_dir: str = MODEL_DIR) -> str:
    return _resolve_model(filename, version='v2', base_dir=base_dir)


class MotorPipeline:
    """
    Pipeline giam sat va phat hien bat thuong dong co.
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        scaler_path: Optional[str] = None,
        ai_threshold: float = DEFAULT_AI_THRESHOLD,
        filter_k: int = 3,
        filter_window: int = 5,
        state_off_n: int = 3,
    ):
        self.ai_threshold = ai_threshold
        self.filter_k = filter_k
        self.filter_window = filter_window
        self.state_off_n = state_off_n

        model_p = model_path or resolve_model_path(DEFAULT_MODEL_FILE, MODEL_DIR)
        scaler_p = scaler_path or resolve_model_path(DEFAULT_SCALER_FILE, MODEL_DIR)

        self.model = None
        self.scaler = None
        if os.path.exists(model_p) and os.path.exists(scaler_p):
            self.model = joblib.load(_resolve_model(model_p, version='v2'))
            self.scaler = joblib.load(_resolve_model(scaler_p, version='v2'))
        else:
            print(f"[CẢNH BÁO] Không tìm thấy model hoặc scaler tại {model_p}, {scaler_p}")

        # Streaming state
        self._raw_history = deque(maxlen=filter_window)
        self._alarm_active = False
        self._consecutive_normal = 0
        self._sample_index = 0

    def reset_stream(self):
        """Dat lai trang thai bo dem streaming."""
        self._raw_history.clear()
        self._alarm_active = False
        self._consecutive_normal = 0
        self._sample_index = 0

    @staticmethod
    def check_physical_rules(mA: float, rpm: float) -> Tuple[bool, str]:
        """
        Kiem tra quy tac vat ly:
        - Ket truc (Stall): mA > 900 va rpm < 30
        - Qua tai (Overload): mA trong [600, 700] va rpm trong [60, 70]
        """
        if mA > STALL_MA_THRESHOLD and rpm < STALL_RPM_THRESHOLD:
            return True, "STALL_RULE"
        if (OVERLOAD_MA_LOW <= mA <= OVERLOAD_MA_HIGH) and (OVERLOAD_RPM_LOW <= rpm <= OVERLOAD_RPM_HIGH):
            return True, "OVERLOAD_RULE"
        return False, "NONE"

    def predict_ai_single(self, mV: float, mA: float, mW: float, rpm: float) -> Tuple[float, bool]:
        """Du doan bat thuong bang mo hinh AI tren 1 mau."""
        if self.model is None or self.scaler is None:
            return 0.0, False

        X_df = pd.DataFrame([[mV, mA, mW, rpm]], columns=FEATURES)
        X_scaled = self.scaler.transform(X_df)
        score = float(self.model.decision_function(X_scaled)[0])
        ai_flag = bool(score < self.ai_threshold)
        return score, ai_flag

    def process_sample(
        self,
        mV: float,
        mA: float,
        rpm: float,
        mW: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Xu ly 1 mau theo thoi gian thuc (streaming mode).
        Tra ve dict ket qua day du:
          - score, ai_anomaly, rule_anomaly, raw_anomaly,
          - sliding_alarm, state_alarm, anomaly_source
        """
        if mW is None:
            mW = (mV * mA) / 1000.0

        score, ai_flag = self.predict_ai_single(mV, mA, mW, rpm)
        rule_flag, rule_source = self.check_physical_rules(mA, rpm)

        raw_anomaly = ai_flag or rule_flag

        # Xac dinh nguon bat thuong
        if rule_flag:
            source = rule_source
        elif ai_flag:
            source = "AI_ISOLATION_FOREST"
        else:
            source = "NORMAL"

        # Cap nhat sliding window
        self._raw_history.append(int(raw_anomaly))
        sliding_alarm = bool(sum(self._raw_history) >= self.filter_k)

        # Cap nhat state machine
        if not self._alarm_active:
            if sum(self._raw_history) >= self.filter_k:
                self._alarm_active = True
                self._consecutive_normal = 0
        else:
            if not raw_anomaly:
                self._consecutive_normal += 1
            else:
                self._consecutive_normal = 0

            if self._consecutive_normal >= self.state_off_n:
                self._alarm_active = False
                self._consecutive_normal = 0

        self._sample_index += 1

        return {
            "index": self._sample_index,
            "mV": mV,
            "mA": mA,
            "mW": mW,
            "rpm": rpm,
            "score": score,
            "ai_anomaly": ai_flag,
            "rule_anomaly": rule_flag,
            "raw_anomaly": raw_anomaly,
            "sliding_alarm": sliding_alarm,
            "state_alarm": self._alarm_active,
            "source": source
        }

    def process_batch(
        self,
        df: pd.DataFrame,
        features: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Xu ly toan bo DataFrame (batch mode).
        Tao ra cac cot: score, ai_anomaly, rule_anomaly, raw_anomaly,
        sliding_alarm, state_alarm, source.
        """
        res = df.copy()
        if "mW" not in res.columns:
            res["mW"] = (res["mV"] * res["mA"]) / 1000.0

        feat = features or FEATURES
        if self.model is not None and self.scaler is not None:
            X = self.scaler.transform(res[feat])
            scores = self.model.decision_function(X)
            ai_pred = (scores < self.ai_threshold).astype(int)
        else:
            scores = np.zeros(len(res), dtype=float)
            ai_pred = np.zeros(len(res), dtype=int)

        # Quy tac vat ly vector hoa
        stall_mask = (res["mA"] > STALL_MA_THRESHOLD) & (res["rpm"] < STALL_RPM_THRESHOLD)
        overload_mask = (
            res["mA"].between(OVERLOAD_MA_LOW, OVERLOAD_MA_HIGH) &
            res["rpm"].between(OVERLOAD_RPM_LOW, OVERLOAD_RPM_HIGH)
        )
        rule_pred = (stall_mask | overload_mask).astype(int).to_numpy()

        raw_pred = (ai_pred | rule_pred).astype(int)

        # Loc thoi gian dung alarm_filter.py
        sliding = sliding_filter(raw_pred, k=self.filter_k, window=self.filter_window)
        state = state_machine(raw_pred, on_k=self.filter_k, off_n=self.state_off_n, window=self.filter_window)

        res["score"] = scores
        res["ai_anomaly"] = ai_pred
        res["rule_anomaly"] = rule_pred
        res["raw_anomaly"] = raw_pred
        res["sliding_alarm"] = sliding
        res["state_alarm"] = state

        # Ghi chu nguon
        source = np.full(len(res), "NORMAL", dtype=object)
        source[ai_pred == 1] = "AI_ISOLATION_FOREST"
        source[overload_mask.to_numpy()] = "OVERLOAD_RULE"
        source[stall_mask.to_numpy()] = "STALL_RULE"
        res["source"] = source

        return res


# ============================================================
# SELF-TEST & CLI
# ============================================================

def self_test():
    print("\n=== KIEM TRA MOTOR PIPELINE ===")
    pipeline = MotorPipeline()
    if pipeline.model is None:
        print("[LOI] Khong the load model/scaler.")
        return False

    # 1. Kiem tra streaming voi sample binh thuong
    s_normal = pipeline.process_sample(mV=11700, mA=100, rpm=140)
    print("Normal sample:", s_normal)
    assert not s_normal["raw_anomaly"], "Normal sample khong duoc bao anomaly"
    assert s_normal["source"] == "NORMAL"

    # 2. Kiem tra sample Stall
    s_stall = pipeline.process_sample(mV=11300, mA=1050, rpm=10)
    print("Stall sample:", s_stall)
    assert s_stall["raw_anomaly"], "Stall sample phai bao anomaly"
    assert s_stall["rule_anomaly"]
    assert s_stall["source"] == "STALL_RULE"

    # 3. Kiem tra Batch mode tren tap du lieu validation_v2
    val_path = resolve_data_path("validation_v2.csv")
    if os.path.exists(val_path):
        val_df = pd.read_csv(_resolve_data(val_path, version='v2'))
        out_df = pipeline.process_batch(val_df)
        print("\nBatch processed validation_v2.csv:")
        print(f"Total samples: {len(out_df)}")
        print(f"Raw anomalies: {out_df['raw_anomaly'].sum()}")
        print(f"Sliding alarms: {out_df['sliding_alarm'].sum()}")
        print(f"State alarms: {out_df['state_alarm'].sum()}")

        # Assert stall anomaly duoc phat hien hoan toan
        stall_df = out_df[(out_df["scenario"] == "anomaly_stall") & (out_df["label"] == 1)]
        assert len(stall_df) > 0
        stall_recall = stall_df["raw_anomaly"].mean() * 100
        print(f"Stall recall: {stall_recall:.2f}%")
        assert stall_recall >= 95.0, f"Stall recall qua thap: {stall_recall}%"

    print("\n[PASS] MotorPipeline self-test thanh cong!")
    return True


if __name__ == "__main__":
    success = self_test()
    sys.exit(0 if success else 1)
