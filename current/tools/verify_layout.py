"""Validate ORG-001 relocation without training, serial access or data edits."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from project_layout import PROJECT_ROOT, resolve_data_path, resolve_model_path


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify() -> dict:
    manifest_path = PROJECT_ROOT / "engineering/ORG-001-moves.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    path_edits = json.loads((PROJECT_ROOT / "engineering/ORG-001-path-edits.json").read_text(encoding="utf-8"))
    editable = set(path_edits["scripts"]) | {
        "current/STM32_Project/reports/model_registry.json",
        "current/STM32_Project/docs/PIPELINE_CODE_SUMMARY.md",
        "current/STM32_Project/motor/motor Debug.launch",
        "current/docs/DEBUG_GUIDE.md",
        "current/docs/LIBRARIES.md",
        "current/dashboard/docs/VERIFICATION.md",
    }
    missing, unexpected_changes, changed = [], [], []
    checked_hashes = 0
    for item in manifest["files"]:
        path = PROJECT_ROOT / item["new"]
        if not path.is_file():
            missing.append(item["new"])
            continue
        expected_hash = item["sha256_before"]
        if expected_hash is not None:
            actual_hash = sha256(path)
            checked_hashes += 1
            item["sha256_after"] = actual_hash
            if actual_hash != expected_hash:
                changed.append(item["new"])
                if item["new"] not in editable:
                    unexpected_changes.append(item["new"])
        elif path.stat().st_size != item["bytes"]:
            unexpected_changes.append(item["new"])
    assert not missing, f"Missing files: {missing}"
    assert not unexpected_changes, f"Unexpected content changes: {unexpected_changes}"

    checked_scripts = 0
    for directory in (PROJECT_ROOT / "current/STM32_Project/scripts", PROJECT_ROOT / "current/tools",
                      *(PROJECT_ROOT / "archived" / version / "scripts" for version in ("v0", "v1", "v2", "v3"))):
        for path in directory.rglob("*.py"):
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
            checked_scripts += 1
    data_cases = {
        "v1": ["dataset_combined.csv", "dataset_clean.csv", "dataset_time_fixed.csv", "train.csv", "validation.csv", "test.csv"],
        "v2": ["train_v2.csv", "train_normal_v2.csv", "validation_v2.csv", "test_v2.csv", "normal_light_load.csv", "normal_medium_load.csv"],
        "v3": ["train_normal_v3.csv", "validation_normal_v3.csv", "test_normal_v3.csv", "normal_heavy_load_session_1.csv"],
        "v4": ["train_data.csv", "test_data.csv", "dataset_main.csv"],
    }
    resolved = []
    for version, names in data_cases.items():
        for name in names:
            path = Path(resolve_data_path(name, version=version))
            assert path.is_file(), f"Cannot resolve {version}/{name}"
            resolved.append(path.relative_to(PROJECT_ROOT).as_posix())
    for version, names in {
        "v0": ["isolation_forest.pkl"], "v1": ["isolation_forest_v1.pkl", "scaler.pkl"],
        "v2": ["isolation_forest_v2.pkl", "scaler_v2.pkl"],
        "v4": ["isolation_forest_v4.pkl", "scaler_v4.pkl"],
    }.items():
        for name in names:
            path = Path(resolve_model_path(name, version=version))
            assert path.is_file(), f"Cannot resolve {version}/{name}"
            assert path.parent == PROJECT_ROOT / ("current/STM32_Project/models" if version == "v4" else f"archived/{version}/models")
    # Current datasets must continue to be the exact datasets used before the move.
    for current_name, archived_name in (("train_data.csv", "train_v2.csv"), ("test_data.csv", "test_v2.csv")):
        assert sha256(Path(resolve_data_path(current_name, "v4"))) == sha256(Path(resolve_data_path(archived_name, "v2")))

    manifest["status"] = "VERIFIED_AFTER_PATH_UPDATES"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    result = {"task": "ORG-001", "original_files_present": len(manifest["files"]),
              "hashes_checked": checked_hashes, "intentional_text_edits": changed,
              "python_files_parsed": checked_scripts, "data_paths_resolved": len(resolved),
              "missing_files": missing, "unexpected_changes": unexpected_changes}
    (PROJECT_ROOT / "engineering/ORG-001-integrity.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    result = verify()
    print(f"PASS: {result['original_files_present']} original files present; "
          f"{result['hashes_checked']} hashes checked; {result['python_files_parsed']} Python files parsed; "
          f"{result['data_paths_resolved']} representative data paths resolved; no unexpected changes.")
