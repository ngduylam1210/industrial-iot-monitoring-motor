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
import numpy as np
import os

np.random.seed(42)

SAMPLE_RATE = 100  # Hz

def generate_normal(duration_s, scenario):
    """Tạo dữ liệu bình thường"""
    n = duration_s * SAMPLE_RATE
    t = np.arange(n) / SAMPLE_RATE
    
    rpm = 150 + np.random.normal(0, 1, n)
    current = 65 + np.random.normal(0, 1, n)
    voltage = 12.0 + np.random.normal(0, 0.05, n)
    
    if scenario == 'light_load':
        rpm -= 20
        current += 50
    elif scenario == 'heavy_load':
        rpm -= 80
        current += 300
    
    power = voltage * current / 1000
    
    return pd.DataFrame({
        'timestamp': (t * 1000).astype(int),
        'rpm': rpm,
        'current_mA': current,
        'voltage_V': voltage,
        'power_mW': power * 1000,
        'pwm': 100,
        'label': 0,
        'scenario': scenario
    })

def generate_anomaly(duration_s, scenario):
    """Tạo dữ liệu bất thường"""
    n = duration_s * SAMPLE_RATE
    t = np.arange(n) / SAMPLE_RATE
    
    if scenario == 'stall':
        rpm = np.random.normal(0, 0.5, n)
        current = np.random.normal(1300, 20, n)
        voltage = np.random.normal(11.9, 0.05, n)
    elif scenario == 'overload':
        rpm = np.random.normal(30, 2, n)
        current = np.random.normal(1000, 30, n)
        voltage = np.random.normal(11.9, 0.05, n)
    elif scenario == 'misalign':
        rpm = 90 + 10 * np.sin(2 * np.pi * 5 * t) + np.random.normal(0, 2, n)
        current = 400 + 50 * np.sin(2 * np.pi * 5 * t) + np.random.normal(0, 10, n)
        voltage = np.random.normal(12.0, 0.05, n)
    
    power = voltage * current / 1000
    
    return pd.DataFrame({
        'timestamp': (t * 1000).astype(int),
        'rpm': rpm,
        'current_mA': current,
        'voltage_V': voltage,
        'power_mW': power * 1000,
        'pwm': 100,
        'label': 1,
        'scenario': f'anomaly_{scenario}'
    })

# ============ TẠO DATASET ============
print("Đang tạo dataset mẫu...")

df1 = generate_normal(60, 'no_load')
df2 = generate_normal(60, 'light_load')
df3 = generate_normal(60, 'heavy_load')
df4 = generate_anomaly(10, 'stall')
df5 = generate_anomaly(10, 'overload')
df6 = generate_anomaly(10, 'misalign')

df = pd.concat([df1, df2, df3, df4, df5, df6], ignore_index=True)
df['timestamp'] = np.arange(len(df)) * 10

# Tạo thư mục
DATA_DIR = _data_directory('v0')
os.makedirs(DATA_DIR, exist_ok=True)
df.to_csv(os.path.join(DATA_DIR, 'sample_dataset.csv'), index=False)

print(f"\n=== KẾT QUẢ ===")
print(f"Tổng mẫu: {len(df)}")
print(f"Normal: {len(df[df['label']==0])}")
print(f"Anomaly: {len(df[df['label']==1])}")
print(f"\nĐã lưu: ../data/sample_dataset.csv")