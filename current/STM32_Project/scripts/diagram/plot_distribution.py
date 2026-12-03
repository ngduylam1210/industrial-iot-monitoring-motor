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


import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# =====================================================
# 1. CẤU HÌNH ĐƯỜNG DẪN
# =====================================================

# Vị trí: STM32_Project/scripts/diagram/
BASE_DIR = Path(__file__).resolve().parent

# Thư mục gốc STM32_Project
PROJECT_DIR = BASE_DIR.parent.parent

# Dữ liệu chuẩn dùng trong nghiên cứu V4 (từ thư mục datamain)
INPUT_FILE = (
    _LayoutPath(_resolve_data(PROJECT_DIR
    / "data"
    / "datamain"
    / "dataset_main.csv", version='v4'))
)

# Thư mục xuất biểu đồ
OUTPUT_DIR = PROJECT_DIR / "reports" / "figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_IMG = OUTPUT_DIR / "data_distribution_v4.png"

# =====================================================
# 2. ĐỌC DỮ LIỆU
# =====================================================

if not INPUT_FILE.is_file():
    raise FileNotFoundError(
        f"Không tìm thấy file dữ liệu:\n{INPUT_FILE}"
    )

print(f"[INFO] Đọc dữ liệu: {INPUT_FILE}")

df = pd.read_csv(_resolve_data(INPUT_FILE, version='v4'))

required_columns = ["mA", "rpm", "label"]

missing = [
    col for col in required_columns
    if col not in df.columns
]

if missing:
    raise ValueError(
        f"Dataset thiếu các cột: {missing}"
    )

for col in required_columns:
    df[col] = pd.to_numeric(
        df[col], errors="coerce"
    )

# Loại bỏ bản ghi không hợp lệ cho biểu đồ
df = df.dropna(subset=required_columns)
df = df[df["label"].isin([0, 1])].copy()

# =====================================================
# 3. PHÂN LOẠI THEO NHÃN GỐC
# =====================================================

normal_data = df[df["label"] == 0]
anomaly_data = df[df["label"] == 1]

print("\n========== THỐNG KÊ DATASET V4 ==========")
print(f"Tổng số mẫu : {len(df):,}")
print(f"Normal      : {len(normal_data):,}")
print(f"Anomaly     : {len(anomaly_data):,}")
print("=========================================\n")

# =====================================================
# 4. VẼ BIỂU ĐỒ SCATTER
# =====================================================

fig, ax = plt.subplots(figsize=(11, 7))

# Normal - màu xanh
ax.scatter(
    normal_data["mA"],
    normal_data["rpm"],
    color="#2563EB",
    marker="o",
    s=12,
    alpha=0.35,
    edgecolors="none",
    label=f"Normal (n={len(normal_data):,})",
    rasterized=True,
    zorder=2
)

# Anomaly - màu đỏ
ax.scatter(
    anomaly_data["mA"],
    anomaly_data["rpm"],
    color="#DC2626",
    marker="x",
    s=18,
    alpha=0.55,
    linewidths=0.7,
    label=f"Anomaly (n={len(anomaly_data):,})",
    rasterized=True,
    zorder=3
)

# =====================================================
# 5. ĐỊNH DẠNG BIỂU ĐỒ
# =====================================================

ax.set_title(
    "Phân bố dòng điện và tốc độ quay - Dataset V4",
    fontsize=15,
    fontweight="bold",
    pad=16
)

ax.set_xlabel(
    "Dòng điện (mA)",
    fontsize=12
)

ax.set_ylabel(
    "Tốc độ quay (RPM)",
    fontsize=12
)

ax.grid(
    True,
    linestyle="--",
    linewidth=0.6,
    alpha=0.3
)

ax.legend(
    loc="best",
    fontsize=11,
    frameon=True
)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax.tick_params(axis="both", labelsize=11)

fig.tight_layout()

# =====================================================
# 6. XUẤT HÌNH CHẤT LƯỢNG CAO
# =====================================================

fig.savefig(
    OUTPUT_IMG,
    dpi=300,
    bbox_inches="tight",
    facecolor="white"
)

print(f"[SUCCESS] Đã lưu biểu đồ:\n{OUTPUT_IMG}")
plt.close(fig)
