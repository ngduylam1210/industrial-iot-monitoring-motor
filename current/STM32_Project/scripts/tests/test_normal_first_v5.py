"""DATA-001: scientific data integrity and evaluation contract tests."""
import importlib.util
import json
from pathlib import Path

import joblib
import numpy as np
import openpyxl
import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "build_normal_first_v5.py"
SPEC = importlib.util.spec_from_file_location("normal_first", SCRIPT)
pipeline = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pipeline)


@pytest.fixture(scope="module")
def built():
    return pipeline.build_frames()


@pytest.fixture(scope="module")
def artifacts():
    output = pipeline.DEFAULT_OUTPUT
    assert (output / "verification.json").exists(), "Run build_normal_first_v5.py first"
    return output


@pytest.mark.parametrize("split", pipeline.SPLITS)
def test_csv_xlsx_values_and_original_presentation(split, built, artifacts):
    frames, _ = built
    csv = pd.read_csv(artifacts / f"{split}_data.csv")
    xlsx = pd.read_excel(artifacts / f"{split}_data.xlsx")
    assert list(csv.columns) == pipeline.COLUMNS
    pd.testing.assert_frame_equal(csv, xlsx)
    pd.testing.assert_frame_equal(csv, frames[split][pipeline.COLUMNS])
    template = openpyxl.load_workbook(pipeline.TEMPLATE)
    book = openpyxl.load_workbook(artifacts / f"{split}_data.xlsx")
    assert book.sheetnames == template.sheetnames
    for old, new in zip(template.active[1], book.active[1]):
        assert old._style == new._style
    assert {k: v.width for k, v in book.active.column_dimensions.items()} == {
        k: v.width for k, v in template.active.column_dimensions.items()}


def test_lineage_matches_original_and_has_temporal_embargo(built, artifacts):
    frames, sources = built
    assert pipeline.verify_frames(frames, sources)["source_rows_disjoint"]
    lineage = pd.read_csv(artifacts / "row_provenance.csv")
    assert len(lineage) == sum(len(frame) for frame in frames.values())
    assert not lineage.duplicated(["source_file", "source_row"]).any()
    for split, frame in frames.items():
        observed = lineage[lineage.split.eq(split)]
        assert observed.output_row.tolist() == list(range(2, len(frame)+2))
        assert observed.source_row.tolist() == frame.source_row.tolist()


def test_duplicate_source_row_is_rejected(built):
    frames, sources = built
    corrupted = dict(frames)
    corrupted["test"] = pd.concat([frames["test"], frames["train"].iloc[:1]], ignore_index=True)
    with pytest.raises(AssertionError, match="leakage"):
        pipeline.verify_frames(corrupted, sources)


def test_target_prevalence_and_original_stall_events(built):
    frames, _ = built
    assert frames["train"].label.eq(0).all()
    for split in ("validation", "test"):
        assert frames[split].label.eq(0).mean() >= 0.98
    combined = pd.concat(frames.values(), ignore_index=True)
    stall = combined[combined.scenario.eq("anomaly_stall")]
    assert len(stall) == 600 and stall.label.eq(1).sum() == 45
    for split, expected in [("validation", 2), ("test", 1)]:
        frame = frames[split]
        result = pipeline.event_metrics(frame, frame.label.to_numpy().astype(bool))
        assert sum(event["scenario"] == "anomaly_stall" for event in result["events"]) == expected
        assert result["detected_events"] == result["event_count"]
        assert all(event["delay_ms"] == 0 for event in result["events"])


def test_fixed_overload_excerpts_and_original_irregular_timestamps(built):
    frames, sources = built
    for split, start in [("validation", 0), ("test", 300000)]:
        excerpt = frames[split].loc[frames[split].scenario.eq("anomaly_overload")]
        assert excerpt.ms.tolist() == list(range(start, start + 10000, 100))
    for source, frame in sources.items():
        if source.endswith(".csv"):
            assert set(frame.ms.diff().dropna()) == {102, 122}
            assert not frame.ms.diff().dropna().eq(100).any()


def test_calibration_requires_each_fault_and_reports_infeasibility():
    frame = pd.DataFrame({"label": [0]*1000 + [1]*20,
                          "scenario": ["normal"]*1000 + ["overload"]*10 + ["stall"]*10})
    scores = np.r_[np.linspace(0, 1, 1000), np.full(20, -1.)]
    threshold, trials = pipeline.calibrate_threshold(scores, frame)
    selected = next(trial for trial in trials if trial.get("selected"))
    assert selected["alpha"] == 0.001 and threshold == selected["threshold"]
    assert selected["recall_constraint_pass"]
    assert all(trial["validation_fpr"] <= trial["alpha"] for trial in trials)
    scores[-10:] = 2  # Undetectable stall: overload alone must not satisfy the policy.
    _, trials = pipeline.calibrate_threshold(scores, frame)
    selected = next(trial for trial in trials if trial.get("selected"))
    assert not selected["recall_constraint_pass"]
    assert selected["validation_recall_by_fault"]["stall"] == 0


def test_protected_hashes_and_baseline_test_not_in_candidate_training(built, artifacts):
    verification = json.loads((artifacts / "verification.json").read_text(encoding="utf-8"))
    assert all(verification["protected_inputs_unchanged"].values())
    manifest = json.loads((artifacts / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert manifest["synthetic_rows"] == 0
    assert manifest["independent_session_holdout"] is False
    for source in manifest["sources"]:
        assert pipeline.sha256(pipeline.ROOT / source["path"]) == source["sha256"]
    frames, _ = built
    train_rows = set(frames["train"][pipeline.COLUMNS].itertuples(index=False, name=None))
    legacy = pd.read_csv(pipeline.BASELINE_FILES[3])
    assert not train_rows.intersection(legacy.itertuples(index=False, name=None))


def test_saved_candidate_reproduces_report_metrics(built, artifacts):
    frames, _ = built
    model = joblib.load(artifacts / "isolation_forest_v5.pkl")
    scaler = joblib.load(artifacts / "scaler_v5.pkl")
    metadata = json.loads((artifacts / "model_metadata.json").read_text(encoding="utf-8"))
    report = json.loads((artifacts / "evaluation.json").read_text(encoding="utf-8"))
    expected = next(r for r in report["comparisons"] if r["model"] == "V5" and
                    r["policy"] == "few_fault_validation" and r["dataset"] == "normal_first_test")
    test = frames["test"]
    score = model.decision_function(scaler.transform(test[pipeline.FEATURES].to_numpy()))
    actual = pipeline.metrics(test, score, metadata["threshold"])
    for key in ("tn", "fp", "fn", "tp", "precision", "recall", "fpr", "detected_events"):
        assert actual[key] == expected[key]
    validation = frames["validation"]
    val_score = model.decision_function(scaler.transform(validation[pipeline.FEATURES].to_numpy()))
    threshold, _ = pipeline.calibrate_threshold(val_score, validation)
    assert threshold == metadata["threshold"]
