"""ORG-001 path-only edits following the recorded file migration."""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOTSTRAP = '''# ORG-001: locate the shared layout helper from any working directory.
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

'''


def update_script(path: Path, version: str) -> bool:
    text = path.read_text(encoding="utf-8-sig")
    if "# ORG-001: locate" in text:
        return False
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))

    def offset(line: int, col: int) -> int:
        return starts[line - 1] + len(lines[line - 1].encode("utf-8")[:col].decode("utf-8"))

    def bounds(node: ast.AST) -> tuple[int, int]:
        return offset(node.lineno, node.col_offset), offset(node.end_lineno, node.end_col_offset)

    edits: list[tuple[int, int, str]] = []

    def replace(node: ast.AST, replacement: str) -> None:
        start, end = bounds(node)
        if any(left <= start and end <= right for left, right, _ in edits):
            return
        edits[:] = [(left, right, value) for left, right, value in edits
                    if not (start <= left and right <= end)]
        edits.append((start, end, replacement))

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in {"resolve_data_path", "resolve_model_path"}:
            helper = "_resolve_data" if node.name == "resolve_data_path" else "_resolve_model"
            first = node.body[0]
            last = node.body[-1]
            left, _ = bounds(first)
            _, right = bounds(last)
            edits.append((left, right, f"return {helper}(filename, version={version!r}, base_dir=base_dir)"))
        if not isinstance(node, ast.Assign) or len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        name = node.targets[0].id
        value = ast.get_source_segment(text, node.value)
        if name == "DATA_DIR":
            replacement = f"_data_directory({version!r})"
            if path.name in {"collect_data.py", "read_motor_usb.py"}:
                replacement = 'str(_raw_directory() / "measurements")'
            elif path.name == "check_voltage_coverage_v3.py":
                replacement = f'str(_LayoutPath(_data_directory({version!r})) / "generated-normal")'
            replace(node.value, replacement)
        elif name == "MODEL_DIR":
            replace(node.value, f"_model_directory({version!r})")
        elif name == "DATAMAIN_DIR":
            replace(node.value, 'str(_LayoutPath(_data_directory("v4")) / "datamain")')
        elif name == "LOG_DIR":
            replace(node.value, 'str(_raw_directory() / "realtime_logs")')
        elif name in {"V3_DIR", "OUT_DIR"} and version == "v3":
            replace(node.value, 'str(_LayoutPath(_data_directory("v3")) / "generated-normal")')
        elif name in {"INPUT_FILE", "FILE", "DATA"}:
            if any(isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.endswith((".csv", ".xlsx")) for n in ast.walk(node.value)):
                expression = f"_resolve_data({value}, version={version!r})"
                if path.name.startswith("plot_"):
                    expression = f"_LayoutPath({expression})"
                replace(node.value, expression)
        elif name in {"MODEL", "SCALER"} and path.name.startswith("plot_"):
            replace(node.value, f"_LayoutPath(_resolve_model({value}, version={version!r}))")
        elif name == "excel_files" and path.name == "prepare_dataset.py":
            replace(node.value, '[str(p) for p in sorted(_raw_directory().rglob("*.xlsx"))]')

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        function = ast.unparse(node.func)
        helper = "_resolve_data" if function in {"pd.read_csv", "pd.read_excel"} else "_resolve_model" if function == "joblib.load" else None
        if helper:
            original = ast.get_source_segment(text, node.args[0])
            replace(node.args[0], f"{helper}({original}, version={version!r})")
    if not edits:
        return False
    insertion_node = tree.body[0]
    if isinstance(insertion_node, ast.Expr) and isinstance(insertion_node.value, ast.Constant) and isinstance(insertion_node.value.value, str):
        insertion = starts[insertion_node.end_lineno]
    else:
        insertion = 0
    edits.append((insertion, insertion, BOOTSTRAP))
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    ast.parse(text)
    path.write_text(text, encoding="utf-8")
    return True


def main() -> None:
    manifest = json.loads((ROOT / "engineering/ORG-001-moves.json").read_text(encoding="utf-8"))
    if manifest["status"] != "MOVED_HASHES_VERIFIED":
        raise SystemExit("Move verification must complete before path updates.")
    changed = []
    roots = [(ROOT / "current/STM32_Project/scripts", "v4")]
    roots += [(ROOT / "archived" / version / "scripts", version) for version in ("v0", "v1", "v2", "v3")]
    for directory, version in roots:
        for path in sorted(directory.rglob("*.py")):
            if "__pycache__" not in path.parts and update_script(path, version):
                changed.append(path.relative_to(ROOT).as_posix())
    (ROOT / "engineering/ORG-001-path-edits.json").write_text(
        json.dumps({"task": "ORG-001", "scripts": changed}, indent=2) + "\n", encoding="utf-8")
    print(f"Updated paths in {len(changed)} Python scripts; no detection/training parameters changed.")


if __name__ == "__main__":
    main()
