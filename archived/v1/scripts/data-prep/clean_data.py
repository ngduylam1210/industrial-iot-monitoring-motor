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
import os

DATA_DIR = _data_directory('v1')
INPUT_FILE = _resolve_data(os.path.join(DATA_DIR, "dataset_combined.csv"), version='v1')
OUTPUT_FILE = os.path.join(DATA_DIR, "dataset_clean.csv")

df = pd.read_csv(_resolve_data(INPUT_FILE, version='v1'))
print(f"Tổng số mẫu ban đầu: {len(df)}")

# TIÊU CHÍ LỌC MỚI:
# 1. Mẫu Anomaly thực sự: Phải có dấu hiệu bất thường (Dòng > 600mA HOẶC RPM < 50)
is_really_anomaly = (df['mA'] > 600) | (df['rpm'] < 50)

# 2. Mẫu Normal thực sự: Phải có dấu hiệu bình thường (Dòng < 900mA VÀ RPM > 20)
is_really_normal = (df['mA'] < 900) & (df['rpm'] > 20)

# Lọc dữ liệu
df_anomaly_clean = df[(df['label'] == 1) & is_really_anomaly]
df_normal_clean = df[(df['label'] == 0) & is_really_normal]

# Gộp lại
df_clean = pd.concat([df_normal_clean, df_anomaly_clean], ignore_index=True)

print(f"\n=== KẾT QUẢ LÀM SẠCH ===")
print(f"Tổng số mẫu sau khi làm sạch: {len(df_clean)}")
print(f"Normal (Nhãn 0): {len(df_normal_clean)}")
print(f"Anomaly (Nhãn 1): {len(df_anomaly_clean)}")

# Thống kê tỷ lệ
ratio = len(df_normal_clean) / len(df_clean) * 100
print(f"Tỷ lệ Normal: {ratio:.1f}%")

df_clean.to_csv(OUTPUT_FILE, index=False)
print(f"\nĐã lưu file sạch tại: {OUTPUT_FILE}")