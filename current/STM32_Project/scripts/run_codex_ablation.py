"""Run the isolated DATA-001 ablation on the frozen Normal-first V5 splits."""
from __future__ import annotations

from collections.abc import Callable
import csv
import json
from pathlib import Path
import shutil

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from build_normal_first_v5 import (
    BASELINE_FILES, COLUMNS, DEFAULT_OUTPUT, FEATURES, OLD_THRESHOLD, PC, ROOT,
    SEED, SPLITS, calibrate_threshold, metrics, sha256,
)


DATA = PC / "data/in-progress/codex_ablation"
REPORTS = PC / "reports/codex_ablation"
MEDIUM = "normal_medium_load"
FIELDS = ("run_id", "change_description", "threshold", "f1_anomaly", "precision",
          "recall", "fp", "fn", "fp_medium_load", "notes")


def write_json(path: Path, values: dict) -> None:
    path.write_text(json.dumps(values, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def protected_hashes() -> dict[str, str]:
    protected_dirs = (PC / "data/raw", PC / "data/in-progress/datamain",
                      DEFAULT_OUTPUT, PC / "models")
    paths = [path for folder in protected_dirs for path in folder.rglob("*") if path.is_file()]
    paths.extend((PC / "reports/model_registry.json", PC / "scripts/realtime/realtime_inference.py"))
    return {path.relative_to(ROOT).as_posix(): sha256(path) for path in sorted(paths)}


def fit(train: pd.DataFrame) -> tuple[IsolationForest, StandardScaler]:
    assert train.label.eq(0).all()
    features = train[FEATURES].to_numpy()
    scaler = StandardScaler().fit(features)
    model = IsolationForest(n_estimators=200, contamination=0.01, random_state=SEED, n_jobs=1)
    return model.fit(scaler.transform(features)), scaler


def score(model_pair: tuple[IsolationForest, StandardScaler], frame: pd.DataFrame) -> np.ndarray:
    model, scaler = model_pair
    return model.decision_function(scaler.transform(frame[FEATURES].to_numpy()))


def validation_summary(frame: pd.DataFrame, scores: np.ndarray, threshold: float, trials: list) -> dict:
    predicted = scores < threshold
    normal = frame.label.eq(0).to_numpy()
    medium = np.flatnonzero(normal & frame.scenario.eq(MEDIUM).to_numpy())
    blocks = np.array_split(medium, 2)
    return {
        "threshold": threshold,
        "fp_normal": int(predicted[normal].sum()),
        "fp_medium_load": int(predicted[medium].sum()),
        "medium_blocks": [{"samples": len(block), "fp": int(predicted[block].sum()),
                           "fpr": float(predicted[block].mean())} for block in blocks],
        "calibration_trials": trials,
    }


def evaluate(frame: pd.DataFrame, scores: np.ndarray, threshold: float) -> dict:
    result = metrics(frame, scores, threshold)
    flags = pd.DataFrame({
        "scenario": frame.scenario,
        "fp": frame.label.eq(0) & (scores < threshold),
        "fn": frame.label.eq(1) & (scores >= threshold),
    })
    result["counts_by_scenario"] = flags.groupby("scenario")[["fp", "fn"]].sum().to_dict("index")
    return result


def record(writer: csv.DictWriter, handle, run_id: str, description: str, result: dict,
           notes: str, **details) -> None:
    medium_fp = result["counts_by_scenario"][MEDIUM]["fp"]
    writer.writerow({
        "run_id": run_id, "change_description": description, "threshold": result["threshold"],
        "f1_anomaly": result["f1"], "precision": result["precision"], "recall": result["recall"],
        "fp": result["fp"], "fn": result["fn"], "fp_medium_load": medium_fp, "notes": notes,
    })
    handle.flush()
    write_json(REPORTS / f"{run_id}.json",
               dict(run_id=run_id, change_description=description, test=result, notes=notes, **details))
    print(f"{run_id}: FP={result['fp']} FN={result['fn']} medium FP={medium_fp} "
          f"F1={result['f1']:.4f}", flush=True)


def save_model(output: Path, model_pair: tuple[IsolationForest, StandardScaler]) -> None:
    output.mkdir(exist_ok=True)
    model, scaler = model_pair
    joblib.dump(model, output / "isolation_forest.pkl")
    joblib.dump(scaler, output / "scaler.pkl")


def repeat_rows(train: pd.DataFrame, rows: pd.DataFrame, count: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    extra = pd.concat([rows] * count)
    provenance = pd.DataFrame({"kind": "repeated_train",
                               "parent_a_train_csv_line": extra.index.to_numpy() + 2})
    return pd.concat([train, extra], ignore_index=True), provenance


def interpolate_rows(train: pd.DataFrame, rows: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    values = rows[FEATURES].to_numpy()
    normalized = StandardScaler().fit_transform(values)
    neighbors = NearestNeighbors(n_neighbors=3).fit(normalized).kneighbors(return_distance=False)
    rng = np.random.default_rng(SEED)
    left = np.repeat(np.arange(len(rows)), 3)
    right = neighbors[left, rng.integers(neighbors.shape[1], size=len(left))]
    mix = rng.uniform(0.25, 0.75, len(left))
    extra = rows.iloc[left].copy()
    # Features are interpolated jointly. Synthetic rows have no acquisition timestamp.
    extra[FEATURES] = values[left] * (1 - mix[:, None]) + values[right] * mix[:, None]
    extra["ms"] = np.nan
    provenance = pd.DataFrame({
        "kind": "interpolated_train", "parent_a_train_csv_line": rows.index[left] + 2,
        "parent_b_train_csv_line": rows.index[right] + 2, "parent_b_weight": mix,
    })
    return pd.concat([train, extra], ignore_index=True), provenance


def training_variants(train: pd.DataFrame) -> tuple[dict, list[tuple[str, str, Callable]]]:
    medium = train.loc[train.scenario.eq(MEDIUM)]
    cutoffs = {"mV_q25": float(medium.mV.quantile(.25)), "mA_q75": float(medium.mA.quantile(.75)),
               "rpm_q25": float(medium.rpm.quantile(.25))}
    rare = medium.loc[(medium.mV <= cutoffs["mV_q25"]) &
                      ((medium.mA >= cutoffs["mA_q75"]) | (medium.rpm <= cutoffs["rpm_q25"]))]
    return dict(cutoffs, targeted_train_rows=len(rare), medium_train_rows=len(medium)), [
        ("01_repeat_target_1x", "Train: append one copy of each targeted medium-load row",
         lambda: repeat_rows(train, rare, 1)),
        ("02_repeat_target_3x", "Train: append three copies of each targeted medium-load row",
         lambda: repeat_rows(train, rare, 3)),
        ("03_interpolate_target", "Train: add three local interpolations per targeted medium-load row",
         lambda: interpolate_rows(train, rare)),
        ("04_repeat_all_medium", "Train: append one copy of every medium-load row",
         lambda: repeat_rows(train, medium, 1)),
    ]


def drift(test: pd.DataFrame, voltage_factor: float, rpm_factor: float, run_id: str) -> pd.DataFrame:
    changed = test.copy()
    changed["mV"] = (test.mV * voltage_factor).round().astype(int)
    changed["mW"] = (test.mW * voltage_factor).round().astype(int)
    changed["rpm"] = (test.rpm * rpm_factor).round().astype(int)
    output = DATA / run_id
    output.mkdir()
    changed[COLUMNS].to_csv(output / "test_data.csv", index=False)
    return changed


def stop_reason(result: dict, baseline: dict) -> list[str]:
    reasons = []
    if result["fp"] >= 2 * baseline["fp"] and result["fp"] > baseline["fp"]:
        reasons.append("FP reached at least 2x clean V5 baseline")
    if result["f1"] <= .85 * baseline["f1"] and result["f1"] < baseline["f1"]:
        reasons.append("Anomaly F1 fell at least 15% relative to clean V5 baseline")
    return reasons


def validation_key(summary: dict) -> tuple:
    # Variants must satisfy the original per-fault recall / FPR calibration policy.
    trial = next(row for row in summary["calibration_trials"] if row.get("selected"))
    return (not trial["recall_constraint_pass"],
            max(block["fpr"] for block in summary["medium_blocks"]),
            summary["fp_medium_load"], summary["fp_normal"])


def run(writer: csv.DictWriter, handle) -> None:
    frames = {split: pd.read_csv(DEFAULT_OUTPUT / f"{split}_data.csv") for split in SPLITS}
    train, validation, test = (frames[split] for split in SPLITS)
    cutoffs, variants = training_variants(train)
    lineage = pd.read_csv(DEFAULT_OUTPUT / "row_provenance.csv").query("split == 'test'")
    test = test.assign(source_file=lineage.source_file.to_numpy(), source_row=lineage.source_row.to_numpy())
    assert np.array_equal(lineage.output_row.to_numpy(), np.arange(2, len(test) + 2))

    clean_pair = fit(train)
    save_model(DATA / "baseline_v5", clean_pair)
    val_scores = score(clean_pair, validation)
    clean_threshold, clean_trials = calibrate_threshold(val_scores, validation)
    clean_validation = validation_summary(validation, val_scores, clean_threshold, clean_trials)
    test_scores = score(clean_pair, test)
    baseline = evaluate(test, test_scores, clean_threshold)
    reference = json.loads((DEFAULT_OUTPUT / "evaluation.json").read_text(encoding="utf-8"))
    expected = next(row for row in reference["comparisons"]
                    if (row["dataset"], row["model"], row["policy"]) ==
                    ("normal_first_test", "V5", "few_fault_validation"))
    for key in ("threshold", "fp", "fn", "f1", "precision", "recall"):
        np.testing.assert_allclose(baseline[key], expected[key], rtol=0, atol=1e-12)
    record(writer, handle, "baseline_v5", "Clean V5 re-fit, original validation policy", baseline,
           "Clean common test; ablation reference", validation=clean_validation)

    v4_model, v4_scaler = (joblib.load(path) for path in BASELINE_FILES[:2])
    v4_model.n_jobs = 1
    v4 = evaluate(test, score((v4_model, v4_scaler), test), OLD_THRESHOLD)
    record(writer, handle, "baseline_v4", "Saved realtime V4 on the same clean test", v4,
           "Clean common test; frozen reference")

    best_id, best_validation, best_test = "baseline_v5", clean_validation, baseline
    best_train = DEFAULT_OUTPUT / "train_data.csv"
    tested = []
    reasons = []
    for run_id, description, transform in variants:
        changed, provenance = transform()
        output = DATA / run_id
        output.mkdir()
        resulting_train = output / "train_data.csv"
        changed[COLUMNS].to_csv(resulting_train, index=False)
        provenance.insert(0, "output_csv_line", np.arange(len(train) + 2, len(changed) + 2))
        provenance.to_csv(output / "added_row_provenance.csv", index=False)
        candidate_pair = fit(pd.read_csv(resulting_train, float_precision="round_trip"))
        save_model(output, candidate_pair)
        candidate_scores = score(candidate_pair, validation)
        threshold, trials = calibrate_threshold(candidate_scores, validation)
        candidate_validation = validation_summary(validation, candidate_scores, threshold, trials)
        selected_on_validation = validation_key(candidate_validation) < validation_key(best_validation)
        result = evaluate(test, score(candidate_pair, test), threshold)
        record(writer, handle, run_id, description, result, "Clean common test",
               validation=candidate_validation, original_train_rows=len(train), added_rows=len(provenance))
        tested.append(run_id)
        if selected_on_validation:
            best_id, best_validation, best_test = run_id, candidate_validation, result
            best_train = resulting_train
        reasons = stop_reason(result, baseline)
        if reasons:
            break

    stress = [
        ("05_tight_threshold", "Validation: impose alpha=0.5% without per-fault recall gate",
         lambda: (test, test_scores, next(r["threshold"] for r in clean_trials if r["alpha"] == .005))),
        ("06_test_drift", "Test: apply -3% voltage/power and +4% RPM to every row",
         lambda: score_drift(test, clean_pair, clean_threshold, -.03, .04, "06_test_drift")),
        ("07_stronger_drift", "Test: apply -6% voltage/power and +8% RPM to every row",
         lambda: score_drift(test, clean_pair, clean_threshold, -.06, .08, "07_stronger_drift")),
        ("08_tightest_threshold", "Validation: impose alpha=0.25% without per-fault recall gate",
         lambda: (test, test_scores, next(r["threshold"] for r in clean_trials if r["alpha"] == .0025))),
    ]
    if not reasons:
        for run_id, description, apply_stress in stress:
            frame, scores, threshold = apply_stress()
            result = evaluate(frame, scores, threshold)
            record(writer, handle, run_id, description, result, "Stress on fixed V5; excluded from selection")
            tested.append(run_id)
            reasons = stop_reason(result, baseline)
            if reasons:
                break

    shutil.copyfile(best_train, DATA / "best_train_data.csv")
    write_json(REPORTS / "selection.json", {
        "winner": best_id,
        "selection_rule": "Validation-only: satisfy V5 calibration gate; minimize worst chronological "
                          "medium-load half FPR, then medium-load FP, then total Normal FP. Ties retain earlier run.",
        "train_target_cutoffs": cutoffs,
        "validation": best_validation,
        "clean_test": best_test,
        "completed_variants": tested,
        "stop_reason": reasons or ["Configured variant limit reached"],
        "best_train_sha256": sha256(DATA / "best_train_data.csv"),
        "limitations": ["Retrospective test was already examined in DATA-001.",
                        "Splits are chronological blocks from the same runs.",
                        "Stress changes are simulated and their test metrics are excluded from selection."],
    })


def score_drift(test: pd.DataFrame, clean_pair: tuple, threshold: float, voltage_delta: float,
                rpm_delta: float, run_id: str) -> tuple:
    changed = drift(test, 1 + voltage_delta, 1 + rpm_delta, run_id)
    return changed, score(clean_pair, changed), threshold


def main() -> None:
    if DATA.exists() or REPORTS.exists():
        raise SystemExit("Ablation output already exists; preserve it before starting another run.")
    before = protected_hashes()
    DATA.mkdir(parents=True)
    REPORTS.mkdir(parents=True)
    try:
        with (REPORTS / "ablation_results.csv").open("x", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            run(writer, handle)
    finally:
        after = protected_hashes()
        changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
        write_json(REPORTS / "protected_sha256.json", {
            "protected_files": len(before), "changed_paths": changed, "before": before, "after": after,
        })
        if changed:
            raise RuntimeError(f"Protected files changed: {changed}")


if __name__ == "__main__":
    main()
