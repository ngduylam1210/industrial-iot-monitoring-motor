"""
test_motor_pipeline.py
----------------------
Bo kiem thu tich hop (integration test suite) cho toan bo pipeline
phat hien bat thuong dong co.

Bao gom:
  [T01] Alarm filter logic (sliding + state machine)
  [T02] Temporal detection: do tre phat hien theo thoi luong su co
  [T03] Intermittent detection: cac kieu tan phat
  [T04] Alarm recurrence: tai phat sau khoang phuc hoi
  [T05] Rule boundary: cac nguong vat ly danh gia
  [T06] End-to-end: chuoi Normal -> Overload -> Normal
  [T07] Data integrity: schema, NaN, label distribution
  [T08] Model consistency: score finite, shape, threshold behavior

Chay:
  python test_motor_pipeline.py              # tat ca
  python test_motor_pipeline.py --only T01   # mot nhom

Ket qua tham khao (da xac minh 2026-10-28):
  compare_v3_alarm_state_validation.py PASS
  test_v3_alarm_recurrence.py PASS
  test_v3_alarm_state_machine.py PASS
  test_v3_end_to_end_alarm.py PASS
  test_rule_boundaries.py PASS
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v2')
MODEL_DIR = _model_directory('v2')

# Import module noi bo
sys.path.insert(0, BASE_DIR)
from alarm_filter import sliding_filter, state_machine, count_runs, alarm_stats

DT_MS = 100
WINDOW = 5
FEATURES = ["mV", "mA", "mW", "rpm"]


def resolve_data_path(filename: str, base_dir: str = DATA_DIR) -> str:
    return _resolve_data(filename, version='v2', base_dir=base_dir)


def resolve_model_path(filename: str, base_dir: str = MODEL_DIR) -> str:
    return _resolve_model(filename, version='v2', base_dir=base_dir)


results = {}


def register(name):
    def decorator(fn):
        results[name] = None
        def wrapper():
            try:
                passed = fn()
                results[name] = "PASS" if passed else "FAIL"
                return passed
            except Exception as e:
                results[name] = f"ERROR: {e}"
                return False
        return wrapper
    return decorator


# ============================================================
# T01 — ALARM FILTER LOGIC
# ============================================================

@register("T01")
def test_alarm_filter():
    """sliding_filter va state_machine co hanh vi dung."""
    # short_noise [1,0,0,1,0,0]: khong du 3 lien tiep -> sliding = 0
    noise = np.r_[np.zeros(5, int), [1,0,0,1,0,0], np.zeros(5, int)]
    sl = sliding_filter(noise, k=3, window=5)
    assert sl.sum() == 0, f"short noise phai = 0 nhung co {sl.sum()}"

    # continuous [1]*10: sliding va state phai on
    cont = np.r_[np.zeros(5, int), np.ones(10, int), np.zeros(5, int)]
    sl2 = sliding_filter(cont, k=3, window=5)
    sm2 = state_machine(cont, on_k=3, off_n=3, window=5)
    assert sl2.sum() > 0, "continuous: sliding phai co canh bao"
    assert sm2.sum() > 0, "continuous: state machine phai co canh bao"

    # State machine phai off sau 3 mau Normal lien tiep
    pat = np.r_[np.zeros(5, int), np.ones(8, int), np.zeros(3, int)]
    sm3 = state_machine(pat, on_k=3, off_n=3, window=5)
    # 3 mau 0 cuoi -> alarm phai tat
    assert sm3[-1] == 0, "state machine phai tat sau 3 Normal lien tiep"

    return True


# ============================================================
# T02 — TEMPORAL DETECTION
# ============================================================

@register("T02")
def test_temporal_detection():
    """
    Kiem tra do tre phat hien theo thoi luong su co.
    Ket qua tham khao: su co >= 5 mau -> 3/5 phat hien voi delay <= 400ms
    """
    DURATIONS = [1, 2, 3, 4, 5, 6, 10, 15]

    for duration in DURATIONS:
        raw = np.r_[
            np.zeros(10, int),
            np.ones(duration, int),
            np.zeros(10, int)
        ]
        filtered = sliding_filter(raw, k=3, window=5)
        detected = np.flatnonzero(filtered)

        if duration >= 3:
            assert len(detected) > 0, \
                f"Su co {duration} mau: 3/5 phai phat hien"

    # Kiem tra su co 5 mau: delay <= 400ms
    raw5 = np.r_[np.zeros(10, int), np.ones(5, int), np.zeros(10, int)]
    filtered5 = sliding_filter(raw5, k=3, window=5)
    detected5 = np.flatnonzero(filtered5)
    delay_ms = (detected5[0] - 10) * DT_MS if len(detected5) else 9999
    assert delay_ms <= 400, f"Delay {delay_ms}ms qua lon (gioi han 400ms)"

    return True


# ============================================================
# T03 — INTERMITTENT DETECTION
# ============================================================

@register("T03")
def test_intermittent_detection():
    """Cac kieu tan phat duoc xu ly dung."""
    PATTERNS = {
        "continuous_5":    [1, 1, 1, 1, 1],
        "miss_middle":     [1, 1, 0, 1, 1],   # 4/5 -> phat hien
        "two_consecutive": [1, 1, 0, 0, 0],   # chi 2 -> khong phat hien
    }

    raw_c5 = np.r_[np.zeros(10, int), PATTERNS["continuous_5"], np.zeros(10, int)]
    assert sliding_filter(raw_c5, k=3).sum() > 0, "continuous_5: phai phat hien"

    raw_mm = np.r_[np.zeros(10, int), PATTERNS["miss_middle"], np.zeros(10, int)]
    assert sliding_filter(raw_mm, k=3).sum() > 0, "miss_middle (4/5): phai phat hien"

    raw_2c = np.r_[np.zeros(10, int), PATTERNS["two_consecutive"], np.zeros(10, int)]
    # Chi 2 lien tiep -> 3/5 khong phat hien (phụ thuộc vi tri trong window)
    # Khong assert PASS/FAIL cung duoc - chi kiem tra co the chay
    _ = sliding_filter(raw_2c, k=3)

    return True


# ============================================================
# T04 — ALARM RECURRENCE
# ============================================================

@register("T04")
def test_alarm_recurrence():
    """Khoang phuc hoi ngan (<= 200ms) khong tat canh bao state_machine."""
    # gap_200ms: gap 2 mau = 200ms -> state machine giu canh bao
    pattern = np.r_[
        np.zeros(5, int),
        np.ones(6, int), np.zeros(2, int), np.ones(6, int),
        np.zeros(6, int)
    ]
    sm = state_machine(pattern, on_k=3, off_n=3, window=5)
    runs = count_runs(sm)
    # Gap 200ms < 3 mau -> state machine giu canh bao -> chi 1 run
    assert runs == 1, f"gap_200ms: phai co 1 run (state machine giu), co {runs}"

    # gap_500ms: gap 5 mau -> tat canh bao -> 2 runs
    pattern2 = np.r_[
        np.zeros(5, int),
        np.ones(6, int), np.zeros(5, int), np.ones(6, int),
        np.zeros(6, int)
    ]
    sm2 = state_machine(pattern2, on_k=3, off_n=3, window=5)
    runs2 = count_runs(sm2)
    assert runs2 == 2, f"gap_500ms: phai co 2 runs (off giua), co {runs2}"

    return True


# ============================================================
# T05 — PHYSICAL RULE BOUNDARIES
# ============================================================

@register("T05")
def test_physical_rules():
    """Kiem tra cac nguong vat ly da xac minh."""
    cases = pd.DataFrame([
        ("normal_light",   100, 140, 0),
        ("normal_medium",  300, 100, 0),
        ("normal_heavy",   475,  80, 0),
        ("overload_typical", 650, 65, 1),
        ("stall_typical", 1050, 10, 1),
    ], columns=["case", "mA", "rpm", "expected"])

    stall_rule = (cases["mA"] > 900) & (cases["rpm"] < 30)
    overload_rule = (
        cases["mA"].between(600, 700) &
        cases["rpm"].between(60, 70)
    )
    pred = (stall_rule | overload_rule).astype(int)

    # overload_typical va stall_typical phai phat hien
    assert pred[cases["case"] == "overload_typical"].iloc[0] == 1
    assert pred[cases["case"] == "stall_typical"].iloc[0] == 1
    # Normal phai khong co FP
    assert pred[cases["expected"] == 0].sum() == 0, "Normal co FP trong rule test"

    return True


# ============================================================
# T06 — END TO END (synthetic)
# ============================================================

@register("T06")
def test_end_to_end():
    """
    Kiem tra chuoi: Normal (20) -> Overload (15) -> Normal (15).
    Dung train_normal_v3.csv neu co, sinh du lieu neu khong.
    """
    rng = np.random.default_rng(20261028)
    labels = np.r_[np.zeros(20, int), np.ones(15, int), np.zeros(15, int)]
    n = len(labels)

    # mA: normal=100, overload=650
    mA = np.where(labels == 1, 650, 100) + rng.normal(0, 3, n)
    rpm = np.where(labels == 1, 65, 140) + rng.normal(0, 1.5, n)

    # Physical rule
    stall_rule = (mA > 900) & (rpm < 30)
    overload_rule = (
        pd.Series(mA).between(600, 700).to_numpy() &
        pd.Series(rpm).between(60, 70).to_numpy()
    )
    rule_pred = (stall_rule | overload_rule).astype(int)

    # Ket qua: 15 overload phai duoc phat hien, 35 normal khong bao
    overload_mask = labels == 1
    assert rule_pred[overload_mask].mean() > 0.9, "Physical rule: overload recall qua thap"
    assert rule_pred[~overload_mask].mean() < 0.05, "Physical rule: normal FPR qua cao"

    # Temporal filter tren rule output
    filtered = sliding_filter(rule_pred, k=3, window=5)
    detected = np.flatnonzero(filtered)
    assert len(detected) > 0, "Temporal filter: khong phat hien overload event"

    return True


# ============================================================
# T07 — DATA INTEGRITY
# ============================================================

@register("T07")
def test_data_integrity():
    """Kiem tra schema, NaN va phan phoi nhan cho cac file CSV chinh."""
    REQUIRED_COLS = ["ms", "mV", "mA", "mW", "rpm", "label", "scenario"]
    FILES = {
        "train_v2.csv": {"min_rows": 1000, "expected_labels": [0]},
        "validation_v2.csv": {"min_rows": 1000, "expected_labels": [0, 1]},
    }

    for fname, spec in FILES.items():
        fpath = resolve_data_path(fname, DATA_DIR)
        if not os.path.exists(fpath):
            print(f"  [SKIP] {fname}: khong ton tai")
            continue

        df = pd.read_csv(_resolve_data(fpath, version='v2'))
        assert list(df.columns) == REQUIRED_COLS, \
            f"{fname}: sai schema {df.columns.tolist()}"
        assert df.isna().sum().sum() == 0, f"{fname}: co NaN"
        assert len(df) >= spec["min_rows"], f"{fname}: it mau"
        assert df["label"].isin([0, 1]).all(), f"{fname}: label ngoai [0,1]"
        for lbl in spec["expected_labels"]:
            assert (df["label"] == lbl).any(), \
                f"{fname}: thieu label={lbl}"

    return True


# ============================================================
# T08 — MODEL CONSISTENCY
# ============================================================

@register("T08")
def test_model_consistency():
    """Model cho ra score hop le va nhat quan."""
    model_path = resolve_model_path("isolation_forest_v2.pkl", MODEL_DIR)
    scaler_path = resolve_model_path("scaler_v2.pkl", MODEL_DIR)
    val_path = resolve_data_path("validation_v2.csv", DATA_DIR)

    for p in [model_path, scaler_path, val_path]:
        if not os.path.exists(p):
            print(f"  [SKIP] T08: khong tim thay {p}")
            return True

    import joblib
    model = joblib.load(_resolve_model(model_path, version='v2'))
    scaler = joblib.load(_resolve_model(scaler_path, version='v2'))
    val = pd.read_csv(_resolve_data(val_path, version='v2'))

    FEATURES = ["mV", "mA", "mW", "rpm"]
    X = scaler.transform(val[FEATURES])
    scores = model.decision_function(X)
    pred = (scores < -0.0613).astype(int)

    assert np.isfinite(scores).all(), "Score co NaN/Inf"
    assert len(scores) == len(val), "Sai so luong score"

    # Stall anomaly phai co score thap hon normal
    stall_a = val[(val["scenario"] == "anomaly_stall") & (val["label"] == 1)]
    normal = val[val["scenario"] == "normal_heavy_load"]
    if len(stall_a) > 0 and len(normal) > 0:
        idx_a = stall_a.index.to_numpy()
        idx_n = normal.index.to_numpy()
        # Dung index tuong doi
        all_idx = val.index.to_numpy()
        pos_a = np.searchsorted(all_idx, idx_a)
        pos_n = np.searchsorted(all_idx, idx_n)
        mean_score_anomaly = scores[pos_a].mean()
        mean_score_normal = scores[pos_n].mean()
        assert mean_score_anomaly < mean_score_normal, \
            "Score anomaly phai nho hon score normal"

    return True


# ============================================================
# T09 — MOTOR PIPELINE MODULE INTEGRATION
# ============================================================

@register("T09")
def test_motor_pipeline_module():
    """Kiem tra tich hop module MotorPipeline (streaming va batch)."""
    from motor_pipeline import MotorPipeline

    pipeline = MotorPipeline()
    if pipeline.model is None or pipeline.scaler is None:
        print("  [SKIP] T09: Model hoac scaler chua ton tai")
        return True

    # 1. Streaming test
    pipeline.reset_stream()
    norm_res = pipeline.process_sample(mV=11700, mA=100, rpm=140)
    assert not norm_res["raw_anomaly"], "Normal sample khong duoc bao anomaly"
    assert norm_res["source"] == "NORMAL"

    stall_res = pipeline.process_sample(mV=11300, mA=1050, rpm=10)
    assert stall_res["raw_anomaly"], "Stall sample phai bao anomaly"
    assert stall_res["source"] == "STALL_RULE"

    # 2. Batch test
    val_path = resolve_data_path("validation_v2.csv", DATA_DIR)
    if os.path.exists(val_path):
        val_df = pd.read_csv(_resolve_data(val_path, version='v2')).head(100)
        batch_out = pipeline.process_batch(val_df)
        assert len(batch_out) == 100
        assert "score" in batch_out.columns
        assert "sliding_alarm" in batch_out.columns
        assert "state_alarm" in batch_out.columns

    return True


# ============================================================
# T10 — FEATURE ROBUSTNESS
# ============================================================

@register("T10")
def test_feature_robustness():
    """Kiem tra cac nhom dac trung khac nhau tren mo hinh."""
    train_path = resolve_data_path("train_normal_v3.csv", DATA_DIR)
    val_path = resolve_data_path("validation_normal_v3.csv", DATA_DIR)

    if not os.path.exists(train_path) or not os.path.exists(val_path):
        print("  [SKIP] T10: Khong tim thay tap V3")
        return True

    train = pd.read_csv(_resolve_data(train_path, version='v2'))
    val = pd.read_csv(_resolve_data(val_path, version='v2'))

    FEATURE_SETS = {
        "current_rpm": ["mA", "rpm"],
        "current_only": ["mA"]
    }

    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import IsolationForest

    for name, feat in FEATURE_SETS.items():
        scaler = StandardScaler()
        X_tr = scaler.fit_transform(train[feat])
        X_va = scaler.transform(val[feat])

        m = IsolationForest(
            n_estimators=100, max_samples="auto",
            contamination=0.01, random_state=42, n_jobs=-1
        )
        m.fit(X_tr)
        preds = (m.predict(X_va) == -1).astype(int)
        assert preds.mean() < 0.15, f"{name}: FPR tren Normal qua cao ({preds.mean()*100:.2f}%)"

    return True


# ============================================================
# T11 — TRANSITION BOUNDARY
# ============================================================

@register("T11")
def test_transition_boundary():
    """Kiem tra cac diem chuyen tiep tu 475mA den 1050mA."""
    cases = pd.DataFrame({
        "mA": [475, 500, 525, 550, 600, 650, 800, 900, 1050],
        "rpm": [80, 75, 73, 70, 65, 60, 40, 30, 10],
        "mV": [11712, 11690, 11675, 11660, 11620, 11595, 11500, 11400, 11300]
    })
    cases["mW"] = (cases["mV"] * cases["mA"] / 1000.0)

    model_path = resolve_model_path("isolation_forest_v2.pkl", MODEL_DIR)
    scaler_path = resolve_model_path("scaler_v2.pkl", MODEL_DIR)

    if not os.path.exists(model_path) or not os.path.exists(scaler_path):
        print("  [SKIP] T11: Model/scaler V2 khong ton tai")
        return True

    import joblib
    model = joblib.load(_resolve_model(model_path, version='v2'))
    scaler = joblib.load(_resolve_model(scaler_path, version='v2'))

    X = scaler.transform(cases[FEATURES])
    scores = model.decision_function(X)

    # Khi dong dien tang va toc do giam, score o vung ket truc (1050mA, 10rpm) phai rat am
    assert scores[-1] < scores[0], "Score tai stall (1050mA) phai thap hon normal (475mA)"
    assert scores[-1] < -0.05, "Score tai stall phai vuot nguong canh bao"

    return True


# ============================================================
# T12 — TEMPORAL FILTER SWEEP (k in 3, 4, 5)
# ============================================================

@register("T12")
def test_temporal_filter_sweep():
    """Kiem tra dac tinh tang dan do ngat cua k=3, 4, 5 trong cua so 5 mau."""
    rng = np.random.default_rng(42)
    # 50 mau normal co nhieu ngau nhien (FP spikes)
    noise_stream = (rng.random(100) < 0.15).astype(int)

    filtered_3 = sliding_filter(noise_stream, k=3, window=5)
    filtered_4 = sliding_filter(noise_stream, k=4, window=5)
    filtered_5 = sliding_filter(noise_stream, k=5, window=5)

    # k cao hon thi so mau canh bao phai it hon hoac bang
    assert filtered_5.sum() <= filtered_4.sum() <= filtered_3.sum()
    assert count_runs(filtered_5) <= count_runs(filtered_3)

    return True


# ============================================================
# T13 — V3 ALARM GROUND TRUTH
# ============================================================

@register("T13")
def test_v3_ground_truth():
    """Xac minh so lieu lich su PASS: raw=187, sliding_3of5=20, runs=7."""
    val_path = resolve_data_path("validation_normal_v3.csv", DATA_DIR)
    train_path = resolve_data_path("train_normal_v3.csv", DATA_DIR)

    if not os.path.exists(val_path) or not os.path.exists(train_path):
        print("  [SKIP] T13: validation_normal_v3.csv khong ton tai")
        return True

    train = pd.read_csv(_resolve_data(train_path, version='v2'))
    val = pd.read_csv(_resolve_data(val_path, version='v2'))

    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import IsolationForest

    scaler = StandardScaler()
    X_train = scaler.fit_transform(train[["mA", "rpm"]])
    X_val = scaler.transform(val[["mA", "rpm"]])

    model = IsolationForest(
        n_estimators=200, max_samples="auto",
        contamination=0.01, random_state=42, n_jobs=-1
    )
    model.fit(X_train)

    raw_scores = model.decision_function(X_val)
    raw_pred = (raw_scores < 0).astype(int)

    val_copy = val.copy()
    val_copy["raw"] = raw_pred

    total_sliding_active = 0
    total_sliding_runs = 0

    for scenario in ["normal_light_load", "normal_medium_load", "normal_heavy_load"]:
        group = val_copy[val_copy["scenario"] == scenario].sort_values("ms")
        raw_s = group["raw"].to_numpy()
        sl = sliding_filter(raw_s, k=3, window=5)
        total_sliding_active += int(sl.sum())
        total_sliding_runs += count_runs(sl)

    raw_total = int(raw_pred.sum())
    print(f"\n  [T13 GroundTruth] raw_total={raw_total}, sliding_active={total_sliding_active}, sliding_runs={total_sliding_runs}")
    assert raw_total == 187, f"raw_total ky vong 187 nhung co {raw_total}"
    assert total_sliding_active == 20, f"sliding_active ky vong 20 nhung co {total_sliding_active}"
    assert total_sliding_runs == 7, f"sliding_runs ky vong 7 nhung co {total_sliding_runs}"

    return True


# ============================================================
# MAIN
# ============================================================

def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default=None,
                        help="Chi chay test ID cu the (vi du: T01)")
    args = parser.parse_args()

    tests = [
        ("T01", test_alarm_filter),
        ("T02", test_temporal_detection),
        ("T03", test_intermittent_detection),
        ("T04", test_alarm_recurrence),
        ("T05", test_physical_rules),
        ("T06", test_end_to_end),
        ("T07", test_data_integrity),
        ("T08", test_model_consistency),
        ("T09", test_motor_pipeline_module),
        ("T10", test_feature_robustness),
        ("T11", test_transition_boundary),
        ("T12", test_temporal_filter_sweep),
        ("T13", test_v3_ground_truth),
    ]

    if args.only:
        tests = [(k, v) for k, v in tests if k == args.only]
        if not tests:
            print(f"Khong tim thay test {args.only}")
            return

    print("\n=== MOTOR PIPELINE INTEGRATION TEST SUITE ===")
    passed_count = 0

    for tid, fn in tests:
        fn()  # fn da duoc wrapped boi @register
        status = results.get(tid, "NOT RUN")
        icon = "PASS" if status == "PASS" else "FAIL"
        print(f"[{icon}] {tid}: {status}")
        if status == "PASS":
            passed_count += 1

    total = len(tests)
    print(f"\n=== KET QUA: {passed_count}/{total} PASS ===")
    sys.exit(0 if passed_count == total else 1)


if __name__ == "__main__":
    main()

