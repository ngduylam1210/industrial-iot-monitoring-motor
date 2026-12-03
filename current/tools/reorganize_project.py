"""ORG-001: preserve files while moving the original layout into lifecycle folders."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "engineering/ORG-001-moves.json"


def inside(relative: str) -> Path:
    path = (ROOT / relative).resolve()
    if path == ROOT or not path.is_relative_to(ROOT):
        raise ValueError(f"Path outside project: {relative}")
    return path


def build_plan() -> list[tuple[str, str]]:
    plan: list[tuple[str, str]] = []

    def add(source: str, destination: str) -> None:
        if inside(source).exists():
            plan.append((source, destination))

    for name in ("data", "models", "scripts"):
        add(f"STM32_Project/{name}_backup_pre_audit", f"obsolete/backups/pre-audit/{name}")
    for name in ("Debug", "Release"):
        add(f"STM32_Project/motor/{name}", f"obsolete/build-artifacts/motor/{name}")
    add("STM32_Project/motor/Antigravity-cheaper", "obsolete/tools/Antigravity-cheaper")
    for path in sorted((ROOT / "STM32_Project/motor").glob("*.ps1")):
        add(path.relative_to(ROOT).as_posix(), f"obsolete/firmware-patches/{path.name}")
    add("STM32_Project/motor/Core/Src/main.c.bak", "obsolete/firmware-backups/main.c.bak")
    add("STM32_Project/motor/Core/Src/embedded_motor_roadmap.code-workspace",
        "obsolete/workspaces/embedded_motor_roadmap.code-workspace")
    add("STM32_Project/motor/Architecture/README.md", "archived/design-records/firmware-original.md")
    add("dashboard/.npm-cache", "obsolete/caches/dashboard/npm")
    add("dashboard/.verification", "obsolete/verification-tools/dashboard")
    add("STM32_Project/scripts/__pycache__", "obsolete/caches/python/scripts")

    v1_prep = {"prepare_dataset.py", "clean_data.py", "fix_time.py", "check_data.py",
               "check_time.py", "check_physics.py", "prepare_scaler.py", "split_dataset.py",
               "visualize_data.py"}
    for path in sorted((ROOT / "STM32_Project/scripts/archive/v1_v2_data_prep").glob("*.py")):
        version = "v0" if path.name == "generate_sample.py" else "v1" if path.name in v1_prep else "v2"
        add(path.relative_to(ROOT).as_posix(), f"archived/{version}/scripts/data-prep/{path.name}")
    for path in sorted((ROOT / "STM32_Project/scripts/archive/v1_v2_research").glob("*.py")):
        version = "v1" if path.name in {"train_isolation_forest_v1.py", "analyze_validation.py", "analyze_normal_regions.py"} else "v2"
        add(path.relative_to(ROOT).as_posix(), f"archived/{version}/scripts/research/{path.name}")
    add("STM32_Project/scripts/archive/v3_research", "archived/v3/scripts/research")
    add("STM32_Project/scripts/archive", "archived/research-index")
    for name in ("alarm_filter.py", "motor_pipeline.py", "train_model.py", "evaluate_model.py", "test_motor_pipeline.py"):
        add(f"STM32_Project/scripts/{name}", f"archived/v2/scripts/{name}")

    add("STM32_Project/data/archive", "archived/v1/data/in-progress/splits")
    add("STM32_Project/data/splits/v2", "archived/v2/data/in-progress/splits")
    add("STM32_Project/data/splits/v3", "archived/v3/data/in-progress/splits")
    add("STM32_Project/data/raw/normal_v3", "archived/v3/data/in-progress/generated-normal")
    for path in sorted((ROOT / "STM32_Project/data/processed").iterdir()):
        if path.name in {"normal_light_load.csv", "normal_medium_load.csv"}:
            destination = f"archived/v2/data/in-progress/generated-normal/{path.name}"
        elif path.suffix == ".png":
            destination = f"archived/v1/reports/figures/{path.name}"
        else:
            destination = f"archived/v1/data/in-progress/processed/{path.name}"
        add(path.relative_to(ROOT).as_posix(), destination)
    add("STM32_Project/data/datamain", "current/STM32_Project/data/in-progress/datamain")
    add("STM32_Project/data/realtime_logs", "current/STM32_Project/data/raw/realtime_logs")
    for path in sorted((ROOT / "STM32_Project/data/raw").glob("*")):
        if path.is_file():
            group = "reference-xlsx" if path.suffix == ".xlsx" else "measurements"
            add(path.relative_to(ROOT).as_posix(), f"current/STM32_Project/data/raw/{group}/{path.name}")
    for path in sorted((ROOT / "STM32_Project/models/active").glob("*.pkl")):
        destination = f"archived/v2/models/{path.name}" if "v2" in path.name else f"current/STM32_Project/models/{path.name}"
        add(path.relative_to(ROOT).as_posix(), destination)
    for path in sorted((ROOT / "STM32_Project/models/archive").glob("*.pkl")):
        version = "v0" if path.name == "isolation_forest.pkl" else "v1"
        add(path.relative_to(ROOT).as_posix(), f"archived/{version}/models/{path.name}")
    add("STM32_Project/reports/evaluation_results", "archived/v2/reports/evaluation_results")
    add("STM32_Project/reports/dataset_manifest.csv", "archived/audits/2026-10-28/dataset_manifest.csv")
    add("STM32_Project/docs", "archived/audits/2026-10-28/docs")
    add("STM32_Project/PIPELINE_CODE_SUMMARY.md", "current/STM32_Project/docs/PIPELINE_CODE_SUMMARY.md")
    add("DEBUG_GUIDE.md", "current/docs/DEBUG_GUIDE.md")
    add("LIBRARIES.md", "current/docs/LIBRARIES.md")
    add("archive", "archived/project-history")
    add("dashboard", "current/dashboard")
    add("designs", "current/designs")
    add("STM32_Project", "current/STM32_Project")
    return plan


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        result = hashlib.file_digest(handle, "sha256")
    return result.hexdigest()


def main() -> None:
    if MANIFEST.exists():
        raise SystemExit("Migration manifest already exists; refusing to run twice.")
    plan = build_plan()
    roots = [ROOT / name for name in ("STM32_Project", "dashboard", "designs", "archive")]
    files = [path for base in roots for path in base.rglob("*") if path.is_file()]
    files += [ROOT / name for name in ("DEBUG_GUIDE.md", "LIBRARIES.md")]
    records = []
    for path in files:
        old = path.relative_to(ROOT)
        new = old
        for source, destination in plan:
            try:
                tail = new.relative_to(Path(source))
            except ValueError:
                continue
            new = Path(destination) / tail
        # Installed npm dependencies move atomically with their application.
        # Record every path/size, and hash project sources, datasets and models.
        file_hash = None if "node_modules" in path.parts else digest(path)
        records.append({"old": old.as_posix(), "new": new.as_posix(),
                        "bytes": path.stat().st_size, "sha256_before": file_hash})
    if len({item["new"] for item in records}) != len(records):
        raise ValueError("Migration would merge two existing files.")
    payload = {"task": "ORG-001", "status": "PLANNED", "operations": plan, "files": records}
    MANIFEST.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # All directory targets are resolved and checked before moving anything.
    for source, destination in plan:
        inside(source)
        inside(destination)
    for source, destination in plan:
        src, dst = inside(source), inside(destination)
        if dst.exists():
            # Only the final project container may already exist from earlier moves.
            if source != "STM32_Project":
                raise FileExistsError(dst)
            for child in list(src.iterdir()):
                target = dst / child.name
                if target.exists():
                    merge_directories(child, target)
                else:
                    child.rename(target)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dst)
    for item in records:
        path = inside(item["new"])
        if (not path.is_file() or path.stat().st_size != item["bytes"] or
                (item["sha256_before"] is not None and digest(path) != item["sha256_before"])):
            raise RuntimeError(f"File changed during move: {item['old']}")
    payload["status"] = "MOVED_HASHES_VERIFIED"
    MANIFEST.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    hashed = sum(item["sha256_before"] is not None for item in records)
    print(f"Moved {len(plan)} entries; verified {len(records)} paths/sizes and {hashed} hashes; nothing deleted.")


def merge_directories(source: Path, destination: Path) -> None:
    if not source.resolve().is_relative_to(ROOT) or not destination.resolve().is_relative_to(ROOT):
        raise ValueError("Merge escaped project directory")
    if not source.is_dir() or not destination.is_dir():
        raise FileExistsError(destination)
    for child in list(source.iterdir()):
        target = destination / child.name
        if target.exists():
            merge_directories(child, target)
        else:
            child.rename(target)
    source.rmdir()  # Empty directory only; no file deletion.


if __name__ == "__main__":
    main()
