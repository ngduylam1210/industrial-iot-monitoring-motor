"""Reproduce training and evaluation for the registered PC model without replacing it."""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd

from build_normal_first_v5 import FEATURES, PC, ROOT, calibrate_threshold, sha256
from run_codex_ablation import evaluate, fit, score, write_json

sys.path.insert(0, str(ROOT / "current" / "tools"))
from project_layout import pc_artifact, pc_model_profile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New output directory for model, scaler and report")
    args = parser.parse_args()
    profile = pc_model_profile()
    if profile["features"] != FEATURES:
        raise ValueError(f"Unexpected feature order: {profile['features']}")
    train_path = pc_artifact(profile, "training_dataset", "training_sha256")
    validation_path = pc_artifact(profile, "validation_dataset", "validation_sha256")
    test_path = pc_artifact(profile, "test_dataset", "test_sha256")
    train = pd.read_csv(train_path, float_precision="round_trip")
    validation = pd.read_csv(validation_path)
    test = pd.read_csv(test_path)
    lineage = pd.read_csv(test_path.with_name("row_provenance.csv")).query("split == 'test'")
    if not np.array_equal(lineage.output_row.to_numpy(), np.arange(2, len(test) + 2)):
        raise ValueError("Test CSV and row provenance are misaligned.")
    test = test.assign(source_file=lineage.source_file.to_numpy(), source_row=lineage.source_row.to_numpy())

    pair = fit(train)
    threshold, trials = calibrate_threshold(score(pair, validation), validation)
    selected = next(trial for trial in trials if trial.get("selected"))
    if not selected["recall_constraint_pass"]:
        raise ValueError("Validation did not pass the configured recall gate.")
    result = evaluate(test, score(pair, test), threshold)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output = args.output or PC / "models" / "training_runs" / f"{profile['version']}_{timestamp}"
    output.mkdir(parents=True, exist_ok=False)
    model, scaler = pair
    model_path, scaler_path = output / "isolation_forest.pkl", output / "scaler.pkl"
    joblib.dump(model, model_path)
    joblib.dump(scaler, scaler_path)
    write_json(output / "evaluation.json", {
        "model_id": profile["model_id"], "features": FEATURES,
        "training_data": str(train_path.relative_to(ROOT)), "training_sha256": profile["training_sha256"],
        "training_samples": len(train), "validation_data": str(validation_path.relative_to(ROOT)),
        "test_data": str(test_path.relative_to(ROOT)), "calibration_trials": trials,
        "expected_active_threshold": profile["decision_threshold"], "test_metrics": result,
        "model_sha256": sha256(model_path), "scaler_sha256": sha256(scaler_path),
    })
    print(f"{profile['version']}: {len(train):,} train; threshold={threshold:.16f}; "
          f"F1={result['f1']:.4%}; FP={result['fp']}; FN={result['fn']}")
    print(f"Artifacts: {output.resolve()}")


if __name__ == "__main__":
    main()
