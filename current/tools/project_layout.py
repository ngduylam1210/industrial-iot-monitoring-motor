"""Shared path lookup for the current workflow and archived experiments.

This module only resolves locations. It never edits measurements, labels or models.
"""
import hashlib
import json
from pathlib import Path

PROJECT_ROOT = next(parent for parent in Path(__file__).resolve().parents
                    if (parent / "project_state.yaml").is_file())
CURRENT_PC = PROJECT_ROOT / "current" / "STM32_Project"
MODEL_REGISTRY = CURRENT_PC / "reports" / "model_registry.json"


def pc_model_profile(version: str | None = None) -> dict:
    """Read a registered PC model bundle, using the project default if omitted."""
    registry = json.loads(MODEL_REGISTRY.read_text(encoding="utf-8"))
    requested = version or registry["active_pc_version"]
    for entry in registry["models"]:
        if entry["version"] == requested and "model_id" in entry:
            profile = entry.copy()
            for field in ("path", "scaler_path", "training_dataset", "validation_dataset", "test_dataset"):
                if field in profile:
                    profile[field] = PROJECT_ROOT / profile[field]
            return profile
    raise ValueError(f"Unknown PC model profile: {requested}")


def pc_artifact(profile: dict, path_field: str, hash_field: str) -> Path:
    """Return the exact registered artifact after verifying its content."""
    path = profile[path_field]
    if hashlib.sha256(path.read_bytes()).hexdigest() != profile[hash_field]:
        raise ValueError(f"SHA-256 mismatch for {profile['version']}: {path}")
    return path


def version_directory(version: str) -> Path:
    if version not in {"v0", "v1", "v2", "v3", "v4"}:
        raise ValueError(f"Unknown version: {version}")
    return CURRENT_PC if version == "v4" else PROJECT_ROOT / "archived" / version


def data_directory(version: str) -> str:
    return str(version_directory(version) / "data" / "in-progress")


def model_directory(version: str) -> str:
    return str(version_directory(version) / "models")


def raw_directory() -> Path:
    return CURRENT_PC / "data" / "raw"


def _existing_file(filename: str, roots: list[Path]) -> str | None:
    requested = Path(filename)
    if requested.is_absolute() and requested.is_file():
        return str(requested)
    # Legacy scripts used flat data folders. Resolve their basenames in the
    # versioned splits/processed/generated-normal folders without copying data.
    name = requested.name
    names = [name]
    if name == "train_normal_v2.csv":
        names.append("train_v2.csv")  # Byte-identical alias removed in the old audit.
    for root in roots:
        for candidate_name in names:
            candidate = root / candidate_name
            if candidate.is_file():
                return str(candidate)
        matches = sorted(path for path in root.rglob("*")
                         if path.is_file() and path.name in names) if root.is_dir() else []
        if matches:
            return str(matches[0])
    return None


def resolve_data_path(filename: str, version: str = "v4", base_dir: str | None = None) -> str:
    preferred = Path(base_dir) if base_dir is not None else Path(data_directory(version))
    if base_dir is None and version == "v4" and Path(filename).name in {
        "train_data.csv", "test_data.csv", "dataset_main.csv",
    }:
        preferred = preferred / "datamain"
    # Cross-version dependencies are historical: V2 regression tests use V3
    # normal sessions; V2 dataset assembly uses V1 anomaly splits.
    versions = list(dict.fromkeys([version, "v2", "v1", "v3", "v0"]))
    roots = [preferred] + [Path(data_directory(item)) for item in versions]
    roots.append(raw_directory())
    return _existing_file(filename, roots) or str(preferred / Path(filename).name)


def resolve_model_path(filename: str, version: str = "v4", base_dir: str | None = None) -> str:
    preferred = Path(base_dir) if base_dir is not None else Path(model_directory(version))
    versions = list(dict.fromkeys([version, "v2", "v1", "v3", "v0"]))
    roots = [preferred] + [Path(model_directory(item)) for item in versions]
    return _existing_file(filename, roots) or str(preferred / Path(filename).name)
