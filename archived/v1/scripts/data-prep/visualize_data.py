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

import pandas as pd
import matplotlib.pyplot as plt
import os

# ============ ĐƯỜNG DẪN ============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = _data_directory('v1')
INPUT_FILE = _resolve_data(os.path.join(DATA_DIR, "dataset_combined.csv"), version='v1')

# Đọc dữ liệu
print(f"Đang đọc dữ liệu từ: {INPUT_FILE}")
df = pd.read_csv(_resolve_data(INPUT_FILE, version='v1'))

# ============ VẼ BIỂU ĐỒ ============
# Tạo figure với 3 biểu đồ con xếp dọc
fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)

# Lấy dữ liệu Normal và Anomaly
normal_data = df[df['label'] == 0]
anomaly_data = df[df['label'] == 1]

# 1. Biểu đồ Dòng điện (mA)
axes[0].scatter(normal_data.index, normal_data['mA'], c='blue', s=5, label='Normal', alpha=0.5)
axes[0].scatter(anomaly_data.index, anomaly_data['mA'], c='red', s=5, label='Anomaly', alpha=0.5)
axes[0].set_ylabel('Dòng điện (mA)')
axes[0].legend(loc='upper right')
axes[0].grid(True)
axes[0].set_title('Phân bố Dòng điện (mA) giữa Normal và Anomaly')

# 2. Biểu đồ Tốc độ (RPM)
axes[1].scatter(normal_data.index, normal_data['rpm'], c='blue', s=5, alpha=0.5)
axes[1].scatter(anomaly_data.index, anomaly_data['rpm'], c='red', s=5, alpha=0.5)
axes[1].set_ylabel('Tốc độ (RPM)')
axes[1].grid(True)
axes[1].set_title('Phân bố Tốc độ (RPM) giữa Normal và Anomaly')

# 3. Biểu đồ Công suất (mW)
axes[2].scatter(normal_data.index, normal_data['mW'], c='blue', s=5, alpha=0.5)
axes[2].scatter(anomaly_data.index, anomaly_data['mW'], c='red', s=5, alpha=0.5)
axes[2].set_ylabel('Công suất (mW)')
axes[2].set_xlabel('Chỉ số mẫu (Sample Index)')
axes[2].grid(True)
axes[2].set_title('Phân bố Công suất (mW) giữa Normal và Anomaly')

plt.tight_layout()
output_plot = os.path.join(DATA_DIR, "data_distribution.png")
plt.savefig(output_plot, dpi=150)
print(f"\n[+] Đã lưu biểu đồ tại: {output_plot}")
plt.show()