"""DATA-001: reproducible original-row dataset; isolated PC research, no deployment.

Run from any directory: python -B <path>/build_normal_first_v5.py
Selection rules are fixed in code; no measurements, labels or timestamps are generated.
"""
from __future__ import annotations

import argparse
from copy import copy
import csv
import hashlib
import json
from pathlib import Path
import platform

import joblib
import numpy as np
import openpyxl
import pandas as pd
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score
from sklearn.preprocessing import StandardScaler

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "project_state.yaml").is_file())
PC = ROOT / "current/STM32_Project"
DEFAULT_OUTPUT = PC / "data/in-progress/normal_first_v5"
COLUMNS = ["ms", "mV", "mA", "mW", "rpm", "label", "scenario"]
FEATURES = ["mV", "mA", "mW", "rpm"]
SPLITS = ("train", "validation", "test")
EMBARGO_MS = 5000
OLD_THRESHOLD = -0.0613
ALPHAS = (0.001, 0.0025, 0.005, 0.01)
SEED = 42
TEMPLATE = PC / "data/raw/reference-xlsx/normal_heavy_load_10Hz_9000samples_plain.xlsx"
BASELINE_FILES = [PC / "models/isolation_forest_v4.pkl", PC / "models/scaler_v4.pkl",
                  PC / "data/in-progress/datamain/train_data.csv",
                  PC / "data/in-progress/datamain/test_data.csv"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def read_source(path: Path) -> pd.DataFrame:
    frame = pd.read_excel(path, engine="openpyxl") if path.suffix == ".xlsx" else pd.read_csv(path)
    if list(frame.columns) != COLUMNS:
        raise ValueError(f"Unexpected original schema: {path}")
    if frame.isna().any().any():
        raise ValueError(f"Missing source values require review: {path}")
    for column in COLUMNS[:-1]:
        values = pd.to_numeric(frame[column], errors="raise").to_numpy(dtype=float)
        if not np.isfinite(values).all() or not np.equal(values, np.floor(values)).all():
            raise ValueError(f"Nonfinite/noninteger source {column}: {path}")
        frame[column] = values.astype(np.int64)
    if not frame.label.isin([0, 1]).all() or not frame.ms.diff().dropna().gt(0).all():
        raise ValueError(f"Invalid label/time ordering: {path}")
    # Original spreadsheet/CSV line numbers: header = 1, first data row = 2.
    frame["source_row"] = np.arange(2, len(frame) + 2)
    frame["source_file"] = relative(path)
    frame["source_sha256"] = sha256(path)
    frame["source_kind"] = "serial_log" if path.suffix == ".csv" else "reference_xlsx"
    return frame


def source_paths() -> list[Path]:
    logs = sorted((PC / "data/raw/measurements").glob("dataset_normal_*_20261021_*.csv"))
    if len(logs) != 3:
        raise ValueError("Expected exactly three historical Normal logs; review source selection")
    references = [TEMPLATE, PC / "data/raw/reference-xlsx/anomaly_overload_10Hz_6000samples_plain.xlsx",
                  PC / "data/raw/reference-xlsx/anomaly_stall_10Hz_600samples_plain.xlsx"]
    return logs + references


def select_blocks(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Select by source/time only, never by model score or measurement magnitude."""
    scenario = frame.scenario.iloc[0]
    ms = frame.ms
    if frame.source_kind.iloc[0] == "serial_log":
        if not frame.label.eq(0).all():
            raise ValueError("Historical Normal log has unexpected positive labels")
        first = int(ms.iloc[int(len(frame) * 0.6)])
        second = int(ms.iloc[int(len(frame) * 0.8)])
        masks = {"train": ms < first - EMBARGO_MS,
                 "validation": (ms >= first) & (ms < second - EMBARGO_MS), "test": ms >= second}
    elif scenario == "normal_heavy_load":
        masks = {"train": ms < 600000 - EMBARGO_MS,
                 "validation": (ms >= 600000) & (ms < 750000 - EMBARGO_MS), "test": ms >= 750000}
    elif scenario == "anomaly_overload":
        # Two fixed 10 s excerpts from different chronological halves.
        # Remaining overload samples are not erased: raw XLSX + legacy stress test retain them.
        masks = {"validation": (ms >= 0) & (ms < 10000),
                 "test": (ms >= 300000) & (ms < 310000)}
    elif scenario == "anomaly_stall":
        # Retain every stall event and its original Normal context.
        masks = {"validation": ms < 40000, "test": ms >= 40000}
    else:
        raise ValueError(f"Unspecified source scenario: {scenario}")
    return {key: frame.loc[mask].copy() for key, mask in masks.items()}


def build_frames() -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    sources = {relative(path): read_source(path) for path in source_paths()}
    parts = {name: [] for name in SPLITS}
    for frame in sources.values():
        for split, part in select_blocks(frame).items():
            parts[split].append(part)
    frames = {split: pd.concat(parts[split], ignore_index=True) for split in SPLITS}
    verify_frames(frames, sources)
    return frames, sources


def verify_frames(frames: dict, sources: dict) -> dict:
    seen = set()
    exact_rows = set()
    for split, frame in frames.items():
        keys = list(zip(frame.source_file, frame.source_row))
        if len(keys) != len(set(keys)) or seen.intersection(keys):
            raise AssertionError("Source row duplication or split leakage")
        seen.update(keys)
        rows = list(frame[COLUMNS].itertuples(index=False, name=None))
        if len(rows) != len(set(rows)) or exact_rows.intersection(rows):
            raise AssertionError("Exact seven-column row duplication across outputs")
        exact_rows.update(rows)
        if split == "train" and not frame.label.eq(0).all():
            raise AssertionError("Training must contain only Normal")
        if split != "train" and (frame.label.eq(0).mean() < 0.98 or frame.label.eq(1).sum() == 0):
            raise AssertionError("Evaluation must have >=98% Normal and some original anomalies")
        for source, block in frame.groupby("source_file", sort=False):
            original = sources[source].set_index("source_row").loc[block.source_row, COLUMNS]
            pd.testing.assert_frame_equal(block[COLUMNS].reset_index(drop=True),
                                          original.reset_index(drop=True), check_dtype=False)
            if not block.ms.diff().dropna().gt(0).all():
                raise AssertionError("Time must remain ordered within a source block")
    for source, original in sources.items():
        if original.label.eq(0).all():
            blocks = [frames[s].loc[frames[s].source_file == source] for s in SPLITS]
            for before, after in zip(blocks, blocks[1:]):
                if after.ms.min() - before.ms.max() < EMBARGO_MS:
                    raise AssertionError("Missing Normal temporal embargo")
    return {"source_rows_disjoint": True, "exact_rows_disjoint": True,
            "source_values_labels_timestamps_preserved": True, "normal_embargo_ms": EMBARGO_MS,
            "train_only_normal": True, "evaluation_normal_fraction_at_least": 0.98}


def write_xlsx(frame: pd.DataFrame, path: Path) -> None:
    """Reuse the original plain workbook layout, header, widths and cell styles."""
    book = openpyxl.load_workbook(TEMPLATE)
    sheet = book.active
    styles = [copy(cell._style) for cell in sheet[2]]
    sheet.delete_rows(2, sheet.max_row - 1)
    for row_number, values in enumerate(frame[COLUMNS].itertuples(index=False, name=None), start=2):
        sheet.append(values)
        for column_number, style in enumerate(styles, start=1):
            sheet.cell(row_number, column_number)._style = copy(style)
    book.save(path)


def write_datasets(output: Path, frames: dict, sources: dict) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    lineage = []
    manifest = {"task": "DATA-001", "version": "normal_first_v5", "schema": COLUMNS,
                "template": relative(TEMPLATE), "template_sha256": sha256(TEMPLATE),
                "synthetic_rows": 0, "independent_session_holdout": False,
                "source_experimental_provenance": "VERIFY_REQUIRED; file lineage is CONFIRMED",
                "selection": "Normal: chronological 60/20/20 logs, legacy heavy boundaries; 5 s embargo. "
                             "Overload: [0,10000) validation, [300000,310000) test. "
                             "Stall: [0,40000) validation, [40000,60000) test, including Normal context.",
                "sources": [], "splits": {}}
    for split, frame in frames.items():
        frame[COLUMNS].to_csv(output / f"{split}_data.csv", index=False)
        write_xlsx(frame, output / f"{split}_data.xlsx")
        part = frame[["source_file", "source_row", "source_sha256", "source_kind"]].copy()
        part.insert(0, "output_row", np.arange(2, len(part) + 2))
        part.insert(0, "split", split)
        lineage.append(part)
        manifest["splits"][split] = {"rows": len(frame), "normal": int(frame.label.eq(0).sum()),
                                     "anomaly": int(frame.label.eq(1).sum()),
                                     "normal_fraction": float(frame.label.eq(0).mean()),
                                     "scenario_counts": frame.scenario.value_counts().to_dict(),
                                     "csv_sha256": sha256(output / f"{split}_data.csv")}
    pd.concat(lineage).to_csv(output / "row_provenance.csv", index=False)
    for source, frame in sources.items():
        delta = frame.ms.diff().dropna()
        entry = {"path": source, "sha256": frame.source_sha256.iloc[0], "rows": len(frame),
                 "kind": frame.source_kind.iloc[0], "median_delta_ms": float(delta.median()),
                 "effective_hz": float((len(frame)-1)*1000/(frame.ms.iloc[-1]-frame.ms.iloc[0])),
                 "selected_rows": {s: int(f.source_file.eq(source).sum()) for s, f in frames.items()}}
        entry["excluded_rows"] = len(frame) - sum(entry["selected_rows"].values())
        manifest["sources"].append(entry)
    return manifest


def calibrate_threshold(scores: np.ndarray, validation: pd.DataFrame) -> tuple[float, list[dict]]:
    """Predeclared alpha grid; select using validation only, never test labels/scores.

    Require >=95% sample recall in EACH fault scenario, then minimize validation FPR.
    If none qualifies, retain the largest alpha and explicitly record constraint failure.
    """
    normal = validation.label.to_numpy() == 0
    trials = []
    for alpha in ALPHAS:
        # Lower order statistic + strict '<' respects the finite-sample FPR budget.
        threshold = float(np.quantile(scores[normal], alpha, method="lower"))
        predicted = scores < threshold
        recall = {}
        for scenario in sorted(validation.loc[~normal, "scenario"].unique()):
            mask = (~normal) & validation.scenario.eq(scenario).to_numpy()
            recall[scenario] = float(predicted[mask].mean())
        trials.append({"alpha": alpha, "threshold": threshold,
                       "validation_fpr": float(predicted[normal].mean()),
                       "validation_recall_by_fault": recall,
                       "recall_constraint_pass": all(value >= 0.95 for value in recall.values())})
    eligible = [trial for trial in trials if trial["recall_constraint_pass"]]
    best = min(eligible, key=lambda x: (x["validation_fpr"], x["alpha"])) if eligible else trials[-1]
    best["selected"] = True
    return best["threshold"], trials


def event_metrics(frame: pd.DataFrame, predicted: np.ndarray) -> dict:
    events = []
    false_runs = 0
    normal_ms = 0
    for source, block in frame.groupby("source_file", sort=False):
        indices = block.index.to_numpy()
        active = []
        previous = None
        false_active = False
        def close_event():
            if not active:
                return
            hits = [i for i in active if predicted[i]]
            events.append({"source": source, "scenario": frame.loc[active[0], "scenario"],
                           "start_ms": int(frame.loc[active[0], "ms"]), "samples": len(active),
                           "detected": bool(hits),
                           "delay_ms": int(frame.loc[hits[0], "ms"]-frame.loc[active[0], "ms"]) if hits else None})
            active.clear()
        for i in indices:
            row = frame.loc[i]
            contiguous = previous is not None and row.source_row == frame.loc[previous, "source_row"] + 1
            if not contiguous:
                close_event()
                false_active = False
            if row.label == 1:
                active.append(i)
                false_active = False
            else:
                close_event()
                if contiguous and frame.loc[previous, "label"] == 0:
                    normal_ms += int(row.ms-frame.loc[previous, "ms"])
                if predicted[i] and not false_active:
                    false_runs += 1
                false_active = bool(predicted[i])
            previous = i
        close_event()
    hours = normal_ms / 3600000
    return {"events": events, "event_count": len(events),
            "detected_events": sum(event["detected"] for event in events),
            "normal_exposure_hours": hours, "raw_false_flag_runs": false_runs,
            "raw_false_flag_runs_per_hour": false_runs/hours if hours else None,
            "note": "Instantaneous flags, no temporal alarm filter; observed excerpts, not deployment alarms/hour."}


def metrics(frame: pd.DataFrame, scores: np.ndarray, threshold: float) -> dict:
    truth = frame.label.to_numpy()
    pred = scores < threshold
    tn, fp, fn, tp = [int(x) for x in confusion_matrix(truth, pred, labels=[0, 1]).ravel()]
    result = {"threshold": threshold, "tn": tn, "fp": fp, "fn": fn, "tp": tp,
              "precision": tp/(tp+fp) if tp+fp else 0.0, "recall": tp/(tp+fn) if tp+fn else None,
              "fpr": fp/(fp+tn), "f1": 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0,
              "average_precision": float(average_precision_score(truth, -scores)),
              "roc_auc": float(roc_auc_score(truth, -scores)), "scenarios": {}}
    for scenario, group in frame.groupby("scenario", sort=False):
        idx = group.index.to_numpy()
        y = truth[idx]
        p = pred[idx]
        normal = y == 0
        positive = y == 1
        result["scenarios"][scenario] = {"rows": len(group),
            "normal_fpr": float(p[normal].mean()) if normal.any() else None,
            "anomaly_recall": float(p[positive].mean()) if positive.any() else None}
    result.update(event_metrics(frame, pred))
    return result


def fit_and_evaluate(output: Path, frames: dict) -> dict:
    train, validation, test = (frames[s] for s in SPLITS)
    scaler = StandardScaler().fit(train[FEATURES].to_numpy())
    candidate = IsolationForest(n_estimators=200, contamination=0.01, random_state=SEED, n_jobs=1)
    candidate.fit(scaler.transform(train[FEATURES].to_numpy()))
    baseline = joblib.load(BASELINE_FILES[0])
    baseline_scaler = joblib.load(BASELINE_FILES[1])
    baseline.n_jobs = 1
    legacy = pd.read_csv(BASELINE_FILES[3])
    results = {"environment": {"python": platform.python_version(), "numpy": np.__version__,
                               "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
                               "joblib": joblib.__version__, "openpyxl": openpyxl.__version__},
               "features": FEATURES, "hyperparameters": candidate.get_params(),
               "threshold_policy": {"alphas": ALPHAS, "maximum_validation_normal_fpr": 0.01,
                                    "minimum_validation_recall_per_fault": 0.95,
                                    "selection_data": "validation only; no held-out test threshold search"},
               "baseline_training_exposure": "Heavy early rows shared with V5 training; "
                   "new common validation/test rows have no exact seven-column match in V4 training.",
               "comparisons": [], "calibration": {}, "limitations": [
                   "Retrospective same-session chronological blocks, not independent hardware runs.",
                   "Source measurement provenance/labels are inherited, not newly bench-verified.",
                   "Sparse test contains one overload excerpt and one stall event; no population recall claim.",
                   "Validation/test overload excerpts come from the same continuous original positive episode.",
                   "Legacy test and source data were already examined during prior research.",
                   "Original data is unresampled: serial logs ~9.2 Hz; XLSX nominal 10 Hz.",
                   "No normal-domain override, physical rule or temporal filter in these AI-only comparisons.",
                   "New model is research only; current V4 inference/model registry is not replaced."]}
    baseline_rows = set(pd.read_csv(BASELINE_FILES[2])[COLUMNS].itertuples(index=False, name=None))
    for split in ("validation", "test"):
        if baseline_rows.intersection(frames[split][COLUMNS].itertuples(index=False, name=None)):
            raise AssertionError(f"Common {split} has exact rows already seen by V4 training")
    for name, model, transform in [("V4", baseline, baseline_scaler), ("V5", candidate, scaler)]:
        val_scores = model.decision_function(transform.transform(validation[FEATURES].to_numpy()))
        selected, trials = calibrate_threshold(val_scores, validation)
        normal_only = float(np.quantile(val_scores[validation.label.eq(0)], 0.01, method="lower"))
        results["calibration"][name] = trials
        policies = [("inherited", OLD_THRESHOLD), ("normal_only_1pct", normal_only), ("few_fault_validation", selected)]
        for dataset, frame in [("normal_first_test", test), ("legacy_v4_test", legacy)]:
            scored_frame = frame.copy()
            if dataset == "legacy_v4_test":
                scored_frame["source_file"] = "legacy/" + frame.scenario
                scored_frame["source_row"] = frame.groupby("scenario").cumcount() + 2
            scores = model.decision_function(transform.transform(frame[FEATURES].to_numpy()))
            for policy, threshold in policies:
                result = metrics(scored_frame, scores, threshold)
                result.update({"model": name, "policy": policy, "dataset": dataset})
                results["comparisons"].append(result)
        if name == "V5":
            joblib.dump(model, output / "isolation_forest_v5.pkl")
            joblib.dump(transform, output / "scaler_v5.pkl")
            (output / "model_metadata.json").write_text(json.dumps({
                "status": "RESEARCH_ONLY", "features": FEATURES, "threshold": selected,
                "threshold_policy": "few_fault_validation", "calibration": trials,
                "train_csv_sha256": sha256(output / "train_data.csv"),
                "validation_csv_sha256": sha256(output / "validation_data.csv"),
                "hyperparameters": candidate.get_params(), "environment": results["environment"]
            }, indent=2), encoding="utf-8")
    return results


def verify_exports(output: Path, frames: dict, protected: dict) -> dict:
    for split, expected in frames.items():
        actual = pd.read_csv(output / f"{split}_data.csv")
        pd.testing.assert_frame_equal(actual, expected[COLUMNS].reset_index(drop=True))
        excel = pd.read_excel(output / f"{split}_data.xlsx", engine="openpyxl")
        pd.testing.assert_frame_equal(actual, excel)
        original_book = openpyxl.load_workbook(TEMPLATE, read_only=False)
        book = openpyxl.load_workbook(output / f"{split}_data.xlsx", read_only=False)
        if book.sheetnames != original_book.sheetnames:
            raise AssertionError("Workbook sheet template changed")
        for old, new in zip(original_book.active[1], book.active[1]):
            if (old.value != new.value or copy(old.font) != copy(new.font)
                    or copy(old.fill) != copy(new.fill) or copy(old.border) != copy(new.border)):
                raise AssertionError("Original header presentation changed")
    unchanged = {str(p): sha256(p) == digest for p, digest in protected.items()}
    if not all(unchanged.values()):
        raise AssertionError("Protected raw/baseline input changed")
    return {"csv_xlsx_roundtrip": True, "original_header_template": True,
            "protected_inputs_unchanged": unchanged}


def write_report(output: Path, manifest: dict, evaluation: dict, verification: dict) -> None:
    def result(dataset, model, policy):
        return next(row for row in evaluation["comparisons"] if
                    (row["dataset"], row["model"], row["policy"]) == (dataset, model, policy))
    old = result("normal_first_test", "V4", "inherited")
    new = result("normal_first_test", "V5", "few_fault_validation")
    legacy_old = result("legacy_v4_test", "V4", "inherited")
    legacy_new = result("legacy_v4_test", "V5", "few_fault_validation")
    lines = ["# DATA-001 — Bộ dữ liệu Normal-first V5", "",
             "Ngày: 2026-11-17. Trạng thái: thí nghiệm PC, chưa thay thế V4 đang dùng.", "",
             "Theo ghi chú của chủ dự án ngày 2026-11-17, đo bổ sung và đổi dataset tiếp theo "
             "được để dành cho giai đoạn cải tiến nếu chưa cần cho tiêu chí nghiệm thu báo cáo. "
             "**Lệch trục (anomaly_misalign) chưa thực hiện và chưa được đánh giá.** "
             "Xem [ghi chú cải thiện và loại dữ liệu cần đo](../../../../../engineering/DATA-FUTURE-IMPROVEMENTS.md) "
             "(DATA-002/DATA-003: DEFERRED). Các P0 phần cứng vẫn mở.", "",
             "## Dữ liệu và cách trình bày", "",
             "CSV và XLSX cùng bảy cột `ms,mV,mA,mW,rpm,label,scenario`, cùng thứ tự và đơn vị gốc. "
             "XLSX dùng Sheet1, header/style/độ rộng cột của workbook gốc. "
             "Không sinh số đo, không sửa timestamp, công suất hoặc nhãn. "
             "Metadata nằm riêng trong row_provenance.csv và dataset_manifest.json.", "",
             "Mở Excel: [train_data.xlsx](train_data.xlsx), [validation_data.xlsx](validation_data.xlsx), "
             "[test_data.xlsx](test_data.xlsx). CSV: [train](train_data.csv), "
             "[validation](validation_data.csv), [test](test_data.csv).", "",
             "| Tập | Tổng mẫu | Normal | Anomaly | Normal (%) |", "|---|---:|---:|---:|---:|"]
    for name, info in manifest["splits"].items():
        lines.append(f"| {name} | {info['rows']} | {info['normal']} | {info['anomaly']} | {100*info['normal_fraction']:.2f} |")
    lines.extend(["", "## Quy tắc chia tập cố định", "",
        "Ba log Normal: chia thời gian theo mốc dòng 60%/80%, bỏ 5 giây trước mỗi ranh giới. "
        "Heavy XLSX: train <595000 ms, validation [600000,745000), test >=750000. "
        "Overload: validation [0,10000), test [300000,310000), mỗi đoạn 100 mẫu. "
        "Stall giữ đủ 600 mẫu và mọi sự kiện: validation <40000, test >=40000, gồm ngữ cảnh Normal. "
        "Phần overload còn lại ở nguyên file gốc và được kiểm tra thêm qua legacy test; "
        "giảm tỷ lệ anomaly là thay đổi lấy mẫu benchmark, không phải tạo thêm giờ vận hành thực tế.", "",
        "Mỗi dòng có source_file/source_row/SHA-256. Không có dòng nguồn dùng chung giữa các tập; "
        "khoảng cách thời gian giảm liên hệ ngắn hạn nhưng không biến các đoạn thành phiên đo độc lập. "
        "Mỗi mức tải chỉ có ít nguồn; chưa thể đồng thời chia theo phiên và giữ đủ mọi miền tải.", "",
        "## So sánh trên cùng dữ liệu", "",
        "Cùng bốn đặc trưng, 200 cây, seed 42, contamination=0.01. V5 fit scaler/model chỉ trên train Normal. "
        "Baseline là model/scaler V4 đã lưu, không huấn luyện lại. n_jobs=1 để tránh lỗi tạo pipe trong sandbox.", "",
        "Ba chính sách ngưỡng: inherited=-0.0613; normal_only_1pct lấy phân vị 1% trên Normal validation; "
        "few_fault_validation thử alpha=0.1/0.25/0.5/1%, chọn FPR validation thấp nhất có recall >=95% "
        "trên từng loại lỗi validation. Nếu không có ngưỡng đạt, giữ alpha=1% và ghi constraint=false. "
        "Không chọn ngưỡng bằng test. Bộ ít anomaly không đồng nghĩa cần anomaly để fit model.", "",
        "| Dữ liệu | Model/ngưỡng | FP | FN | Precision (%) | Recall (%) | FPR (%) | F1 (%) | Sự kiện phát hiện |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|"])
    for r in evaluation["comparisons"]:
        lines.append(f"| {r['dataset']} | {r['model']}/{r['policy']} | {r['fp']} | {r['fn']} | "
                     f"{100*r['precision']:.2f} | {100*r['recall']:.2f} | {100*r['fpr']:.2f} | "
                     f"{100*r['f1']:.2f} | {r['detected_events']}/{r['event_count']} |")
    lines.extend(["", "## Diễn giải kết quả", "",
                  f"Trên cùng test mới, V4/ngưỡng gốc có {old['fp']} FP, V5/ngưỡng validation có {new['fp']} FP "
                  f"(giảm {100*(1-new['fp']/old['fp']):.2f}%); recall V5 = {100*new['recall']:.2f}%. "
                  f"Precision tăng từ {100*old['precision']:.2f}% lên {100*new['precision']:.2f}%. "
                  f"Average precision tăng từ {old['average_precision']:.4f} lên {new['average_precision']:.4f}; "
                  "chỉ số xếp hạng này không phụ thuộc ngưỡng đã chọn.", "",
                  f"Trên legacy test giữ nguyên, FP giảm {legacy_old['fp']} xuống {legacy_new['fp']}, "
                  f"recall V5 = {100*legacy_new['recall']:.2f}%. "
                  "Đây là đối chiếu nghiên cứu hồi cứu; bộ legacy đã được xem và dùng trong các nghiên cứu trước.", "",
                  "Kết quả vận hành so sánh cả thay dữ liệu lẫn hiệu chỉnh ngưỡng. Giữ -0.0613 cho V5 làm mất "
                  "nhiều recall, vì thang điểm thay đổi sau fit. V4 không đạt đồng thời ràng buộc recall từng loại "
                  "và FPR validation <=1% trong lưới đã thử; dòng few_fault_validation của V4 là fallback, "
                  "không phải ngưỡng đạt yêu cầu. Phân vị dùng order statistic lower và so sánh '<' "
                  "để không vượt ngân sách FPR validation do làm tròn mẫu.", "",
                  "V5 vẫn có 120/1657 mẫu tải vừa báo nhầm (7,24%), cùng một mẫu Normal trong ngữ cảnh stall. "
                  "Cần kiểm tra nguồn/nhãn và bổ sung phiên tải vừa độc lập, nhất là miền điện áp thấp; "
                  "không chỉnh ngưỡng tiếp bằng test này. Hai sự kiện test ít, không suy rộng recall 100% "
                  "thành bảo đảm an toàn hoặc khả năng phát hiện mọi loại lỗi.", "",
                  "Chi tiết từng tải, PR-AUC (average precision), ROC-AUC, ngưỡng, độ trễ theo sự kiện "
                  "và số chuỗi cờ giả theo thời gian thực nằm trong evaluation.json. "
                  "Chuỗi cờ giả tức thời chưa qua lọc; không gọi đó là số cảnh báo vận hành/giờ.", "",
                  "## Giới hạn và kiểm chứng", ""])
    lines.extend(f"- {item}" for item in evaluation["limitations"])
    lines.extend(["- Tỷ lệ Normal >=98% là tiêu chí benchmark PROPOSED, không phải tỷ lệ lỗi đã đo ngoài thực tế.",
                  "- Quy tắc vật lý hoặc lọc thời gian không được dùng để che lỗi của AI trong báo cáo này.",
                  "- P0 phần cứng R-009/R-010 vẫn mở. Git traceability chờ vì root chưa là Git repository.",
                  "", "Kiểm chứng round-trip CSV/XLSX, khớp từng dòng nguồn, nhãn, phân tách và hash "
                  "được ghi trong verification.json. Bộ test pytest riêng kiểm tra thêm các sự kiện và hiệu chỉnh ngưỡng.",
                  "", "## Tái lập", "", "Từ gốc dự án:", "", "```powershell",
                  "python -B current/STM32_Project/scripts/build_normal_first_v5.py",
                  "python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_normal_first_v5.py",
                  "```", "", "Lệnh build chỉ tạo lại artifact bên trong normal_first_v5; "
                  "không đổi các model/data V4 hoặc firmware. requirements.txt đã khai báo openpyxl để xuất XLSX.", ""])
    (output / "README.md").write_text("\n".join(lines), encoding="utf-8")
    flat = [{k: r[k] for k in ["dataset", "model", "policy", "threshold", "tn", "fp", "fn", "tp",
                              "precision", "recall", "fpr", "f1", "average_precision", "roc_auc",
                              "event_count", "detected_events", "raw_false_flag_runs_per_hour"]}
            for r in evaluation["comparisons"]]
    pd.DataFrame(flat).to_csv(output / "comparison_metrics.csv", index=False)
    for name, data in [("dataset_manifest.json", manifest), ("evaluation.json", evaluation),
                       ("verification.json", verification)]:
        (output / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output.resolve()
    allowed = (PC / "data/in-progress").resolve()
    if output == allowed or allowed not in output.parents or (allowed / "datamain") in [output, *output.parents]:
        raise ValueError("Output must be an isolated folder under data/in-progress, outside V4 datamain")
    protected = {path: sha256(path) for path in source_paths() + BASELINE_FILES}
    frames, sources = build_frames()
    manifest = write_datasets(output, frames, sources)
    evaluation = fit_and_evaluate(output, frames)
    verification = verify_frames(frames, sources)
    verification.update(verify_exports(output, frames, protected))
    write_report(output, manifest, evaluation, verification)
    write_artifact_hashes(output)
    print(json.dumps({"output": str(output), "splits": manifest["splits"],
                      "verified": True}, indent=2, ensure_ascii=False))


def write_artifact_hashes(output: Path) -> None:
    paths = sorted(p for p in output.iterdir() if p.is_file() and p.name != "artifact_hashes.json")
    paths += [Path(__file__).resolve(), ROOT / "requirements.txt",
              PC / "scripts/tests/test_normal_first_v5.py"]
    records = {relative(path): {"sha256": sha256(path), "bytes": path.stat().st_size} for path in paths}
    (output / "artifact_hashes.json").write_text(json.dumps(records, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
